"""Operational dashboard, vintage dashboard, and multi-year aggregation routes."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from statistics import median
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response

from ..access import authorize, authorize_admin, has_finance_access
from ..config import Settings, get_settings
from ..db import fetch_all, fetch_one
from ..display_data import display_payload
from ..vineyard_cycle import vineyard_year_stage
from ..historical_dashboard import (
    FIRST_ESTATE_VINTAGE,
    all_vintage_rows,
    historical_note_facts,
    merge_historical_fact_overview,
    merge_historical_work_overview,
    merge_variety_history,
    merge_variety_summaries,
    reconciled_vintage_values,
    selected_dashboard_activities,
    selected_dashboard_history,
    selected_vintage_rows,
)
from ..prediction_evidence import maturity_evidence_sql
from ..prediction_sources import prediction_source_context
from ..production_capability import production_capability
from ..production_impact import adjust_production_forecasts
from ..service import estate_id, json_ready
from ..varietal_yield import variety_key
from ..official_facts import official_pipeline_context
from .display_presence import _configured_phone_trackers, admin_phone_visit_times, display_presence
from .harvest import latest_scouting_by_variety
from .messaging import event_payload


router = APIRouter(tags=["dashboard"])


def _harvest_date_value(value: Any) -> date | None:
    """Return a calendar date without allowing malformed evidence to win."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value or "")[:10])
    except ValueError:
        return None


def _current_harvest_candidate(values: list[Any], today: date) -> date | None:
    """Choose the first usable estimate that has not already expired."""
    return next((candidate for value in values if (candidate := _harvest_date_value(value)) and candidate >= today), None)


def build_future_vintage_outlook(
    year: int,
    variety_rows: list[dict[str, Any]],
    history_rows: list[dict[str, Any]],
    production_rows: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Build an early, non-operational vintage outlook from recorded evidence.

    Production forecasts supply estate kilograms.  Recorded estate pick dates
    supply the calendar estimate.  Purchased fruit is deliberately excluded:
    it is only counted after a receipt or an explicit plan is recorded.
    """
    forecasts = {variety_key(row.get("variety_name")): row for row in production_rows}
    outlook: dict[str, dict[str, Any]] = {}
    for variety in variety_rows:
        key = variety_key(variety.get("name"))
        forecast = forecasts.get(key)
        dated = []
        for row in history_rows:
            if variety_key(row.get("variety_name")) != key or int(row.get("vintage_year") or 0) >= year:
                continue
            picked = _harvest_date_value(row.get("first_pick_date"))
            if picked:
                dated.append((int(row.get("vintage_year") or picked.year), picked))
        dated = sorted(dated, key=lambda item: item[0], reverse=True)[:5]
        offsets = [(picked - date(picked.year, 8, 1)).days for _, picked in dated]
        predicted_date = date(year, 8, 1) + timedelta(days=round(median(offsets))) if offsets else None
        window_start = predicted_date - timedelta(days=7) if predicted_date else None
        window_end = predicted_date + timedelta(days=7) if predicted_date else None
        projected_kg = float(forecast.get("adjusted_grape_kg", forecast.get("grape_kg")) or 0) if forecast else None
        if projected_kg is None and predicted_date is None:
            continue
        samples = len(dated)
        outlook[variety["id"]] = {
            "predicted_date": predicted_date,
            "final_forecast_date": predicted_date,
            "window_start": window_start,
            "window_end": window_end,
            "projected_kg": round(projected_kg, 3) if projected_kg is not None else None,
            "confidence": "medium" if samples >= 3 and forecast else "low",
            "date_samples": samples,
            "historical_vintages": sorted(year_value for year_value, _ in dated),
            "forecast_basis": "Early calendar estimate from recorded estate pick dates; quantity from the estate production forecast",
            "quantity_source": forecast.get("source") if forecast else None,
            "is_early_outlook": True,
            "purchased_fruit_assumed_kg": 0,
        }
    return outlook


def build_future_phenology_outlook(year: int, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Project recorded growth-stage timing without inventing future field facts."""
    grouped: dict[str, list[tuple[int, date]]] = {}
    labels: dict[str, str] = {}
    for row in rows:
        observed = _harvest_date_value(row.get("observed_date"))
        stage = str(row.get("stage_code") or "").strip()
        if not observed or not stage or observed.year >= year:
            continue
        labels[stage] = str(row.get("stage_name") or stage.replace("_", " ").title())
        grouped.setdefault(stage, []).append((observed.year, observed))
    result = []
    for stage, observations in grouped.items():
        recent = sorted(observations, key=lambda item: item[0], reverse=True)[:5]
        offsets = [(day - date(day.year, 1, 1)).days for _, day in recent]
        estimated = date(year, 1, 1) + timedelta(days=round(median(offsets)))
        result.append({
            "stage_code": stage, "stage_name": labels[stage], "estimated_date": estimated,
            "confidence": "medium" if len(recent) >= 2 else "low", "historical_vintages": sorted(vintage for vintage, _ in recent),
            "basis": "Median calendar timing from recorded prior-vintage phenology",
        })
    return sorted(result, key=lambda item: item["estimated_date"])


@router.get("/api/v1/dashboard", dependencies=[Depends(authorize)])
def dashboard(year: int = Query(default_factory=lambda: date.today().year, ge=FIRST_ESTATE_VINTAGE)) -> dict[str, Any]:
    season = fetch_one("SELECT id FROM seasons WHERE estate_id=%s AND vintage_year=%s", (estate_id(), year))
    season_id = season["id"] if season else ""
    historical = selected_dashboard_history(year, season_id)
    activity = selected_dashboard_activities(year, season_id)
    current_year = datetime.now(ZoneInfo("Europe/Rome")).year
    estate_today = datetime.now(ZoneInfo("Europe/Rome")).date()
    today_rome = estate_today.isoformat()
    recent_activities = [
        row for row in activity["activities"]
        if year != current_year or str(row.get("activity_date") or row.get("record_date") or "")[:10] <= today_rome
    ][:6]
    fruit_sources = fetch_one(
        "SELECT COALESCE(SUM(CASE WHEN source_type='estate_harvest' THEN weight_kg ELSE 0 END),0) estate_harvest_kg,"
        "COALESCE(SUM(CASE WHEN source_type='purchased' THEN weight_kg ELSE 0 END),0) purchased_fruit_kg,"
        "COALESCE(SUM(weight_kg),0) total_fruit_received_kg FROM harvest_lots WHERE season_id=%s",
        (season_id,),
    ) or {}
    stage_varieties = fetch_all(
        "SELECT v.name,p.planned_kg,h.harvested_kg,h.estate_harvested_kg,h.last_pick_date FROM grape_varieties v "
        "LEFT JOIN (SELECT variety_id,SUM(planned_kg) planned_kg FROM harvest_plans WHERE season_id=%s GROUP BY variety_id) p ON p.variety_id=v.id "
        "LEFT JOIN (SELECT variety_id,SUM(weight_kg) harvested_kg,SUM(CASE WHEN source_type='purchased' THEN 0 ELSE weight_kg END) estate_harvested_kg,DATE(MAX(harvested_at)) last_pick_date FROM harvest_lots WHERE season_id=%s GROUP BY variety_id) h ON h.variety_id=v.id "
        "WHERE v.estate_id=%s AND v.active=1 AND LOWER(v.name) NOT IN ('blend','other') ORDER BY v.name",
        (season_id, season_id, estate_id()),
    )
    return json_ready({
        "year": year,
        "vineyard_stage": vineyard_year_stage(today=estate_today, vintage_year=year, varieties=stage_varieties, harvested_kg=float(fruit_sources.get("total_fruit_received_kg") or 0)),
        "counts": {
            "open_tasks": (fetch_one("SELECT COUNT(*) n FROM tasks WHERE estate_id=%s AND status IN ('planned','in_progress')", (estate_id(),)) or {"n": 0})["n"] if year == current_year else 0,
            "open_alerts": (fetch_one("SELECT COUNT(*) n FROM alerts WHERE estate_id=%s AND status='open'", (estate_id(),)) or {"n": 0})["n"] if year == current_year else 0,
            "harvest_kg": historical["recorded_kg"] or historical["totals"].get("grapes_kg") or 0,
            **fruit_sources,
            "work_hours": activity["work_hours"],
            "historical_work_records": activity["historical_records"],
            "labor_records": activity["labor_records"],
            "work_records": activity["work_records"],
            "historical_work_audit": activity["historical_audit"],
        },
        "tasks": fetch_all("SELECT id,title,category,priority,status,due_date,block_code,block_name,days_until_due FROM v_open_work WHERE estate_id=%s ORDER BY due_date IS NULL,due_date LIMIT 6", (estate_id(),)) if year == current_year else [],
        "activities": recent_activities,
        "historical_facts": historical_note_facts(year),
        "official_facts": official_pipeline_context(year),
        "harvest": historical["harvest"],
        "weather": historical["weather"],
        "historical_summary": historical["totals"] if historical["has_summary"] else None,
        "alerts": fetch_all("SELECT id,alert_type,severity,title,message,source_id,status,triggered_at FROM alerts WHERE estate_id=%s AND status='open' ORDER BY FIELD(severity,'critical','warning','info'),triggered_at DESC", (estate_id(),)) if year == current_year else [],
    })


@router.get("/api/v1/estate-presence", dependencies=[Depends(authorize_admin)])
def gui_estate_presence(response: Response) -> dict[str, Any]:
    """Use the TV presence projection for the authenticated Today card."""
    response.headers["Cache-Control"] = "private, no-store"
    return display_presence()


@router.get("/api/v1/admin/people/{person_entity}/visit-time", dependencies=[Depends(authorize_admin)])
def person_visit_time(person_entity: str, response: Response, day: date | None = None) -> dict[str, Any]:
    from ..access import people_profiles
    from ..intelligence import cached_home_assistant_directory

    response.headers["Cache-Control"] = "private, no-store"
    snapshot = cached_home_assistant_directory()
    profile = people_profiles().get(person_entity) or {}
    state = snapshot["states"].get(person_entity) or {}
    blocked = snapshot["local_only_user_ids"]
    if profile.get("ha_user_id") in blocked or (state.get("attributes") or {}).get("user_id") in blocked:
        raise HTTPException(404, "No linked GPS phone.")
    tracker = _configured_phone_trackers("presence_gps_phone_trackers", set()).get(person_entity)
    if not tracker:
        return {"available": False, "reason": "No verified GPS phone linked."}
    now = datetime.now(timezone.utc)
    today = now.astimezone(ZoneInfo("Europe/Rome")).date()
    day = day or today
    if not today - timedelta(days=60) <= day <= today:
        raise HTTPException(422, "Select a day within the last 60 days.")
    try:
        result = admin_phone_visit_times(tracker, day, int(now.timestamp() // 60))
    except (OSError, ValueError):
        return {"available": False, "reason": "Home Assistant GPS history is unavailable."}
    return {"available": True, **result}


def _people_phone_target(person_entity: str) -> tuple[str, str]:
    from ..intelligence import cached_home_assistant_directory
    from .security import _review_phone_targets

    snapshot = cached_home_assistant_directory()
    person = snapshot["states"].get(person_entity) or {}
    target = _review_phone_targets().get(person_entity)
    if not target or (person.get("attributes") or {}).get("user_id") in snapshot["local_only_user_ids"]:
        raise HTTPException(404, "No verified phone linked.")
    return target


def _people_phone_fix_time(tracker: str) -> datetime | None:
    from ..intelligence import _ha_get
    from .display_presence import _gps_startup_state, _utc

    state = _ha_get(f"/states/{tracker}") or {}
    attrs = state.get("attributes") or {}
    if attrs.get("source_type") != "gps" or state.get("state") in {None, "unknown", "unavailable"}:
        return None
    if not all(isinstance(attrs.get(key), (float, int)) for key in ("latitude", "longitude", "gps_accuracy")):
        return None
    from urllib.error import HTTPError

    try:
        uptime = _ha_get("/states/sensor.uptime")
    except HTTPError as error:
        if error.code != 404:
            raise
        uptime = None
    return None if _gps_startup_state(state, uptime) else _utc(state.get("last_updated"))


@router.post("/api/v1/admin/people/{person_entity}/location-update", dependencies=[Depends(authorize_admin)])
def request_person_location_update(person_entity: str, request: Request, response: Response) -> dict[str, Any]:
    from .security import request_linked_phone_fix

    _, target = _people_phone_target(person_entity)
    after = datetime.now(timezone.utc)
    sent = request_linked_phone_fix(person_entity, target, request, {"source": "admin_people"})
    response.headers["Cache-Control"] = "private, no-store"
    return {"after": after.isoformat(), "sent": sent}


@router.get("/api/v1/admin/people/{person_entity}/location-update", dependencies=[Depends(authorize_admin)])
def person_location_update_status(person_entity: str, after: datetime, response: Response) -> dict[str, Any]:
    if after.tzinfo is None:
        raise HTTPException(422, "Include a timezone for the location request.")
    tracker, _ = _people_phone_target(person_entity)
    checked_at = _people_phone_fix_time(tracker)
    response.headers["Cache-Control"] = "private, no-store"
    return {"updated": bool(checked_at and checked_at > after)}


@router.get("/api/display-data", dependencies=[Depends(authorize)])
def ingress_display_data() -> dict[str, Any]:
    return display_payload()


@router.get("/api/v1/grapes/dashboard", dependencies=[Depends(authorize)])
def grape_dashboard(year: int = Query(default_factory=lambda: date.today().year, ge=FIRST_ESTATE_VINTAGE)) -> dict[str, Any]:
    today_estate = datetime.now(ZoneInfo("Europe/Rome")).date()
    season = fetch_one("SELECT id FROM seasons WHERE estate_id=%s AND vintage_year=%s", (estate_id(), year))
    season_id = season["id"] if season else ""
    varieties = fetch_all(
        "SELECT v.id,v.name,v.color_hex,v.target_gdd,"
        "p.planned_kg,p.planned_pick_date,p.plan_status,p.confidence,p.weather_risk,p.dependencies,"
        "h.harvested_kg,h.estate_harvested_kg,h.purchased_fruit_kg,h.crates,h.first_pick_date,h.last_pick_date,h.first_purchase_date,h.avg_babo,h.avg_brix,h.avg_ph,h.avg_ta "
        "FROM grape_varieties v "
        "LEFT JOIN (SELECT variety_id,SUM(planned_kg) planned_kg,MIN(planned_pick_date) planned_pick_date,"
        "GROUP_CONCAT(DISTINCT status ORDER BY status SEPARATOR ', ') plan_status,MAX(confidence) confidence,"
        "GROUP_CONCAT(DISTINCT weather_risk SEPARATOR '; ') weather_risk,GROUP_CONCAT(DISTINCT dependencies SEPARATOR '; ') dependencies "
        "FROM harvest_plans WHERE season_id=%s GROUP BY variety_id) p ON p.variety_id=v.id "
        "LEFT JOIN (SELECT variety_id,SUM(weight_kg) harvested_kg,"
        "SUM(CASE WHEN source_type='estate_harvest' THEN weight_kg ELSE 0 END) estate_harvested_kg,"
        "SUM(CASE WHEN source_type='purchased' THEN weight_kg ELSE 0 END) purchased_fruit_kg,SUM(crate_count) crates,"
        "MIN(CASE WHEN source_type='estate_harvest' THEN DATE(harvested_at) END) first_pick_date,"
        "MAX(CASE WHEN source_type='estate_harvest' THEN DATE(harvested_at) END) last_pick_date,"
        "MIN(CASE WHEN source_type='purchased' THEN DATE(harvested_at) END) first_purchase_date,"
        "AVG(babo) avg_babo,AVG(brix) avg_brix,AVG(ph) avg_ph,AVG(ta_g_l) avg_ta "
        "FROM harvest_lots WHERE season_id=%s GROUP BY variety_id) h ON h.variety_id=v.id "
        "WHERE v.estate_id=%s AND v.active=1 AND LOWER(v.name) NOT IN ('blend','other') ORDER BY v.name",
        (season_id, season_id, estate_id()),
    )
    selected_vintage_summaries = selected_vintage_rows(year)
    varieties = merge_variety_summaries(varieties, selected_vintage_summaries)
    future_year = year > today_estate.year
    future_production_rows = []
    future_outlook: dict[str, dict[str, Any]] = {}
    future_phenology: list[dict[str, Any]] = []
    if future_year:
        future_production_rows = adjust_production_forecasts(fetch_all(
            "SELECT vintage_year,variety_name,grape_kg,crates_15kg,source,notes,updated_at "
            "FROM production_forecasts WHERE estate_id=%s AND vintage_year=%s AND scenario='base' ORDER BY variety_name",
            (estate_id(), year),
        ), year)
        future_outlook = build_future_vintage_outlook(year, varieties, all_vintage_rows(), future_production_rows)
        future_phenology = build_future_phenology_outlook(year, fetch_all(
            "SELECT YEAR(observed_date) vintage_year,stage_code,MAX(stage_name) stage_name,MIN(observed_date) observed_date "
            "FROM phenology_observations WHERE estate_id=%s AND YEAR(observed_date)<%s "
            "GROUP BY YEAR(observed_date),stage_code ORDER BY observed_date",
            (estate_id(), year),
        ))
    forecasts = fetch_all(
        "SELECT g.variety_id,g.observed_through,g.observed_gdd,g.target_gdd,g.predicted_date,g.final_forecast_date,g.confidence,g.calibration_evidence "
        "FROM gdd_forecasts g JOIN (SELECT variety_id,MAX(computed_at) computed_at FROM gdd_forecasts WHERE season_id=%s GROUP BY variety_id) latest "
        "ON latest.variety_id=g.variety_id AND latest.computed_at=g.computed_at WHERE g.season_id=%s",
        (season_id, season_id),
    ) if season_id else []
    for forecast in forecasts:
        calibration = event_payload(forecast.get("calibration_evidence"))
        learned_model = calibration.get("learned_model") if isinstance(calibration.get("learned_model"), dict) else {}
        forecast["target_gdd_source"] = calibration.get("target_gdd_source") or "unknown"
        forecast["gdd_forecast_ready"] = bool(calibration.get("gdd_forecast_ready"))
        forecast["learned_model"] = learned_model
        forecast["forecast_basis"] = (
            "Learned and backtested harvest model" if forecast["target_gdd_source"] == "learned_model" and learned_model.get("ready")
            else "Configured expert GDD target" if forecast["target_gdd_source"] == "configured"
            else "Provisional seasonal date while the model gathers exact harvest evidence"
        )
    forecast_by_variety = {row["variety_id"]: row for row in forecasts}
    maturity_rows = fetch_all(
        "SELECT m.* FROM maturity_samples m JOIN (SELECT candidate.variety_id,MAX(candidate.sampled_at) sampled_at FROM maturity_samples candidate WHERE candidate.season_id=%s AND candidate.variety_id IS NOT NULL AND " + maturity_evidence_sql("candidate") + " GROUP BY candidate.variety_id) latest "
        "ON latest.variety_id=m.variety_id AND latest.sampled_at=m.sampled_at WHERE m.season_id=%s",
        (season_id, season_id),
    ) if season_id else []
    maturity_by_variety = {row["variety_id"]: row for row in maturity_rows}
    recent_weather = fetch_one(
        "SELECT MAX(weather_date) observed_through,SUM(rain_mm) rain_7d_mm,MAX(rain_rate_max_mm_h) rain_rate_max_7d_mm_h,AVG(temp_avg_c) temp_avg_7d_c,MAX(temp_max_c) temp_max_7d_c,AVG(humidity_avg_pct) humidity_avg_7d_pct,AVG(dew_point_avg_c) dew_point_avg_7d_c,AVG(vpd_avg_kpa) vpd_avg_7d_kpa,AVG(leaf_wetness_avg_pct) leaf_wetness_avg_7d_pct,AVG(soil_moisture_avg_pct) soil_moisture_avg_7d_pct,AVG(soil_temp_avg_c) soil_temp_avg_7d_c,MAX(wind_max_kph) wind_max_7d_kph,SUM(gdd_base10) gdd_7d "
        "FROM weather_daily WHERE estate_id=%s AND weather_date>=CURDATE()-INTERVAL 7 DAY",
        (estate_id(),),
    ) or {}
    scouting_by_variety = latest_scouting_by_variety(season_id)
    chemistry_rows = fetch_all(
        "SELECT s.variety_id,s.lab_date,r.analyte_code,r.analyte_name,r.numeric_value,r.unit "
        "FROM lab_samples s JOIN lab_results r ON r.sample_id=s.id "
        "WHERE s.estate_id=%s AND s.season_id=%s AND s.sample_type='grape' AND s.needs_review=0 AND r.numeric_value IS NOT NULL "
        "ORDER BY s.lab_date DESC,s.created_at DESC",
        (estate_id(), season_id),
    ) if season_id else []
    chemistry: dict[str, dict[str, Any]] = {}
    for row in chemistry_rows:
        item = chemistry.setdefault(row["variety_id"] or "unassigned", {"lab_date": row["lab_date"], "results": {}})
        code = (row["analyte_code"] or row["analyte_name"]).casefold()
        if code not in item["results"]:
            item["results"][code] = {"value": row["numeric_value"], "unit": row["unit"], "name": row["analyte_name"]}
    preferred_plans = fetch_all(
        "SELECT p.* FROM harvest_plans p WHERE p.season_id=%s AND p.id=(SELECT p2.id FROM harvest_plans p2 "
        "WHERE p2.season_id=p.season_id AND p2.variety_id=p.variety_id "
        "ORDER BY (p2.status IN ('confirmed','in_progress','complete','hold')) DESC,(p2.approved_by IS NOT NULL) DESC,p2.updated_at DESC LIMIT 1)",
        (season_id,),
    ) if season_id else []
    preferred_plan_by_variety = {row["variety_id"]: row for row in preferred_plans}
    for row in varieties:
        early_outlook = future_outlook.get(row["id"]) or {}
        if early_outlook and row.get("planned_kg") is None:
            row["planned_kg"] = early_outlook.get("projected_kg")
            row["planned_pick_date"] = early_outlook.get("predicted_date")
            row["plan_status"] = "forecast estimate"
            row["quantity_is_forecast"] = True
            row["quantity_basis"] = early_outlook.get("quantity_source") or "estate production forecast"
        planned = float(row.get("planned_kg") or 0)
        estate_harvested = float(row.get("estate_harvested_kg") or 0)
        row["total_fruit_received_kg"] = float(row.get("harvested_kg") or 0)
        row["remaining_kg"] = max(planned - estate_harvested, 0) if row.get("planned_kg") is not None else None
        row["completion_pct"] = round(estate_harvested / planned * 100, 1) if planned else None
        completed_pick = bool(row.get("first_pick_date")) and (
            year < date.today().year or str((preferred_plan_by_variety.get(row["id"]) or {}).get("status") or "") == "complete"
        )
        if completed_pick:
            row.update(plan_status="picked / complete", remaining_kg=0, completion_pct=100.0)
        row["forecast"] = forecast_by_variety.get(row["id"]) or early_outlook or None
        row["latest_grape_lab"] = chemistry.get(row["id"])
        maturity = maturity_by_variety.get(row["id"]) or {}
        scouting = scouting_by_variety.get(row["id"]) or {}
        forecast = row["forecast"] or {}
        preferred_plan = preferred_plan_by_variety.get(row["id"]) or {}
        if preferred_plan:
            # The aggregate above supports quantity totals, but MIN(date) can
            # expose an obsolete scheduler plan when a newer owner-approved
            # working plan exists. Operational date/status fields always come
            # from the same preferred plan used by the recommendation engine.
            row["planned_pick_date"] = preferred_plan.get("planned_pick_date")
            row["plan_status"] = preferred_plan.get("status")
            row["confidence"] = preferred_plan.get("confidence") or row.get("confidence")
            row["weather_risk"] = preferred_plan.get("weather_risk") or row.get("weather_risk")
            row["dependencies"] = preferred_plan.get("dependencies") or row.get("dependencies")
        # A named owner can author a working estimate without freezing it.
        # Only an operational schedule or hold is immutable.
        protected_plan = preferred_plan.get("status") in {"confirmed", "in_progress", "complete", "hold"}
        candidates = [maturity.get("provisional_pick_date"), forecast.get("final_forecast_date"), forecast.get("predicted_date"), preferred_plan.get("planned_pick_date"), row.get("planned_pick_date")]
        current_candidate = _current_harvest_candidate(candidates, today_estate) if year == today_estate.year else next((_harvest_date_value(value) for value in candidates if _harvest_date_value(value)), None)
        stale_projection = year == today_estate.year and not protected_plan and any(_harvest_date_value(value) for value in candidates) and current_candidate is None
        recommended = _harvest_date_value(preferred_plan.get("planned_pick_date")) if protected_plan else current_candidate
        if row.get("first_pick_date"):
            recommended = row["first_pick_date"]
        elif maturity.get("decision") == "ready":
            soon = today_estate + timedelta(days=3)
            recommended = min(recommended, soon) if recommended else soon
        elif maturity.get("decision") == "hold":
            hold_until = today_estate + timedelta(days=7)
            recommended = max(recommended, hold_until) if recommended else hold_until
        evidence = []
        if forecast.get("observed_through"):
            evidence.append(f"Weather/GDD through {forecast['observed_through']}")
        elif not future_year and recent_weather.get("observed_through"):
            evidence.append(f"Weather through {recent_weather['observed_through']}")
        if early_outlook.get("date_samples"):
            evidence.append(f"Recorded estate pick dates from {early_outlook['date_samples']} prior vintage(s)")
        if early_outlook.get("projected_kg") is not None:
            evidence.append(f"Estate crop outlook {early_outlook['projected_kg']:,.0f} kg; purchased fruit not assumed")
        lab = row.get("latest_grape_lab") or {}
        if lab.get("lab_date"):
            evidence.append(f"Grape lab {lab['lab_date']}")
        if maturity.get("sampled_at"):
            evidence.append(f"Field maturity {str(maturity['sampled_at'])[:10]}: {maturity.get('decision') or 'monitor'}")
        if scouting.get("observed_at"):
            evidence.append(f"Reported field check {str(scouting['observed_at'])[:10]}: {scouting.get('issue_type') or 'observation'}")
        if protected_plan:
            evidence.append(f"Human plan: {preferred_plan.get('status') or 'approved'}" + (f" by {preferred_plan['approved_by']}" if preferred_plan.get("approved_by") else ""))
        weather_notes = []
        if not future_year and recent_weather.get("rain_7d_mm") is not None:
            weather_notes.append(f"{float(recent_weather['rain_7d_mm']):.1f} mm rain / 7d")
        if not future_year and recent_weather.get("temp_max_7d_c") is not None:
            weather_notes.append(f"{float(recent_weather['temp_max_7d_c']):.1f}°C max / 7d")
        row["harvest_recommendation"] = {
            "recommended_pick_date": recommended,
            "approval_status": "picked_complete" if completed_pick else "recorded" if row.get("first_pick_date") else preferred_plan.get("status") if protected_plan else "recalculating" if stale_projection else "ready_for_approval" if maturity.get("decision") == "ready" else "hold" if maturity.get("decision") == "hold" else "review",
            "time_window": preferred_plan.get("planned_pick_window") if protected_plan else None,
            "confidence": early_outlook.get("confidence") or ("high" if len(evidence) >= 3 else "medium" if len(evidence) >= 2 else "low"),
            "evidence": evidence,
            "weather_summary": " · ".join(weather_notes),
            "note": (preferred_plan.get("notes") or "Human-confirmed harvest plan.") if protected_plan else "Previous estimate passed; the date is recalculating from current evidence." if stale_projection else ((forecast.get("forecast_basis") or "Decision-support date") + "; confirm current fruit, forecast, crew and cellar readiness before picking."),
        }
    metrics = fetch_one(
        "SELECT (SELECT SUM(planned_kg) FROM harvest_plans WHERE season_id=%s) planned_kg,"
        "(SELECT SUM(weight_kg) FROM harvest_lots WHERE season_id=%s) harvested_kg,"
        "(SELECT SUM(CASE WHEN source_type='estate_harvest' THEN weight_kg ELSE 0 END) FROM harvest_lots WHERE season_id=%s) estate_harvested_kg,"
        "(SELECT SUM(CASE WHEN source_type='purchased' THEN weight_kg ELSE 0 END) FROM harvest_lots WHERE season_id=%s) purchased_fruit_kg,"
        "(SELECT COUNT(*) FROM harvest_lots WHERE season_id=%s) harvest_lots,"
        "(SELECT SUM(volume_l) FROM wine_lots WHERE season_id=%s) cellar_volume_l,"
        "(SELECT SUM(regular_hours+COALESCE(overtime_hours,0)) FROM labor_entries WHERE season_id=%s) labor_hours,"
        "(SELECT SUM(labor_cost_eur) FROM labor_entries WHERE season_id=%s) labor_cost_eur",
        (season_id, season_id, season_id, season_id, season_id, season_id, season_id, season_id),
    ) or {}
    selected_historical_totals = reconciled_vintage_values(selected_vintage_summaries)
    if not float(metrics.get("harvested_kg") or 0):
        metrics["harvested_kg"] = selected_historical_totals.get("grapes_kg")
    if not float(metrics.get("cellar_volume_l") or 0):
        metrics["cellar_volume_l"] = selected_historical_totals.get("wine_l")
    metrics["historical_summary"] = bool(selected_vintage_summaries)
    planned_total = float(metrics.get("planned_kg") or 0)
    estate_harvested_total = float(metrics.get("estate_harvested_kg") or 0)
    metrics["total_fruit_received_kg"] = float(metrics.get("harvested_kg") or 0)
    metrics["completion_pct"] = round(estate_harvested_total / planned_total * 100, 1) if planned_total else None
    if future_year and not planned_total:
        forecast_total = round(sum(float(row.get("projected_kg") or 0) for row in future_outlook.values()), 3)
        if forecast_total:
            metrics["planned_kg"] = forecast_total
            metrics["planned_kg_is_forecast"] = True
            metrics["planning_basis"] = "Estate production forecast; purchased fruit excluded until explicitly planned or received"
    vintages = fetch_all(
        "SELECT vintage_year,COALESCE(MAX(CASE WHEN LOWER(TRIM(variety_name))='vintage total' THEN grapes_kg END),SUM(CASE WHEN LOWER(TRIM(variety_name))<>'vintage total' THEN grapes_kg END)) grapes_kg,"
        "COALESCE(MAX(CASE WHEN LOWER(TRIM(variety_name))='vintage total' THEN wine_l END),SUM(CASE WHEN LOWER(TRIM(variety_name))<>'vintage total' THEN wine_l END)) wine_l,"
        "COALESCE(MAX(CASE WHEN LOWER(TRIM(variety_name))='vintage total' THEN cassette_count END),SUM(CASE WHEN LOWER(TRIM(variety_name))<>'vintage total' THEN cassette_count END)) cassette_count,"
        "GROUP_CONCAT(DISTINCT evidence_status ORDER BY evidence_status SEPARATOR ', ') evidence_status,"
        "GROUP_CONCAT(DISTINCT reconciliation_note SEPARATOR '; ') reconciliation_note "
        "FROM vintage_summaries WHERE estate_id=%s AND vintage_year>=%s GROUP BY vintage_year ORDER BY vintage_year",
        (estate_id(), FIRST_ESTATE_VINTAGE),
    )
    source_totals = fetch_all(
        "SELECT s.vintage_year,"
        "SUM(CASE WHEN h.source_type='estate_harvest' THEN h.weight_kg ELSE 0 END) estate_harvested_kg,"
        "SUM(CASE WHEN h.source_type='purchased' THEN h.weight_kg ELSE 0 END) purchased_fruit_kg,"
        "SUM(h.weight_kg) total_fruit_received_kg FROM seasons s JOIN harvest_lots h ON h.season_id=s.id "
        "WHERE s.estate_id=%s AND s.vintage_year>=%s GROUP BY s.vintage_year",
        (estate_id(), FIRST_ESTATE_VINTAGE),
    )
    sources_by_year = {int(row["vintage_year"]): row for row in source_totals}
    for vintage in vintages:
        sources = sources_by_year.get(int(vintage["vintage_year"])) or {}
        vintage.update(sources)
        if sources.get("total_fruit_received_kg") is not None:
            vintage["grapes_kg"] = sources["total_fruit_received_kg"]
    blocks = fetch_all(
        "SELECT b.id,b.code,b.name,b.area_ha,GROUP_CONCAT(DISTINCT v.name ORDER BY v.name SEPARATOR ', ') varieties,"
        "SUM(h.weight_kg/NULLIF((SELECT COUNT(*) FROM harvest_lot_blocks hlbc WHERE hlbc.harvest_lot_id=h.id),0)) harvested_kg,COUNT(DISTINCT h.id) lot_count "
        "FROM vineyard_blocks b LEFT JOIN block_varieties bv ON bv.block_id=b.id LEFT JOIN grape_varieties v ON v.id=bv.variety_id "
        "LEFT JOIN harvest_lot_blocks hlb ON hlb.block_id=b.id LEFT JOIN harvest_lots h ON h.id=hlb.harvest_lot_id AND h.season_id=%s WHERE b.estate_id=%s AND b.active=1 "
        "GROUP BY b.id,b.code,b.name,b.area_ha ORDER BY b.code",
        (season_id, estate_id()),
    )
    harvest_lots = fetch_all(
        "SELECT h.id,h.lot_code,h.source_type,h.supplier_name,h.source_plot_reference,h.harvested_at,h.gross_kg,h.tare_kg,h.weight_kg,h.field_weight_kg,h.winery_weight_kg,h.winery_weighed_at,h.winery_weight_notes,h.crate_count,h.avg_crate_kg,h.destination,h.brix,h.babo,h.ph,h.ta_g_l,h.condition_grade,h.status,h.notes,v.name variety_name,b.code block_code,"
        "(SELECT GROUP_CONCAT(DISTINCT vb.code ORDER BY vb.code SEPARATOR ', ') FROM harvest_lot_blocks hlb JOIN vineyard_blocks vb ON vb.id=hlb.block_id WHERE hlb.harvest_lot_id=h.id) block_summary,"
        "(SELECT GROUP_CONCAT(CONCAT(p.municipality,' · sheet ',p.cadastral_sheet,' · parcel ',p.parcel_number) ORDER BY p.municipality,p.cadastral_sheet,p.parcel_number SEPARATOR '; ') "
        "FROM harvest_lot_parcels hp JOIN cadastral_parcels p ON p.id=hp.parcel_id WHERE hp.harvest_lot_id=h.id) parcel_summary "
        "FROM harvest_lots h JOIN grape_varieties v ON v.id=h.variety_id LEFT JOIN vineyard_blocks b ON b.id=h.block_id WHERE h.season_id=%s ORDER BY h.harvested_at DESC",
        (season_id,),
    ) if season_id else []
    cellar_lots = fetch_all(
        "SELECT w.id,w.code,w.name,w.stage,w.lot_status,w.volume_l,w.fruit_kg,w.initial_l,w.free_run_l,w.press_l,w.loss_l,w.variety_summary,w.designation_intent,w.designation_label,w.designation_decision_status,w.blend_components_text,w.designation_source_note,w.harvest_lot_reference,w.started_at,w.responsible,w.notes,c.code container_code,c.name container_name "
        "FROM wine_lots w LEFT JOIN cellar_containers c ON c.id=w.current_container_id WHERE w.season_id=%s ORDER BY w.started_at,w.code",
        (season_id,),
    ) if season_id else []
    variety_history = fetch_all(
        "SELECT s.vintage_year,v.name variety_name,p.planned_kg,h.harvested_kg,h.estate_harvested_kg,h.purchased_fruit_kg,h.crates,h.first_pick_date,h.last_pick_date,"
        "m.latest_sample_at,m.max_brix,m.avg_ph "
        "FROM seasons s JOIN grape_varieties v ON v.estate_id=s.estate_id "
        "LEFT JOIN (SELECT season_id,variety_id,SUM(planned_kg) planned_kg FROM harvest_plans GROUP BY season_id,variety_id) p ON p.season_id=s.id AND p.variety_id=v.id "
        "LEFT JOIN (SELECT season_id,variety_id,SUM(weight_kg) harvested_kg,"
        "SUM(CASE WHEN source_type='estate_harvest' THEN weight_kg ELSE 0 END) estate_harvested_kg,"
        "SUM(CASE WHEN source_type='purchased' THEN weight_kg ELSE 0 END) purchased_fruit_kg,"
        "SUM(crate_count) crates,MIN(CASE WHEN source_type='estate_harvest' THEN DATE(harvested_at) END) first_pick_date,"
        "MAX(CASE WHEN source_type='estate_harvest' THEN DATE(harvested_at) END) last_pick_date FROM harvest_lots GROUP BY season_id,variety_id) h ON h.season_id=s.id AND h.variety_id=v.id "
        "LEFT JOIN (SELECT season_id,variety_id,MAX(sampled_at) latest_sample_at,MAX(brix) max_brix,AVG(ph) avg_ph FROM maturity_samples GROUP BY season_id,variety_id) m ON m.season_id=s.id AND m.variety_id=v.id "
        "WHERE s.estate_id=%s AND s.vintage_year>=%s AND v.active=1 "
        "AND (p.planned_kg IS NOT NULL OR h.harvested_kg IS NOT NULL OR m.latest_sample_at IS NOT NULL) ORDER BY s.vintage_year,v.name",
        (estate_id(), FIRST_ESTATE_VINTAGE),
    )
    all_variety_summaries = all_vintage_rows()
    variety_history = merge_variety_history(variety_history, all_variety_summaries)
    capability = production_capability(year)
    future_plan = None
    if future_year and future_outlook:
        profiles = capability.get("yield_profiles") or {}
        variety_plans = []
        for row in varieties:
            outlook = future_outlook.get(row["id"]) or {}
            kg = outlook.get("projected_kg")
            ratio = (profiles.get(variety_key(row.get("name"))) or {}).get("predictive_l_per_kg")
            variety_plans.append({
                "variety_name": row.get("name"), "estate_grapes_kg": kg,
                "predicted_pick_date": outlook.get("predicted_date"),
                "window_start": outlook.get("window_start"), "window_end": outlook.get("window_end"),
                "predicted_wine_l": round(float(kg) * float(ratio), 1) if kg is not None and ratio else None,
                "predicted_full_bottles_750ml": int(float(kg) * float(ratio) / 0.75) if kg is not None and ratio else None,
                "predictive_l_per_kg": ratio, "confidence": outlook.get("confidence"),
                "date_samples": outlook.get("date_samples"), "purchased_fruit_assumed_kg": 0,
                "yield_prediction_source": (profiles.get(variety_key(row.get("name"))) or {}).get("prediction_source"),
                "yield_historical_vintages": (profiles.get(variety_key(row.get("name"))) or {}).get("historical_vintages") or [],
                "yield_historical_results": (profiles.get(variety_key(row.get("name"))) or {}).get("historical_results") or [],
            })
        future_plan = {
            "status": "early_outlook", "year": year,
            "crop": {"estate_grapes_kg": metrics.get("planned_kg"), "purchased_fruit_assumed_kg": 0, "varieties": variety_plans},
            "agronomy": {"basis": "Recorded prior-vintage phenology and estate pick dates", "phenology_milestones": future_phenology, "learning": {
                "status": "active" if future_phenology else "awaiting_phenology_history",
                "pick_date_model": "active",
                "phenology_model": "active" if future_phenology else "awaiting source-backed observations",
                "update_policy": "2027 field phenology, weather, maturity and harvest records replace calendar estimates as they arrive.",
            }, "milestones": [
                {"name": row["variety_name"], "estimated_pick_date": row["predicted_pick_date"], "window_start": row["window_start"], "window_end": row["window_end"], "confidence": row["confidence"]}
                for row in variety_plans
            ], "guardrail": "Calendar outlook only. Current 2027 phenology, weather, maturity and Agronomist review will replace it as observations arrive."},
            "enology": {"predicted_wine_l": round(sum(float(row.get("predicted_wine_l") or 0) for row in variety_plans), 1), "predicted_full_bottles_750ml": sum(int(row.get("predicted_full_bottles_750ml") or 0) for row in variety_plans), "varieties": variety_plans, "available_working_capacity_l": (capability.get("vessels") or {}).get("available_working_capacity_l"), "learning": {"status": "active", "method": "Per-variety weighted reconciled prior-vintage yield", "update_policy": "A completed, reconciled vintage becomes training evidence automatically; live must and tank readings remain observations until reconciliation."}, "basis": "Forecast estate kilograms × reconciled prior-vintage variety yield ratios", "guardrail": "Capacity and output planning only; no tank reservation, addition, recipe or cellar action is approved."},
            "guardrail": "Forecast, not a harvest plan or actual record. Purchased fruit remains zero until explicitly planned or received.",
        }
    return json_ready({"year": year, "metrics": metrics, "varieties": varieties, "vintages": vintages, "blocks": blocks, "harvest_lots": harvest_lots, "cellar_lots": cellar_lots, "variety_history": variety_history, "production_capability": capability, "planning_outlook": future_plan, "vinification_policy": "separate_varietals", "prediction_sources": prediction_source_context() if year == date.today().year else {}})



@router.get("/api/v1/history/overview", dependencies=[Depends(authorize)])
def multi_year_overview(
    request: Request,
    from_year: int = FIRST_ESTATE_VINTAGE,
    to_year: int = Query(default_factory=lambda: date.today().year),
    x_api_key: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    from_year = max(FIRST_ESTATE_VINTAGE, from_year)
    include_finance = has_finance_access(request, x_api_key, settings)
    years: dict[int, dict[str, Any]] = {
        year: {"year": year, "harvest_kg": None, "harvest_lots": 0, "cellar_l": None, "labor_hours": None, "labor_entries": 0, "historical_work_records": 0, "historical_known_hour_records": 0, "historical_exact_date_records": 0, "historical_month_date_records": 0, "historical_broad_date_records": 0, "labor_hours_status": "not_available", "expenses_eur": None, "payments_eur": None, "treatments": 0, "treatments_completed": 0, "treatment_records": 0, "lab_samples": 0, "olives_kg": None, "oil_l": None, "history_source": None}
        for year in range(from_year, to_year + 1)
    }
    queries = {
        "harvest": "SELECT s.vintage_year year,COALESCE(SUM(h.weight_kg),0) harvest_kg,COALESCE(SUM(CASE WHEN h.source_type='estate_harvest' THEN h.weight_kg ELSE 0 END),0) estate_harvest_kg,COALESCE(SUM(CASE WHEN h.source_type='purchased' THEN h.weight_kg ELSE 0 END),0) purchased_fruit_kg,COALESCE(SUM(h.weight_kg),0) total_fruit_received_kg,COUNT(h.id) harvest_lots FROM seasons s LEFT JOIN harvest_lots h ON h.season_id=s.id WHERE s.estate_id=%s AND s.vintage_year BETWEEN %s AND %s GROUP BY s.vintage_year",
        "cellar": "SELECT s.vintage_year year,COALESCE(SUM(w.volume_l),0) cellar_l FROM seasons s LEFT JOIN wine_lots w ON w.season_id=s.id WHERE s.estate_id=%s AND s.vintage_year BETWEEN %s AND %s GROUP BY s.vintage_year",
        "labor": "SELECT YEAR(work_date) year,COUNT(*) labor_entries,COALESCE(SUM(COALESCE(regular_hours,0)+COALESCE(overtime_hours,0)),0) recorded_labor_hours FROM labor_entries WHERE estate_id=%s AND YEAR(work_date) BETWEEN %s AND %s GROUP BY YEAR(work_date)",
        "treatments": "SELECT YEAR(application_date) year,SUM(status='completed') treatments,SUM(status='completed') treatments_completed,COUNT(*) treatment_records FROM spray_applications WHERE estate_id=%s AND YEAR(application_date) BETWEEN %s AND %s GROUP BY YEAR(application_date)",
        "labs": "SELECT COALESCE(vintage_year,YEAR(lab_date)) year,COUNT(*) lab_samples FROM lab_samples WHERE estate_id=%s AND COALESCE(vintage_year,YEAR(lab_date)) BETWEEN %s AND %s GROUP BY COALESCE(vintage_year,YEAR(lab_date))",
        "olives": "SELECT record_year year,COALESCE(SUM(olives_harvested_kg),0) olives_kg,COALESCE(SUM(oil_liters),0) oil_l FROM olive_records WHERE estate_id=%s AND record_year BETWEEN %s AND %s GROUP BY record_year",
    }
    if include_finance:
        queries["historical_costs"] = "SELECT record_year year,SUM(CASE WHEN included_in_totals=1 THEN amount_eur ELSE 0 END) expenses_eur,SUM(CASE WHEN record_kind='payment' THEN amount_eur ELSE 0 END) payments_eur FROM historical_cost_records WHERE estate_id=%s AND record_year BETWEEN %s AND %s GROUP BY record_year"
    for sql in queries.values():
        for row in fetch_all(sql, (estate_id(), from_year, to_year)):
            year = int(row.pop("year"))
            years.setdefault(year, {"year": year}).update(row)
    merge_historical_work_overview(years, from_year, to_year)
    merge_historical_fact_overview(years, from_year, to_year)
    for row in fetch_all(
        "SELECT vintage_year year,"
        "COALESCE(MAX(CASE WHEN LOWER(TRIM(variety_name))='vintage total' THEN grapes_kg END),SUM(CASE WHEN LOWER(TRIM(variety_name))<>'vintage total' THEN grapes_kg END)) summary_harvest_kg,"
        "COALESCE(MAX(CASE WHEN LOWER(TRIM(variety_name))='vintage total' THEN wine_l END),SUM(CASE WHEN LOWER(TRIM(variety_name))<>'vintage total' THEN wine_l END)) summary_cellar_l "
        "FROM vintage_summaries WHERE estate_id=%s AND vintage_year BETWEEN %s AND %s GROUP BY vintage_year",
        (estate_id(), from_year, to_year),
    ):
        year = int(row["year"])
        item = years.setdefault(year, {"year": year})
        if not item.get("harvest_kg"):
            item["harvest_kg"] = row.get("summary_harvest_kg")
        if not item.get("cellar_l"):
            item["cellar_l"] = row.get("summary_cellar_l")
        item["history_source"] = "reconciled vintage summary"
    for item in years.values():
        recorded = item.pop("recorded_labor_hours", None)
        historical = item.pop("historical_labor_hours", None)
        if recorded is not None or historical is not None:
            item["labor_hours"] = float(recorded or 0) + float(historical or 0)
        historical_records = int(item.get("historical_work_records") or 0)
        known_records = int(item.get("historical_known_hour_records") or 0)
        if historical_records and known_records == historical_records:
            item["labor_hours_status"] = "complete"
        elif historical_records and (known_records or int(item.get("labor_entries") or 0)):
            item["labor_hours_status"] = "partial"
        elif historical_records:
            item["labor_hours_status"] = "not_recorded"
        elif int(item.get("labor_entries") or 0):
            item["labor_hours_status"] = "recorded"
    return json_ready([years[year] for year in sorted(years, reverse=True)])
