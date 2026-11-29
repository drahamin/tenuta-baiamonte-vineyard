"""Cellar dashboard, tank lifecycle, traceability, and label-device routes."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import json
import re
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pymysql.err import IntegrityError

from ..access import authorize, authorize_write
from ..cellar_demo import (
    apply_live_sensor_readings,
    cellar_guardrails,
    demo_cellar,
    demo_enabled,
    evaluate_cellar_tanks,
    live_sensor_entity_ids,
    live_sensor_tank_keys,
)
from ..cellar_identity import apply_cellar_identity, canonical_container_code
from ..config import Settings, get_settings, runtime_option
from ..db import fetch_all, fetch_one, transaction
from ..display_provisioning import cellar_label_origin, url_qr
from ..historical_dashboard import (
    FIRST_ESTATE_VINTAGE,
    all_vintage_rows,
    historical_cellar_summary,
    merge_cellar_history,
    variety_vintage_history,
)
from ..intelligence import home_assistant_state_map
from ..service import audit, estate_id, json_ready, new_id, season_for_year
from ..production_capability import production_capability
from ..remote_erp import locked_reporting_record
from ..tank_labels import (
    CELLAR_STAGES,
    WINE_COLORS,
    WINE_LOT_STAGES,
    approve_device_enrollment,
    create_kiosk,
    ensure_tank_label,
    reject_kiosk_enrollment,
    reprovision_device,
    retire_kiosk,
    save_legal_profile,
    update_kiosk,
)
from .cellar import manual_tank_definitions, update_tank_details
from .laboratory import cellar_laboratory_evidence
from .people_roles import require_discipline_approval
from .plaato import apply_plaato_readings, fetch_plaato_snapshot, plaato_tank_keys


router = APIRouter(tags=["cellar"])


def _remote_reading_headers(request: Request, profile_id: str) -> tuple[str, int, str]:
    command_id = str(request.headers.get("X-Baiamonte-Command-ID") or "").strip().lower()
    requested_record = str(request.headers.get("X-Baiamonte-Record-ID") or "").strip()
    expected_text = request.headers.get("X-Baiamonte-Expected-Revision")
    actor = str(request.headers.get("X-Remote-User-Name") or "").strip()
    client_host = str(request.client.host if request.client else "")
    settings = get_settings()
    if client_host not in {"127.0.0.1", "::1"} or not settings.api_key or request.headers.get("X-API-Key") != settings.api_key:
        raise HTTPException(403, "Remote readings are accepted only from the local authenticated worker")
    if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", command_id, re.I):
        raise HTTPException(422, "Invalid remote command ID")
    if requested_record != profile_id:
        raise HTTPException(422, "Remote command record mismatch")
    try:
        expected = int(str(expected_text))
    except (TypeError, ValueError) as error:
        raise HTTPException(422, "Remote tank readings require an expected revision") from error
    if expected < 0:
        raise HTTPException(422, "Invalid expected revision")
    if not actor or len(actor) > 190:
        raise HTTPException(422, "Remote tank reading actor is invalid")
    return command_id, expected, actor


def _remote_reading_time(value: Any) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise HTTPException(422, "Enter the actual reading date and time")
    if not re.match(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", value.strip()):
        raise HTTPException(422, "Enter the actual reading date and time")
    try:
        observed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as error:
        raise HTTPException(422, "Enter a valid reading date and time") from error
    if observed.tzinfo is not None:
        observed = observed.astimezone(ZoneInfo("Europe/Rome")).replace(tzinfo=None)
    if observed > datetime.now(ZoneInfo("Europe/Rome")).replace(tzinfo=None) + timedelta(minutes=5):
        raise HTTPException(422, "Reading date and time cannot be in the future")
    return observed


def _stored_cellar_time(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if isinstance(value, str) and value.strip():
        try:
            return datetime.fromisoformat(value.strip()).replace(tzinfo=None)
        except ValueError:
            return None
    return None


def _prior_remote_reading(cursor: Any, command_id: str, *, current_read: bool = False) -> dict[str, Any] | None:
    cursor.execute(
        "SELECT after_data FROM audit_events WHERE estate_id=%s AND actor='remote-erp' "
        "AND action='remote_command_applied' AND entity_type='remote_command' AND entity_id=%s "
        "ORDER BY id DESC LIMIT 1" + (" FOR UPDATE" if current_read else ""),
        (estate_id(), command_id),
    )
    row = cursor.fetchone()
    if not row:
        return None
    try:
        decoded = json.loads(str(row.get("after_data") or "{}"))
    except (TypeError, ValueError):
        return None
    result = decoded.get("result") if isinstance(decoded, dict) else None
    return result if isinstance(result, dict) else None


@router.get("/api/v1/cellar/dashboard", dependencies=[Depends(authorize)])
def cellar_dashboard(year: int = Query(default_factory=lambda: date.today().year, ge=FIRST_ESTATE_VINTAGE)) -> dict[str, Any]:
    settings = get_settings()
    if demo_enabled(settings):
        result = demo_cellar(settings, year)
        result["history"] = fetch_all(
            "SELECT s.vintage_year,w.lot_count,w.volume_l,w.fruit_kg,co.operation_count,co.latest_operation_at "
            "FROM seasons s LEFT JOIN (SELECT season_id,COUNT(*) lot_count,SUM(COALESCE(volume_l,initial_l)) volume_l,SUM(fruit_kg) fruit_kg FROM wine_lots GROUP BY season_id) w ON w.season_id=s.id "
            "LEFT JOIN (SELECT season_id,COUNT(*) operation_count,MAX(operation_at) latest_operation_at FROM cellar_operations GROUP BY season_id) co ON co.season_id=s.id "
            "WHERE s.estate_id=%s AND s.vintage_year>=%s ORDER BY s.vintage_year",
            (estate_id(), FIRST_ESTATE_VINTAGE),
        )
        return json_ready(result)
    return _live_cellar_dashboard(year, settings)


def _live_cellar_dashboard(year: int, settings: Settings) -> dict[str, Any]:
    season = fetch_one("SELECT id FROM seasons WHERE estate_id=%s AND vintage_year=%s", (estate_id(), year)) or {}
    season_id = season.get("id", "")
    tanks = fetch_all(
        "SELECT c.id,c.code,c.name,c.container_type,c.material,c.capacity_l,c.location,c.notes,c.sensor_entity_id,c.status,"
        "w.id wine_lot_id,w.code lot_code,w.name lot_name,ws.vintage_year,COALESCE(w.stage,cp.manual_stage) stage,"
        "CASE WHEN lp.id IS NOT NULL THEN COALESCE(lp.recorded_volume_l,cp.manual_volume_l) ELSE COALESCE(w.volume_l,cp.manual_volume_l) END volume_l,"
        "lp.volume_status placement_volume_status,COALESCE(w.variety_summary,cp.manual_contents) variety_summary,cp.wine_color,w.started_at,"
        "CASE WHEN lp.id IS NOT NULL THEN cp.manual_temp_c ELSE COALESCE((SELECT f.temp_c FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.temp_c IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_temp_c) END temp_c,"
        "CASE WHEN lp.id IS NOT NULL THEN cp.manual_density_sg ELSE COALESCE((SELECT f.density_sg FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.density_sg IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_density_sg) END density_sg,"
        "CASE WHEN lp.id IS NOT NULL THEN cp.manual_brix ELSE COALESCE((SELECT f.brix FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.brix IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_brix) END brix,"
        "CASE WHEN lp.id IS NOT NULL THEN cp.manual_babo ELSE COALESCE((SELECT f.babo FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.babo IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_babo) END babo,"
        "CASE WHEN lp.id IS NOT NULL THEN cp.manual_ph ELSE COALESCE((SELECT f.ph FROM fermentation_observations f WHERE f.wine_lot_id=w.id AND f.ph IS NOT NULL ORDER BY f.observed_at DESC LIMIT 1),cp.manual_ph) END ph,"
        "CASE WHEN lp.id IS NOT NULL THEN cp.manual_reading_at ELSE COALESCE((SELECT f.observed_at FROM fermentation_observations f WHERE f.wine_lot_id=w.id ORDER BY f.observed_at DESC LIMIT 1),cp.manual_reading_at) END reading_at,"
        "(SELECT f.next_check_at FROM fermentation_observations f WHERE f.wine_lot_id=w.id ORDER BY f.observed_at DESC LIMIT 1) next_check_at,"
        "COALESCE(cp.reading_mode,'manual') reading_mode,COALESCE(cp.sensor_status,'not_configured') sensor_status,"
        "cp.last_maintenance_at,cp.next_maintenance_at,cp.maintenance_notes "
        "FROM cellar_containers c LEFT JOIN cellar_lot_placements lp ON lp.id=("
        "SELECT lp2.id FROM cellar_lot_placements lp2 JOIN wine_lots lw ON lw.id=lp2.wine_lot_id "
        "WHERE lp2.estate_id=c.estate_id AND lp2.container_id=c.id AND lp2.released_at IS NULL AND (%s=%s OR lw.season_id=%s) "
        "ORDER BY lp2.placed_at DESC,lp2.id DESC LIMIT 1) "
        "LEFT JOIN wine_lots w ON w.id=COALESCE(lp.wine_lot_id,("
        "SELECT wx.id FROM wine_lots wx WHERE wx.current_container_id=c.id AND (%s=%s OR wx.season_id=%s) "
        "ORDER BY wx.started_at DESC,wx.id DESC LIMIT 1)) "
        "LEFT JOIN seasons ws ON ws.id=w.season_id "
        "LEFT JOIN cellar_control_profiles cp ON cp.container_id=c.id AND cp.estate_id=c.estate_id "
        "WHERE c.estate_id=%s AND c.active=1 ORDER BY c.code",
        (year, date.today().year, season_id, year, date.today().year, season_id, estate_id()),
    )
    for tank in tanks:
        capacity = float(tank.get("capacity_l") or 0)
        volume = float(tank.get("volume_l") or 0)
        tank["level_pct"] = round(volume / capacity * 100, 1) if capacity else None
        tank["source"] = "Manual record"
        tank["vintage_year"] = int(tank["vintage_year"]) if tank.get("wine_lot_id") and tank.get("vintage_year") else None
        apply_cellar_identity(tank)
    configured_keys = live_sensor_tank_keys(settings)
    for tank in tanks:
        tank["sensor_configured"] = bool(
            tank.get("sensor_entity_id")
            or str(tank.get("code") or "").casefold() in configured_keys
            or str(tank.get("name") or "").casefold() in configured_keys
        )
        if tank.get("reading_mode") == "sensor":
            tank["sensor_status"] = "configured" if tank["sensor_configured"] else "not_configured"
    try:
        sensor_tanks = [tank for tank in tanks if tank.get("reading_mode") == "sensor" and tank.get("sensor_configured")]
        apply_live_sensor_readings(sensor_tanks, settings, home_assistant_state_map(live_sensor_entity_ids(settings)))
        for tank in sensor_tanks:
            tank["sensor_status"] = "fault" if tank.get("sensor_issues") else "live"
    except Exception:
        for tank in tanks:
            if tank.get("reading_mode") == "sensor" and tank.get("sensor_configured"):
                tank["sensor_status"] = "fault"
    plaato = {"configured": False, "connected": False, "status": "Not configured", "tanks": {}}
    # Demo credentials make an automatic Tank Sensor selectable without a
    # physical mapping, but they must never turn manual vessels into simulated
    # live vessels. Reading mode is the authoritative per-tank boundary.
    auto_tanks = [tank for tank in tanks if tank.get("reading_mode") == "auto"]
    if auto_tanks:
        plaato = fetch_plaato_snapshot(settings)
        apply_plaato_readings(auto_tanks, plaato)
        for tank in auto_tanks:
            if not tank.get("plaato"):
                tank["sensor_status"] = "fault" if plaato.get("configured") else "not_configured"
                tank["sensor_issues"] = [plaato.get("status") or "Tank Sensor mapping unavailable"]
    cellar_laboratory_evidence(tanks, year)
    guard_alerts = evaluate_cellar_tanks(tanks, settings)
    process_history = fetch_all(
        "SELECT f.id,f.wine_lot_id,f.observed_at,f.vessel_name,f.stage,f.temp_c,f.density_sg,f.brix,f.babo,f.ph,f.cap_management,f.addition_action,f.sensory_observation,f.owner_text,f.next_check_at,f.status,w.code lot_code,w.name lot_name "
        "FROM fermentation_observations f LEFT JOIN wine_lots w ON w.id=f.wine_lot_id WHERE f.estate_id=%s "
        "AND (w.season_id=%s OR w.season_id IS NULL) ORDER BY f.observed_at DESC LIMIT 500",
        (estate_id(), season_id),
    )
    for tank in tanks:
        tank_keys = {str(tank.get("code") or "").strip().casefold(), str(tank.get("name") or "").strip().casefold()}
        tank["fermentation_process"] = [
            row for row in process_history
            if (tank.get("wine_lot_id") and row.get("wine_lot_id") == tank.get("wine_lot_id"))
            or str(row.get("vessel_name") or "").strip().casefold() in tank_keys
        ]
        tank["calculated_metrics"] = _tank_calculated_metrics(tank)
    processes = process_history[:30]
    if year != date.today().year:
        tanks = [tank for tank in tanks if tank.get("wine_lot_id")]
        processes = [process for process in processes if process.get("lot_code")]
        guard_alerts = evaluate_cellar_tanks(tanks, settings)
    history = fetch_all(
        "SELECT s.vintage_year,w.lot_count,w.volume_l,w.fruit_kg,co.operation_count,co.latest_operation_at "
        "FROM seasons s LEFT JOIN (SELECT season_id,COUNT(*) lot_count,SUM(COALESCE(volume_l,initial_l)) volume_l,SUM(fruit_kg) fruit_kg FROM wine_lots GROUP BY season_id) w ON w.season_id=s.id "
        "LEFT JOIN (SELECT season_id,COUNT(*) operation_count,MAX(operation_at) latest_operation_at FROM cellar_operations GROUP BY season_id) co ON co.season_id=s.id "
        "WHERE s.estate_id=%s AND s.vintage_year>=%s ORDER BY s.vintage_year",
        (estate_id(), FIRST_ESTATE_VINTAGE),
    )
    all_vintage_summaries = all_vintage_rows()
    for tank in tanks:
        tank["wine_history"] = variety_vintage_history(tank.get("variety_summary"), all_vintage_summaries)
    history = merge_cellar_history(history, all_vintage_summaries)
    selected_rows = [row for row in all_vintage_summaries if int(row["vintage_year"]) == year]
    return json_ready({"year": year, "demo": False, "tanks": tanks, "processes": processes, "guardrails": cellar_guardrails(settings), "guard_alerts": guard_alerts, "history": history, "historical_summary": historical_cellar_summary(year, selected_rows), "production_capability": production_capability(year), "plaato": {key: value for key, value in plaato.items() if key != "tanks"}})


def _tank_calculated_metrics(tank: dict[str, Any]) -> dict[str, Any]:
    """Summarize manual fermentation progress and exact-lot lab calculations for tank views."""
    readings = sorted(
        [row for row in tank.get("fermentation_process", []) if row.get("observed_at")],
        key=lambda row: str(row.get("observed_at")),
    )
    babo_values = [float(row["babo"]) for row in readings if row.get("babo") is not None]
    babo_start = babo_values[0] if babo_values else None
    babo_latest = babo_values[-1] if babo_values else None
    progress = round(max(0.0, min(100.0, (babo_start - babo_latest) / babo_start * 100)), 1) if babo_start else None
    authoritative = [
        sample for sample in (tank.get("laboratory_evidence") or {}).get("samples", [])
        if sample.get("authoritative_for_tank")
    ]
    latest_results: dict[str, dict[str, Any]] = {}
    for sample in authoritative:
        for result in sample.get("results", []):
            code = re.sub(r"[^a-z0-9]+", "_", str(result.get("analyte_code") or result.get("analyte_name") or "").casefold()).strip("_")
            latest_results.setdefault(code, result)
    potential = latest_results.get("potential_alcohol") or latest_results.get("alcol_potenziale")
    yan = latest_results.get("yan") or latest_results.get("apa") or latest_results.get("azoto_prontamente_assimilabile_apa_yan")
    turbidity = latest_results.get("turbidity") or latest_results.get("ntu") or latest_results.get("torbidita") or latest_results.get("torbidita_ntu")
    return {
        "babo_start": babo_start,
        "babo_latest": babo_latest,
        "babo_progress_pct": progress,
        "potential_alcohol_pct": potential.get("numeric_value") if potential else None,
        "yan_mg_l": yan.get("numeric_value") if yan else None,
        "turbidity_ntu": turbidity.get("numeric_value") if turbidity else None,
        "source": "Dated manual readings and exact-lot laboratory results",
    }


def _cellar_container(container_id: str) -> dict[str, Any]:
    row = fetch_one(
        "SELECT c.*,COALESCE(cp.reading_mode,'manual') reading_mode,COALESCE(cp.sensor_status,'not_configured') sensor_status "
        "FROM cellar_containers c LEFT JOIN cellar_control_profiles cp ON cp.container_id=c.id AND cp.estate_id=c.estate_id "
        "WHERE c.id=%s AND c.estate_id=%s AND c.active=1",
        (container_id, estate_id()),
    )
    if not row:
        raise HTTPException(404, "Cellar tank not found")
    return row


def _ensure_current_manual_tanks(settings: Settings) -> None:
    raw = str(runtime_option("cellar_demo_tanks", settings.cellar_demo_tanks) or settings.cellar_demo_tanks)
    definitions = manual_tank_definitions(raw)
    with transaction() as (_, cursor):
        for index, parts in enumerate(definitions, start=1):
            name = parts[0] if parts and parts[0] else f"Tank {index}"
            try:
                capacity = max(1.0, float(parts[1]))
            except (IndexError, TypeError, ValueError):
                capacity = 750.0
            try:
                level = min(100.0, max(0.0, float(parts[4])))
            except (IndexError, TypeError, ValueError):
                level = 0.0
            stage = parts[3] if len(parts) > 3 and parts[3] else None
            contents = parts[2] if len(parts) > 2 and parts[2] else None
            def configured_number(position: int) -> float | None:
                try:
                    return float(parts[position]) if parts[position] else None
                except (IndexError, TypeError, ValueError):
                    return None
            temp = configured_number(5)
            density = configured_number(6)
            brix = configured_number(7)
            ph = configured_number(8)
            container_type = "barrel" if str(stage or "").casefold() == "aging" else "tank"
            cursor.execute("SELECT id FROM cellar_containers WHERE estate_id=%s AND (name=%s OR code=%s) LIMIT 1", (estate_id(), name, f"T-{index:02d}"))
            existing = cursor.fetchone()
            if existing:
                cursor.execute(
                    "INSERT IGNORE INTO cellar_control_profiles (id,estate_id,container_id,reading_mode,sensor_status,manual_contents,manual_volume_l,manual_stage,manual_temp_c,manual_density_sg,manual_brix,manual_ph,manual_reading_at,manual_updated_at,updated_by) "
                    "VALUES (%s,%s,%s,'manual','not_configured',%s,%s,%s,%s,%s,%s,%s,NOW(6),NOW(6),'startup-import')",
                    (new_id(), estate_id(), existing["id"], contents, round(capacity * level / 100, 3), stage, temp, density, brix, ph),
                )
                cursor.execute(
                    "UPDATE cellar_control_profiles SET manual_contents=COALESCE(manual_contents,%s),manual_volume_l=COALESCE(manual_volume_l,%s),manual_stage=COALESCE(manual_stage,%s),"
                    "manual_temp_c=COALESCE(manual_temp_c,%s),manual_density_sg=COALESCE(manual_density_sg,%s),manual_brix=COALESCE(manual_brix,%s),manual_ph=COALESCE(manual_ph,%s),"
                    "manual_reading_at=COALESCE(manual_reading_at,NOW(6)),manual_updated_at=COALESCE(manual_updated_at,NOW(6)) WHERE estate_id=%s AND container_id=%s",
                    (contents, round(capacity * level / 100, 3), stage, temp, density, brix, ph, estate_id(), existing["id"]),
                )
                continue
            container_id = new_id()
            cursor.execute(
                "INSERT INTO cellar_containers (id,estate_id,code,name,container_type,capacity_l,status,notes,active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1)",
                (container_id, estate_id(), f"T-{index:02d}", name, container_type, capacity, "in_use" if level else "empty", "Imported from the prior configured tank list"),
            )
            cursor.execute(
                "INSERT INTO cellar_control_profiles (id,estate_id,container_id,reading_mode,sensor_status,manual_contents,manual_volume_l,manual_stage,manual_temp_c,manual_density_sg,manual_brix,manual_ph,manual_reading_at,manual_updated_at,updated_by) VALUES (%s,%s,%s,'manual','not_configured',%s,%s,%s,%s,%s,%s,%s,NOW(6),NOW(6),'startup-import')",
                (new_id(), estate_id(), container_id, contents, round(capacity * level / 100, 3), stage, temp, density, brix, ph),
            )
            audit(cursor, "import", "cellar_container", container_id, {"source": "configured tank list", "reading_mode": "manual"}, "startup")

        cursor.execute(
            "SELECT id FROM cellar_containers WHERE estate_id=%s AND active=1",
            (estate_id(),),
        )
        for tank in cursor.fetchall():
            ensure_tank_label(cursor, tank["id"])


@router.post("/api/v1/agronomy/tanks", dependencies=[Depends(authorize_write)])
def create_manual_tank(request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    container_type = str(payload.get("container_type") or "tank").strip().casefold()
    if container_type not in {"tank", "fermenter", "aging", "barrel", "amphora", "demijohn", "bin", "press", "other"}:
        raise HTTPException(422, "Choose a supported container type")
    try:
        code = canonical_container_code(payload.get("code"), container_type)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    name = str(payload.get("name") or "").strip() or (f"Tank {int(code.split('-')[1])}" if re.fullmatch(r"T-\d{2,3}", code) else code)
    capacity = float(payload.get("capacity_l") or 0)
    if not 0 < capacity <= 1000000:
        raise HTTPException(422, "Enter a valid capacity in liters")
    actor = request.headers.get("X-Remote-User-Name") or "api"
    container_id = new_id()
    try:
        with transaction() as (_, cursor):
            cursor.execute(
                "INSERT INTO cellar_containers (id,estate_id,code,name,container_type,material,capacity_l,location,status,notes,active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'empty',%s,1)",
                (container_id, estate_id(), code, name, container_type, str(payload.get("material") or "").strip() or None, capacity, str(payload.get("location") or "").strip() or None, str(payload.get("notes") or "").strip() or None),
            )
            cursor.execute("INSERT INTO cellar_control_profiles (id,estate_id,container_id,reading_mode,sensor_status,updated_by) VALUES (%s,%s,%s,'manual','not_configured',%s)", (new_id(), estate_id(), container_id, actor))
            ensure_tank_label(cursor, container_id)
            audit(cursor, "create", "cellar_container", container_id, {"code": code, "name": name, "capacity_l": capacity, "reading_mode": "manual"}, actor)
    except IntegrityError as exc:
        raise HTTPException(409, "A tank with that code already exists") from exc
    return {"saved": True, "id": container_id, "reading_mode": "manual"}

@router.put("/api/v1/agronomy/tanks/{container_id}/legal-label", dependencies=[Depends(authorize_write)])
def update_tank_legal_label(container_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    require_discipline_approval(request, "enology")
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        result = save_legal_profile(container_id, payload, actor)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with transaction() as (_, cursor):
        audit(cursor, "update", "tank_legal_label", container_id, {"wine_lot_id": result["wine_lot_id"]}, actor)
    return result


@router.post("/api/v1/agronomy/label-kiosks", dependencies=[Depends(authorize_write)])
def add_tank_label_kiosk(request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        result = create_kiosk(payload)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with transaction() as (_, cursor):
        audit(cursor, "create", "cellar_label_kiosk", result["id"], {"name": payload.get("name"), "container_id": payload.get("container_id")}, actor)
    return result


@router.put("/api/v1/agronomy/label-kiosks/{kiosk_id}", dependencies=[Depends(authorize_write)])
def edit_tank_label_kiosk(kiosk_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        result = update_kiosk(kiosk_id, payload)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with transaction() as (_, cursor):
        audit(cursor, "update", "cellar_label_kiosk", kiosk_id, {"name": payload.get("name"), "container_id": payload.get("container_id")}, actor)
    return result


@router.get("/api/v1/agronomy/label-kiosks/{kiosk_id}/qr", dependencies=[Depends(authorize_write)])
def tank_label_kiosk_qr(kiosk_id: str) -> Response:
    kiosk = fetch_one(
        "SELECT public_token FROM cellar_label_kiosks WHERE id=%s AND estate_id=%s AND active=1",
        (kiosk_id, estate_id()),
    )
    if not kiosk:
        raise HTTPException(404, "Tablet not found")
    origin = cellar_label_origin(get_settings())
    return url_qr(f"{origin}/kiosk/{kiosk['public_token']}")


@router.delete("/api/v1/agronomy/label-kiosks/{kiosk_id}", dependencies=[Depends(authorize_write)])
def delete_tank_label_kiosk(kiosk_id: str, request: Request) -> dict[str, Any]:
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        result = retire_kiosk(kiosk_id)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    with transaction() as (_, cursor):
        audit(cursor, "retire", "cellar_label_kiosk", kiosk_id, {}, actor)
    return result


@router.post("/api/v1/agronomy/label-enrollments/{enrollment_id}/approve", dependencies=[Depends(authorize_write)])
def approve_tank_label_enrollment(enrollment_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        result = approve_device_enrollment(
            enrollment_id,
            payload,
            actor,
            get_settings().cellar_ipad_dashboard_url,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with transaction() as (_, cursor):
        audit(cursor, "approve", "cellar_label_enrollment", enrollment_id, {
            "device_role": result.get("device_role"),
            "kiosk_id": result.get("id"),
            "container_id": payload.get("container_id"),
        }, actor)
    return result


@router.delete("/api/v1/agronomy/label-enrollments/{enrollment_id}", dependencies=[Depends(authorize_write)])
def reject_tank_label_enrollment(enrollment_id: str, request: Request) -> dict[str, Any]:
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        result = reject_kiosk_enrollment(enrollment_id, actor)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    with transaction() as (_, cursor):
        audit(cursor, "reject", "cellar_label_enrollment", enrollment_id, {}, actor)
    return result


@router.post("/api/v1/agronomy/label-enrollments/{enrollment_id}/reprovision", dependencies=[Depends(authorize_write)])
def reprovision_tank_label_device(enrollment_id: str, request: Request) -> dict[str, Any]:
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        result = reprovision_device(enrollment_id, actor)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    with transaction() as (_, cursor):
        audit(cursor, "reprovision", "cellar_label_enrollment", enrollment_id, {
            "expires_in_seconds": result["expires_in_seconds"],
        }, actor)
    return result


@router.post("/api/v1/agronomy/tanks/{container_id}/lot-transfer", dependencies=[Depends(authorize_write)])
def save_harvest_lot_transfer(container_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    tank = _cellar_container(container_id)
    year = int(payload.get("year") or date.today().year)
    season = season_for_year(year)
    harvest_lot_id = str(payload.get("harvest_lot_id") or "").strip()
    wine_lot_id = str(payload.get("wine_lot_id") or "").strip()
    harvest_lot = fetch_one("SELECT * FROM harvest_lots WHERE id=%s AND estate_id=%s AND season_id=%s", (harvest_lot_id, estate_id(), season))
    wine_lot = fetch_one("SELECT * FROM wine_lots WHERE id=%s AND estate_id=%s AND season_id=%s", (wine_lot_id, estate_id(), season))
    if not harvest_lot or not wine_lot:
        raise HTTPException(422, "Choose a harvest lot and cellar lot from this vintage")
    parcel_rows = fetch_all(
        "SELECT p.id,p.municipality,p.cadastral_sheet,p.parcel_number FROM harvest_lot_parcels hp "
        "JOIN cadastral_parcels p ON p.id=hp.parcel_id AND p.estate_id=hp.estate_id "
        "WHERE hp.estate_id=%s AND hp.harvest_lot_id=%s ORDER BY p.municipality,p.cadastral_sheet,p.parcel_number",
        (estate_id(), harvest_lot_id),
    )

    def optional_number(key: str) -> float | None:
        raw = payload.get(key)
        if raw in (None, ""):
            return None
        value = float(raw)
        if value < 0:
            raise HTTPException(422, f"{key} cannot be negative")
        return value
    fruit_kg = optional_number("fruit_kg")
    must_l = optional_number("must_l")
    transferred_at = payload.get("transferred_at") or datetime.now(ZoneInfo("Europe/Rome")).replace(tzinfo=None)
    actor = request.headers.get("X-Remote-User-Name") or "api"
    trace_id = new_id()
    with transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO cellar_lot_trace_records (id,estate_id,season_id,harvest_lot_id,wine_lot_id,container_id,transferred_at,fruit_kg,must_l,notes,recorded_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (trace_id, estate_id(), season, harvest_lot_id, wine_lot_id, container_id, transferred_at, fruit_kg, must_l, str(payload.get("notes") or "").strip() or None, actor),
        )
        cursor.execute(
            "UPDATE wine_lots SET current_container_id=%s,harvest_lot_reference=%s,"
            "fruit_kg=CASE WHEN %s IS NULL THEN fruit_kg ELSE COALESCE(fruit_kg,0)+%s END,"
            "initial_l=CASE WHEN %s IS NULL THEN initial_l ELSE COALESCE(initial_l,0)+%s END,"
            "volume_l=CASE WHEN %s IS NULL THEN volume_l ELSE COALESCE(volume_l,0)+%s END "
            "WHERE id=%s AND estate_id=%s",
            (container_id, harvest_lot_id, fruit_kg, fruit_kg, must_l, must_l, must_l, must_l, wine_lot_id, estate_id()),
        )
        cursor.execute("UPDATE cellar_containers SET status='in_use' WHERE id=%s AND estate_id=%s", (container_id, estate_id()))
        audit(cursor, "transfer", "harvest_lot_to_tank", trace_id, {"harvest_lot_id": harvest_lot_id, "wine_lot_id": wine_lot_id, "container_id": container_id, "fruit_kg": fruit_kg, "must_l": must_l, "tank": tank.get("code"), "parcel_ids": [row["id"] for row in parcel_rows]}, actor)
    return {"saved": True, "id": trace_id, "legal_parcels_carried_to_tank": len(parcel_rows)}


@router.put("/api/v1/agronomy/tanks/{container_id}/mode", dependencies=[Depends(authorize_write)])
def set_agronomy_tank_mode(container_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    tank = _cellar_container(container_id)
    settings = get_settings()
    actor = request.headers.get("X-Remote-User-Name") or "api"
    try:
        return update_tank_details(tank, payload, actor, live_sensor_tank_keys(settings), plaato_tank_keys(settings))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except IntegrityError as error:
        raise HTTPException(409, "Another tank already uses that code") from error


@router.post("/api/v1/agronomy/tanks/{container_id}/reading", dependencies=[Depends(authorize_write)])
def save_manual_tank_reading(container_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    tank = _cellar_container(container_id)
    if tank.get("reading_mode") in {"sensor", "auto"}:
        raise HTTPException(409, "This tank is in automatic sensor mode. Switch it to manual mode before entering a manual reading")
    wine_lot_id = str(payload.get("wine_lot_id") or "").strip() or None
    lot = None
    if wine_lot_id:
        lot = fetch_one("SELECT w.* FROM wine_lots w JOIN seasons s ON s.id=w.season_id WHERE w.id=%s AND w.estate_id=%s AND s.vintage_year=%s", (wine_lot_id, estate_id(), int(payload.get("year") or date.today().year)))
        if not lot:
            raise HTTPException(422, "Choose a wine lot from this vintage")
    def number(key: str, minimum: float, maximum: float) -> float | None:
        raw = payload.get(key)
        if raw in (None, ""):
            return None
        value = float(raw)
        if not minimum <= value <= maximum:
            raise HTTPException(422, f"{key} must be between {minimum:g} and {maximum:g}")
        return value
    volume = number("volume_l", 0, max(float(tank.get("capacity_l") or 100000) * 1.05, 1))
    temp = number("temp_c", -20, 60)
    density = number("density_sg", 0.8, 1.5)
    brix = number("brix", -5, 50)
    babo = number("babo", -5, 40)
    ph = number("ph", 0, 14)
    stage = str(payload.get("stage") or (lot or {}).get("stage") or "").strip().casefold() or None
    stage = {"fermenting": "fermentation"}.get(stage, stage)
    if stage and stage not in CELLAR_STAGES:
        raise HTTPException(422, "Choose a supported cellar stage")
    contents = str(payload.get("contents") or (lot or {}).get("variety_summary") or "").strip() or None
    wine_color = str(payload.get("wine_color") or "").strip().casefold() or None
    if wine_color and wine_color not in WINE_COLORS:
        raise HTTPException(422, "Choose red, white or rosé")
    actor = request.headers.get("X-Remote-User-Name") or "api"
    observed = payload.get("observed_at") or datetime.now(ZoneInfo("Europe/Rome")).replace(tzinfo=None)
    next_check = str(payload.get("next_check_at") or "").strip() or None
    if next_check and len(next_check) == 10:
        next_check = f"{next_check} 09:00:00"
    reading_id = new_id()
    with transaction() as (_, cursor):
        if lot:
            lot_stage = stage if stage in WINE_LOT_STAGES else None
            cursor.execute(
                "SELECT id FROM cellar_lot_placements WHERE estate_id=%s AND wine_lot_id=%s AND container_id=%s AND released_at IS NULL ORDER BY placed_at DESC,id DESC LIMIT 1",
                (estate_id(), wine_lot_id, container_id),
            )
            placement = cursor.fetchone()
            if placement:
                cursor.execute(
                    "UPDATE cellar_lot_placements SET recorded_volume_l=COALESCE(%s,recorded_volume_l),volume_status=CASE WHEN %s IS NULL THEN volume_status ELSE 'measured' END WHERE id=%s",
                    (volume, volume, placement["id"]),
                )
                cursor.execute("UPDATE wine_lots SET stage=COALESCE(%s,stage) WHERE id=%s AND estate_id=%s", (lot_stage, wine_lot_id, estate_id()))
            else:
                cursor.execute("UPDATE wine_lots SET current_container_id=%s,volume_l=COALESCE(%s,volume_l),stage=COALESCE(%s,stage) WHERE id=%s AND estate_id=%s", (container_id, volume, lot_stage, wine_lot_id, estate_id()))
            cursor.execute("UPDATE cellar_containers SET status='in_use' WHERE id=%s AND estate_id=%s", (container_id, estate_id()))
        cursor.execute(
            "INSERT INTO cellar_control_profiles (id,estate_id,container_id,reading_mode,sensor_status,manual_contents,wine_color,manual_volume_l,manual_stage,manual_temp_c,manual_density_sg,manual_brix,manual_babo,manual_ph,manual_reading_at,manual_updated_at,updated_by) "
            "VALUES (%s,%s,%s,'manual',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(6),%s) ON DUPLICATE KEY UPDATE manual_contents=COALESCE(VALUES(manual_contents),manual_contents),wine_color=COALESCE(VALUES(wine_color),wine_color),manual_volume_l=COALESCE(VALUES(manual_volume_l),manual_volume_l),manual_stage=COALESCE(VALUES(manual_stage),manual_stage),manual_temp_c=COALESCE(VALUES(manual_temp_c),manual_temp_c),manual_density_sg=COALESCE(VALUES(manual_density_sg),manual_density_sg),manual_brix=COALESCE(VALUES(manual_brix),manual_brix),manual_babo=COALESCE(VALUES(manual_babo),manual_babo),manual_ph=COALESCE(VALUES(manual_ph),manual_ph),manual_reading_at=VALUES(manual_reading_at),manual_updated_at=VALUES(manual_updated_at),updated_by=VALUES(updated_by)",
            (new_id(), estate_id(), container_id, tank.get("sensor_status") or "not_configured", contents, wine_color, volume, stage, temp, density, brix, babo, ph, observed, actor),
        )
        cursor.execute(
            "INSERT INTO fermentation_observations (id,estate_id,wine_lot_id,observed_at,vessel_name,stage,temp_c,density_sg,brix,babo,ph,sensory_observation,owner_text,next_check_at,status) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'manual')",
            (reading_id, estate_id(), wine_lot_id, observed, tank.get("name") or tank.get("code"), stage, temp, density, brix, babo, ph, str(payload.get("notes") or "").strip() or None, actor, next_check),
        )
        audit(cursor, "manual_reading", "cellar_container", container_id, {"reading_id": reading_id, "wine_lot_id": wine_lot_id, "volume_l": volume, "stage": stage, "wine_color": wine_color, "temp_c": temp, "babo": babo}, actor)
    return {"saved": True, "id": reading_id, "container_id": container_id, "reading_mode": "manual"}


@router.post("/api/v1/agronomy/tank-profiles/{profile_id}/reading", dependencies=[Depends(authorize_write)])
def save_remote_manual_tank_reading(profile_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    """Append a revision-protected manual reading received by the outbound ERP worker."""
    allowed = {"babo", "temp_c", "observed_at", "notes"}
    unknown = set(payload) - allowed
    if unknown:
        raise HTTPException(422, "Unsupported remote tank reading fields: " + ", ".join(sorted(unknown)))

    def optional_number(key: str, minimum: float, maximum: float) -> float | None:
        raw = payload.get(key)
        if raw in (None, ""):
            return None
        try:
            value = float(raw)
        except (TypeError, ValueError) as error:
            raise HTTPException(422, f"{key} must be numeric") from error
        if not minimum <= value <= maximum:
            raise HTTPException(422, f"{key} must be between {minimum:g} and {maximum:g}")
        return value

    babo = optional_number("babo", -5, 40)
    temp = optional_number("temp_c", -20, 60)
    if babo is None and temp is None:
        raise HTTPException(422, "Enter Babo, temperature, or both")
    observed = _remote_reading_time(payload.get("observed_at"))
    notes = str(payload.get("notes") or "").strip() or None
    if notes and len(notes) > 2000:
        raise HTTPException(422, "Reading notes are too long")
    command_id, expected, actor = _remote_reading_headers(request, profile_id)
    reading_id = new_id()

    with transaction() as (_, cursor):
        prior = _prior_remote_reading(cursor, command_id)
        if prior is not None:
            return prior
        locked = locked_reporting_record(cursor, "cellar_control_profiles", profile_id, estate_id())
        if not locked:
            raise HTTPException(404, "Manual tank profile not found")
        profile, actual = locked
        prior = _prior_remote_reading(cursor, command_id, current_read=True)
        if prior is not None:
            return prior
        if expected != actual:
            raise HTTPException(409, {"reason": "revision_conflict", "expected_revision": expected, "actual_revision": actual})
        if profile.get("reading_mode") != "manual":
            raise HTTPException(409, "This tank is not in manual reading mode")

        container_id = str(profile.get("container_id") or "")
        cursor.execute(
            "SELECT id,code,name FROM cellar_containers WHERE id=%s AND estate_id=%s AND active=1 FOR UPDATE",
            (container_id, estate_id()),
        )
        tank = cursor.fetchone()
        if not tank:
            raise HTTPException(404, "Cellar tank not found")
        cursor.execute(
            "SELECT w.id,w.stage,w.started_at,w.updated_at,"
            "(SELECT tr.transferred_at FROM cellar_lot_trace_records tr "
            "WHERE tr.estate_id=w.estate_id AND tr.wine_lot_id=w.id AND tr.container_id=%s "
            "AND NOT EXISTS (SELECT 1 FROM cellar_lot_trace_records moved "
            "WHERE moved.estate_id=tr.estate_id AND moved.wine_lot_id=tr.wine_lot_id "
            "AND moved.container_id<>tr.container_id "
            "AND (moved.transferred_at>tr.transferred_at OR "
            "(moved.transferred_at=tr.transferred_at AND moved.id>tr.id))) "
            "ORDER BY tr.transferred_at,tr.id LIMIT 1) current_container_started_at "
            "FROM wine_lots w WHERE w.estate_id=%s AND w.current_container_id=%s "
            "AND COALESCE(w.volume_l,w.initial_l,0)>0 "
            "AND COALESCE(w.stage,'') NOT IN ('bottled','closed') "
            "ORDER BY started_at DESC,id DESC LIMIT 1 FOR UPDATE",
            (container_id, estate_id(), container_id),
        )
        current_lot = cursor.fetchone() or {}
        current_profile_time = _stored_cellar_time(profile.get("manual_reading_at"))
        backdated = bool(current_profile_time and observed <= current_profile_time)
        current_started = _stored_cellar_time(
            current_lot.get("current_container_started_at") or current_lot.get("updated_at")
        )
        lot = current_lot
        lot_resolution = "current_assignment"
        if backdated or not current_started or observed < current_started:
            cursor.execute(
                "SELECT w.id,w.stage,w.started_at,w.current_container_id,tr.transferred_at,"
                "(SELECT later.transferred_at FROM cellar_lot_trace_records later "
                "WHERE later.estate_id=tr.estate_id AND later.wine_lot_id=tr.wine_lot_id "
                "AND later.container_id<>tr.container_id "
                "AND (later.transferred_at>tr.transferred_at OR "
                "(later.transferred_at=tr.transferred_at AND later.id>tr.id)) "
                "ORDER BY later.transferred_at,later.id LIMIT 1) next_transfer_at "
                "FROM cellar_lot_trace_records tr "
                "JOIN wine_lots w ON w.id=tr.wine_lot_id AND w.estate_id=tr.estate_id "
                "WHERE tr.estate_id=%s AND tr.container_id=%s AND tr.transferred_at<=%s "
                "ORDER BY tr.transferred_at DESC,tr.id DESC LIMIT 1 FOR UPDATE",
                (estate_id(), container_id, observed),
            )
            traced_lot = cursor.fetchone()
            traced_end = _stored_cellar_time((traced_lot or {}).get("next_transfer_at"))
            traced_open = bool(
                traced_lot and not traced_end and traced_lot.get("current_container_id") == container_id
            )
            if traced_lot and (traced_open or (traced_end and observed < traced_end)):
                lot, lot_resolution = traced_lot, "dated_trace"
            elif current_started and current_started <= observed:
                lot, lot_resolution = current_lot, "dated_current_lot"
            else:
                lot, lot_resolution = {}, "unresolved_historical"
        belongs_to_current_assignment = bool(
            (not current_lot.get("id") and not backdated)
            or (
                current_lot.get("id") and lot.get("id") == current_lot.get("id")
                and current_started and current_started <= observed
            )
        )
        current_profile_updated = bool(belongs_to_current_assignment and cursor.execute(
            "UPDATE cellar_control_profiles SET manual_temp_c=%s,manual_babo=%s,manual_reading_at=%s,"
            "manual_updated_at=NOW(6),updated_by=%s WHERE id=%s AND estate_id=%s "
            "AND (manual_reading_at IS NULL OR manual_reading_at<%s)",
            (temp, babo, observed, actor, profile_id, estate_id(), observed),
        ))
        cursor.execute(
            "INSERT INTO fermentation_observations "
            "(id,estate_id,wine_lot_id,source_observation_id,observed_at,vessel_name,stage,temp_c,babo,sensory_observation,owner_text,status) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'manual')",
            (reading_id, estate_id(), lot.get("id"), command_id, observed,
             tank.get("name") or tank.get("code"), lot.get("stage"), temp, babo, notes, actor),
        )
        audit(cursor, "manual_reading", "cellar_container", container_id, {
            "reading_id": reading_id, "source_observation_id": command_id,
            "profile_id": profile_id, "wine_lot_id": lot.get("id"),
            "observed_at": observed.isoformat(), "temp_c": temp, "babo": babo,
            "current_profile_updated": current_profile_updated, "wine_lot_resolution": lot_resolution,
        }, actor)
        result = {
            "saved": True, "id": reading_id, "container_id": container_id,
            "profile_id": profile_id, "reading_mode": "manual",
            "observed_at": observed.isoformat(), "current_profile_updated": current_profile_updated,
        }
        audit(cursor, "remote_command_applied", "remote_command", command_id,
              {"record_id": profile_id, "result": result}, "remote-erp")
    return result


@router.post("/api/v1/agronomy/tanks/{container_id}/empty", dependencies=[Depends(authorize_write)])
def mark_tank_empty(container_id: str, request: Request) -> dict[str, Any]:
    """Clear current display state without deleting the vessel or its history."""
    tank = _cellar_container(container_id)
    assigned = fetch_one(
        "SELECT id,code,name,COALESCE(volume_l,initial_l,0) volume_l FROM wine_lots "
        "WHERE estate_id=%s AND current_container_id=%s AND COALESCE(volume_l,initial_l,0)>0 "
        "ORDER BY started_at DESC,id DESC LIMIT 1",
        (estate_id(), container_id),
    )
    if assigned:
        label = assigned.get("code") or assigned.get("name") or assigned.get("id")
        raise HTTPException(409, f"Tank still contains linked wine lot {label}; transfer or close that lot first")
    actor = request.headers.get("X-Remote-User-Name") or "api"
    with transaction() as (_, cursor):
        cursor.execute(
            "UPDATE cellar_containers SET status='empty' WHERE id=%s AND estate_id=%s",
            (container_id, estate_id()),
        )
        cursor.execute(
            "UPDATE cellar_control_profiles SET manual_contents=NULL,wine_color=NULL,manual_volume_l=0,"
            "manual_stage='empty',manual_temp_c=NULL,manual_density_sg=NULL,manual_brix=NULL,manual_ph=NULL,"
            "manual_reading_at=NULL,manual_updated_at=NOW(6),updated_by=%s WHERE container_id=%s AND estate_id=%s",
            (actor, container_id, estate_id()),
        )
        audit(cursor, "mark_empty", "cellar_container", container_id, {
            "code": tank.get("code"),
            "preserved_history": True,
            "reading_mode": tank.get("reading_mode") or "manual",
        }, actor)
    return {
        "saved": True,
        "container_id": container_id,
        "status": "empty",
        "volume_l": 0,
        "history_preserved": True,
    }


@router.delete("/api/v1/agronomy/tanks/{container_id}", dependencies=[Depends(authorize_write)])
def delete_manual_tank(container_id: str, request: Request) -> dict[str, Any]:
    tank = _cellar_container(container_id)
    if tank.get("reading_mode") != "manual":
        raise HTTPException(409, "Switch this tank to manual mode before removing it")
    assigned = fetch_one(
        "SELECT id,code,name FROM wine_lots WHERE estate_id=%s AND current_container_id=%s LIMIT 1",
        (estate_id(), container_id),
    )
    if assigned:
        raise HTTPException(409, f"Move wine lot {assigned.get('code') or assigned.get('name')} out of this tank before removing it")
    actor = request.headers.get("X-Remote-User-Name") or "api"
    with transaction() as (_, cursor):
        cursor.execute("UPDATE cellar_containers SET active=0,status='retired' WHERE id=%s AND estate_id=%s", (container_id, estate_id()))
        cursor.execute("UPDATE cellar_tank_labels SET active=0,retired_at=NOW(6) WHERE container_id=%s AND estate_id=%s", (container_id, estate_id()))
        audit(cursor, "retire", "cellar_container", container_id, {"code": tank.get("code"), "reading_mode": "manual"}, actor)
    return {"saved": True, "container_id": container_id, "active": False, "status": "retired"}


@router.post("/api/v1/agronomy/tanks/{container_id}/maintenance", dependencies=[Depends(authorize_write)])
def save_tank_maintenance(container_id: str, request: Request, payload: dict[str, Any]) -> dict[str, Any]:
    tank = _cellar_container(container_id)
    status = str(payload.get("status") or "completed").casefold()
    if status not in {"planned", "in_progress", "completed"}:
        raise HTTPException(422, "Choose planned, in progress or completed")
    maintenance_type = str(payload.get("maintenance_type") or "").strip()
    if not maintenance_type:
        raise HTTPException(422, "Enter the maintenance type")
    actor = request.headers.get("X-Remote-User-Name") or "api"
    record_id = new_id()
    occurred = payload.get("maintenance_at") or datetime.now(ZoneInfo("Europe/Rome")).replace(tzinfo=None)
    with transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO cellar_maintenance_records (id,estate_id,container_id,maintenance_at,maintenance_type,status,performed_by,next_due_at,notes) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (record_id, estate_id(), container_id, occurred, maintenance_type, status, actor, payload.get("next_due_at") or None, str(payload.get("notes") or "").strip() or None),
        )
        sensor_status = "maintenance" if status == "in_progress" else tank.get("sensor_status")
        cursor.execute(
            "INSERT INTO cellar_control_profiles (id,estate_id,container_id,reading_mode,sensor_status,last_maintenance_at,next_maintenance_at,maintenance_notes,updated_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE sensor_status=VALUES(sensor_status),last_maintenance_at=VALUES(last_maintenance_at),next_maintenance_at=VALUES(next_maintenance_at),maintenance_notes=VALUES(maintenance_notes),updated_by=VALUES(updated_by)",
            (new_id(), estate_id(), container_id, tank.get("reading_mode") or "manual", sensor_status, occurred, payload.get("next_due_at") or None, str(payload.get("notes") or "").strip() or None, actor),
        )
        if status == "in_progress":
            cursor.execute("UPDATE cellar_containers SET status='maintenance' WHERE id=%s AND estate_id=%s", (container_id, estate_id()))
        audit(cursor, "maintenance", "cellar_container", container_id, {"record_id": record_id, "type": maintenance_type, "status": status}, actor)
    return {"saved": True, "id": record_id}
