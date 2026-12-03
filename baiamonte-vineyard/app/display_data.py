"""Presentation-safe, read-only data for the vineyard entrance display."""

from __future__ import annotations

import json
import logging
import math
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .db import fetch_all, fetch_one
from .config import addon_version, get_settings, runtime_option
from .cellar_demo import apply_live_sensor_readings, cellar_guardrails, demo_cellar, demo_enabled, evaluate_cellar_tanks, live_sensor_entity_ids, live_sensor_tank_keys
from .ha_auth import home_assistant_token
from .ha_entities import build_power_indicators, camera_health_inventory, estate_utility_entities, find_baiamonte_media, find_lte_status, find_network_equipment, gw2000_metric_value, home_assistant_inventory, home_assistant_state_is_fresh, home_assistant_state_timestamp, merge_display_weather, network_operations_entities, resolve_gw2000_entities, solar_energy_summary
from .service import estate_id, json_ready
from .official_facts import authoritative_estate_facts
from .intelligence import latest_cistern_level, predict_next_treatment, pressure_codes_for_crop
from .domains.vineyard_visual import public_status as vineyard_visual_status
from .process_control import process_controls
from .process_runtime import processing_runtime_snapshot
from .etna import etna_display_status
from .airport import airport_status
from .weather_advisory import severe_weather_advisories
from .weather_gateway import weather_gateway_readings
from .planning_sync import planning_view
from .production_impact import adjust_production_forecasts
from .historical_dashboard import all_vintage_rows, historical_forecast_evidence, reconciled_vintage_history
from .domains.harvest import calculate_varietal_program
from .wine_conversion import yield_disclosure
from .varietal_yield import build_varietal_yield_profiles, variety_key
from .vineyard_cycle import vineyard_year_stage
from .estate_time import estate_year
from .domains.mobile_weather_reports import build_station_evidence


ACCESS_CAMERA_TERMS = ("gate", "door", "entrance", "entry", "driveway", "access", "parking", "cancello", "porta", "ingresso", "parcheggio")


def display_battery(states: dict[str, dict[str, Any]], now: datetime | None = None) -> dict[str, Any]:
    """Use source timestamps and only bridge slow charge reports when the bank is online."""
    checked = now or datetime.now(timezone.utc)
    online = (states.get("binary_sensor.baiamonte_can_bank_all_batteries_online") or {}).get("state") == "on"

    def reading(suffix: str, max_age_seconds: int = 600) -> tuple[float | None, str | None]:
        state = states.get(f"sensor.baiamonte_can_bank_{suffix}")
        timestamp = home_assistant_state_timestamp(state)
        if not state or not home_assistant_state_is_fresh(state, now=checked, max_age_seconds=max_age_seconds):
            return None, timestamp
        try:
            value = float(state["state"])
        except (KeyError, TypeError, ValueError):
            return None, timestamp
        return (value if math.isfinite(value) else None), timestamp

    power, power_at = reading("power")
    charge_max_age = 20 * 60 if online and power is not None else 600
    soc, soc_at = reading("soc", charge_max_age)
    remaining, remaining_at = reading("remaining_energy", charge_max_age)
    runtime = remaining * 1000 / power if remaining is not None and remaining >= 0 and power is not None and power >= 1 else None
    return {
        "soc_pct": soc if soc is not None and 0 <= soc <= 100 else None,
        "power_w": power, "runtime_hours": runtime, "power_at": power_at,
        "charge_at": soc_at, "energy_at": remaining_at,
    }


def battery_runtime_with_recent_load(battery: dict[str, Any]) -> dict[str, Any]:
    """Use recent discharge observations to damp brief load changes."""
    if battery.get("runtime_hours") is None:
        return battery
    row = fetch_one(
        "SELECT COUNT(*) samples,AVG(battery_power_w) mean_w "
        "FROM estate_energy_observations WHERE estate_id=%s AND observed_at>=UTC_TIMESTAMP()-INTERVAL 15 MINUTE "
        "AND battery_power_w>=1",
        (estate_id(),),
    ) or {}
    if int(row.get("samples") or 0) < 3 or not row.get("mean_w"):
        return battery
    return {
        **battery, "runtime_hours": battery["runtime_hours"] * battery["power_w"] / float(row["mean_w"]),
        "runtime_basis": "recent_discharge",
    }


def ai_service_indicator(configured: bool, provider: dict[str, Any]) -> dict[str, Any]:
    state, detail = "amber", "Configured · no recent verification" if configured else "API key not configured"
    if configured and provider.get("status") == "failed":
        state, detail = "red", "Provider request failed · see Admin"
    elif configured and provider.get("status") == "processed":
        checked = provider.get("occurred_at")
        if isinstance(checked, datetime) and 0 <= (datetime.now(checked.tzinfo) - checked).total_seconds() <= 86400:
            state, detail = "green", "Provider verified"
    return {"code": "ai", "name": "AI analysis", "state": state, "detail": detail, "checked_at": provider.get("occurred_at")}


def tv_system_status(status: dict[str, Any]) -> dict[str, Any]:
    """Keep the TV feed free of admin inventory and diagnostic payloads."""
    services = []
    for service in status.get("services", []):
        item = {key: service[key] for key in ("code", "name", "state", "detail", "error_count") if key in service}
        if item["code"] == "errors":
            count = item.get("error_count") or 0
            item["detail"] = f"{count} unresolved errors · see Admin" if count else "No unresolved errors"
        elif item["code"] in {"weather", "publisher", "processing", "lte"}:
            item["detail"] = {"green": "Available", "red": "Check Admin", "amber": "Attention needed", "off": "Off"}.get(item["state"], "Unknown")
        services.append(item)
    return {key: status[key] for key in ("overall", "checked_at", "network", "planning") if key in status} | {"services": services}


def tv_alerts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sensitive = {"mail", "ai_service", "gmail", "whatsapp", "intake", "communications"}
    return [
        {**row, "title": "Processing issue", "message": "Open Admin to review the issue.", "source_id": None}
        if row.get("alert_type") in sensitive else row for row in rows
    ]


def display_resolved_alerts(estate: str) -> list[dict[str, Any]]:
    rows = fetch_all(
        "SELECT id,alert_type,title,resolved_at FROM alerts WHERE estate_id=%s "
        "AND status='resolved' AND resolved_at>=DATE_SUB(UTC_TIMESTAMP(), INTERVAL 30 DAY) "
        "ORDER BY resolved_at DESC,id LIMIT 12",
        (estate,),
    )
    return [
        {"title": row["title"], "resolved_at": row["resolved_at"]}
        for row in tv_alerts(rows)
    ]


_TV_WEATHER_FIELDS = (
    "temp_c", "humidity_pct", "rain_mm", "wind_kph", "feels_like_c", "wind_gust_kph",
    "pressure_hpa", "solar_wm2", "uv_index", "leaf_wetness_pct", "soil_moisture_pct",
    "dew_point_c", "vpd_kpa", "rain_rate_mm_h", "gust_max_today_kph", "soil_temp_c",
)
_TV_DAILY_WEATHER_FIELDS = {"rain_mm", "gust_max_today_kph"}


def _display_weather_time(value: Any) -> datetime | None:
    try:
        timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return timestamp if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)


def display_current_weather(
    history: list[dict[str, Any]],
    live: dict[str, Any],
    station_reports: dict[str, Any],
    now: datetime,
    estate_zone: ZoneInfo,
    gateway: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Project a TV reading per sensor while retaining the original observation series."""
    metrics = station_reports.get("metrics") or {}
    result = {"condition": live.get("condition"), "field_times": {}, "older_fields": []}
    live_time = _display_weather_time(live.get("observed_at"))
    gateway = gateway or {}
    gateway_time = _display_weather_time(gateway.get("observed_at"))
    estate_day = now.astimezone(estate_zone).date()
    recorded = [(_display_weather_time(row.get("observed_at")), row) for row in history]
    for field in _TV_WEATHER_FIELDS:
        report = metrics.get(field) or {}
        report_time = _display_weather_time(report.get("reported_at"))
        if report_time is not None and report.get("value") is not None:
            candidates = [(report_time, report["value"])]
        else:
            candidates = [(live_time, live.get(field))]
        candidates.append((gateway_time, gateway.get(field)))
        candidates.extend((at, row.get(field)) for at, row in recorded)
        latest = max(
            ((at, value) for at, value in candidates if at and value is not None and at <= now
             and (at.astimezone(estate_zone).date() == estate_day
                  if field in _TV_DAILY_WEATHER_FIELDS else now - at <= timedelta(hours=2))),
            key=lambda item: item[0],
            default=None,
        )
        if latest is None:
            continue
        at, value = latest
        result[field] = value
        result["field_times"][field] = at
        if now - at > timedelta(minutes=10):
            result["older_fields"].append(field)
    result["observed_at"] = max(result["field_times"].values(), default=None)
    return result


def display_pressure_freshness(pressure: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    snapshot = pressure.get("input_snapshot") or {}
    if isinstance(snapshot, str):
        try:
            snapshot = json.loads(snapshot)
        except ValueError:
            snapshot = {}
    if not isinstance(snapshot, dict):
        snapshot = {}

    def utc_timestamp(value: Any) -> datetime | None:
        try:
            timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
        return timestamp.replace(tzinfo=timezone.utc) if timestamp.tzinfo is None else timestamp

    assessed = utc_timestamp(pressure.get("assessed_at"))
    observed = utc_timestamp(snapshot.get("weather_latest_at"))
    checked = now or datetime.now(timezone.utc)
    return {
        "assessed_at": assessed,
        "weather_at": observed,
        "current": (
            assessed is not None and observed is not None
            and 0 <= (checked - assessed).total_seconds() <= 2 * 3600
            and 0 <= (checked - observed).total_seconds() <= 2 * 3600
        ),
        "scouting_count": len(snapshot.get("scouting") or []),
        "leaf_wetness_available": snapshot.get("leaf_wetness_avg_pct") is not None,
    }


def display_treatment_decision(
    treatments: list[dict[str, Any]],
    assessments: list[dict[str, Any]],
    today: date,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Keep the TV decision tied to the timestamps of its vineyard evidence."""
    codes = set(pressure_codes_for_crop("vineyard")) - {"heat_stress"}
    rows = [
        (row, display_pressure_freshness(row, now))
        for row in assessments
        if row.get("disease_code") in codes and row.get("agronomist_status") != "rejected"
    ]
    fresh = [(row, evidence) for row, evidence in rows if evidence["current"]]
    decision = predict_next_treatment(treatments, [row for row, _ in fresh], prediction_date=today)
    if decision["type"] in {"recorded_plan", "overdue_verification"}:
        return decision
    if decision["type"] == "insufficient_data":
        last = max(
            (evidence for _, evidence in rows if evidence["assessed_at"]),
            key=lambda evidence: evidence["assessed_at"],
            default=None,
        )
        return {
            **decision,
            "headline": "Screening update needed" if last and not fresh else "Waiting for screening evidence",
            "timing_label": "Check assessment and weather",
            "screening_evidence": last and {**last, "current": False},
        }
    assessment, evidence = next(
        (row, evidence) for row, evidence in fresh if row["disease_code"] == decision["target_code"]
    )
    return {
        **decision,
        "screening_evidence": {
            **evidence, "target_name": assessment.get("disease_name"), "risk_score": assessment.get("risk_score"),
            "expires_at": min(evidence["assessed_at"], evidence["weather_at"]) + timedelta(hours=2),
        },
    }


def display_lab_samples(estate: str) -> list[dict[str, Any]]:
    samples = fetch_all(
        "SELECT s.id,s.sample_name,s.sample_type,s.lab_date,s.needs_review,"
        "r.review_status,r.decision_action,r.next_check_at,r.enologist_approval_required,r.approved_by "
        "FROM lab_samples s LEFT JOIN lab_reviews r ON r.sample_id=s.id "
        "WHERE s.estate_id=%s ORDER BY s.lab_date DESC,s.sample_name,s.id LIMIT 16",
        (estate,),
    )
    if not samples:
        return []
    placeholders = ",".join(["%s"] * len(samples))
    results = fetch_all(
        "SELECT sample_id,analyte_name,numeric_value,text_value,unit,flag FROM lab_results "
        f"WHERE sample_id IN ({placeholders}) "
        "ORDER BY CASE WHEN flag IN ('high','low','review') THEN 0 ELSE 1 END,analyte_name",
        tuple(sample["id"] for sample in samples),
    )
    by_sample: dict[str, list[dict[str, Any]]] = {sample["id"]: [] for sample in samples}
    for result in results:
        by_sample[result["sample_id"]].append(result)
    for sample in samples:
        sample["results"] = by_sample[sample["id"]]
    return samples


def _communications_review_condition(alias: str = "i") -> str:
    """Keep the TV review column limited to items that still need a person."""
    base_external_id = f"SUBSTRING_INDEX({alias}.external_id,':',1)"
    pending_action = (
        "EXISTS (SELECT 1 FROM integration_events pending WHERE pending.estate_id=" + alias + ".estate_id "
        "AND pending.integration_name='whatsapp-channel' AND pending.status='received' "
        "AND pending.event_type IN ('intake_approval_pending','manager_control_pending','manager_device_control_pending') "
        "AND (JSON_UNQUOTE(JSON_EXTRACT(pending.payload,'$.record_id'))=" + alias + ".id "
        "OR JSON_UNQUOTE(JSON_EXTRACT(pending.payload,'$.message_id'))=" + base_external_id + "))"
    )
    successful_answer = (
        "EXISTS (SELECT 1 FROM integration_events answered WHERE answered.estate_id=" + alias + ".estate_id "
        "AND answered.integration_name='whatsapp-channel' AND answered.direction='outbound' "
        "AND answered.external_id=" + base_external_id + " AND answered.status='processed' "
        "AND answered.event_type IN ('chatbot_reply','manager_camera_snapshot','inbound_routing'))"
    )
    return (
        f"({alias}.review_status IN ('new','processing','failed') OR "
        f"({alias}.review_status='ready_for_review' AND "
        f"({alias}.source<>'whatsapp' OR {pending_action} OR NOT {successful_answer})))"
    )


def is_access_camera_entity(entity_id: str) -> bool:
    """Limit automatic TV discovery to camera IDs that clearly describe estate access."""
    normalized = entity_id.casefold()
    return normalized.startswith("camera.") and any(term in normalized for term in ACCESS_CAMERA_TERMS)


def is_access_camera(entity_id: str, friendly_name: str = "") -> bool:
    return entity_id.startswith("camera.") and any(term in f"{entity_id} {friendly_name}".casefold() for term in ACCESS_CAMERA_TERMS)


def _load_home_assistant_display_data() -> dict[str, Any]:
    token = home_assistant_token()
    if not token:
        return {"available": False, "diagnostic": {"token_present": False, "attempts": []}}
    states = None
    attempts = []
    # Supervisor tokens are valid through the Supervisor proxy.  Reusing one
    # against Core's direct port produces an invalid-auth warning during Core
    # startup and cannot improve recovery, so keep this request on the
    # authenticated proxy only.
    for url in ("http://supervisor/core/api/states",):
        try:
            request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
            with urllib.request.urlopen(request, timeout=1.5) as response:
                states = json.loads(response.read())
            break
        except urllib.error.HTTPError as error:
            attempts.append({"host": urllib.parse.urlparse(url).hostname, "status": error.code})
        except Exception as error:
            attempts.append({"host": urllib.parse.urlparse(url).hostname, "error": type(error).__name__})
    if states is None:
        return {"available": False, "diagnostic": {"token_present": True, "attempts": attempts}}

    state_map = {item.get("entity_id"): item for item in states}
    cellar_entities = live_sensor_entity_ids(get_settings())
    cellar_sensor_states = {entity_id: state_map[entity_id] for entity_id in cellar_entities if entity_id in state_map}
    weather_entities = resolve_gw2000_entities(states, get_settings().gw2000_entity_prefix)
    settings = get_settings()
    camera_setting = str(runtime_option("tv_camera_entities", settings.tv_camera_entities))
    configured_cameras = [value.strip() for value in camera_setting.split(",") if value.strip().startswith("camera.")]
    access_cameras = sorted(str(item.get("entity_id")) for item in states if is_access_camera(str(item.get("entity_id") or ""), str((item.get("attributes") or {}).get("friendly_name") or "")))
    # A saved list is exact: removed cameras must disappear from the TV page.
    # Gate/door discovery remains the no-configuration fallback.
    camera_ids = list(dict.fromkeys(configured_cameras or access_cameras))

    def camera_row(entity_id: str) -> dict[str, Any]:
        item = state_map.get(entity_id) or {}
        attributes = item.get("attributes") or {}
        base = entity_id.removeprefix("camera.")
        capabilities = attributes.get("capabilities") if isinstance(attributes.get("capabilities"), dict) else {}
        activity = [
            label
            for label, suffix in (("MOTION", "motion_detected"), ("PERSON", "person_detected"), ("VEHICLE", "vehicle_detected"), ("PET", "pet_detected"))
            if str((state_map.get(f"binary_sensor.{base}_{suffix}") or {}).get("state") or "").casefold() == "on"
        ]
        battery_state = (state_map.get(f"sensor.{base}_battery") or {}).get("state")
        try:
            battery = round(float(battery_state))
        except (TypeError, ValueError):
            battery = None
        wifi_state = (state_map.get(f"sensor.{base}_wifi_rssi") or {}).get("state")
        try:
            wifi = round(float(wifi_state))
        except (TypeError, ValueError):
            wifi = None
        connected_state = str((state_map.get(f"binary_sensor.{base}_connected") or {}).get("state") or "").casefold()
        available = item.get("state") not in {None, "unavailable", "unknown"}
        sleeping = available and connected_state in {"off", "false"}
        return {
            "entity_id": entity_id,
            "name": attributes.get("friendly_name") or base.replace("_", " ").title(),
            "available": available,
            "availability": "sleeping" if sleeping else "online" if available else "unavailable",
            "model": attributes.get("model"),
            "ptz": bool(capabilities.get("ptz")),
            "battery": battery,
            "wifi": wifi,
            "activity": activity,
            "snapshot_available": bool(attributes.get("snapshot_available")),
            "snapshot_source": attributes.get("snapshot_source"),
            "snapshot_updated_at": attributes.get("snapshot_updated_at"),
        }

    camera_pages_configured = bool(runtime_option("tv_camera_pages_configured", settings.tv_camera_pages_configured))
    if camera_pages_configured:
        page_ids = [
            list(dict.fromkeys(value.strip() for value in str(runtime_option(
                f"tv_camera_page_{index}_entities", getattr(settings, f"tv_camera_page_{index}_entities")
            )).split(",") if value.strip().startswith("camera.")))[:6]
            for index in range(1, 6)
        ]
    else:
        page_ids = [
            [entity_id for entity_id in camera_ids if is_access_camera(entity_id, str(((state_map.get(entity_id) or {}).get("attributes") or {}).get("friendly_name") or ""))][:6],
            [entity_id for entity_id in camera_ids if not is_access_camera(entity_id, str(((state_map.get(entity_id) or {}).get("attributes") or {}).get("friendly_name") or ""))][:6],
            [],
            [],
            [],
        ]
    default_names = ("Entrance cameras", "Vineyard cameras", "Inside", "Buildings", "Spaces")
    camera_pages = []
    for index, ids in enumerate(page_ids, start=1):
        enabled_fallback = True if index == 1 else settings.tv_vineyard_camera_page_enabled if index == 2 else getattr(settings, f"tv_camera_page_{index}_enabled")
        enabled = bool(runtime_option(f"tv_camera_page_{index}_enabled", enabled_fallback)) if camera_pages_configured else bool(ids) and (index != 2 or bool(runtime_option("tv_vineyard_camera_page_enabled", settings.tv_vineyard_camera_page_enabled)))
        name = str(runtime_option(f"tv_camera_page_{index}_name", getattr(settings, f"tv_camera_page_{index}_name")) or default_names[index - 1]).strip()[:80]
        featured = ""
        if camera_pages_configured:
            slots = runtime_option(f"tv_camera_page_{index}_slots", getattr(settings, f"tv_camera_page_{index}_slots"))
            if str(slots) in {"1", "2", "3", "4", "5", "6"}:
                ids = ids[:int(slots)]
            if len(ids) == 3:
                choice = runtime_option(f"tv_camera_page_{index}_featured", getattr(settings, f"tv_camera_page_{index}_featured"))
                if choice in ids:
                    featured = choice
        camera_pages.append({
            "page": index, "name": name or default_names[index - 1], "enabled": enabled,
            "featured_camera": featured, "cameras": [camera_row(entity_id) for entity_id in ids],
        })
    entrance_cameras = camera_pages[0]["cameras"]
    vineyard_cameras = camera_pages[1]["cameras"]
    cameras = [camera for page in camera_pages for camera in page["cameras"]]

    solar = solar_energy_summary(states)
    current = solar["current_power"]
    today = solar["energy_today"]
    forecast_today = solar["forecast_energy_today"]
    forecast_points = solar["forecast_points"]
    power_indicators = build_power_indicators(states, current)
    network_setting = str(runtime_option("network_equipment_entities", get_settings().network_equipment_entities))
    network_equipment = find_network_equipment(states, network_setting)
    lte_status = find_lte_status(states)
    station_report_evidence = build_station_evidence(state_map, weather_entities, estate_id())
    def station_value(metric: str) -> float | None:
        item = state_map.get(weather_entities.get(metric, ""))
        return gw2000_metric_value(item, metric) if home_assistant_state_is_fresh(item) else None
    weather_source_ids = [entity_id for entity_id in weather_entities.values() if entity_id]
    weather_timestamps = [
        str(home_assistant_state_timestamp(state_map.get(entity_id)))
        for entity_id in weather_source_ids
        if home_assistant_state_timestamp(state_map.get(entity_id))
    ]
    live_weather = {
        "observed_at": max(weather_timestamps) if weather_timestamps else date.today().isoformat(),
        "temp_c": station_value("temp_c"),
        "feels_like_c": station_value("feels_like_c"),
        "humidity_pct": station_value("humidity_pct"),
        "dew_point_c": station_value("dew_point_c"),
        "vpd_kpa": station_value("vpd_kpa"),
        "rain_mm": station_value("rain_mm"),
        "rain_rate_mm_h": station_value("rain_rate_mm_h"),
        "wind_kph": station_value("wind_kph"),
        "wind_gust_kph": station_value("wind_gust_kph"),
        "gust_max_today_kph": station_value("gust_max_today_kph"),
        "wind_direction_deg": station_value("wind_direction_deg"),
        "wind_direction_10m_deg": station_value("wind_direction_10m_deg"),
        "pressure_hpa": station_value("pressure_hpa"),
        "solar_wm2": station_value("solar_wm2"),
        "uv_index": station_value("uv_index"),
        "leaf_wetness_pct": station_value("leaf_wetness_pct"),
        "soil_moisture_pct": station_value("soil_moisture_1"),
        "soil_temp_c": station_value("soil_temp_c"),
        "sensor_battery_v": station_value("sensor_battery_v"),
        "sensor_capacitor_v": station_value("sensor_capacitor_v"),
        "raining_now": (station_value("rain_rate_mm_h") > 0) if station_value("rain_rate_mm_h") is not None else None,
    }

    def service_response(domain: str, service: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            request = urllib.request.Request(
                f"http://supervisor/core/api/services/{domain}/{service}?return_response",
                data=json.dumps(payload).encode(),
                method="POST",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=1.5) as response:
                result = json.loads(response.read())
            return result.get("service_response") or result
        except Exception:
            return {}

    weather_ids = [
        str(item.get("entity_id")) for item in states
        if str(item.get("entity_id") or "").startswith("weather.")
        and item.get("state") not in {None, "unknown", "unavailable"}
    ]
    configured_weather_ids = [
        str(item.get("entity_id")) for item in states
        if str(item.get("entity_id") or "").startswith("weather.")
    ]
    selectable_weather_ids = weather_ids or configured_weather_ids
    preferred_weather = next(
        (entity_id for entity_id in selectable_weather_ids if any(term in entity_id.casefold() for term in ("baiamonte", "ecowitt", "gw2000", "home"))),
        selectable_weather_ids[0] if selectable_weather_ids else None,
    )
    if preferred_weather:
        live_weather["condition"] = (state_map.get(preferred_weather) or {}).get("state")
    forecast_data = service_response("weather", "get_forecasts", {
        "entity_id": [preferred_weather],
        "type": "daily",
    }) if preferred_weather else {}
    forecast_rows = ((forecast_data.get(preferred_weather) or {}).get("forecast") or []) if preferred_weather else []
    if not forecast_rows and preferred_weather:
        forecast_rows = ((state_map.get(preferred_weather) or {}).get("attributes") or {}).get("forecast") or []
    # Keep provider-declared units with the existing forecast read. Do not
    # infer them from estate locale or request another HA entity/service.
    forecast_attributes = (state_map.get(preferred_weather) or {}).get("attributes") or {}
    forecast_units = {
        "temperature": "celsius" if forecast_attributes.get("temperature_unit") == "°C" else None,
        "precipitation": "millimetres" if forecast_attributes.get("precipitation_unit") == "mm" else None,
        "wind_speed": "kilometres_per_hour" if forecast_attributes.get("wind_speed_unit") == "km/h" else None,
    }
    forecast_rows = [{**row, "_units": forecast_units} for row in forecast_rows[:7] if isinstance(row, dict)]
    # The scheduled MariaDB mirror is authoritative for the app view. It
    # provides deduplication, survives temporary Google outages and reports a
    # genuine successful sync instead of merely finding an entity name.
    planning = planning_view(display_month=True)
    return {"available": True, "battery": display_battery(state_map), "solar_available": bool(current or forecast_today), "current_power": current, "current_power_is_forecast": solar["current_power_is_forecast"], "energy_today": today, "forecast_energy_today": forecast_today, "forecast_energy_remaining": solar["forecast_energy_remaining"], "forecast_energy_tomorrow": solar["forecast_energy_tomorrow"], "forecast_range_today": solar["forecast_range_today"], "forecast_range_remaining": solar["forecast_range_remaining"], "forecast_range_tomorrow": solar["forecast_range_tomorrow"], "solar_forecast": forecast_points, "local_solar_forecast": solar["local_forecast"], "solar_sources": {"actual": solar["actual_source"], "forecast": solar["forecast_source"], "forecast_available": solar["forecast_available"]}, "inventory": home_assistant_inventory(states), "power_indicators": power_indicators, "water_entities": estate_utility_entities(states, "water"), "solar_entities": estate_utility_entities(states, "solar"), "network_equipment": network_equipment, "network_entities": network_operations_entities(states), "camera_health": camera_health_inventory(states), "lte_status": lte_status, "cameras": cameras, "camera_pages": camera_pages, "entrance_cameras": entrance_cameras, "vineyard_cameras": vineyard_cameras, "live_weather": live_weather, "weather_station_reports": station_report_evidence, "weather_station_capabilities": {"resolved_entities": weather_entities, "leaf_wetness": "active" if live_weather.get("leaf_wetness_pct") is not None else "ready_for_gw2000_sensor", "forecast_entity_available": preferred_weather in weather_ids if preferred_weather else False}, "weather_forecast": forecast_rows[:7], "weather_forecast_entity": preferred_weather, "media": find_baiamonte_media(states), "planning": planning, "cellar_sensor_states": cellar_sensor_states}


# Home Assistant's full state inventory and daily forecast are shared by the
# operational UI, worker portal and TV payload. None of those consumers needs
# a second copy inside the station's normal 15-minute ingestion cadence. A
# short 30-second snapshot keeps controls responsive while coalescing bursts
# from several tablets, televisions and browser tabs.
_HA_CACHE_SECONDS = 30
_ha_cache: tuple[float, dict[str, Any]] | None = None
_ha_cache_lock = threading.Lock()


def _home_assistant_display_data(force: bool = False) -> dict[str, Any]:
    """Reuse one short-lived Core snapshot across API and TV consumers.

    A full Home Assistant state inventory is comparatively expensive and the
    operations UI can request status, weather and TV data at nearly the same
    moment. The short cache keeps controls and weather current while preventing
    duplicate state inventories and forecast service calls.
    """
    global _ha_cache
    now = time.monotonic()
    if not force and _ha_cache and now - _ha_cache[0] < _HA_CACHE_SECONDS:
        return _ha_cache[1]
    with _ha_cache_lock:
        now = time.monotonic()
        if not force and _ha_cache and now - _ha_cache[0] < _HA_CACHE_SECONDS:
            return _ha_cache[1]
        payload = _load_home_assistant_display_data()
        _ha_cache = (time.monotonic(), payload)
        return payload


def system_status_payload(home_assistant: dict[str, Any] | None = None) -> dict[str, Any]:
    settings = get_settings()
    controls = process_controls()
    home_assistant = home_assistant if home_assistant is not None else _home_assistant_display_data()
    checkpoints = {row["integration_name"]: row for row in fetch_all(
        "SELECT integration_name,last_success_at,last_attempt_at,last_error FROM sync_checkpoints WHERE estate_id=%s",
        (estate_id(),),
    )}
    weather = checkpoints.get("home_assistant_gw2000_history") or {}
    publisher = checkpoints.get("public_harvest_publisher") or {}
    # Upgraded databases can retain a different utf8mb4 collation on older
    # operational tables. Keep acknowledgement joins explicit so a benign
    # collation difference never turns the entire status endpoint into a 500.
    collation = "utf8mb4_unicode_ci"
    failed_intake_rows = fetch_all(
        "SELECT i.title,i.original_filename,i.processing_error FROM intake_items i WHERE i.estate_id=%s AND i.review_status='failed' "
        "AND i.received_at>=NOW()-INTERVAL 7 DAY AND NOT EXISTS ("
        f"SELECT 1 FROM error_acknowledgements a WHERE a.estate_id COLLATE {collation}=i.estate_id COLLATE {collation} "
        f"AND a.error_kind='intake' AND a.record_id COLLATE {collation}=CAST(i.id AS CHAR) COLLATE {collation}"
        ") ORDER BY i.received_at DESC",
        (estate_id(),),
    )
    failed_integration_rows = fetch_all(
        "SELECT current_event.integration_name,current_event.error_message FROM integration_events current_event "
        "WHERE current_event.estate_id=%s AND current_event.status='failed' "
        "AND current_event.integration_name<>'whatsapp-channel' "
        "AND current_event.occurred_at>=NOW()-INTERVAL 24 HOUR "
        f"AND NOT EXISTS (SELECT 1 FROM error_acknowledgements a WHERE a.estate_id COLLATE {collation}=current_event.estate_id COLLATE {collation} "
        f"AND a.error_kind='integration' AND a.record_id COLLATE {collation}=CAST(current_event.id AS CHAR) COLLATE {collation}) "
        "AND NOT EXISTS ("
        "SELECT 1 FROM integration_events newer_event "
        "WHERE newer_event.estate_id=current_event.estate_id "
        "AND newer_event.integration_name=current_event.integration_name "
        "AND newer_event.event_type=current_event.event_type "
        "AND (newer_event.occurred_at>current_event.occurred_at "
        "OR (newer_event.occurred_at=current_event.occurred_at AND newer_event.id>current_event.id))"
        ") "
        "ORDER BY current_event.occurred_at DESC",
        (estate_id(),),
    )
    live_weather = home_assistant.get("live_weather") or {}
    has_live_weather = any(value is not None for key, value in live_weather.items() if key != "observed_at")
    if not home_assistant.get("available"):
        weather_state, weather_detail = "red", "Home Assistant weather access is unavailable"
    elif not has_live_weather:
        weather_state, weather_detail = "red", "GW2000 weather entities are unavailable in Home Assistant"
    elif weather.get("last_error"):
        weather_state, weather_detail = "red", str(weather["last_error"])
    else:
        weather_state = "green"
        weather_detail = "Live station data" + (" · history updated " + str(weather.get("last_success_at")) if weather.get("last_success_at") else "")
    runtime = processing_runtime_snapshot()
    active_jobs = runtime.get("jobs") or []
    timed_out_jobs = [item for item in active_jobs if item.get("state") == "timed_out"]
    if controls["paused"]:
        processing_state, processing_detail = "off", "Scheduler paused"
    elif timed_out_jobs:
        processing_state = "amber"
        processing_detail = f"{len(active_jobs)} active · {len(timed_out_jobs)} exceeded the expected run time"
    elif active_jobs:
        names = ", ".join(str(item.get("code") or item.get("integration_name")).replace("_", " ") for item in active_jobs[:3])
        processing_state, processing_detail = "amber", f"Running {names}"
    else:
        processing_state, processing_detail = "green", "Idle"
    all_error_details = [
        f"{str(row.get('integration_name') or 'Process').replace('-', ' ')}: {row.get('error_message') or 'Update failed'}"
        for row in failed_integration_rows
    ] + [
        f"{row.get('title') or row.get('original_filename') or 'Inbox item'}: {row.get('processing_error') or 'Processing failed'}"
        for row in failed_intake_rows
    ]
    active_processing_errors = len(all_error_details)
    error_details = all_error_details[:10]
    if active_processing_errors > len(error_details):
        error_details.append(f"And {active_processing_errors - len(error_details)} more; open Operations Control for the full list")
    errors_state = "red" if active_processing_errors else "green"
    errors_detail = "No unresolved errors" if not error_details else "\n".join(error_details)
    if controls["paused"] or not controls["processes"]["public_feed"]["enabled"]:
        publisher_state, publisher_detail = "off", "Publishing paused"
    elif not settings.public_publish_url:
        publisher_state, publisher_detail = "off", "Website connection not configured"
    elif not settings.public_publish_token:
        publisher_state, publisher_detail = "red", "Website publish token missing"
    elif publisher.get("last_error"):
        publisher_state, publisher_detail = "red", str(publisher["last_error"])
    elif publisher.get("last_success_at"):
        last_success = publisher["last_success_at"]
        age_minutes = max(0, int((datetime.now() - last_success).total_seconds() / 60)) if isinstance(last_success, datetime) else None
        stale_after = controls["processes"]["public_feed"]["interval_minutes"] * 2 + 2
        if age_minutes is not None and age_minutes > stale_after:
            publisher_state, publisher_detail = "red", f"Publish overdue · last sent {last_success}"
        else:
            publisher_state, publisher_detail = "green", "Last sent " + str(last_success)
    else:
        publisher_state, publisher_detail = "amber", "Waiting for first website publish"
    provider = fetch_one(
        "SELECT status,occurred_at FROM integration_events WHERE estate_id=%s AND integration_name='openai-api' "
        "AND event_type='api_request' ORDER BY occurred_at DESC,id DESC LIMIT 1", (estate_id(),),
    ) or {}
    services = [
        {"code": "database", "name": "Database", "state": "green", "detail": "Connected"},
        {"code": "weather", "name": "GW2000 weather", "state": weather_state, "detail": weather_detail},
        ai_service_indicator(bool(settings.openai_api_key), provider),
        {"code": "gmail", "name": "Mail intake", "state": "off" if controls["paused"] or not controls["processes"]["gmail"]["enabled"] else "green" if settings.gmail_address and settings.gmail_app_password else "off", "detail": "Paused" if controls["paused"] or not controls["processes"]["gmail"]["enabled"] else f"Every {controls['processes']['gmail']['interval_minutes']} min" if settings.gmail_address and settings.gmail_app_password else "Not configured"},
        {"code": "publisher", "name": "Public feed", "state": publisher_state, "detail": publisher_detail},
        {"code": "processing", "name": "Processing", "state": processing_state, "detail": processing_detail, "active_count": len(active_jobs), "jobs": active_jobs},
        {"code": "errors", "name": "Errors", "state": errors_state, "detail": errors_detail, "error_count": active_processing_errors, "details": error_details},
        home_assistant.get("lte_status") or {"code": "lte", "name": "LTE", "state": "off", "detail": "Status entity not detected"},
    ]
    overall = "red" if any(item["state"] == "red" for item in services) else "amber" if any(item["state"] == "amber" for item in services) else "green"
    return {
        "overall": overall,
        "checked_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "services": services,
        "power": home_assistant.get("power_indicators", []),
        "battery_telemetry": home_assistant.get("battery", {}),
        "water_entities": home_assistant.get("water_entities", []),
        "solar_entities": home_assistant.get("solar_entities", []),
        "network": home_assistant.get("network_equipment", []),
        "solar": {"current_power": home_assistant.get("current_power"), "current_power_is_forecast": home_assistant.get("current_power_is_forecast"), "energy_today": home_assistant.get("energy_today"), "forecast_energy_today": home_assistant.get("forecast_energy_today"), "forecast_energy_remaining": home_assistant.get("forecast_energy_remaining"), "forecast_energy_tomorrow": home_assistant.get("forecast_energy_tomorrow"), "range_today": home_assistant.get("forecast_range_today"), "range_remaining": home_assistant.get("forecast_range_remaining"), "range_tomorrow": home_assistant.get("forecast_range_tomorrow"), "forecast": home_assistant.get("solar_forecast", []), "local_forecast": home_assistant.get("local_solar_forecast"), "sources": home_assistant.get("solar_sources", {})},
        "inventory": home_assistant.get("inventory") or {},
        "media": home_assistant.get("media"),
        "planning": home_assistant.get("planning") or {"events": [], "items": [], "calendar_connected": False, "tasks_connected": False},
        "cistern_level": latest_cistern_level(),
        "vineyard_visual": vineyard_visual_status(),
    }


_WEATHER_CACHE_SECONDS = 60
_WEATHER_RETRY_SECONDS = 15
_weather_cache: tuple[float, str, str, dict[str, Any]] | None = None
_weather_cache_lock = threading.Lock()
_weather_refreshing = False
_weather_last_refresh_attempt = 0.0


def _weather_context_from_home_assistant(home_assistant: dict[str, Any]) -> dict[str, Any]:
    current = home_assistant.get("live_weather") or {}
    forecast = home_assistant.get("weather_forecast") or []
    return {
        "available": bool(home_assistant.get("available")),
        "current": current,
        "forecast": forecast,
        "advisories": severe_weather_advisories(current, forecast),
        "forecast_entity": home_assistant.get("weather_forecast_entity"),
        "station_capabilities": home_assistant.get("weather_station_capabilities") or {},
        "station_reports": home_assistant.get("weather_station_reports"),
    }


def _database_weather_context() -> dict[str, Any]:
    """Build a cold-start fallback from the most recent recorded observation."""
    columns = (
        "observed_at,temp_c,feels_like_c,humidity_pct,dew_point_c,vpd_kpa,pressure_hpa,"
        "wind_kph,wind_gust_kph,gust_max_today_kph,wind_direction_deg,wind_direction_10m_deg,"
        "rain_mm,rain_rate_mm_h,solar_wm2,uv_index,leaf_wetness_pct,soil_moisture_pct,"
        "soil_temp_c,sensor_battery_v,sensor_capacitor_v"
    )
    try:
        current = fetch_one(
            f"SELECT {columns} FROM weather_observations WHERE estate_id=%s "
            "ORDER BY observed_at DESC LIMIT 1",
            (estate_id(),),
        ) or {}
    except Exception:
        current = {}
    if current.get("rain_rate_mm_h") is not None:
        current["raining_now"] = bool(current["rain_rate_mm_h"] > 0)
    return {
        "available": bool(current),
        "current": current,
        "forecast": [],
        "advisories": severe_weather_advisories(current, []),
        "forecast_entity": None,
        "station_capabilities": {},
    }


def _store_weather_cache(
    payload: dict[str, Any],
    source: str,
    *,
    monotonic_at: float | None = None,
    refreshed_at: str | None = None,
) -> tuple[float, str, str, dict[str, Any]]:
    global _weather_cache
    cached = (
        monotonic_at if monotonic_at is not None else time.monotonic(),
        refreshed_at or datetime.now(ZoneInfo("UTC")).isoformat(timespec="seconds").replace("+00:00", "Z"),
        source,
        payload,
    )
    with _weather_cache_lock:
        _weather_cache = cached
    return cached


def _weather_cache_snapshot() -> tuple[float, str, str, dict[str, Any]] | None:
    with _weather_cache_lock:
        return _weather_cache


def _seed_weather_cache() -> tuple[float, str, str, dict[str, Any]] | None:
    """Reuse an already-loaded display snapshot without initiating network I/O."""
    cached_home_assistant = _ha_cache
    if not cached_home_assistant or not cached_home_assistant[1].get("available"):
        return None
    age = max(0.0, time.monotonic() - cached_home_assistant[0])
    refreshed = datetime.now(ZoneInfo("UTC")).timestamp() - age
    return _store_weather_cache(
        _weather_context_from_home_assistant(cached_home_assistant[1]),
        "home_assistant",
        monotonic_at=cached_home_assistant[0],
        refreshed_at=datetime.fromtimestamp(refreshed, ZoneInfo("UTC")).isoformat(timespec="seconds").replace("+00:00", "Z"),
    )


def _refresh_weather_cache() -> None:
    global _weather_refreshing
    try:
        # Status, TV and weather refreshes share one Core request and timestamp.
        _home_assistant_display_data()
        _seed_weather_cache()
    except Exception:
        # The caller already has a complete last-known response.  The next
        # request may retry; a background transport failure must not replace
        # that snapshot or surface as an unhandled thread exception.
        pass
    finally:
        with _weather_cache_lock:
            _weather_refreshing = False


def _schedule_weather_refresh() -> bool:
    global _weather_last_refresh_attempt, _weather_refreshing
    with _weather_cache_lock:
        now = time.monotonic()
        if _weather_refreshing or now - _weather_last_refresh_attempt < _WEATHER_RETRY_SECONDS:
            return False
        _weather_refreshing = True
        _weather_last_refresh_attempt = now
    threading.Thread(target=_refresh_weather_cache, name="weather-refresh", daemon=True).start()
    return True


def _weather_cache_response(cached: tuple[float, str, str, dict[str, Any]]) -> dict[str, Any]:
    age_seconds = max(0, round(time.monotonic() - cached[0]))
    source = cached[2]
    if source == "home_assistant":
        status = "fresh" if age_seconds < _WEATHER_CACHE_SECONDS else "stale"
    elif source == "database_last_known":
        status = "last_known"
    else:
        status = "unavailable"
    with _weather_cache_lock:
        refresh_pending = _weather_refreshing
    return json_ready({
        **cached[3],
        "source": source,
        "cache": {
            "status": status,
            "refreshed_at": cached[1],
            "age_seconds": age_seconds,
            "refresh_pending": refresh_pending,
        },
    })


def weather_context_payload() -> dict[str, Any]:
    """Return weather immediately and refresh the HA snapshot out of band.

    The GW2000 integration can occasionally make Home Assistant's state API
    slow.  Weather is read much more often than it changes, so readers receive
    the last complete snapshot (or the last database observation on a cold
    start) while one daemon thread refreshes it.  The response describes its
    provenance; cached data is never presented as a new live measurement.
    """
    cached = _weather_cache_snapshot()
    if cached is None:
        cached = _seed_weather_cache()
    if cached is None:
        payload = _database_weather_context()
        source = "database_last_known" if payload.get("current") else "unavailable"
        cached = _store_weather_cache(payload, source)
    needs_refresh = cached[2] != "home_assistant" or time.monotonic() - cached[0] >= _WEATHER_CACHE_SECONDS
    if needs_refresh:
        _schedule_weather_refresh()
    return _weather_cache_response(cached)


def communications_display_payload(settings: Any | None = None) -> dict[str, Any]:
    """Return a compact, privacy-aware communications summary for the public TV."""
    settings = settings or get_settings()
    current_estate_id = estate_id()
    review_condition = _communications_review_condition("i")
    count_rows = fetch_all(
        "SELECT i.source,COUNT(*) total,"
        "SUM(i.review_status IN ('new','processing')) new_total,"
        f"SUM(i.review_status='ready_for_review' AND {review_condition}) review_total,"
        "SUM(i.review_status='failed') failed_total "
        "FROM intake_items i WHERE i.estate_id=%s AND i.source IN ('gmail','whatsapp','imessage','codex') "
        "AND i.received_at>=NOW()-INTERVAL 24 HOUR GROUP BY i.source",
        (current_estate_id,),
    )
    counts = {str(row["source"]): row for row in count_rows}
    recent = fetch_all(
        "SELECT source,received_at,classification,review_status "
        "FROM intake_items WHERE estate_id=%s AND source IN ('gmail','whatsapp','imessage','codex') "
        "AND review_status<>'archived' "
        "ORDER BY received_at DESC LIMIT 12",
        (current_estate_id,),
    )
    review_items = fetch_all(
        "SELECT i.source,i.received_at,i.classification,i.review_status "
        "FROM intake_items i WHERE i.estate_id=%s AND i.source IN ('gmail','whatsapp','imessage','codex') "
        f"AND {review_condition} "
        "ORDER BY FIELD(i.review_status,'failed','ready_for_review','processing','new'),i.received_at DESC LIMIT 8",
        (current_estate_id,),
    )
    events = fetch_all(
        "SELECT integration_name,status,event_type,occurred_at FROM integration_events "
        "WHERE estate_id=%s AND integration_name IN ('gmail-mailbox','whatsapp-channel','gmail-intake','whatsapp-system') "
        "AND occurred_at>=NOW()-INTERVAL 7 DAY "
        "ORDER BY occurred_at DESC,id DESC LIMIT 80",
        (current_estate_id,),
    )
    latest_events: dict[str, dict[str, Any]] = {}
    latest_event_types: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events:
        if event.get("event_type") == "scheduled_sync":
            latest_events.setdefault(str(event.get("integration_name") or ""), event)
        latest_event_types.setdefault((str(event.get("integration_name") or ""), str(event.get("event_type") or "")), event)
    failed_events = [event for event in latest_event_types.values() if event.get("status") == "failed"][:5]
    failed_intake = [item for item in review_items if item.get("review_status") == "failed"]

    channel_specs = (
        ("gmail", "Gmail intake", "gmail-intake"),
        ("whatsapp", "System WhatsApp", "whatsapp-system"),
        ("personal_whatsapp", "Personal WhatsApp", None),
        ("imessage", "Apple Messages", None),
    )
    channels = []
    for code, name, integration_name in channel_specs:
        latest = latest_events.get(integration_name) or {}
        if latest.get("status") == "failed":
            state, value, detail = "red", "Failed", "Check Admin for processing errors"
        elif latest.get("status") == "processed":
            state, value, detail = "amber", "Job ran", "Source freshness unverified"
        elif not integration_name:
            state, value, detail = "amber", "Unverified", "No connector freshness data"
        else:
            state, value, detail = "amber", "Unverified", "No recent job evidence"
        channels.append({
            "code": code,
            "name": name,
            "state": state,
            "short_value": value,
            "detail": detail,
            "last_activity": latest.get("occurred_at"),
        })

    alerts = [
        {
            "title": f"{str(event.get('integration_name') or 'Communications').replace('-channel','').replace('-mailbox','').title()} error",
            "detail": "Open Admin to review the processing error.",
            "occurred_at": event.get("occurred_at"),
            "severity": "error",
        }
        for event in failed_events
    ]
    alerts.extend({
        "title": "Incoming item failed",
        "detail": "Open Vineyard Operations to review the processing error.",
        "occurred_at": item.get("received_at"),
        "severity": "error",
    } for item in failed_intake[:3])
    total_24h = sum(int(row.get("total") or 0) for row in count_rows)
    new_total = sum(int(row.get("new_total") or 0) for row in count_rows)
    review_total = sum(int(row.get("review_total") or 0) for row in count_rows)
    failed_total = sum(int(row.get("failed_total") or 0) for row in count_rows) + len(failed_events)
    return {
        "metrics": {
            "received_24h": total_24h,
            "mail_24h": int((counts.get("gmail") or {}).get("total") or 0),
            "new_items": new_total,
            "needs_review": review_total,
            "problems": failed_total,
        },
        "channels": channels,
        "recent": recent,
        "review": review_items,
        "alerts": alerts[:6],
        "privacy_note": "At-a-glance summaries only · full message content stays in Vineyard Operations",
    }


def _build_display_payload(year: int | None = None) -> dict[str, Any]:
    settings = get_settings()
    if year is None:
        year = estate_year()
    season = fetch_one("SELECT id FROM seasons WHERE estate_id=%s AND vintage_year=%s", (estate_id(), year)) or {}
    season_id = season.get("id", "")
    planned = (fetch_one("SELECT SUM(planned_kg) n FROM harvest_plans WHERE season_id=%s", (season_id,)) or {}).get("n")
    fruit_sources = fetch_one(
        "SELECT COALESCE(SUM(CASE WHEN source_type='purchased' THEN 0 ELSE weight_kg END),0) estate_harvested_kg,"
        "COALESCE(SUM(CASE WHEN source_type='purchased' THEN weight_kg ELSE 0 END),0) purchased_fruit_kg,"
        "COALESCE(SUM(weight_kg),0) total_fruit_received_kg,COALESCE(SUM(crate_count),0) recorded_crates "
        "FROM harvest_lots WHERE season_id=%s",
        (season_id,),
    ) or {}
    estate_harvested = float(fruit_sources.get("estate_harvested_kg") or 0)
    purchased_fruit = float(fruit_sources.get("purchased_fruit_kg") or 0)
    harvested = float(fruit_sources.get("total_fruit_received_kg") or 0)
    completion = round(estate_harvested / float(planned) * 100, 1) if planned else None
    estate = fetch_one("SELECT name,total_area_ha,latitude,longitude FROM estates WHERE id=%s", (estate_id(),)) or {}
    vineyard = fetch_one("SELECT COUNT(*) block_count,COALESCE(SUM(area_ha),0) vineyard_area_ha,COALESCE(SUM(vine_count),0) vine_count FROM vineyard_blocks WHERE estate_id=%s AND active=1", (estate_id(),)) or {}
    official_facts = authoritative_estate_facts(year)
    operational_block_area_ha = vineyard.get("vineyard_area_ha")
    vineyard["operational_block_area_ha"] = operational_block_area_ha
    vineyard["vineyard_area_ha"] = official_facts["vineyard"].get("productive_area_ha_for_selected_year")
    varieties = (fetch_one("SELECT COUNT(*) n FROM grape_varieties WHERE estate_id=%s AND active=1", (estate_id(),)) or {"n": 0})["n"]
    home_assistant = _home_assistant_display_data()
    latest_pressure = fetch_all(
        "SELECT * FROM disease_pressure_assessments WHERE estate_id=%s AND model_version<>'evidence-screen-v2' AND assessment_date=(SELECT MAX(assessment_date) FROM disease_pressure_assessments WHERE estate_id=%s AND model_version<>'evidence-screen-v2') ORDER BY risk_score DESC",
        (estate_id(), estate_id()),
    )
    pressure_history = fetch_all(
        "SELECT disease_code,disease_name,assessment_date,risk_score,risk_level FROM disease_pressure_assessments WHERE estate_id=%s AND model_version<>'evidence-screen-v2' AND assessment_date>=CURDATE()-INTERVAL 14 DAY ORDER BY assessment_date,disease_code",
        (estate_id(),),
    )
    planned_treatments = fetch_all("SELECT * FROM v_treatment_history WHERE estate_id=%s AND crop_scope='vineyard' AND status='planned' ORDER BY application_date", (estate_id(),))
    database_weather = fetch_all(
        "SELECT observed_at,temp_c,feels_like_c,humidity_pct,dew_point_c,vpd_kpa,rain_mm,rain_rate_mm_h,wind_kph,wind_gust_kph,gust_max_today_kph,wind_direction_deg,wind_direction_10m_deg,pressure_hpa,solar_wm2,uv_index,leaf_wetness_pct,soil_moisture_pct,soil_temp_c,sensor_battery_v,sensor_capacitor_v "
        "FROM weather_observations WHERE estate_id=%s ORDER BY observed_at DESC LIMIT 48",
        (estate_id(),),
    )[::-1]
    live_weather = home_assistant.get("live_weather") or {}
    weather_forecast = home_assistant.get("weather_forecast") or []
    weather_alerts = severe_weather_advisories(live_weather, weather_forecast)
    # The TV's Today view must always end on the current station reading;
    # database rows remain available immediately before it for context.
    recorded_weather = database_weather
    database_weather = merge_display_weather(recorded_weather, live_weather)
    vintage_history = reconciled_vintage_history(all_vintage_rows())
    conversion, forecast_evidence = historical_forecast_evidence(year, vintage_history)
    production_forecasts = fetch_all(
        "SELECT vintage_year,variety_name,grape_kg,crates_15kg,source,notes,updated_at FROM production_forecasts "
        "WHERE estate_id=%s AND scenario='base' AND vintage_year BETWEEN %s AND %s ORDER BY vintage_year,variety_name",
        (estate_id(), year, year + 5),
    )
    production_forecasts = adjust_production_forecasts(production_forecasts, year)
    varietal_settings = fetch_one(
        "SELECT crate_weight_kg,expected_yield_l_per_kg,tank_working_fill_pct "
        "FROM varietal_program_settings WHERE estate_id=%s AND vintage_year=%s",
        (estate_id(), year),
    ) or {}
    crate_weight = float(varietal_settings.get("crate_weight_kg") or 15)
    planning_conversion = float(varietal_settings.get("expected_yield_l_per_kg") or conversion)
    conversion_source = "Current vintage configured planning yield" if varietal_settings.get("expected_yield_l_per_kg") is not None else str(forecast_evidence.get("conversion_source") or "Weighted reconciled prior-vintage yield")
    wine_yield_conversion = yield_disclosure(planning_conversion, conversion_source)
    selected_forecasts = [row for row in production_forecasts if int(row.get("vintage_year") or 0) == year]
    has_adjusted_forecast = bool(selected_forecasts)
    received_by_variety = fetch_all(
        "SELECT v.name,COALESCE(SUM(CASE WHEN h.source_type='purchased' THEN 0 ELSE h.weight_kg END),0) estate_grape_kg,"
        "COALESCE(SUM(CASE WHEN h.source_type='purchased' THEN h.weight_kg ELSE 0 END),0) purchased_grape_kg,"
        "COALESCE(SUM(h.weight_kg),0) recorded_grape_kg,COALESCE(SUM(h.crate_count),0) recorded_crates "
        "FROM harvest_lots h JOIN grape_varieties v ON v.id=h.variety_id WHERE h.season_id=%s GROUP BY v.id,v.name",
        (season_id,),
    )

    def adjusted_forecast_amount(name: str) -> float:
        match = next((row for row in selected_forecasts if name in str(row.get("variety_name") or "").casefold()), None)
        return float((match or {}).get("adjusted_grape_kg", (match or {}).get("grape_kg")) or 0)

    def received_amount(name: str, field: str) -> float:
        match = next((row for row in received_by_variety if name in str(row.get("name") or "").casefold()), None)
        return float((match or {}).get(field) or 0)

    operational_inputs: dict[str, dict[str, float]] = {}
    for key, match_name in (("nerello", "nerello"), ("grenache", "grenache"), ("grecanico", "grecanico")):
        estate_actual = received_amount(match_name, "estate_grape_kg")
        purchased_actual = received_amount(match_name, "purchased_grape_kg")
        total_actual = estate_actual + purchased_actual
        forecast = adjusted_forecast_amount(match_name)
        remaining_estate = max(forecast - estate_actual, 0) if has_adjusted_forecast else 0
        operational_inputs[key] = {
            "estate": estate_actual,
            "purchased": purchased_actual,
            "recorded": total_actual,
            "remaining": remaining_estate,
            "total": total_actual + remaining_estate,
            "crates": received_amount(match_name, "recorded_crates"),
        }

    saved_yields = fetch_all(
        "SELECT v.name variety_name,y.expected_finished_wine_l_per_kg FROM varietal_yield_settings y "
        "JOIN grape_varieties v ON v.id=y.variety_id WHERE y.estate_id=%s",
        (estate_id(),),
    )
    current_liquid = fetch_all(
        "SELECT COALESCE(NULLIF(TRIM(w.variety_summary),''),'Unassigned') variety_name,"
        "SUM(COALESCE(w.volume_l,w.initial_l,0)) measured_wine_l,SUM(COALESCE(w.initial_l,0)) initial_liquid_l "
        "FROM wine_lots w WHERE w.estate_id=%s AND w.season_id=%s "
        "GROUP BY COALESCE(NULLIF(TRIM(w.variety_summary),''),'Unassigned')",
        (estate_id(), season_id),
    )
    yield_profiles = build_varietal_yield_profiles(
        year,
        all_vintage_rows(),
        [{"variety_name": row.get("name"), "fruit_kg": row.get("recorded_grape_kg"), "estate_fruit_kg": row.get("estate_grape_kg"), "purchased_fruit_kg": row.get("purchased_grape_kg")} for row in received_by_variety],
        current_liquid,
        fallback_l_per_kg=planning_conversion,
        overrides={str(row["variety_name"]): float(row["expected_finished_wine_l_per_kg"]) for row in saved_yields},
    )

    adjusted_program = calculate_varietal_program(
        nerello_kg=operational_inputs["nerello"]["total"],
        grenache_kg=operational_inputs["grenache"]["total"],
        grecanico_kg=operational_inputs["grecanico"]["total"],
        crate_weight_kg=crate_weight,
        yield_l_per_kg=planning_conversion,
        tank_working_fill_pct=float(varietal_settings.get("tank_working_fill_pct") or 90),
        yield_l_per_kg_by_variety={key: float(row["predictive_l_per_kg"]) for key, row in yield_profiles.items()},
    )
    for wine in adjusted_program["wines"]:
        key = "nerello" if "nerello" in wine["finished_wine"].casefold() else "grecanico" if "grecanico" in wine["finished_wine"].casefold() else "grenache"
        source = operational_inputs[key]
        wine["yield_profile"] = yield_profiles.get(variety_key(wine["finished_wine"]), {})
        wine.update({
            "estate_grape_kg": source["estate"],
            "purchased_grape_kg": source["purchased"],
            "recorded_grape_kg": source["recorded"],
            "projected_remaining_kg": source["remaining"],
            "recorded_crates": source["crates"],
            "projected_crates": source["remaining"] / crate_weight,
        })
        wine["crates"] = source["crates"] + math.ceil(source["remaining"] / crate_weight - 1e-9) if source["remaining"] else source["crates"]
    recorded_total = sum(row["recorded"] for row in operational_inputs.values())
    remaining_total = sum(row["remaining"] for row in operational_inputs.values())
    basis_kg = recorded_total + remaining_total
    adjusted_wine_l = sum(float(row.get("wine_l") or 0) for row in adjusted_program["wines"])
    basis_wine_l = adjusted_wine_l if has_adjusted_forecast else (float(basis_kg) * planning_conversion if basis_kg is not None else None)
    scenario_range = float(forecast_evidence.get("recommended_scenario_range_pct") or 15) / 100
    projection_scenarios = []
    for name, factor in (("Downside", 1 - scenario_range), ("Working", 1.0), ("Upside", 1 + scenario_range)):
        kg = recorded_total + remaining_total * factor
        wine_l = sum(
            (float(row.get("recorded_grape_kg") or 0) + float(row.get("projected_remaining_kg") or 0) * factor)
            * float(row.get("yield_l_per_kg") or planning_conversion)
            for row in adjusted_program["wines"]
        )
        projected_crates = math.ceil(remaining_total * factor / crate_weight - 1e-9) if remaining_total else 0
        projection_scenarios.append({
            "name": name,
            "grapes_kg": kg,
            "wine_l": wine_l,
            "bottle_equivalents": wine_l / 0.75 if wine_l is not None else None,
            "crate_count": float(fruit_sources.get("recorded_crates") or 0) + projected_crates,
            "crates_15kg": float(fruit_sources.get("recorded_crates") or 0) + projected_crates,
            "recorded_crates": float(fruit_sources.get("recorded_crates") or 0),
            "projected_crates": projected_crates,
            "crate_weight_kg": crate_weight,
        })
    prior_vintage = next((row for row in reversed(vintage_history) if int(row["vintage_year"]) < year), None)
    cellar_demo = demo_enabled(settings)
    if cellar_demo:
        cellar_payload = demo_cellar(settings, year)
        cellar_tanks = cellar_payload["tanks"]
        cellar_processes = cellar_payload["processes"]
    else:
        cellar_tanks = fetch_all(
            "SELECT c.id,c.code,c.name,c.container_type,c.material,c.capacity_l,c.sensor_entity_id,c.status,"
            "w.id wine_lot_id,w.code lot_code,w.name lot_name,w.fruit_kg,COALESCE(w.stage,cp.manual_stage) stage,"
            "CASE WHEN lp.id IS NOT NULL THEN COALESCE(lp.recorded_volume_l,cp.manual_volume_l) ELSE COALESCE(w.volume_l,cp.manual_volume_l) END volume_l,"
            "lp.volume_status placement_volume_status,COALESCE(w.variety_summary,cp.manual_contents) variety_summary,cp.wine_color,w.started_at,"
            "CASE WHEN lp.id IS NOT NULL THEN cp.manual_temp_c ELSE COALESCE((SELECT f.temp_c FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.temp_c IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_temp_c) END temp_c,"
            "CASE WHEN lp.id IS NOT NULL THEN cp.manual_density_sg ELSE COALESCE((SELECT f.density_sg FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.density_sg IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_density_sg) END density_sg,"
            "CASE WHEN lp.id IS NOT NULL THEN cp.manual_brix ELSE COALESCE((SELECT f.brix FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.brix IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_brix) END brix,"
            "CASE WHEN lp.id IS NOT NULL THEN cp.manual_ph ELSE COALESCE((SELECT f.ph FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.ph IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_ph) END ph,"
            "CASE WHEN lp.id IS NOT NULL THEN cp.manual_reading_at ELSE COALESCE((SELECT f.observed_at FROM fermentation_observations f WHERE f.wine_lot_id=w.id ORDER BY f.observed_at DESC LIMIT 1),cp.manual_reading_at) END reading_at,"
            "(SELECT f.next_check_at FROM fermentation_observations f WHERE f.wine_lot_id=w.id ORDER BY f.observed_at DESC LIMIT 1) next_check_at,"
            "COALESCE(cp.reading_mode,'manual') reading_mode,COALESCE(cp.sensor_status,'not_configured') sensor_status "
            "FROM cellar_containers c LEFT JOIN cellar_lot_placements lp ON lp.id=("
            "SELECT lp2.id FROM cellar_lot_placements lp2 JOIN wine_lots lw ON lw.id=lp2.wine_lot_id "
            "WHERE lp2.estate_id=c.estate_id AND lp2.container_id=c.id AND lp2.released_at IS NULL AND lw.season_id=%s "
            "ORDER BY lp2.placed_at DESC,lp2.id DESC LIMIT 1) "
            "LEFT JOIN wine_lots w ON w.id=COALESCE(lp.wine_lot_id,("
            "SELECT wx.id FROM wine_lots wx WHERE wx.current_container_id=c.id AND wx.season_id=%s "
            "ORDER BY wx.started_at DESC,wx.id DESC LIMIT 1)) "
            "LEFT JOIN cellar_control_profiles cp ON cp.container_id=c.id AND cp.estate_id=c.estate_id "
            "WHERE c.estate_id=%s AND c.active=1 ORDER BY c.code",
            (season_id, season_id, estate_id()),
        )
        for tank in cellar_tanks:
            capacity = float(tank.get("capacity_l") or 0)
            volume = float(tank.get("volume_l") or 0)
            tank["level_pct"] = round(volume / capacity * 100, 1) if capacity else None
            tank["source"] = "Manual record"
        configured_keys = live_sensor_tank_keys(settings)
        sensor_tanks = []
        for tank in cellar_tanks:
            sensor_configured = bool(
                tank.get("sensor_entity_id")
                or str(tank.get("code") or "").casefold() in configured_keys
                or str(tank.get("name") or "").casefold() in configured_keys
            )
            tank["sensor_configured"] = sensor_configured
            if tank.get("reading_mode") == "sensor" and sensor_configured:
                sensor_tanks.append(tank)
        apply_live_sensor_readings(sensor_tanks, settings, home_assistant.get("cellar_sensor_states") or {})
        cellar_processes = fetch_all(
            "SELECT f.id,f.observed_at,f.vessel_name,f.stage,f.temp_c,f.density_sg,f.brix,f.ph,f.cap_management,f.addition_action,f.sensory_observation,f.owner_text,f.next_check_at,f.status,w.code lot_code,w.name lot_name "
            "FROM fermentation_observations f LEFT JOIN wine_lots w ON w.id=f.wine_lot_id WHERE f.estate_id=%s "
            "AND (w.season_id=%s OR w.season_id IS NULL) ORDER BY COALESCE(f.next_check_at,f.observed_at) DESC LIMIT 12",
            (estate_id(), season_id),
        )
    latest_lab = fetch_one(
        "SELECT s.id,s.sample_name,s.sample_type,s.lab_date,s.laboratory,s.needs_review,"
        "r.review_status,r.interpretation,r.decision_action,r.next_check_at,r.enologist_approval_required,r.approved_by "
        "FROM lab_samples s LEFT JOIN lab_reviews r ON r.sample_id=s.id "
        "WHERE s.estate_id=%s ORDER BY s.lab_date DESC,s.id DESC LIMIT 1",
        (estate_id(),),
    ) or {}
    latest_lab_results = fetch_all(
        "SELECT analyte_name,numeric_value,text_value,unit,flag FROM lab_results "
        "WHERE sample_id=%s ORDER BY FIELD(flag,'high','low','review','normal'),analyte_name LIMIT 6",
        (latest_lab.get("id") or "",),
    ) if latest_lab else []
    flagged_lab_results = [row for row in latest_lab_results if str(row.get("flag") or "").casefold() not in {"", "normal", "none"}]
    lab_suggestion = latest_lab.get("decision_action") or latest_lab.get("interpretation")
    if not lab_suggestion and flagged_lab_results:
        lab_suggestion = "Review flagged results with the enologist before any cellar action."
    if not lab_suggestion and latest_lab:
        lab_suggestion = "No flagged values in the latest sample; continue the recorded monitoring schedule."
    cellar_guard_alerts = evaluate_cellar_tanks(cellar_tanks, settings)
    etna_payload = etna_display_status()
    airport_payload = airport_status(etna_payload)
    calculated_allocations = [
        {"grape_name": "Grecanico", "total_kg": adjusted_program["grecanico_kg"], "total_crates_15kg": math.ceil(adjusted_program["grecanico_kg"] / crate_weight - 1e-9) if adjusted_program["grecanico_kg"] else 0, "wine_destination": "Grecanico · 100% varietal"},
        {"grape_name": "Nerello Mascalese", "total_kg": adjusted_program["nerello_kg"], "total_crates_15kg": math.ceil(adjusted_program["nerello_kg"] / crate_weight - 1e-9) if adjusted_program["nerello_kg"] else 0, "wine_destination": "Nerello Mascalese · 100% varietal"},
        {"grape_name": "Grenache", "total_kg": adjusted_program["grenache_kg"], "total_crates_15kg": math.ceil(adjusted_program["grenache_kg"] / crate_weight - 1e-9) if adjusted_program["grenache_kg"] else 0, "wine_destination": "Grenache · 100% varietal"},
    ]
    grape_allocations = calculated_allocations if has_adjusted_forecast else fetch_all(
        "SELECT grape_name,total_kg,total_crates_15kg,wine_destination,varietal_kg,varietal_crates_15kg,field_instruction "
        "FROM grape_allocation_plans WHERE estate_id=%s AND vintage_year=%s ORDER BY grape_name",
        (estate_id(), year),
    )
    wine_outputs = adjusted_program["wines"] if has_adjusted_forecast else fetch_all(
        "SELECT finished_wine,composition,grape_kg,wine_l,bottles_750ml FROM wine_output_plans "
        "WHERE estate_id=%s AND vintage_year=%s ORDER BY finished_wine",
        (estate_id(), year),
    )
    forecast_totals = []
    for forecast_year in sorted({int(row["vintage_year"]) for row in production_forecasts}):
        rows = [row for row in production_forecasts if int(row["vintage_year"]) == forecast_year]
        total_kg = sum(float(row.get("adjusted_grape_kg", row.get("grape_kg")) or 0) for row in rows)
        forecast_totals.append({
            "vintage_year": forecast_year,
            "grape_kg": total_kg,
            "crates_15kg": round(total_kg / 15),
            "baseline_grape_kg": sum(float(row.get("baseline_grape_kg", row.get("grape_kg")) or 0) for row in rows),
            "wine_l": round(total_kg * planning_conversion),
            "bottles_750ml": int(total_kg * planning_conversion / 0.75),
            "sources": sorted({str(row.get("source") or "unlabelled") for row in rows}),
        })
    display_varieties = fetch_all(
        "SELECT v.id variety_id,v.name,p.planned_kg,p.planned_pick_date,p.plan_status,h.harvested_kg,h.estate_harvested_kg,h.purchased_fruit_kg,h.first_pick_date,h.last_pick_date,"
        "CASE WHEN p.planned_kg>0 THEN ROUND(COALESCE(h.estate_harvested_kg,0)/p.planned_kg*100,1) ELSE NULL END completion_pct "
        "FROM grape_varieties v LEFT JOIN (SELECT variety_id,SUM(planned_kg) planned_kg,MIN(planned_pick_date) planned_pick_date,"
        "GROUP_CONCAT(DISTINCT status SEPARATOR ', ') plan_status FROM harvest_plans WHERE season_id=%s GROUP BY variety_id) p ON p.variety_id=v.id "
        "LEFT JOIN (SELECT variety_id,SUM(weight_kg) harvested_kg,"
        "SUM(CASE WHEN source_type='purchased' THEN 0 ELSE weight_kg END) estate_harvested_kg,"
        "SUM(CASE WHEN source_type='purchased' THEN weight_kg ELSE 0 END) purchased_fruit_kg,DATE(MIN(harvested_at)) first_pick_date,DATE(MAX(harvested_at)) last_pick_date "
        "FROM harvest_lots WHERE season_id=%s GROUP BY variety_id) h ON h.variety_id=v.id "
        "WHERE v.estate_id=%s AND v.active=1 AND LOWER(v.name) NOT IN ('blend','other') ORDER BY v.name",
        (season_id, season_id, estate_id()),
    )
    preferred_display_plans = fetch_all(
        "SELECT p.variety_id,p.planned_pick_date,p.status FROM harvest_plans p WHERE p.season_id=%s "
        "AND p.id=(SELECT p2.id FROM harvest_plans p2 WHERE p2.season_id=p.season_id AND p2.variety_id=p.variety_id "
        "ORDER BY (p2.status IN ('confirmed','in_progress','complete','hold')) DESC,"
        "(p2.approved_by IS NOT NULL) DESC,p2.updated_at DESC LIMIT 1)",
        (season_id,),
    )
    preferred_display_plan_by_variety = {row["variety_id"]: row for row in preferred_display_plans}
    for row in display_varieties:
        preferred = preferred_display_plan_by_variety.get(row["variety_id"])
        if preferred:
            row["planned_pick_date"] = preferred.get("planned_pick_date")
            row["plan_status"] = preferred.get("status")
    try:
        estate_zone = ZoneInfo(settings.tv_time_zone or "Europe/Rome")
    except (ZoneInfoNotFoundError, ValueError):
        estate_zone = ZoneInfo("Europe/Rome")
    gateway = weather_gateway_readings(str(runtime_option("tv_gw2000_gateway_ipv4", settings.tv_gw2000_gateway_ipv4)))
    now = datetime.now(timezone.utc)
    estate_today = now.astimezone(estate_zone).date()
    today_weather = display_current_weather(
        recorded_weather, live_weather, home_assistant.get("weather_station_reports") or {}, now, estate_zone, gateway,
    )
    vineyard_stage = vineyard_year_stage(today=estate_today, vintage_year=year, varieties=display_varieties, harvested_kg=harvested)
    status = system_status_payload(home_assistant)
    cistern = status["cistern_level"]
    return json_ready({
        "version": addon_version(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "year": year,
        "display": {
            "time_zone": str(runtime_option("tv_time_zone", settings.tv_time_zone)) or "Europe/Rome",
            "cycle_seconds": max(10, int(runtime_option("tv_cycle_seconds", settings.tv_cycle_seconds))),
            "refresh_seconds": max(30, int(runtime_option("tv_refresh_seconds", settings.tv_refresh_seconds))),
            "vineyard_camera_page_enabled": bool(runtime_option("tv_vineyard_camera_page_enabled", settings.tv_vineyard_camera_page_enabled)),
            "map_brightness_percent": min(180, max(60, int(runtime_option("tv_map_brightness_percent", settings.tv_map_brightness_percent)))),
            "weather_zoom_level": min(6, max(0, int(runtime_option("tv_weather_zoom_level", settings.tv_weather_zoom_level)))),
            "adsb_zoom_level": min(20, max(-6, int(runtime_option("tv_adsb_zoom_level", settings.tv_adsb_zoom_level)))),
            "ais_zoom_level": min(20, max(-6, int(runtime_option("tv_ais_zoom_level", settings.tv_ais_zoom_level)))),
            "adsb_target_size_percent": min(180, max(30, int(runtime_option("tv_adsb_target_size_percent", settings.tv_adsb_target_size_percent)))),
            "ais_target_size_percent": min(180, max(30, int(runtime_option("tv_ais_target_size_percent", settings.tv_ais_target_size_percent)))),
            "theme": str(runtime_option("tv_theme", settings.tv_theme) or "auto"),
            "controls_enabled": bool(runtime_option("tv_controls_enabled", settings.tv_controls_enabled)),
            "home_airport_enabled": bool(runtime_option("tv_home_airport_enabled", settings.tv_home_airport_enabled)),
            "etna_enabled": bool(runtime_option("etna_enabled", settings.etna_enabled)),
        },
        "estate": {**estate, **vineyard, "variety_count": varieties, "location": "Contrada Baiamonte · Randazzo · Etna", "official_registered_vineyard_area_ha": official_facts["vineyard"].get("official_current_area_ha"), "working_planted_area_ha": official_facts["vineyard"].get("working_planted_area_ha"), "area_basis": official_facts["vineyard"].get("source")},
        "official_facts": official_facts,
        "vineyard_stage": vineyard_stage,
        "battery": battery_runtime_with_recent_load(home_assistant.get("battery", {})),
        "solar": {
            "available": home_assistant.get("solar_available", False),
            "current_power": home_assistant.get("current_power"),
            "current_power_is_forecast": home_assistant.get("current_power_is_forecast"),
            "local_forecast": home_assistant.get("local_solar_forecast"),
            "energy_today": home_assistant.get("energy_today"),
            "forecast_energy_today": home_assistant.get("forecast_energy_today"),
            "forecast_energy_remaining": home_assistant.get("forecast_energy_remaining"),
            "forecast_energy_tomorrow": home_assistant.get("forecast_energy_tomorrow"),
            "range_today": home_assistant.get("forecast_range_today"),
            "range_remaining": home_assistant.get("forecast_range_remaining"),
            "range_tomorrow": home_assistant.get("forecast_range_tomorrow"),
            "forecast": home_assistant.get("solar_forecast", []),
            "sources": home_assistant.get("solar_sources", {}),
        },
        "today_weather": today_weather,
        "weather_forecast": weather_forecast,
        "weather_alerts": weather_alerts,
        "etna": etna_payload,
        "airport": airport_payload,
        "power_indicators": home_assistant.get("power_indicators", []),
        "cistern_level": {key: cistern.get(key) for key in (
            "level_percent", "confidence", "observed_at", "age_seconds", "stale",
            "snapshot_captured_at", "snapshot_age_seconds", "calibrated",
        )},
        "vineyard_visual": {key: value for key, value in status["vineyard_visual"].items() if key != "last_error"},
        "cameras": home_assistant.get("cameras", []),
        "camera_pages": home_assistant.get("camera_pages", []),
        "entrance_cameras": home_assistant.get("entrance_cameras", []),
        "vineyard_cameras": home_assistant.get("vineyard_cameras", []),
        "system_status": tv_system_status(status),
        "communications": communications_display_payload(settings),
        "next_treatment_decision": display_treatment_decision(planned_treatments, latest_pressure, estate_today),
        "dashboard": {
            "counts": {
                "open_tasks": (fetch_one("SELECT COUNT(*) n FROM tasks WHERE estate_id=%s AND status IN ('planned','in_progress')", (estate_id(),)) or {"n": 0})["n"],
                "harvest_kg": harvested,
                "estate_harvest_kg": estate_harvested,
                "purchased_fruit_kg": purchased_fruit,
                "total_fruit_received_kg": harvested,
                "work_hours": (fetch_one("SELECT SUM(labor_hours) n FROM work_activities WHERE season_id=%s", (season_id,)) or {}).get("n"),
                "open_alerts": (fetch_one("SELECT COUNT(*) n FROM alerts WHERE estate_id=%s AND status='open'", (estate_id(),)) or {"n": 0})["n"],
            },
            "tasks": fetch_all(
                "SELECT id,title,category,status,priority,due_date,updated_at,"
                "(SELECT code FROM vineyard_blocks WHERE id=tasks.block_id) block_code "
                "FROM tasks WHERE estate_id=%s AND status IN ('planned','in_progress') "
                "ORDER BY FIELD(priority,'urgent','high','normal','low'),due_date IS NULL,due_date LIMIT 12",
                (estate_id(),),
            ),
            "hospitality_events": fetch_all(
                "SELECT r.id,CONCAT('Hospitality · ',COALESCE(p.name,'Private experience')) title,"
                "r.status,r.start_at,r.end_at,r.guest_count "
                "FROM hospitality_reservations r LEFT JOIN hospitality_packages p ON p.id=r.package_id "
                "WHERE r.estate_id=%s AND r.status IN ('requested','confirmed','arrived','completed') "
                "AND r.end_at>=DATE_FORMAT(CURDATE(),'%%Y-%%m-01')-INTERVAL 7 DAY ORDER BY r.start_at LIMIT 80",
                (estate_id(),),
            ),
            "issues": fetch_all(
                "SELECT id,issue_text,issue_type,priority,status,due_date,subject_ref,owner_text,decision_action "
                "FROM issues_decisions WHERE estate_id=%s AND status IN ('open','monitoring') "
                "ORDER BY FIELD(priority,'critical','high','medium','low'),due_date IS NULL,due_date,opened_date DESC LIMIT 10",
                (estate_id(),),
            ),
            "alerts": tv_alerts(fetch_all(
                "SELECT id,alert_type,severity,title,message,source_id,status,triggered_at,resolved_at FROM alerts "
                "WHERE estate_id=%s AND status='open' "
                "ORDER BY "
                "FIELD(severity,'critical','warning','info'),triggered_at DESC LIMIT 10",
                (estate_id(),),
            )),
            "resolved_alerts": display_resolved_alerts(estate_id()),
            "weather": database_weather,
        },
        "grapes": {
            "metrics": {
                "planned_kg": planned,
                "harvested_kg": harvested,
                "estate_harvested_kg": estate_harvested,
                "purchased_fruit_kg": purchased_fruit,
                "total_fruit_received_kg": harvested,
                "completion_pct": completion,
                "cellar_volume_l": (fetch_one("SELECT SUM(volume_l) n FROM wine_lots WHERE season_id=%s", (season_id,)) or {}).get("n"),
            },
            "varieties": display_varieties,
            "vintages": vintage_history,
            "prior_vintage": prior_vintage,
        },
        "projections": {
            "basis": "recorded estate and purchased fruit plus remaining damage-adjusted estate forecast" if has_adjusted_forecast else "recorded fruit received" if harvested else "harvest plan" if planned is not None else "missing",
            "historical_conversion_l_per_kg": conversion,
            "planning_conversion_l_per_kg": planning_conversion,
            "wine_yield_conversion": wine_yield_conversion,
            "forecast_evidence": forecast_evidence,
            "scenarios": projection_scenarios,
            "working": next((row for row in projection_scenarios if row["name"] == "Working"), {}),
            "production_plan": {
                "policy": "separate_varietals",
                "target_grapes_kg": basis_kg,
                "target_volume_l": basis_wine_l,
                "crates_15kg": float(fruit_sources.get("recorded_crates") or 0) + math.ceil(remaining_total / crate_weight - 1e-9) if remaining_total else float(fruit_sources.get("recorded_crates") or 0),
                "recorded_grapes_kg": recorded_total,
                "estate_grapes_kg": estate_harvested,
                "purchased_grapes_kg": purchased_fruit,
                "projected_remaining_kg": remaining_total,
                "recorded_crates": float(fruit_sources.get("recorded_crates") or 0),
                "projected_crates": remaining_total / crate_weight,
                "crate_weight_kg": crate_weight,
                "estimated_volume_l": basis_wine_l,
                "wines": adjusted_program["wines"],
            },
            "production_forecasts": production_forecasts,
            "production_forecast_totals": forecast_totals,
            "production_forecast_method": "Database planning records with vintage-isolated, approved damage assessments authoritative after Agronomist confirmation; structured AI event estimates are provisional until then.",
            "grape_allocations": grape_allocations,
            "wine_outputs": wine_outputs,
        },
        "cellar": {"year": year, "demo": cellar_demo, "tanks": cellar_tanks, "processes": cellar_processes, "guardrails": cellar_guardrails(settings), "guard_alerts": cellar_guard_alerts},
        "pressure": latest_pressure,
        "pressure_history": pressure_history,
        "pressure_freshness": display_pressure_freshness(latest_pressure[0]) if latest_pressure else {},
        "labs": {"queue": fetch_all(
            "SELECT sample_id id,CONCAT(UPPER(LEFT(sample_type,1)),SUBSTRING(sample_type,2),' sample') sample_name,sample_type,flagged_results,review_status,lab_date "
            "FROM v_lab_decision_queue WHERE estate_id=%s AND (flagged_results>0 OR review_status IN ('decision_needed','reviewing')) ORDER BY lab_date DESC LIMIT 6",
            (estate_id(),),
        ), "latest": latest_lab, "latest_results": latest_lab_results, "suggestion": lab_suggestion,
            "samples": display_lab_samples(estate_id())},
        "weather": fetch_all(
            "SELECT YEAR(weather_date) weather_year,MONTH(weather_date) weather_month,AVG(temp_avg_c) temp_avg_c,AVG(dew_point_avg_c) dew_point_avg_c,AVG(vpd_avg_kpa) vpd_avg_kpa,AVG(leaf_wetness_avg_pct) leaf_wetness_avg_pct,SUM(COALESCE(rain_mm,0)) rain_mm,MAX(rain_rate_max_mm_h) rain_rate_max_mm_h,AVG(soil_temp_avg_c) soil_temp_avg_c "
            "FROM weather_daily WHERE estate_id=%s AND YEAR(weather_date) BETWEEN %s AND %s GROUP BY YEAR(weather_date),MONTH(weather_date) ORDER BY weather_year,weather_month",
            (estate_id(), year - 3, year),
        ),
    })


# TV clients refresh every 120 seconds by default and can be staggered across
# rooms. Reusing one payload for 90 seconds prevents each screen from repeating
# the same database aggregation and Home Assistant inventory while still
# guaranteeing a newly built payload before the following normal refresh.
_DISPLAY_CACHE_SECONDS = 90
_DISPLAY_STALE_SECONDS = 600
_display_cache: dict[int, tuple[float, dict[str, Any]]] = {}
_display_cache_lock = threading.Lock()
_display_refresh_lock = threading.Lock()
_display_retry_after = 0.0


def clear_display_cache() -> None:
    global _display_retry_after
    with _display_cache_lock:
        _display_cache.clear()
        _display_retry_after = 0.0


def _refresh_display_in_background(year: int) -> None:
    global _display_retry_after
    try:
        display_payload(year)
    except Exception as error:
        _display_retry_after = time.monotonic() + 30
        logging.getLogger(__name__).warning("TV data refresh failed: %s", type(error).__name__)
    finally:
        _display_refresh_lock.release()


def display_payload(year: int | None = None, force: bool = False, *, allow_stale: bool = False) -> dict[str, Any]:
    """Share a short-lived payload and let TVs keep rendering during refresh."""
    cache_year = estate_year() if year is None else year
    now = time.monotonic()
    cached = _display_cache.get(cache_year)
    if not force and cached:
        age = now - cached[0]
        if age < _DISPLAY_CACHE_SECONDS:
            return cached[1]
        if allow_stale and age < _DISPLAY_STALE_SECONDS:
            if now >= _display_retry_after and _display_refresh_lock.acquire(blocking=False):
                threading.Thread(target=_refresh_display_in_background, args=(cache_year,), daemon=True).start()
            return cached[1]
    with _display_cache_lock:
        now = time.monotonic()
        cached = _display_cache.get(cache_year)
        if not force and cached and now - cached[0] < _DISPLAY_CACHE_SECONDS:
            return cached[1]
        payload = _build_display_payload(cache_year)
        _display_cache[cache_year] = (time.monotonic(), payload)
        return payload
