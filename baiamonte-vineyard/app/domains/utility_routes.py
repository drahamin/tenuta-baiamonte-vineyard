"""Estate water and off-grid energy operating workspaces."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta, timezone
from math import isfinite
from statistics import mean, median
from typing import Any
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..access import authorize, authorize_admin, request_username
from ..db import fetch_all, fetch_one, transaction
from ..display_data import battery_runtime_with_recent_load, system_status_payload
from ..ha_auth import home_assistant_token
from ..intelligence import record_owner_assisted_cistern_reading
from ..service import estate_id, json_ready
from .cistern_learning import CALIBRATION_REFERENCE, cistern_learning_status


router = APIRouter(prefix="/api/v1/operations", tags=["estate utilities"], dependencies=[Depends(authorize)])

BATTERY_ENTITY_PREFIX = "baiamonte_can_"
SOLAR_ZONE = ZoneInfo("Europe/Rome")
SOLAR_POWER_ENTITY = "sensor.baiamonte_growatt_solar_input_power"
SOLAR_FORECAST_ENTITY = "sensor.baiamonte_growatt_local_solar_forecast"
SOLAR_ENERGY_ENTITY = "sensor.baiamonte_growatt_solar_input_energy"
SOLAR_ACCURACY_ARCHIVE = "sensor.baiamonte_growatt_solar_forecast_accuracy"
SOLCAST_TOMORROW_ENTITY = "sensor.solcast_pv_forecast_forecast_tomorrow"


class CisternReferenceReading(BaseModel):
    level_percent: float = Field(ge=0, le=100)
    confidence: float = Field(default=0.6, ge=0, le=1)
    notes: str = Field(min_length=3, max_length=1000)


def _number(row: dict[str, Any] | None) -> float | None:
    try:
        value = float((row or {}).get("state") if (row or {}).get("state") is not None else (row or {}).get("value"))
        unit = str((row or {}).get("unit") or "")
        return value * 1000 if unit == "kW" else value
    except (TypeError, ValueError):
        return None


def _find(rows: list[dict[str, Any]], terms: tuple[str, ...], units: tuple[str, ...] = ()) -> dict[str, Any] | None:
    ranked = []
    for row in rows:
        text = f"{row.get('entity_id')} {row.get('name')}".casefold().replace("_", " ")
        score = max((len(term) for term in terms if term in text), default=0)
        if score and (not units or str(row.get("unit") or "") in units) and row.get("available"):
            ranked.append((score, row))
    return max(ranked, key=lambda pair: pair[0])[1] if ranked else None


def _entity(rows: list[dict[str, Any]], entity_id: str) -> dict[str, Any] | None:
    return next((row for row in rows if row.get("entity_id") == entity_id and row.get("available")), None)


def _json_mapping(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except (TypeError, ValueError):
            return {}
    return {}


def _cistern_chart_history(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Keep the operational chart on physically calibrated evidence only.

    Older camera experiments used different landmarks and include visually
    dramatic values that are not comparable with the current door/floor
    calibration. They remain retained for audit and model diagnostics, but
    must not be drawn as real fills or drawdowns.
    """
    accepted: list[dict[str, Any]] = []
    excluded = 0
    for row in rows:
        metadata = _json_mapping(row.get("metadata"))
        try:
            level = float(row.get("level_percent"))
            confidence = float(row.get("confidence"))
        except (TypeError, ValueError):
            excluded += 1
            continue
        if metadata.get("calibration_reference") != CALIBRATION_REFERENCE or confidence < 0.35 or not 0 <= level <= 100:
            excluded += 1
            continue
        accepted.append({key: value for key, value in row.items() if key != "metadata"})
    return accepted, excluded


def _battery_bank(rows: list[dict[str, Any]]) -> dict[str, Any]:
    def value(suffix: str) -> Any:
        row = _entity(rows, f"sensor.{BATTERY_ENTITY_PREFIX}{suffix}")
        return _number(row) if row and row.get("unit") else (row or {}).get("state")

    provisioned_count = int(value("bank_provisioned_batteries") or 3)
    active_count = int(value("bank_configured_batteries") or 2)
    packs = []
    for address in range(1, provisioned_count + 1):
        prefix = f"battery_{address}_"
        online = _entity(rows, f"binary_sensor.{BATTERY_ENTITY_PREFIX}battery_{address}_online")
        packs.append({
            "address": address,
            "online": str((online or {}).get("state") or "off").casefold() == "on",
            "provisioning_status": value(prefix + "provisioning_status") or ("offline" if address <= active_count else "awaiting_connection"),
            "soc_pct": value(prefix + "battery_soc"),
            "voltage_v": value(prefix + "battery_voltage"),
            "current_a": value(prefix + "battery_current"),
            "power_w": value(prefix + "battery_power"),
            "temperature_c": value(prefix + "pack_temperature"),
            "cell_spread_mv": value(prefix + "cell_voltage_difference"),
        })
    all_online = _entity(rows, f"binary_sensor.{BATTERY_ENTITY_PREFIX}bank_all_batteries_online")
    online_count = sum(1 for pack in packs if pack["online"])
    return {
        "connected": str((all_online or {}).get("state") or "off").casefold() == "on",
        "online_count": online_count,
        "active_count": active_count,
        "provisioned_count": provisioned_count,
        "health": value("bank_health"),
        "status": value("bank_status"),
        "soc_pct": value("bank_soc"),
        "voltage_v": value("bank_voltage"),
        "current_a": value("bank_current"),
        "power_w": value("bank_power"),
        "remaining_kwh": value("bank_remaining_energy"),
        "nominal_kwh": value("bank_nominal_energy"),
        "soc_difference_pct": value("bank_soc_difference"),
        "maximum_cell_spread_mv": value("bank_maximum_cell_spread"),
        "energy_charged_kwh": value("bank_energy_charged"),
        "energy_discharged_kwh": value("bank_energy_discharged"),
        "packs": packs,
    }


def _energy_settings() -> dict[str, Any]:
    row = fetch_one("SELECT setting_value FROM app_settings WHERE estate_id=%s AND setting_key='energy_management'", (estate_id(),)) or {}
    try:
        raw = row.get("setting_value") or {}
        loaded = raw if isinstance(raw, dict) else json.loads(raw)
    except (TypeError, ValueError):
        loaded = {}
    return {"mode": "shadow", "battery_capacity_kwh": 10.24, "reserve_floor_pct": 30,
            "critical_floor_pct": 20, "recovery_target_pct": 45,
            "automatic_control_enabled": False, "approved_controllable_loads": [], **loaded}


def _energy_snapshot(status: dict[str, Any]) -> dict[str, Any]:
    rows = status.get("solar_entities") or []
    solar = status.get("solar") or {}
    current_power = solar.get("current_power") or {}
    pv_row = (
        _entity(rows, "sensor.baiamonte_growatt_solar_input_power")
        or _entity(rows, "sensor.total_dc_input_power")
    )
    pv = _number(pv_row)
    if pv is None and "growatt" in str(current_power.get("source") or "").casefold():
        pv = _number(current_power)
    load_row = _entity(rows, "sensor.wifi_din_rail_40a_main_power")
    measured_load = _number(load_row)
    soc_row = _entity(rows, "sensor.baiamonte_can_bank_soc") or _find(rows, ("battery state of charge", "battery soc", "battery level"), ("%",))
    telemetry = status.get("battery_telemetry") or {}
    battery_power = telemetry.get("power_w") if telemetry else _number(
        _entity(rows, "sensor.baiamonte_can_bank_power") or _find(rows, ("battery power", "battery charge power", "battery discharge power"), ("W", "kW"))
    )
    battery_soc = telemetry.get("soc_pct") if telemetry else _number(soc_row)
    grid_row = _find(rows, ("grid power", "grid import", "utility power"), ("W", "kW"))
    # Missing grid telemetry is unknown, never zero. Retired equipment and a
    # missing commissioned import meter cannot establish that the estate has no
    # mains input. Generator zero remains safe only because the absence of the
    # dedicated generator meter is explicitly paired with the stopped state.
    generator_row = _entity(rows, "sensor.baiamonte_generator_input_power")
    grid = _number(grid_row) if grid_row else None
    generator = _number(generator_row) if generator_row else 0.0
    generator_source = "verified_meter" if generator_row else "stopped_no_verified_meter"
    if pv is None and measured_load is not None and battery_power is not None and grid is not None:
        # Signed battery power is positive while discharging and negative while
        # charging. Only reconstruct solar when every balance contributor is
        # known: solar = estate load - battery discharge - grid - generator.
        pv = max(0.0, measured_load - battery_power - grid - generator)
        pv_row = {
            "source": "estimated_power_balance",
            "quality": "estimated",
        }
    # Felicity signed power is positive while discharging and negative while charging.
    # Therefore source input + battery output equals the downstream load. Mixing DC PV
    # and AC generator measurements makes this a useful operational estimate, not a
    # revenue-grade measurement; prefer the estate main meter whenever it is online.
    contributors = {"solar_w": pv, "generator_w": generator, "grid_w": grid, "battery_w": battery_power}
    sources = [value for key, value in contributors.items() if key != "battery_w" and value is not None]
    calculated_load = max(0.0, sum(sources) + battery_power) if battery_power is not None and sources and grid is not None else None
    load = measured_load if measured_load is not None else calculated_load
    load_method = "measured" if measured_load is not None else "calculated" if calculated_load is not None else "unavailable"
    load_confidence = "high" if measured_load is not None else "medium" if battery_power is not None and pv is not None and generator is not None else "low" if calculated_load is not None else "none"
    remaining = _number(solar.get("forecast_energy_remaining"))
    return {"pv_power_w": pv, "pv_source": (pv_row or {}).get("source"), "pv_quality": (pv_row or {}).get("quality"),
            "estate_load_w": load, "measured_load_w": measured_load,
            "calculated_load_w": calculated_load, "load_method": load_method, "load_confidence": load_confidence,
            "load_components": contributors, "battery_soc_pct": battery_soc,
            "battery_power_w": battery_power, "grid_power_w": grid, "generator_power_w": generator,
            "generator_source": generator_source,
            "forecast_remaining_kwh": remaining, "soc_entity": soc_row}


def _energy_flow(snapshot: dict[str, Any], battery: dict[str, Any]) -> list[dict[str, Any]]:
    """Readable, curated energy-flow cards for the owner-facing page."""
    battery_power = snapshot.get("battery_power_w")
    battery_direction = "Waiting for BMS"
    if battery_power is not None:
        battery_direction = "Charging" if battery_power < -5 else "Discharging" if battery_power > 5 else "Idle"
    return [
        {"label": "Solar input", "value_w": snapshot.get("pv_power_w"), "detail": "Estimated from live power balance" if snapshot.get("pv_quality") == "estimated" else "Live Growatt DC meter" if snapshot.get("pv_power_w") is not None else "Solar estimate unavailable", "tone": "solar"},
        {"label": "Generator input", "value_w": snapshot.get("generator_power_w"), "detail": "Live verified generator meter" if snapshot.get("generator_source") == "verified_meter" else "Stopped · no verified input meter", "tone": "generator"},
        {"label": "Battery bank", "value_w": abs(battery_power) if battery_power is not None else None, "detail": battery_direction, "tone": "charging" if battery_direction == "Charging" else "discharging"},
        {"label": "Total estate load", "value_w": snapshot.get("estate_load_w"), "detail": f"{str(snapshot.get('load_method') or 'unavailable').title()} · {str(snapshot.get('load_confidence') or 'no')} confidence", "tone": "load"},
        {"label": "Stored energy", "value_kwh": battery.get("remaining_kwh"), "detail": f"{battery.get('soc_pct')}% state of charge" if battery.get("soc_pct") is not None else "Waiting for BMS", "tone": "storage"},
    ]


def _overnight_readiness(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Expose the native HA forecast without duplicating its solar-clock logic."""
    readiness = _entity(rows, "sensor.baiamonte_overnight_readiness")
    return {
        "status": (readiness or {}).get("state"),
        "coverage_pct": _number(_entity(rows, "sensor.baiamonte_overnight_coverage")),
        "energy_required_kwh": _number(_entity(rows, "sensor.baiamonte_overnight_energy_requirement")),
        "target_energy_kwh": _number(_entity(rows, "sensor.baiamonte_overnight_target_energy")),
        "energy_needed_kwh": _number(_entity(rows, "sensor.baiamonte_energy_needed_until_sunrise")),
        "required_net_charge_w": _number(_entity(rows, "sensor.baiamonte_required_net_charging_power")),
        "ready": (_number(_entity(rows, "sensor.baiamonte_overnight_coverage")) or 0) >= 100,
    }


def _record_energy(snapshot: dict[str, Any]) -> None:
    if not any(snapshot.get(key) is not None for key in ("pv_power_w", "estate_load_w", "battery_soc_pct", "battery_power_w")):
        return
    observed = datetime.now(timezone.utc).replace(second=0, microsecond=0).replace(tzinfo=None)
    with transaction() as (_, cursor):
        cursor.execute(
            "INSERT IGNORE INTO estate_energy_observations (estate_id,observed_at,pv_power_w,estate_load_w,battery_soc_pct,battery_power_w,grid_power_w,generator_power_w,forecast_remaining_kwh,evidence) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (estate_id(), observed, snapshot.get("pv_power_w"), snapshot.get("estate_load_w"), snapshot.get("battery_soc_pct"), snapshot.get("battery_power_w"), snapshot.get("grid_power_w"), snapshot.get("generator_power_w"), snapshot.get("forecast_remaining_kwh"), json.dumps({"source": snapshot.get("pv_source") or "Home Assistant", "quality": snapshot.get("pv_quality"), "mode": "shadow"})),
        )


def _solar_chart_history(now: datetime | None = None) -> list[dict[str, Any]]:
    """Return today's observed solar-power evidence on the forecast timeline."""
    local_now = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo("Europe/Rome"))
    local_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    utc_start = local_start.astimezone(timezone.utc).replace(tzinfo=None)
    rows = fetch_all(
        "SELECT observed_at,pv_power_w,evidence FROM estate_energy_observations "
        "WHERE estate_id=%s AND observed_at >= %s AND pv_power_w IS NOT NULL "
        "ORDER BY observed_at ASC LIMIT 600",
        (estate_id(), utc_start),
    )
    points: list[dict[str, Any]] = []
    for row in rows:
        observed = row.get("observed_at")
        try:
            moment = observed if isinstance(observed, datetime) else datetime.fromisoformat(str(observed))
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            power = float(row.get("pv_power_w"))
        except (TypeError, ValueError):
            continue
        evidence = _json_mapping(row.get("evidence"))
        points.append({
            "observed_at": moment.astimezone(ZoneInfo("Europe/Rome")).isoformat(),
            "power_w": round(max(0.0, power), 1),
            "quality": evidence.get("quality") or "unknown",
            "source": evidence.get("source") or "Home Assistant",
        })
    return points


def _solar_ha(path: str, body: dict | None = None) -> Any:
    token = home_assistant_token()
    if not token:
        return None
    request = Request(
        f"http://supervisor/core/api/{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=4) as response:
            return json.load(response)
    except (URLError, TimeoutError, ValueError):
        return None


def _issued_solar_forecast(day: date, today: date, start: datetime, end: datetime) -> dict:
    if day >= today:
        sensor = _solar_ha(f"states/{SOLAR_FORECAST_ENTITY}") or {}
        forecast = sensor.get("attributes") or {}
        if day > today:
            forecast = forecast.get("tomorrow") or {}
        return forecast if forecast.get("target_day") == day.isoformat() else {}
    query = urlencode({
        "filter_entity_id": SOLAR_FORECAST_ENTITY, "end_time": end.isoformat(),
    })
    history = _solar_ha(f"history/period/{quote(start.isoformat(), safe=':-T')}?{query}") or []
    for row in reversed(history[0] if history else []):
        forecast = row.get("attributes") or {}
        if forecast.get("target_day") == day.isoformat() and forecast.get("points"):
            return forecast
    return {}


@router.get("/solar/chart")
def solar_chart(day: date | None = None) -> dict[str, Any]:
    today = datetime.now(SOLAR_ZONE).date()
    day = day or today
    tomorrow = today + timedelta(days=1)
    if day > tomorrow:
        raise HTTPException(status_code=422, detail="Solar forecasts are available through tomorrow")
    start = datetime.combine(day, time.min, tzinfo=SOLAR_ZONE)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=SOLAR_ZONE)
    now = datetime.now(timezone.utc)
    forecast = _issued_solar_forecast(day, today, start, end)
    actual = []
    if day <= today:
        response = _solar_ha("services/recorder/get_statistics?return_response", {
            "statistic_ids": [SOLAR_POWER_ENTITY],
            "start_time": start.isoformat(),
            "end_time": min(now, end).isoformat(),
            "period": "hour", "types": ["mean"], "units": {"power": "W"},
        }) or {}
        rows = ((response.get("service_response") or {}).get("statistics") or {}).get(SOLAR_POWER_ENTITY, [])
        for row in rows:
            value = _number({"value": row.get("mean")})
            if value is not None and isfinite(value):
                actual.append({"observed_at": row["start"], "power_w": value})
        if not actual and day == today:
            try:
                actual = _solar_chart_history()
            except Exception:
                pass
    solcast = forecast.get("solcast") or {}
    return {
        "day": day.isoformat(), "today": today.isoformat(), "latest_day": tomorrow.isoformat(),
        "start": start.isoformat(), "end": end.isoformat(),
        "actual": actual, "actual_label": "Recorded solar · measured or reconstructed",
        "local": {key: forecast[key] for key in ("total_kwh", "points", "days_used", "solcast_used", "weather_hours") if key in forecast},
        "solcast": solcast,
    }


def _nonnegative_kwh(value: Any) -> float | None:
    try:
        amount = float(value)
        return amount if isfinite(amount) and amount >= 0 else None
    except (TypeError, ValueError):
        return None


def _solar_local_date(value: Any) -> date | None:
    try:
        moment = datetime.fromisoformat(value)
        return moment.astimezone(SOLAR_ZONE).date() if moment.tzinfo is not None else None
    except (TypeError, ValueError):
        return None


def _daily_solar_totals(rows: list[dict], field: str) -> dict[date, float]:
    values = {}
    for row in rows:
        day = _solar_local_date(row.get("start"))
        total = _nonnegative_kwh(row.get(field))
        if day is not None and total is not None:
            values[day] = total
    return values


def _solar_miss_summary(rows: list[dict]) -> dict | None:
    if not rows:
        return None
    return {
        "days": len(rows),
        "start": rows[-1]["day"], "end": rows[0]["day"],
        "local_mae_kwh": round(mean(abs(row["local_error_kwh"]) for row in rows), 2),
        "solcast_mae_kwh": round(mean(abs(row["solcast_error_kwh"]) for row in rows), 2),
    }


@router.get("/solar/accuracy")
def solar_accuracy() -> dict[str, Any]:
    """Score completed local calendar days against the Energy dashboard meter."""
    today = datetime.now(SOLAR_ZONE).date()
    first = today - timedelta(days=30)
    response = _solar_ha("services/recorder/get_statistics?return_response", {
        "statistic_ids": [SOLAR_ENERGY_ENTITY, SOLCAST_TOMORROW_ENTITY],
        "start_time": datetime.combine(first - timedelta(days=1), time.min, tzinfo=SOLAR_ZONE).isoformat(),
        "end_time": datetime.combine(today, time.min, tzinfo=SOLAR_ZONE).isoformat(),
        "period": "day", "types": ["change", "state"], "units": {"energy": "kWh"},
    }) or {}
    stats = (response.get("service_response") or {}).get("statistics")
    if not isinstance(stats, dict):
        raise HTTPException(status_code=503, detail="Home Assistant solar statistics are temporarily unavailable")
    recorded = _daily_solar_totals(stats.get(SOLAR_ENERGY_ENTITY, []), "change")
    solcast_tomorrow = _daily_solar_totals(stats.get(SOLCAST_TOMORROW_ENTITY, []), "state")
    sensor = _solar_ha(f"states/{SOLAR_ACCURACY_ARCHIVE}") or {}
    archive = (sensor.get("attributes") or {}).get("forecasts")
    archive_available = isinstance(archive, dict)
    if not archive_available:
        archive = {}
    rows = []
    for offset in range(1, 31):
        day = today - timedelta(days=offset)
        previous = day - timedelta(days=1)
        entry = archive.get(day.isoformat()) or {}
        if _solar_local_date(entry.get("issued_at")) != previous:
            entry = {}
        actual = recorded.get(day)
        local = _nonnegative_kwh(entry.get("local_kwh"))
        solcast = _nonnegative_kwh(entry.get("solcast_kwh"))
        if solcast is None:
            solcast = solcast_tomorrow.get(previous)
        rows.append({
            "day": day.isoformat(),
            "recorded_kwh": actual, "local_kwh": local, "solcast_kwh": solcast,
            "local_error_kwh": round(local - actual, 3) if local is not None and actual is not None else None,
            "solcast_error_kwh": round(solcast - actual, 3) if solcast is not None and actual is not None else None,
        })
    matched = [row for row in rows if row["local_error_kwh"] is not None and row["solcast_error_kwh"] is not None]
    return {
        "days": rows, "matched_days": len(matched), "archive_available": archive_available,
        "recent": _solar_miss_summary(matched[:7]),
        "previous": _solar_miss_summary(matched[7:14]) if len(matched) >= 14 else None,
    }



def _energy_learning(snapshot: dict[str, Any], settings: dict[str, Any]) -> dict[str, Any]:
    rows = fetch_all("SELECT observed_at,estate_load_w,battery_soc_pct FROM estate_energy_observations WHERE estate_id=%s ORDER BY observed_at DESC LIMIT 2016", (estate_id(),))
    def hour(row: dict[str, Any]) -> int:
        value = row.get("observed_at")
        try:
            observed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
            observed = observed.replace(tzinfo=timezone.utc) if observed.tzinfo is None else observed
            return observed.astimezone(ZoneInfo("Europe/Rome")).hour
        except (TypeError, ValueError):
            return 12
    night_loads = [float(row["estate_load_w"]) for row in rows if row.get("estate_load_w") is not None and (hour(row) >= 20 or hour(row) < 7)]
    learned_w = round(median(night_loads), 1) if len(night_loads) >= 12 else None
    soc = snapshot.get("battery_soc_pct")
    capacity = float(settings.get("battery_capacity_kwh") or 10.24)
    reserve = float(settings.get("reserve_floor_pct") or 30)
    usable_kwh = max(0.0, capacity * ((float(soc) - reserve) / 100)) if soc is not None else None
    hours_at_load = usable_kwh / (learned_w / 1000) if usable_kwh is not None and learned_w and learned_w > 0 else None
    status = "commissioning" if soc is None else "learning" if learned_w is None else "guarded"
    risk = "unknown" if soc is None else "critical" if soc <= float(settings.get("critical_floor_pct") or 20) else "reserve" if soc <= reserve else "normal"
    missing = []
    if soc is None: missing.append("Battery state of charge")
    if snapshot.get("estate_load_w") is None: missing.append("Estate load power")
    if snapshot.get("battery_power_w") is None: missing.append("Battery charge / discharge power")
    return {"model": "estate-energy-reserve-v1", "status": status, "risk": risk,
            "observation_count": len(rows), "night_observation_count": len(night_loads),
            "learned_night_load_w": learned_w, "usable_above_reserve_kwh": usable_kwh,
            "estimated_hours_above_reserve": hours_at_load, "missing_evidence": missing,
            "control_eligible": not missing and bool(settings.get("approved_controllable_loads")),
            "control_enabled": bool(settings.get("automatic_control_enabled")) and not missing and bool(settings.get("approved_controllable_loads")),
            "method": "Rolling median night load with a fixed reserve floor; runs in shadow mode until telemetry and controllable loads are approved."}


@router.get("/water")
def water_workspace() -> dict[str, Any]:
    status = system_status_payload()
    history = fetch_all("SELECT id,observed_at,level_percent,confidence,source,model,notes,metadata FROM cistern_level_estimates WHERE estate_id=%s ORDER BY observed_at DESC,id DESC LIMIT 96", (estate_id(),))
    history = list(reversed(history))
    chart_history, excluded_history_count = _cistern_chart_history(history)
    attempt = fetch_one(
        "SELECT occurred_at,status,payload,error_message FROM integration_events "
        "WHERE estate_id=%s AND integration_name='cistern-camera-level' ORDER BY occurred_at DESC,id DESC LIMIT 1",
        (estate_id(),),
    ) or {}
    attempt_payload = _json_mapping(attempt.get("payload"))
    attempt_result = attempt_payload.get("result") if isinstance(attempt_payload.get("result"), dict) else attempt_payload
    accepted = bool(attempt_result.get("updated"))
    analysis = _json_mapping(attempt_result.get("analysis"))
    reason = attempt.get("error_message") or attempt_result.get("reason")
    visible = analysis.get("visible_waterline") is True
    if reason == "Current water surface is not visible" and visible:
        reason = "Waterline detected, but the current height could not be calibrated"
    attempt_status = (
        "failed" if attempt.get("status") == "failed" else
        "accepted" if accepted else
        "camera_unverified" if reason in {"Camera timestamp is out of date", "Cistern camera unavailable"} else
        "needs_calibration" if visible else
        "needs_visibility" if attempt else "pending"
    )
    latest_attempt = {
        "attempted_at": attempt.get("occurred_at"),
        "status": attempt_status,
        "accepted": accepted,
        "reason": reason or ("New calibrated reading accepted" if accepted else "Awaiting a calibrated camera reading"),
    }
    entities = status.get("water_entities") or []
    return json_ready({"checked_at": status.get("checked_at"), "level": status.get("cistern_level") or {},
                       "history": chart_history, "history_quality": {"verified": len(chart_history), "excluded_legacy": excluded_history_count, "retained": len(history)},
                       "latest_attempt": latest_attempt, "learning": cistern_learning_status(),
                       "entities": entities, "health": {"connected": sum(1 for row in entities if row.get("available")), "unavailable": sum(1 for row in entities if not row.get("available"))},
                       "future_integrations": [
                           {"name": "Cistern inflow / outflow meters", "status": "ready for entity"},
                           {"name": "Pump pressure and electrical load", "status": "ready for entity"},
                           {"name": "Irrigation zones and valves", "status": "ready for entity"},
                           {"name": "Additional storage / well", "status": "ready for entity"}]})


@router.post("/water/cistern-reference", dependencies=[Depends(authorize_admin)])
def save_cistern_reference(reading: CisternReferenceReading, username: str = Depends(request_username)) -> dict[str, Any]:
    return {"level": record_owner_assisted_cistern_reading(
        reading.level_percent, reading.confidence, reading.notes, username or "administrator"
    )}


@router.get("/solar")
def solar_workspace() -> dict[str, Any]:
    status = system_status_payload()
    snapshot = _energy_snapshot(status)
    entities = status.get("solar_entities") or []
    battery_bank = _battery_bank(entities)
    telemetry = status.get("battery_telemetry")
    if telemetry:
        telemetry = battery_runtime_with_recent_load(telemetry)
        battery_bank.update(telemetry)
    try:
        _record_energy(snapshot)
        settings = _energy_settings()
        if battery_bank.get("nominal_kwh") is not None:
            settings["battery_capacity_kwh"] = battery_bank["nominal_kwh"]
        learning = _energy_learning(snapshot, settings)
    except Exception:
        settings = _energy_settings()
        learning = {"model": "estate-energy-reserve-v1", "status": "commissioning", "risk": "unknown", "missing_evidence": ["Energy learning database"], "control_enabled": False, "control_eligible": False}
    solar_mode = snapshot.get("pv_source")
    checks = [
        {"name": "Solar power balance fallback" if solar_mode == "estimated_power_balance" else "Growatt inverter telemetry", "ready": snapshot.get("pv_power_w") is not None},
        {"name": "Felicity RS485 bank online", "ready": battery_bank.get("connected")},
        {"name": "Direct battery state of charge", "ready": snapshot.get("battery_soc_pct") is not None},
        {"name": "Direct battery charge / discharge", "ready": snapshot.get("battery_power_w") is not None},
        {"name": "Estate load measurement", "ready": snapshot.get("estate_load_w") is not None},
    ]
    try:
        actual_history = _solar_chart_history()
    except Exception:
        actual_history = []
    actual_quality = snapshot.get("pv_quality") or next((row.get("quality") for row in reversed(actual_history) if row.get("quality")), None)
    actual_label = "Measured actual solar" if actual_quality == "measured" else "Reconstructed solar · load + battery charge"
    return json_ready({"checked_at": status.get("checked_at"), "solar": status.get("solar") or {}, "power": status.get("power") or [],
                       "snapshot": snapshot, "battery_bank": battery_bank, "energy_flow": _energy_flow(snapshot, battery_bank), "settings": settings, "learning": learning, "entities": entities,
                       "solar_chart_actual": actual_history, "solar_chart_actual_label": actual_label,
                       "overnight": _overnight_readiness(entities),
                       "commissioning": checks, "commissioning_ready": all(row["ready"] for row in checks),
                       "battery_live": bool(battery_bank.get("connected") and snapshot.get("battery_soc_pct") is not None and snapshot.get("battery_power_w") is not None),
                       "safety_statement": "The Felicity battery bank is live and read-only. Reserve automation remains disabled unless separate load meters and explicitly approved controls are available; missing sensors are never treated as zero."})
