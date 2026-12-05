"""Administrator-only estate security and vehicle movement intelligence."""

from __future__ import annotations

import asyncio
import base64
import concurrent.futures
import hashlib
import io
import json
import logging
import re
import threading
import time as time_module
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from PIL import Image, ImageChops, ImageOps, ImageStat

from ..access import authorize_admin, people_profiles, request_username
from ..config import get_settings
from ..db import fetch_all, fetch_one, transaction
from ..ha_auth import home_assistant_token
from ..service import audit, estate_id
from .camera_naming import canonical_camera_name
from .worker_evidence_archive import archive_camera_frame, extend_evidence_review, purge_expired_evidence, read_camera_evidence
from .worker_vehicle_presence import _camera_zone, _tracked_profiles


ROME = ZoneInfo("Europe/Rome")
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/admin/security", tags=["estate security"])
PARKING_REFERENCE_MAX_AGE = timedelta(days=14)
GATE_ROLES = {"entry_exit", "doorbell"}
GATE_VISIT_REVIEW = "identity_source:confirmed_gate_visit"
SOURCE_ROLES = GATE_ROLES | {"parking", "perimeter", "supporting"}
DIRECTION_RULES = {"none", "front_right_entry", "front_left_entry", "toward_entry", "away_entry"}
MOVEMENTS = {"entry", "exit", "parked", "passing", "unknown"}
SUBJECT_CATEGORIES = {"staff", "contractor", "visitor", "delivery", "service", "unknown", "other"}
_frame_lock = threading.Lock()
_frames_in_flight: set[tuple[str, str]] = set()


def security_camera_sources(*, enabled_only: bool = False) -> list[dict[str, Any]]:
    where = " AND enabled=1" if enabled_only else ""
    return fetch_all(
        "SELECT id,camera_entity_id,display_name,source_role,direction_rule,enabled,always_analyze,sort_order "
        f"FROM estate_security_cameras WHERE estate_id=%s{where} ORDER BY sort_order,display_name",
        (estate_id(),),
    )


def configured_security_camera_ids(sources: list[dict[str, Any]] | None = None) -> set[str]:
    if sources is None:
        sources = security_camera_sources(enabled_only=True)
    return {str(row["camera_entity_id"]) for row in sources}


def _camera_catalog() -> list[dict[str, Any]]:
    try:
        from ..intelligence import home_assistant_manager_camera_catalog
        return home_assistant_manager_camera_catalog()
    except Exception:
        return []


def _camera_configuration_audit(sources: list[dict[str, Any]], catalog: list[dict[str, Any]]) -> dict[str, Any]:
    """Reconcile the saved vehicle pipeline with the current HA camera inventory."""
    by_entity = {str(row.get("entity_id") or ""): row for row in catalog}
    enabled = [row for row in sources if row.get("enabled")]
    missing = [row for row in enabled if str(row.get("camera_entity_id") or "") not in by_entity]
    unavailable = [
        row for row in enabled
        if str(row.get("camera_entity_id") or "") in by_entity
        and not bool(by_entity[str(row.get("camera_entity_id") or "")].get("available"))
    ]
    name_drift = []
    for source in sources:
        entity_id = str(source.get("camera_entity_id") or "")
        current = by_entity.get(entity_id)
        if current and str(source.get("display_name") or "").strip() != str(current.get("name") or "").strip():
            name_drift.append({"entity_id": entity_id, "saved_name": source.get("display_name"), "current_name": current.get("name")})
    configured_ids = {str(row.get("camera_entity_id") or "") for row in sources}
    available_unconfigured = sum(bool(row.get("available")) and str(row.get("entity_id") or "") not in configured_ids for row in catalog)
    return {
        "status": "attention" if missing or unavailable or name_drift else "healthy",
        "enabled": len(enabled), "missing": missing, "unavailable": unavailable,
        "name_drift": name_drift, "available_unconfigured": available_unconfigured,
    }


def _stored_event_source(event: dict[str, Any], sources: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Match retained HomeBase evidence to one configured security camera."""
    from ..intelligence import _eufy_event_name

    event_name = _eufy_event_name(event.get("device_name"))
    if not event_name:
        return None
    matches: list[tuple[int, dict[str, Any]]] = []
    for source in sources:
        names = {
            _eufy_event_name(source.get("display_name")),
            _eufy_event_name(source.get("camera_entity_id")),
            _eufy_event_name(canonical_camera_name(str(source.get("camera_entity_id") or ""))),
        } - {""}
        score = max(
            (3 if event_name == name else 2 if event_name in name or name in event_name else 0 for name in names),
            default=0,
        )
        if score:
            matches.append((score, source))
    matches.sort(key=lambda item: item[0], reverse=True)
    if not matches or (len(matches) > 1 and matches[0][0] == matches[1][0]):
        return None
    return matches[0][1]


def _eufy_reported_labels(event: dict[str, Any]) -> list[str]:
    ai = event.get("ai") if isinstance(event.get("ai"), dict) else {}
    labels = ai.get("recognized_people") or event.get("recognized_people")
    return sorted({label.strip()[:128] for label in (labels[:32] if isinstance(labels, list) else [])
                   if isinstance(label, str) and label.strip()
                   and not re.fullmatch(r"stranger\d+|unknown|unrecognized", label.strip(), re.I)})


def _eufy_person_records(
    sources: list[dict[str, Any]], events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Normalize person-classified recordings using one exact camera mapping."""
    from ..intelligence import _eufy_event_name

    sources_by_entity = {str(item.get("camera_entity_id") or ""): dict(item) for item in sources}
    catalog = None
    now = datetime.now(timezone.utc)
    records: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events[:200]:
        if event.get("source") not in {"homebase_pro_aic", "homebase_local", "account_index", "hybrid"}:
            continue
        event_id = str(event.get("event_id") or "").strip()
        ai = event.get("ai") if isinstance(event.get("ai"), dict) else {}
        named = _eufy_reported_labels(event)
        categories = [value for values in (ai.get("categories"), event.get("ai_categories"))
                      if isinstance(values, list) for value in values]
        if not event_id or not (named or ai.get("person_from_record") is True
                                or {"person", "face"} & {str(value).casefold().strip() for value in categories}):
            continue
        try:
            observed = datetime.fromisoformat(str(event.get("start") or "").replace("Z", "+00:00"))
            if observed.tzinfo is None or not now - timedelta(days=7) <= observed <= now:
                continue
        except ValueError:
            continue
        if catalog is None:
            catalog = {entity: set() for entity in sources_by_entity if entity.startswith("camera.")}
            for row in _camera_catalog():
                entity = str(row.get("entity_id") or "")
                if entity.startswith("camera."):
                    catalog.setdefault(entity, set()).add(row.get("name"))
        device = _eufy_event_name(event.get("device_name"))
        matches = [
            entity for entity, names in catalog.items() if device and device in {
                _eufy_event_name(value) for value in (
                    *names, entity, canonical_camera_name(entity), sources_by_entity.get(entity, {}).get("display_name"),
                )
            }
        ]
        if len(matches) != 1:
            continue
        camera = matches[0]
        key = (camera, event_id)
        record = records.get(key)
        if record is None:
            name = canonical_camera_name(camera, str(event.get("device_name") or ""))
            record = {
                "camera_entity_id": camera, "camera_name": name, "observation_zone": _camera_zone(camera, name),
                "detected_at": observed.isoformat(), "eufy_event_id": event_id, "labels": {}, "source": event["source"],
            }
            records[key] = record
        links = event.get("ha_persons") if isinstance(event.get("ha_persons"), list) else []
        for label in named:
            matches = {str(item["entity_id"]) for item in links if isinstance(item, dict)
                       and str(item.get("name") or "").strip().casefold() == label.casefold()
                       and re.fullmatch(r"person\.[a-z0-9_]+", str(item.get("entity_id") or ""))}
            record["labels"].setdefault(label, set()).update(matches)
    return list(records.values())


def _import_eufy_named_sightings(
    sources: list[dict[str, Any]], *, events: list[dict[str, Any]] | None = None,
    records: list[dict[str, Any]] | None = None,
) -> int:
    """Import event-linked Eufy names independently of media."""
    from ..intelligence import _eufy_evidence_events
    from .worker_vehicle_presence import _record_eufy_people

    if records is None:
        records = _eufy_person_records(sources, events if events is not None else _eufy_evidence_events())
    triggers = [
        {"camera_entity_id": record["camera_entity_id"], "camera_name": record["camera_name"],
         "detected_at": record["detected_at"], "eufy_event_id": record["eufy_event_id"], "person_name": label,
         "ha_person_entity": next(iter(linked)) if len(linked) == 1 else None,
         "event_types": ["recognized person", "identity_source:eufy_roster"]}
        for record in records for label, linked in record["labels"].items() if len(linked) <= 1
    ]
    if not triggers:
        return 0
    profiles = [{**profile, "person_entity": entity} for entity, profile in people_profiles().items()
                if isinstance(profile, dict) and str(entity).startswith("person.")]
    return _record_eufy_people(triggers[:200], profiles)


def _save_eufy_person_recordings(records: list[dict[str, Any]]) -> int:
    """Persist completed provider events, including those seen between live polls."""
    if not records:
        return 0
    inserted = 0
    with transaction() as (_, cursor):
        for record in records:
            camera = record["camera_entity_id"]
            observed = datetime.fromisoformat(record["detected_at"]).astimezone(timezone.utc).replace(tzinfo=None)
            key = hashlib.sha256(f"{camera}|{record['eufy_event_id']}".encode()).hexdigest()
            cursor.execute(
                "INSERT IGNORE INTO camera_security_events "
                "(id,estate_id,source_key,camera_entity_id,camera_name,area,event_type,severity,"
                "detected_at,last_seen_at,ended_at,metadata) VALUES (%s,%s,%s,%s,%s,%s,'person','info',%s,%s,%s,%s)",
                (
                    str(uuid4()), estate_id(), "eufy-recording:" + key, camera, record["camera_name"],
                    record["observation_zone"], observed, observed, observed,
                    json.dumps({"source": "eufy_recording", "provider": record["source"]}),
                ),
            )
            inserted += int(cursor.rowcount or 0)
    return inserted


def _unseen_stored_security_frames(
    token: str, sources: list[dict[str, Any]], *, limit: int = 4, diagnostics: dict[str, Any] | None = None,
    events: list[dict[str, Any]] | None = None, max_age: timedelta = timedelta(days=2),
    request_timeout: int = 45, candidate_limit: int = 12,
    handled_recordings: set[str] | None = None,
) -> list[tuple[dict[str, Any], bytes, str, dict[str, Any]]]:
    """Load recent saved Eufy frames that the periodic sensor poll could miss."""
    from ..intelligence import _eufy_evidence_events

    try:
        if events is None:
            events = _eufy_evidence_events(diagnostics=diagnostics)
    except Exception as error:
        if diagnostics is not None:
            diagnostics["index_error"] = type(error).__name__
        return []
    if diagnostics is not None:
        diagnostics["indexed"] = len(events)
    now = datetime.now(timezone.utc)
    candidates: list[tuple[datetime, dict[str, Any], dict[str, Any]]] = []
    gate_events = []
    for event in events:
        recording_id = str(event.get("event_id") or "")
        if handled_recordings is not None and recording_id and recording_id in handled_recordings:
            continue
        source = _stored_event_source(event, sources)
        media_path = str(event.get("recognition_image_url") or "")
        if not source:
            continue
        try:
            observed_at = datetime.fromisoformat(str(event.get("start") or "").replace("Z", "+00:00"))
            if observed_at.tzinfo is None:
                observed_at = observed_at.replace(tzinfo=timezone.utc)
            observed_at = observed_at.astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        if observed_at < now - max_age or observed_at > now + timedelta(minutes=5):
            continue
        if source["source_role"] in GATE_ROLES and observed_at.astimezone(ROME).date() == now.astimezone(ROME).date():
            gate_events.append({
                "camera": source["camera_entity_id"], "at": observed_at.isoformat(),
                "recognition_frame_available": bool(media_path),
            })
        if media_path.startswith("/api/baiamonte_eufy/evidence/"):
            candidates.append((observed_at, source, event))

    if diagnostics is not None:
        diagnostics["gate_events_today"] = gate_events[:24]
        diagnostics["eligible_gate_frames"] = sum(source["source_role"] in GATE_ROLES for _, source, _ in candidates)
    frames: list[tuple[dict[str, Any], bytes, str, dict[str, Any]]] = []
    ordered = sorted(candidates, key=lambda item: (item[1]["source_role"] in GATE_ROLES, item[0]), reverse=True)
    for observed_at, source, event in ordered[:candidate_limit]:
        image = b""
        failure = None
        for path in (event.get("recognition_image_url"), event.get("thumbnail_url")):
            if not isinstance(path, str) or not path.startswith("/api/baiamonte_eufy/evidence/"):
                continue
            request = urllib.request.Request(
                "http://supervisor/core" + path,
                headers={"Authorization": f"Bearer {token}", "Accept": "image/jpeg,image/png,image/webp"},
            )
            try:
                with urllib.request.urlopen(request, timeout=request_timeout) as response:
                    image = response.read(12 * 1024 * 1024)
                    content_type = str(response.headers.get_content_type() or "image/jpeg")
                if image and content_type.startswith("image/"):
                    break
                failure = "invalid_image"
            except urllib.error.HTTPError as error:
                failure = f"http_{error.code}"
                if error.code in {401, 403}:
                    break
            except (OSError, ValueError) as error:
                failure = type(error).__name__
        else:
            image = b""
        if failure and diagnostics is not None:
            counts = diagnostics.setdefault("frame_fetch_errors", {})
            counts[failure] = counts.get(failure, 0) + 1
        if failure in {"http_401", "http_403"} or not image:
            continue
        digest = hashlib.sha256(image).hexdigest()
        if fetch_one(
            "SELECT id FROM estate_vehicle_frame_checks WHERE estate_id=%s AND camera_entity_id=%s AND frame_sha256=%s LIMIT 1",
            (estate_id(), str(source["camera_entity_id"]), digest),
        ):
            if handled_recordings is not None and event.get("event_id"):
                handled_recordings.add(str(event["event_id"]))
            continue
        ai = event.get("ai") if isinstance(event.get("ai"), dict) else {}
        categories = list(dict.fromkeys([
            *(event.get("ai_categories") or []), *(ai.get("categories") or []),
        ]))[:16]
        trigger = {
            "camera_entity_id": source["camera_entity_id"],
            "camera_name": source.get("display_name"),
            "detected_at": observed_at.isoformat(),
            "event_types": [
                *(f"homebase_ai:{value}" for value in categories if value),
                "image_source:homebase_stored_recording",
                "timestamp_source:homebase_recording",
            ],
            "homebase_ai_categories": categories,
            "recognition_image_source": "homebase_stored_recording",
            "recording_id": str(event.get("event_id") or ""),
        }
        frames.append((source, image, content_type, trigger))
        if len(frames) >= max(1, min(int(limit), 8)):
            break
    return frames


def _fresh_security_camera_image(token: str, camera_entity_id: str) -> tuple[bytes, str]:
    """Request one bounded Eufy still before reading the HA camera proxy."""
    from ..intelligence import _ha_post, _home_assistant_image

    try:
        _ha_post("/services/eufy_security/capture_snapshot", {"entity_id": camera_entity_id})
        time_module.sleep(3.0)
    except Exception:
        # Wired or non-Eufy cameras do not expose this service; their normal
        # Home Assistant camera proxy remains the correct bounded fallback.
        pass
    return _home_assistant_image(token, camera_entity_id, image_entity=False)


def _staff_candidates() -> list[dict[str, Any]]:
    saved = people_profiles()
    candidates = []
    for profile in _tracked_profiles():
        person_entity = str(profile.get("person_entity") or "")
        vehicles = []
        for vehicle in profile.get("vehicles") or []:
            if not isinstance(vehicle, dict):
                continue
            vehicles.append({
                key: str(vehicle.get(key) or "").strip()[:120]
                for key in ("make", "model", "type", "color", "plate", "notes")
            })
        candidates.append({
            "person_entity": person_entity,
            "name": str((saved.get(person_entity) or {}).get("name") or profile.get("name") or person_entity.removeprefix("person.").replace("_", " ").title())[:180],
            "vehicles": vehicles,
        })
    return candidates


def _known_vehicle_candidates(*, include_recent_inactive: bool = False) -> list[dict[str, Any]]:
    active_clause = "" if include_recent_inactive else " AND active=1"
    history_clause = " AND (active=1 OR last_seen_at >= DATE_SUB(UTC_TIMESTAMP(), INTERVAL 90 DAY))" if include_recent_inactive else ""
    rows = fetch_all(
        "SELECT id,display_name,vehicle_type,vehicle_make,vehicle_model,vehicle_color,license_plate,plate_country,"
        "person_entity,person_name,subject_category,flagged,flag_reason,confirmed_observations,last_seen_at,active,notes "
        f"FROM estate_known_vehicles WHERE estate_id=%s{active_clause}{history_clause} "
        "ORDER BY active DESC,last_seen_at DESC,display_name LIMIT 250",
        (estate_id(),),
    )
    for row in rows:
        for key in ("first_seen_at", "last_seen_at"):
            value = row.get(key)
            if isinstance(value, datetime):
                row[key] = value.replace(tzinfo=timezone.utc).astimezone(ROME)
    return rows


def _percent(value: Any) -> float:
    try:
        number = float(value or 0)
        return round(max(0.0, min(100.0, number * 100 if number <= 1 else number)), 2)
    except (TypeError, ValueError):
        return 0.0


def _review_status_for_finding(
    known_vehicle: dict[str, Any] | None, movement: str, confidence_pct: float,
) -> str:
    """Auto-clear only routine, high-confidence matches to an approved vehicle."""
    if (
        known_vehicle
        and not bool(known_vehicle.get("flagged"))
        and movement != "unknown"
        and confidence_pct >= 90
    ):
        return "confirmed"
    return "unreviewed"


def _plate(value: Any) -> str | None:
    cleaned = re.sub(r"[^A-Z0-9 -]+", "", str(value or "").upper()).strip()
    return cleaned[:40] or None


def _plate_pattern(value: Any) -> str | None:
    pattern = re.sub(r"[^A-Z0-9?]+", "", str(value or "").upper())
    if not 4 <= len(pattern) <= 10 or sum(char != "?" for char in pattern) < 3:
        return None
    return pattern


def _merge_plate_patterns(values: list[Any]) -> str | None:
    combined = _combine_plate_patterns(values)
    return combined if combined and "?" not in combined else None


def _combine_plate_patterns(values: list[Any]) -> str | None:
    """Combine compatible views while preserving unresolved positions as question marks."""
    patterns = [pattern for value in values if (pattern := _plate_pattern(value))]
    if len(patterns) < 2:
        return None
    lengths: dict[int, list[str]] = {}
    for pattern in patterns:
        lengths.setdefault(len(pattern), []).append(pattern)
    compatible = max(lengths.values(), key=len)
    if len(compatible) < 2:
        return None
    overlap = max(
        sum(left == right and left != "?" for left, right in zip(first, second))
        for index, first in enumerate(compatible)
        for second in compatible[index + 1:]
    )
    if overlap < 2:
        return None
    resolved = []
    for index in range(len(compatible[0])):
        observed = {pattern[index] for pattern in compatible if pattern[index] != "?"}
        resolved.append(observed.pop() if len(observed) == 1 else "?")
    return _plate_pattern("".join(resolved))


def _review_plate_key(plate: Any) -> str:
    return re.sub(r"[^A-Z0-9]+", "", str(plate or "").upper())


def _known_vehicle_identity_basis(
    plate: str | None,
    person_entity: str | None,
    vehicle_color: Any,
    vehicle_make: Any,
    vehicle_model: Any,
    vehicle_type: Any,
) -> str | None:
    """Return a stable identity only when the evidence distinguishes a vehicle."""
    if plate:
        return f"plate:{_review_plate_key(plate)}"
    appearance = [
        str(value or "").casefold().strip()
        for value in (vehicle_color, vehicle_make, vehicle_model, vehicle_type)
    ]
    if not person_entity or not _appearance_signature(vehicle_make, vehicle_model, vehicle_color):
        return None
    return "appearance:" + "|".join([str(person_entity or "unlinked").casefold().strip(), *appearance])


def _captured_at(value: Any = None) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc).replace(tzinfo=None) if parsed.tzinfo else parsed
    except (TypeError, ValueError):
        return datetime.now(timezone.utc).replace(tzinfo=None)


def _plate_crop(image: bytes, normalized_box: Any) -> bytes | None:
    """Crop and enlarge a model-located plate from the untouched camera frame."""
    if not isinstance(normalized_box, list) or len(normalized_box) != 4:
        return None
    try:
        coords = [max(0.0, min(1000.0, float(value))) for value in normalized_box]
        source = Image.open(io.BytesIO(image)).convert("RGB")
    except (TypeError, ValueError, OSError):
        return None
    x1, y1, x2, y2 = coords
    if x2 <= x1 or y2 <= y1:
        return None
    left, top, right, bottom = (
        x1 * source.width / 1000, y1 * source.height / 1000,
        x2 * source.width / 1000, y2 * source.height / 1000,
    )
    pad_x = max(8, (right - left) * 0.45)
    pad_y = max(8, (bottom - top) * 0.9)
    bounds = (
        max(0, int(left - pad_x)), max(0, int(top - pad_y)),
        min(source.width, int(right + pad_x)), min(source.height, int(bottom + pad_y)),
    )
    crop = source.crop(bounds)
    if crop.width < 24 or crop.height < 10:
        return None
    scale = min(6, max(2, 1200 // max(crop.width, 1)))
    crop = crop.resize((crop.width * scale, crop.height * scale), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    crop.save(output, format="JPEG", quality=96, subsampling=0)
    return output.getvalue()


def _vehicle_plate_search_crop(image: bytes, normalized_box: Any) -> bytes | None:
    """Create a conservative lower-vehicle search crop when no tight plate box is available."""
    if not isinstance(normalized_box, list) or len(normalized_box) != 4:
        return None
    try:
        coords = [max(0.0, min(1000.0, float(value))) for value in normalized_box]
        source = Image.open(io.BytesIO(image)).convert("RGB")
    except (TypeError, ValueError, OSError):
        return None
    x1, y1, x2, y2 = coords
    if x2 <= x1 or y2 <= y1:
        return None
    width, height = x2 - x1, y2 - y1
    # Front and rear plates normally occupy the lower half of a vehicle. Keep
    # enough context for the reader to locate the plate without sending the
    # entire wide security frame a second time.
    bounds = (
        max(0, int((x1 - width * 0.08) * source.width / 1000)),
        max(0, int((y1 + height * 0.38) * source.height / 1000)),
        min(source.width, int((x2 + width * 0.08) * source.width / 1000)),
        min(source.height, int((y2 + height * 0.08) * source.height / 1000)),
    )
    crop = source.crop(bounds)
    if crop.width < 40 or crop.height < 20:
        return None
    scale = min(5, max(2, 1200 // max(crop.width, 1)))
    crop = crop.resize((crop.width * scale, crop.height * scale), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    crop.save(output, format="JPEG", quality=96, subsampling=0)
    return output.getvalue()


def _read_plate_crop(crop: bytes, camera_name: str) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.openai_api_key:
        return None
    from ..intelligence import _openai_json_request, _openai_response_body, _response_text, record_ai_usage

    prompt = (
        "This is an enlarged crop containing a vehicle plate area from an estate security camera. "
        "Return JSON only as {license_plate:string|null,plate_pattern:string|null,plate_country:string|null,plate_confidence:0..1}. "
        "Transcribe only characters that are genuinely legible. plate_pattern must preserve character positions and use ? for each unreadable character, "
        "for example AB?23?D. license_plate must be null unless every character is legible. Omit spaces only when clearly decorative. "
        "Return null values with low confidence if even the character positions are unclear. Never complete or guess characters. "
        f"Camera: {camera_name}."
    )
    encoded = base64.b64encode(crop).decode("ascii")
    body = _openai_response_body({
        "model": settings.openai_model,
        "input": [{"role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image", "image_url": f"data:image/jpeg;base64,{encoded}", "detail": "high"},
        ]}],
        "text": {"format": {"type": "json_object"}},
    })
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses", data=body,
        headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"},
    )
    try:
        result = _openai_json_request(request, 45, "estate_vehicle_plate_read")
        record_ai_usage("estate_vehicle_plate_read", result, hashlib.sha256(crop).hexdigest()[:24])
        parsed = json.loads(_response_text(result) or "{}")
        pattern = _plate_pattern(parsed.get("plate_pattern") or parsed.get("license_plate"))
        plate = _plate(parsed.get("license_plate")) if pattern and "?" not in pattern else None
        confidence = float(parsed.get("plate_confidence") or 0)
        if not pattern or confidence < 0.45:
            return None
        return {
            "license_plate": plate if plate and confidence >= 0.7 else None,
            "plate_pattern": pattern,
            "plate_country": str(parsed.get("plate_country") or "")[:80] or None,
            "plate_confidence": min(1.0, confidence),
        }
    except Exception:
        return None


def _plate_is_within_vehicle(plate_box: Any, vehicle_box: Any) -> bool:
    if any(not isinstance(box, list) or len(box) != 4 for box in (plate_box, vehicle_box)):
        return False
    try:
        x1, y1, x2, y2 = map(float, plate_box)
        left, top, right, bottom = map(float, vehicle_box)
    except (TypeError, ValueError):
        return False
    return left <= x1 < x2 <= right and top <= y1 < y2 <= bottom


def _enrich_plate_reads(
    image: bytes, rows: list[dict[str, Any]], camera_name: str, *,
    verify_plate: bool = False, tight_only: bool = False,
) -> list[dict[str, Any]]:
    reads = 0
    for row in rows:
        if reads >= 2 or (not verify_plate and _plate(row.get("license_plate")) and _percent(row.get("plate_confidence")) >= 70):
            continue
        box = row.get("plate_box")
        if tight_only and not _plate_is_within_vehicle(box, row.get("vehicle_box")):
            continue
        crop = _plate_crop(image, box)
        if not crop and not tight_only:
            crop = _vehicle_plate_search_crop(image, row.get("vehicle_box"))
        if not crop:
            continue
        row["_plate_read_attempted"] = True
        reads += 1
        plate = _read_plate_crop(crop, camera_name)
        if plate:
            row.update(plate)
        elif verify_plate:
            row.update(license_plate=None, plate_pattern=None, plate_country=None, plate_confidence=0)
    return rows


def _analyze_frame(
    image: bytes, content_type: str, source: dict[str, Any], trigger: dict[str, Any] | None,
) -> dict[str, Any]:
    settings = get_settings()
    if not settings.openai_api_key:
        return {"updated": False, "reason": "Visual security analysis is not configured"}
    from ..intelligence import _openai_json_request, _openai_response_body, _response_text, record_ai_usage

    homebase_ai = list((trigger or {}).get("homebase_ai_categories") or [])
    prompt = (
        "Inspect this estate security camera frame. Return JSON only as "
        "{vehicle_visible:boolean,vehicles:[{vehicle_type:string,make:string,model:string,color:string,"
        "license_plate:string|null,plate_country:string|null,plate_confidence:0..1,"
        "plate_box:[x1,y1,x2,y2]|null,vehicle_box:[x1,y1,x2,y2]|null,"
        "front_direction:'left'|'right'|'toward_camera'|'away_from_camera'|'unclear',"
        "movement_state:'entry'|'exit'|'parked'|'passing'|'unknown',confidence:0..1,"
        "reason:string}]}. "
        "Return one row for every distinct visible vehicle, including a partially hidden one when enough of it is visible. "
        "Check behind and beside each vehicle. Count each physical vehicle once, even if multiple parts are visible. "
        "When two vehicles overlap, draw a separate tight box for each one you can distinguish; never copy a plate or appearance to a different vehicle. "
        "Read a license plate only when characters are genuinely legible; never guess hidden characters. "
        "Always include a tight vehicle_box using 0..1000 coordinates. When a plate is visible, include its tight plate_box even if the characters are too small to read. "
        "Do not identify owners or drivers. Use null for a make, model, or color that cannot be seen reliably. "
        f"Camera: {source['display_name']}; role: {source['source_role']}; direction rule: {source['direction_rule']}. "
        "For front_right_entry, a moving vehicle front pointing right is entry and left is exit. "
        "For front_left_entry use the reverse. For toward_entry, toward camera is entry and away is exit; for away_entry use the reverse. "
        "A stationary vehicle is parked, not an entry or exit. "
        f"HomeBase AI object categories: {json.dumps(homebase_ai)}. Use these only as location hints."
    )
    encoded = base64.b64encode(image).decode("ascii")
    body = _openai_response_body({
        "model": settings.openai_model,
        "input": [{"role": "user", "content": [
            {"type": "input_text", "text": prompt},
            {"type": "input_image", "image_url": f"data:{content_type};base64,{encoded}", "detail": "high"},
        ]}],
        "text": {"format": {"type": "json_object"}},
    })
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses", data=body,
        headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"},
    )
    try:
        result = _openai_json_request(request, 60, "estate_vehicle_security")
        record_ai_usage("estate_vehicle_security", result, hashlib.sha256(image).hexdigest()[:24])
        return {"updated": True, "model": str(result.get("model") or settings.openai_model), "analysis": json.loads(_response_text(result) or "{}")}
    except Exception as error:
        return {"updated": False, "reason": f"Security analysis unavailable: {type(error).__name__}"}


def _deduplicate_vehicle_boxes(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep one detection when two boxes cover essentially the same vehicle."""
    boxes = []
    for row in rows:
        box = row.get("vehicle_box")
        if not isinstance(box, list) or len(box) != 4:
            boxes.append(None)
            continue
        try:
            left, top, right, bottom = (
                max(0.0, min(1000.0, float(value))) for value in box
            )
        except (TypeError, ValueError):
            boxes.append(None)
            continue
        boxes.append((left, top, right, bottom) if right > left and bottom > top else None)

    kept = set()
    for index in sorted(range(len(rows)), key=lambda index: -_percent(rows[index].get("confidence"))):
        box = boxes[index]
        if box is not None:
            left, top, right, bottom = box
            area = (right - left) * (bottom - top)
            for other in kept:
                if boxes[other] is None:
                    continue
                x1, y1, x2, y2 = boxes[other]
                overlap = max(0, min(right, x2) - max(left, x1)) * max(0, min(bottom, y2) - max(top, y1))
                if overlap >= 0.75 * (area + (x2 - x1) * (y2 - y1) - overlap):
                    break
            else:
                kept.add(index)
        else:
            kept.add(index)
    return [row for index, row in enumerate(rows) if index in kept]


def _parking_vehicle_crops(image: bytes, rows: list[dict[str, Any]]) -> dict[int, bytes]:
    """Keep a separate, original-pixel crop for each reviewable parking detection."""
    try:
        source = Image.open(io.BytesIO(image)).convert("RGB")
    except OSError:
        return {}
    crops = {}
    for index, row in enumerate(rows):
        box = row.get("vehicle_box")
        if not isinstance(box, list) or len(box) != 4:
            continue
        try:
            x1, y1, x2, y2 = [max(0.0, min(1000.0, float(value))) for value in box]
        except (TypeError, ValueError):
            continue
        left, right = int(x1 * source.width / 1000), int(x2 * source.width / 1000)
        top, bottom = int(y1 * source.height / 1000), int(y2 * source.height / 1000)
        if right - left < 24 or bottom - top < 12:
            continue
        output = io.BytesIO()
        source.crop((left, top, right, bottom)).save(output, format="JPEG", quality=96, subsampling=0)
        crops[index] = output.getvalue()
    return crops


def _reviewed_parking_references(
    camera: str, known_ids: set[str], observed_at: datetime | None = None, *, samples_per_vehicle: int = 2,
) -> dict[str, list[bytes]]:
    """Read a small set of distinct, human-confirmed crops from the same camera."""
    if not known_ids:
        return {}
    bounds = ""
    params = (estate_id(), camera, *sorted(known_ids))
    placeholders = ",".join(["%s"] * len(known_ids))
    if observed_at is not None:
        bounds = (
            "AND m.movement_state='parked' AND m.observed_at BETWEEN %s AND %s "
            "AND e.width_px>=75 AND e.height_px>=35 AND e.width_px/e.height_px BETWEEN 1.1 AND 3.8 "
        )
        params += (observed_at - PARKING_REFERENCE_MAX_AGE, observed_at)
    candidates = fetch_all(
        "WITH reviewed AS ("
        "SELECT m.id,m.known_vehicle_id,m.evidence_id,m.front_direction,m.observed_at,"
        "COALESCE(m.reviewed_at,m.observed_at) reviewed_at,"
        "ROW_NUMBER() OVER (PARTITION BY m.known_vehicle_id,m.evidence_id "
        "ORDER BY COALESCE(m.reviewed_at,m.observed_at) DESC,m.observed_at DESC,m.id) duplicate_rank "
        "FROM estate_vehicle_movements m "
        "JOIN worker_camera_evidence e ON e.estate_id=m.estate_id AND e.id=m.evidence_id "
        "JOIN estate_known_vehicles k ON k.estate_id=m.estate_id AND k.id=m.known_vehicle_id AND k.active=1 "
        f"WHERE m.estate_id=%s AND m.camera_entity_id=%s AND m.known_vehicle_id IN ({placeholders}) "
        "AND m.review_status='confirmed' "
        "AND m.reviewed_by IS NOT NULL AND m.reviewed_by NOT IN ('','automatic_known_vehicle','automatic_parking_repeat','parking_evidence_reconciliation') "
        "AND e.camera_entity_id=m.camera_entity_id AND e.source_kind='security_vehicle_crop' "
        "AND (e.legal_hold=1 OR e.retention_until>UTC_TIMESTAMP()) "
        f"{bounds}), capture_periods AS ("
        "SELECT *,ROW_NUMBER() OVER (PARTITION BY known_vehicle_id,"
        "TIMESTAMPDIFF(MINUTE,'2000-01-01',observed_at) DIV 30 "
        "ORDER BY reviewed_at DESC,observed_at DESC,id) period_rank FROM reviewed WHERE duplicate_rank=1), ranked AS ("
        "SELECT *,ROW_NUMBER() OVER (PARTITION BY known_vehicle_id "
        "ORDER BY period_rank,reviewed_at DESC,observed_at DESC,id) vehicle_rank FROM capture_periods) "
        "SELECT known_vehicle_id,evidence_id,front_direction,observed_at FROM ranked WHERE vehicle_rank<=12 "
        "ORDER BY vehicle_rank,reviewed_at DESC,observed_at DESC,id",
        params,
    )
    owners: dict[str, set[str]] = {}
    for item in candidates:
        owners.setdefault(str(item["evidence_id"]), set()).add(str(item["known_vehicle_id"]))
    references: dict[str, list[bytes]] = {}
    seen: set[str] = set()
    directions: dict[str, set[str]] = {}
    capture_times: dict[str, list[datetime]] = {}
    for selection in ("view", "time", "remaining"):
        for item in candidates:
            vehicle_id, evidence_id = str(item["known_vehicle_id"]), str(item["evidence_id"])
            direction = str(item.get("front_direction") or "unclear")
            views = references.get(vehicle_id, [])
            if len(owners[evidence_id]) != 1 or evidence_id in seen or len(views) >= samples_per_vehicle:
                continue
            if not views and len(references) >= 4:
                continue
            if selection == "view" and direction in directions.get(vehicle_id, set()):
                continue
            captured_at = item.get("observed_at")
            if selection == "time" and captured_at and any(
                abs(captured_at - earlier) < timedelta(minutes=30) for earlier in capture_times.get(vehicle_id, [])
            ):
                continue
            seen.add(evidence_id)
            sample = _parking_reference_image(evidence_id)
            if not sample:
                continue
            references.setdefault(vehicle_id, []).append(sample)
            directions.setdefault(vehicle_id, set()).add(direction)
            if captured_at:
                capture_times.setdefault(vehicle_id, []).append(captured_at)
    return references


_REFERENCE_FEATURES = {"wheel design", "window outline", "lamp outline", "bumper detail", "grille detail",
                       "mirror detail", "door trim", "roof fittings", "visible badge", "distinctive mark"}



def _parking_reference_image(evidence_id: str) -> bytes | None:
    retained = read_camera_evidence(evidence_id)
    if not retained:
        return None
    try:
        with Image.open(io.BytesIO(retained[1])) as image:
            if image.width < 40 or image.height < 16:
                return None
            sample = image.convert("RGB")
            sample.thumbnail((512, 512), Image.Resampling.LANCZOS)
            output = io.BytesIO()
            sample.save(output, format="JPEG", quality=90)
            return output.getvalue()
    except (ValueError, OSError):
        return None


def _parking_visit_references(
    camera: str, arrivals: list[dict[str, Any]], observed_at: datetime,
) -> dict[str, list[bytes]]:
    """Use confirmed crops from the current visit without learning from carried matches."""
    if not arrivals:
        return {}
    bounds = " OR ".join("(m.known_vehicle_id=%s AND m.observed_at>=%s)" for _ in arrivals)
    arrival_params = tuple(
        value for item in arrivals
        for value in (item["known_vehicle_id"], item["observed_at"].astimezone(timezone.utc).replace(tzinfo=None))
    )
    candidates = fetch_all(
        "WITH anchored AS (SELECT m.known_vehicle_id,m.evidence_id,"
        "ROW_NUMBER() OVER (PARTITION BY m.known_vehicle_id ORDER BY m.observed_at DESC,m.id) AS rank_in_visit "
        "FROM estate_vehicle_movements m "
        "JOIN worker_camera_evidence e ON e.estate_id=m.estate_id AND e.id=m.evidence_id "
        "WHERE m.estate_id=%s AND m.camera_entity_id=%s AND m.observed_at<%s "
        "AND m.movement_state='parked' AND m.review_status='confirmed' "
        "AND m.reviewed_by IS NOT NULL AND m.reviewed_by NOT IN ('','parking_evidence_reconciliation') "
        "AND (LEFT(m.reviewed_by,10)<>'automatic_' OR m.reviewed_by IN ('automatic_known_vehicle','automatic_parking_repeat')) "
        "AND COALESCE(m.edge_event_types,'[]') NOT LIKE '%%identity_source:parking_visit_repeat%%' "
        "AND e.camera_entity_id=m.camera_entity_id AND e.source_kind='security_vehicle_crop' "
        "AND (e.legal_hold=1 OR e.retention_until>UTC_TIMESTAMP()) "
        "AND NOT EXISTS (SELECT 1 FROM estate_vehicle_movements conflicting "
        "WHERE conflicting.estate_id=m.estate_id AND conflicting.evidence_id=m.evidence_id "
        "AND conflicting.review_status='confirmed' AND conflicting.known_vehicle_id<>m.known_vehicle_id) "
        f"AND ({bounds})) "
        "SELECT known_vehicle_id,evidence_id FROM anchored WHERE rank_in_visit<=2 ORDER BY rank_in_visit",
        (estate_id(), camera, observed_at, *arrival_params),
    )
    references: dict[str, list[bytes]] = {}
    for candidate in candidates:
        if sample := _parking_reference_image(str(candidate["evidence_id"])):
            references.setdefault(str(candidate["known_vehicle_id"]), []).append(sample)
    return references

def _read_parking_appearances(
    crops: dict[int, bytes], references: dict[str, list[bytes]],
) -> dict[int, dict[str, Any]]:
    settings = get_settings()
    if not crops or not settings.openai_api_key:
        return {}
    from ..intelligence import _openai_json_request, _openai_response_body, _response_text, record_ai_usage

    reference_ids = {f"R{index}": key for index, key in enumerate(references, start=1)}
    content = [{"type": "input_text", "text": (
        "Compare each numbered parking crop with the human-reviewed images labeled R1, R2 and so on. "
        "Multiple reviewed images with one label show the same vehicle. Match only a vehicle with at least two "
        "distinguishing visual details visible in both the new crop and a reviewed image. A similar color, "
        "hatchback shape, position, or size alone is insufficient. Return an unmatched crop when occluded, "
        "unclear, or when more than one reference could fit. Do not match two crops to the same reviewed vehicle. "
        "Do not identify people, use background or plate characters as identifiers, or guess a make/model. "
        "For a crop without a reviewed match, report make/model only if visually supported by a badge or unique model detail. "
        "Return JSON only as {vehicles:[{index:integer,make:string|null,model:string|null,color:string|null,"
        "vehicle_type:string|null,appearance_confidence:0..1,reference:string|null,reference_confidence:0..1,"
        "reference_features:[string]}]}. "
        f"Use only these feature labels: {', '.join(sorted(_REFERENCE_FEATURES))}. "
        "Confidence for a reference means that the specific vehicles match."
    )}]
    for label, vehicle_id in reference_ids.items():
        for reference in references[vehicle_id][:2]:
            content.append({"type": "input_text", "text": f"Human-reviewed reference {label}"})
            content.append({"type": "input_image", "image_url": f"data:image/jpeg;base64,{base64.b64encode(reference).decode('ascii')}", "detail": "high"})
    for index, crop in crops.items():
        content.append({"type": "input_text", "text": f"New crop {index}"})
        content.append({"type": "input_image", "image_url": f"data:image/jpeg;base64,{base64.b64encode(crop).decode('ascii')}", "detail": "high"})
    body = _openai_response_body({
        "model": settings.openai_model,
        "input": [{"role": "user", "content": content}],
        "text": {"format": {"type": "json_object"}},
    })
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses", data=body,
        headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"},
    )
    try:
        result = _openai_json_request(request, 35, "estate_vehicle_parking_appearance")
        record_ai_usage("estate_vehicle_parking_appearance", result)
        parsed = json.loads(_response_text(result) or "{}")
        return {
            item["index"]: {**item, "reference_id": reference_ids.get(str(item.get("reference") or ""))}
            for item in parsed.get("vehicles") or []
            if isinstance(item, dict) and type(item.get("index")) is int and item["index"] in crops
        }
    except Exception:
        return {}


def _appearance_signature(make: Any, model: Any, color: Any) -> tuple[str, str, str] | None:
    make, model, color = (" ".join(str(value or "").casefold().split()) for value in (make, model, color))
    if any(value in {"", "unknown", "unclear", "other", "car", "vehicle", "hatchback"} for value in (make, model, color)):
        return None
    return ("volkswagen" if make == "vw" else make, model, "gray" if color == "grey" else color)


def _parking_crop_signature(content: bytes) -> tuple[float, Image.Image] | None:
    try:
        with Image.open(io.BytesIO(content)) as image:
            width, height = image.size
            if width < 75 or height < 35 or not 1.1 <= width / height <= 3.8:
                return None
            # Match the body of the already reviewed constant-camera crop.
            border = (int(width * .05), int(height * .07), int(width * .95), int(height * .93))
            detail = ImageOps.autocontrast(image.convert("L").crop(border), cutoff=1)
            return width / height, detail.resize((32, 20), Image.Resampling.LANCZOS)
    except (OSError, ValueError):
        return None


def _parking_crop_scores(
    crops: dict[int, bytes], references: dict[str, list[bytes]],
) -> dict[int, list[tuple[float, str]]]:
    signatures = {
        vehicle_id: [signature for img in images if (signature := _parking_crop_signature(img))]
        for vehicle_id, images in references.items()
    }
    signatures = {vehicle_id: values for vehicle_id, values in signatures.items() if values}
    if len(signatures) < 2:
        return {}
    scores = {}
    for index, content in crops.items():
        signature = _parking_crop_signature(content)
        if signature is None:
            continue
        aspect, tile = signature
        scores[index] = sorted(
            (min(ImageStat.Stat(ImageChops.difference(tile, template)).mean[0] + abs(aspect - ratio) * 10
                 for ratio, template in templates), vehicle_id)
            for vehicle_id, templates in signatures.items()
        )
    return scores


def _parking_crop_repeats(
    scores: dict[int, list[tuple[float, str]]], gate_arrivals: set[str],
) -> dict[int, str]:
    matches = {}
    for index, scored in scores.items():
        distance, vehicle_id = scored[0]
        # A verified gate arrival can support a close visual match. A gate
        # arrival alone cannot identify either of two overlapping vehicles.
        margin = 13 if vehicle_id in gate_arrivals else 17
        if distance <= 41 and scored[1][0] - distance >= margin:
            matches[index] = vehicle_id
    return {index: vehicle_id for index, vehicle_id in matches.items() if list(matches.values()).count(vehicle_id) == 1}



def _parking_visit_matches(
    crops: dict[int, bytes], references: dict[str, list[bytes]], visit_refs: dict[str, list[bytes]],
    repeats: dict[int, str],
) -> dict[int, str]:
    comparison = dict(references)
    for vehicle_id, images in visit_refs.items():
        comparison[vehicle_id] = comparison.get(vehicle_id, []) + images
    matches = _parking_crop_repeats(_parking_crop_scores(crops, comparison), set(visit_refs))
    already_matched = set(repeats.values())
    return {
        index: vehicle_id for index, vehicle_id in matches.items()
        if index not in repeats and vehicle_id in visit_refs and vehicle_id not in already_matched
    }

def _suggest_parking_matches(
    rows: list[dict[str, Any]], appearances: dict[int, dict[str, Any]], known: list[dict[str, Any]],
    reviewed_ids: set[str] | None = None, repeats: dict[int, str] | None = None,
    crop_scores: dict[int, list[tuple[float, str]]] | None = None,
) -> None:
    reviewed_ids = reviewed_ids or set()
    repeats = repeats or {}
    known_by_id = {str(vehicle["id"]): vehicle for vehicle in known}
    proposals: dict[str, list[tuple[dict[str, Any], float, bool]]] = {}
    exact_ids = {row.get("known_vehicle_id") for row in rows if row.get("_exact_plate_identity")}
    repeated_ids = set(repeats.values()) - exact_ids
    for index, row in enumerate(rows):
        appearance = appearances.get(index) or {}
        # The detector's guess is not independent vehicle identity evidence.
        row["make"] = row["model"] = None
        for key in ("color", "vehicle_type"):
            row[key] = appearance.get(key) or row.get(key)
        if row.get("_exact_plate_identity"):
            vehicle = known_by_id.get(str(row.get("known_vehicle_id") or ""))
            if vehicle:
                row.update(make=vehicle.get("vehicle_make"), model=vehicle.get("vehicle_model"))
            continue
        if _review_plate_key(row.get("license_plate")) and _percent(row.get("plate_confidence")) >= 70:
            continue

        repeat = repeats.get(index)
        if repeat in repeated_ids and repeat in known_by_id and row.get("movement_state") == "parked":
            row["_parking_crop_repeat"] = True
            proposals.setdefault(repeat, []).append((row, 90.0, True))
            continue
        reference_id = str(appearance.get("reference_id") or "")
        confidence = _percent(appearance.get("reference_confidence"))
        features = appearance.get("reference_features")
        distinct = {str(feature).casefold() for feature in features} & _REFERENCE_FEATURES if isinstance(features, list) else set()
        if reference_id in reviewed_ids and reference_id in known_by_id and confidence >= 90 and len(distinct) >= 2:
            if reference_id not in exact_ids and reference_id not in repeated_ids:
                scores = (crop_scores or {}).get(index)
                if scores and row.get("movement_state") == "parked":
                    distance, best_id = scores[0]
                    row["_parking_reference_agreement"] = (
                        best_id == reference_id and distance <= 41 and scores[1][0] - distance >= 7
                    )
                proposals.setdefault(reference_id, []).append((row, confidence, True))
            continue

        if reviewed_ids:
            continue
        confidence = _percent(appearance.get("appearance_confidence"))
        signature = _appearance_signature(appearance.get("make"), appearance.get("model"), row.get("color"))
        if not signature or confidence < 90:
            continue
        matches = [str(vehicle["id"]) for vehicle in known if signature == _appearance_signature(
            vehicle.get("vehicle_make"), vehicle.get("vehicle_model"), vehicle.get("vehicle_color"),
        )]
        if len(matches) == 1 and matches[0] not in exact_ids:
            proposals.setdefault(matches[0], []).append((row, confidence, False))

    for vehicle_id, sightings in proposals.items():
        if len(sightings) != 1:
            continue
        row, confidence, reviewed = sightings[0]
        vehicle = known_by_id[vehicle_id]
        row.update(known_vehicle_id=vehicle_id, staff_match_confidence=confidence,
                   make=vehicle.get("vehicle_make"), model=vehicle.get("vehicle_model"),
                   _reviewed_vehicle_reference=reviewed)


def _recent_parking_reviews(cursor, camera: str, observed_at: datetime) -> set[str]:
    """Check that the recent same-camera reference is still confirmed."""
    start = observed_at - PARKING_REFERENCE_MAX_AGE
    cursor.execute(
        "SELECT DISTINCT known_vehicle_id FROM estate_vehicle_movements "
        "WHERE estate_id=%s AND camera_entity_id=%s AND observed_at BETWEEN %s AND %s "
        "AND movement_state='parked' AND review_status='confirmed' "
        "AND known_vehicle_id IS NOT NULL AND reviewed_by NOT IN ('','automatic_known_vehicle','automatic_parking_repeat','parking_evidence_reconciliation')",
        (estate_id(), camera, start, observed_at),
    )
    return {str(row["known_vehicle_id"]) for row in cursor.fetchall()}


def _resolve_exact_plate_identity(row: dict[str, Any], staff: list[dict[str, Any]], known: list[dict[str, Any]]) -> None:
    """An independently legible plate takes priority over an appearance match."""
    plate = _plate_pattern(_plate(row.get("license_plate")))
    if not plate or _percent(row.get("plate_confidence")) < 70:
        return
    vehicles = [item for item in known if _plate_pattern(_plate(item.get("license_plate"))) == plate]
    people = {str(item["person_entity"]) for item in vehicles if item.get("person_entity")}
    people.update(str(person["person_entity"]) for person in staff
                  if any(_plate_pattern(_plate(vehicle.get("plate"))) == plate for vehicle in person.get("vehicles") or []))
    if not vehicles and not people:
        return
    row["known_vehicle_id"] = str(vehicles[0]["id"]) if len(vehicles) == 1 and len(people) <= 1 else None
    row["staff_person_entity"] = next(iter(people)) if len(people) == 1 else None
    row["staff_match_confidence"] = row.get("plate_confidence") if len(people) == 1 else 0
    row["_exact_plate_identity"] = True


def _save_analysis(
    source: dict[str, Any], image: bytes, content_type: str, trigger: dict[str, Any] | None,
) -> dict[str, Any]:
    digest = hashlib.sha256(image).hexdigest()
    camera = str(source["camera_entity_id"])
    key = (camera, digest)
    with _frame_lock:
        if key in _frames_in_flight:
            return {"updated": False, "camera": camera, "reason": "Frame analysis in progress"}
        _frames_in_flight.add(key)
    try:
        return _save_vehicle_frame(source, image, content_type, trigger, digest)
    finally:
        with _frame_lock:
            _frames_in_flight.discard(key)


def _save_vehicle_frame(
    source: dict[str, Any], image: bytes, content_type: str, trigger: dict[str, Any] | None,
    digest: str,
) -> dict[str, Any]:
    camera = str(source["camera_entity_id"])
    duplicate = fetch_one(
        "SELECT id,vehicle_visible,movement_count FROM estate_vehicle_frame_checks WHERE estate_id=%s AND camera_entity_id=%s AND frame_sha256=%s LIMIT 1",
        (estate_id(), camera, digest),
    )
    parking = source.get("source_role") == "parking"
    plate_backfill = bool(duplicate and duplicate.get("vehicle_visible") and duplicate.get("movement_count") == 1 and not parking)
    plate_checked = fetch_one(
        "SELECT id FROM estate_vehicle_plate_reads WHERE estate_id=%s AND frame_sha256=%s LIMIT 1",
        (estate_id(), digest),
    ) if plate_backfill else None
    if duplicate and (not plate_backfill or plate_checked):
        return {"updated": False, "duplicate": True, "camera": camera, "reason": "Frame already analyzed"}
    observed_at = _captured_at((trigger or {}).get("detected_at"))
    zone = _camera_zone(camera, str(source.get("display_name") or ""))
    evidence_id = archive_camera_frame(
        image, content_type=content_type, camera_entity_id=camera, observation_zone=zone,
        captured_at=observed_at, source_kind="security_event" if trigger else "security_manual_scan",
    )
    outcome = _analyze_frame(image, content_type, source, trigger)
    if not outcome.get("updated"):
        return {**outcome, "camera": camera, "evidence_id": evidence_id}
    parsed = outcome.get("analysis") or {}
    rows = [row for row in parsed.get("vehicles") or [] if isinstance(row, dict)][:12]
    if not trigger and not plate_backfill:
        # Periodic stills can mistake IR flare and foliage for a vehicle.
        # Keep the frame evidence but don't turn weak static detections into reviews.
        rows = [row for row in rows if _percent(row.get("confidence")) >= 65 or _plate(row.get("license_plate"))]
    if not plate_backfill:
        rows = _deduplicate_vehicle_boxes(rows)
    if not rows:
        with transaction() as (_, cursor):
            cursor.execute(
                "INSERT IGNORE INTO estate_vehicle_frame_checks "
                "(estate_id,camera_entity_id,frame_sha256,evidence_id,vehicle_visible,movement_count,source_kind) "
                "VALUES (%s,%s,%s,%s,FALSE,0,%s)",
                (estate_id(), camera, digest, evidence_id, "event" if trigger else "scheduled"),
            )
        return {"updated": False, "screened": True, "camera": camera, "evidence_id": evidence_id, "reason": "No vehicle visible"}

    candidates = {row["person_entity"]: row for row in _staff_candidates()}
    # Inactive vehicles remain in history but cannot match new observations.
    known_candidates = {str(row["id"]): row for row in _known_vehicle_candidates()}
    if plate_backfill and len(rows) != 1:
        return {"updated": False, "duplicate": True, "camera": camera, "reason": "Plate backfill requires one vehicle in both readings"}
    for row in rows:
        row.update(known_vehicle_id=None, staff_person_entity=None, staff_match_confidence=0)
    if parking and len(rows) > 1:
        # A lower-body search can see the adjacent car's plate in this view.
        for row in rows:
            row.update(license_plate=None, plate_pattern=None, plate_country=None, plate_confidence=0)
    # Gate plates get an independent read from original pixels. That reader
    # receives no staff/known-plate list, so a remembered plate cannot stand in
    # for characters visible in this sighting. Keep the two-crop work bound.
    rows = _enrich_plate_reads(
        image, rows, str(source.get("display_name") or canonical_camera_name(camera)),
        verify_plate=source.get("source_role") in GATE_ROLES,
        tight_only=parking and len(rows) > 1,
    )
    plate_occurrences: dict[str, int] = {}
    for row in rows:
        plate_key = _plate_pattern(row.get("license_plate"))
        if plate_key:
            plate_occurrences[plate_key] = plate_occurrences.get(plate_key, 0) + 1
    for row in rows:
        if plate_occurrences.get(_plate_pattern(row.get("license_plate")) or "", 0) > 1:
            row.update(license_plate=None, plate_pattern=None, plate_country=None, plate_confidence=0)
        _resolve_exact_plate_identity(row, list(candidates.values()), list(known_candidates.values()))
    crops = _parking_vehicle_crops(image, rows) if parking else {}
    if parking:
        known_ids = set(known_candidates)
        recent_references = (
            _reviewed_parking_references(camera, known_ids, observed_at, samples_per_vehicle=6) if crops else {}
        )
        arrivals = _verified_gate_arrivals(observed_at, include_reviewed_identity=True) if crops else []
        gate_arrivals = {str(item["known_vehicle_id"]) for item in arrivals}
        eligible_crops = {
            index: crop for index, crop in crops.items() if rows[index].get("movement_state") == "parked"
            and not rows[index].get("_exact_plate_identity") and not (
                _review_plate_key(rows[index].get("license_plate")) and _percent(rows[index].get("plate_confidence")) >= 70
            )
        }
        crop_scores = _parking_crop_scores(eligible_crops, recent_references)
        repeats = _parking_crop_repeats(crop_scores, gate_arrivals)
        if len(repeats) < len(eligible_crops) and gate_arrivals - set(repeats.values()):
            visit_refs = _parking_visit_references(camera, arrivals, observed_at)
            if visit_refs:
                visit_matches = _parking_visit_matches(eligible_crops, recent_references, visit_refs, repeats)
                repeats.update(visit_matches)
                for index in visit_matches:
                    rows[index]["_parking_visit_repeat"] = True
        remaining = {index: crop for index, crop in crops.items() if index not in repeats}
        references = {}
        if remaining:
            references = recent_references if len(recent_references) >= 2 else _reviewed_parking_references(camera, known_ids)
            references = dict(sorted(references.items(), key=lambda item: item[0] not in gate_arrivals))
        appearances = _read_parking_appearances(dict(list(remaining.items())[:6]), references)
        _suggest_parking_matches(rows, appearances, list(known_candidates.values()), set(references), repeats, crop_scores)
    crop_evidence = {
        index: archive_camera_frame(
            crop, content_type="image/jpeg", camera_entity_id=camera, observation_zone=zone,
            captured_at=observed_at, source_kind="security_vehicle_crop",
        )
        for index, crop in crops.items()
    }
    saved = 0
    plate_updates = 0
    with transaction() as (_, cursor):
        cursor.execute(
            "DELETE FROM estate_vehicle_plate_reads WHERE estate_id=%s AND observed_at<DATE_SUB(UTC_TIMESTAMP(),INTERVAL 180 DAY)",
            (estate_id(),),
        )
        reviewed_parking_ids = _recent_parking_reviews(cursor, camera, observed_at) if parking else set()
        for index, row in enumerate(rows):
            movement = str(row.get("movement_state") or "unknown").casefold()
            movement = movement if movement in MOVEMENTS else "unknown"
            if not trigger and source.get("source_role") in GATE_ROLES and movement in {"entry", "exit"}:
                movement = "unknown"
            direction = str(row.get("front_direction") or "unclear").casefold()
            if direction not in {"left", "right", "toward_camera", "away_from_camera", "unclear"}:
                direction = "unclear"
            person_entity = str(row.get("staff_person_entity") or "").strip()
            person = candidates.get(person_entity)
            if not person:
                person_entity = None
            known_vehicle_id = str(row.get("known_vehicle_id") or "").strip()
            known_vehicle = known_candidates.get(known_vehicle_id)
            if not known_vehicle:
                known_vehicle_id = None
            if not person_entity and known_vehicle and row.get("_exact_plate_identity") and known_vehicle.get("person_entity"):
                person_entity = str(known_vehicle["person_entity"])
                person = candidates.get(person_entity) or {"name": known_vehicle.get("person_name")}
            confidence_pct = _percent(row.get("confidence"))
            event_types = list((trigger or {}).get("event_types") or [])
            if (
                known_vehicle_id and movement in {"entry", "exit"} and source.get("source_role") in GATE_ROLES
                and {"timestamp_source:homebase_recording", "retained_gate_event"}.intersection(event_types)
            ):
                cursor.execute(
                    "SELECT id FROM estate_vehicle_movements WHERE estate_id=%s AND camera_entity_id=%s "
                    "AND known_vehicle_id=%s AND movement_state=%s AND review_status='confirmed' "
                    "AND observed_at BETWEEN %s AND %s LIMIT 1",
                    (estate_id(), camera, known_vehicle_id, movement,
                     observed_at - timedelta(seconds=20), observed_at + timedelta(seconds=20)),
                )
                if cursor.fetchone():
                    continue
            review_status = (
                _review_status_for_finding(known_vehicle, movement, confidence_pct)
                if row.get("_exact_plate_identity") else "unreviewed"
            )
            reviewer = "automatic_known_vehicle" if review_status == "confirmed" else None
            if (
                parking and movement == "parked" and index in crop_evidence and crop_evidence[index]
                and (row.get("_parking_crop_repeat") or row.get("_parking_reference_agreement"))
                and known_vehicle_id in reviewed_parking_ids
                and known_vehicle and not known_vehicle.get("flagged")
            ):
                review_status, reviewer = "confirmed", "automatic_parking_repeat"
            source_key = hashlib.sha256(f"{camera}|{digest}|{index}".encode()).hexdigest()
            cursor.execute(
                "SELECT known_vehicle_id,staff_person_entity,staff_name FROM estate_vehicle_movements "
                "WHERE estate_id=%s AND source_key=%s LIMIT 1",
                (estate_id(), source_key),
            )
            existing_movement = cursor.fetchone()
            if existing_movement and existing_movement.get("known_vehicle_id") and not row.get("_exact_plate_identity"):
                known_vehicle_id = str(existing_movement["known_vehicle_id"])
                known_vehicle = known_candidates.get(known_vehicle_id)
                person_entity = str(existing_movement.get("staff_person_entity") or person_entity or "") or None
                person = candidates.get(person_entity or "") or {"name": existing_movement.get("staff_name")}
            plate = _plate(row.get("license_plate"))
            pattern = _plate_pattern(row.get("plate_pattern") or plate)
            vehicle_learning_key = (
                f"known:{known_vehicle_id}" if known_vehicle_id and row.get("_exact_plate_identity") else None
            )
            if row.get("_plate_read_attempted") or pattern:
                cursor.execute(
                    "INSERT IGNORE INTO estate_vehicle_plate_reads "
                    "(id,estate_id,source_key,camera_entity_id,frame_sha256,vehicle_identity_key,plate_pattern,plate_country,confidence_pct,observed_at,evidence_id) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (str(uuid4()), estate_id(), source_key, camera, digest, vehicle_learning_key, pattern,
                     str(row.get("plate_country") or "")[:80] or None, _percent(row.get("plate_confidence")), observed_at, evidence_id),
                )
            if pattern and vehicle_learning_key:
                cursor.execute(
                    "SELECT plate_pattern FROM estate_vehicle_plate_reads WHERE estate_id=%s AND vehicle_identity_key=%s AND plate_pattern IS NOT NULL "
                    "AND observed_at>=DATE_SUB(%s,INTERVAL 180 DAY) ORDER BY confidence_pct DESC,observed_at DESC LIMIT 24",
                    (estate_id(), vehicle_learning_key, observed_at),
                )
                learned_plate = _merge_plate_patterns([item["plate_pattern"] for item in cursor.fetchall()])
                if learned_plate:
                    plate = learned_plate
                    row["plate_confidence"] = max(75.0, _percent(row.get("plate_confidence")))
            if plate and vehicle_learning_key:
                cursor.execute(
                    "UPDATE estate_known_vehicles SET license_plate=COALESCE(license_plate,%s),"
                    "plate_country=COALESCE(plate_country,%s) WHERE estate_id=%s AND id=%s",
                    (plate, str(row.get("plate_country") or "")[:80] or None, estate_id(), known_vehicle_id),
                )
            if plate_backfill:
                if plate and existing_movement:
                    cursor.execute(
                        "UPDATE estate_vehicle_movements SET license_plate=%s,plate_country=COALESCE(plate_country,%s),"
                        "plate_confidence_pct=GREATEST(plate_confidence_pct,%s) WHERE estate_id=%s AND source_key=%s",
                        (plate, str(row.get("plate_country") or "")[:80] or None,
                         _percent(row.get("plate_confidence")), estate_id(), source_key),
                    )
                    plate_updates += int(cursor.rowcount > 0)
                continue
            if row.get("_reviewed_vehicle_reference"):
                event_types.append("identity_source:reviewed_vehicle_reference")
            if row.get("_parking_crop_repeat"):
                event_types.append("identity_source:parking_crop_repeat")
            if row.get("_parking_visit_repeat") and reviewer == "automatic_parking_repeat":
                event_types.append("identity_source:parking_visit_repeat")
            if row.get("_parking_reference_agreement") and reviewer == "automatic_parking_repeat":
                event_types.append("identity_source:parking_reference_agreement")
            if parking and known_vehicle_id in gate_arrivals:
                event_types.append("identity_context:verified_gate_arrival")
            cursor.execute(
                "INSERT IGNORE INTO estate_vehicle_movements "
                "(id,estate_id,source_key,camera_entity_id,camera_name,observation_zone,observed_at,movement_state,front_direction,vehicle_index,"
                "vehicle_type,vehicle_make,vehicle_model,vehicle_color,license_plate,plate_country,plate_confidence_pct,staff_person_entity,staff_name,"
                "staff_match_confidence_pct,known_vehicle_id,subject_category,tag_label,flagged,flag_reason,confidence_pct,edge_event_types,evidence_id,model_version,"
                "review_status,reviewed_by,reviewed_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    str(uuid4()), estate_id(), source_key, camera, str(source.get("display_name") or canonical_camera_name(camera)), zone,
                    observed_at, movement, direction, index, str(row.get("vehicle_type") or "")[:120] or None,
                    str(row.get("make") or "")[:120] or None, str(row.get("model") or "")[:120] or None,
                    str(row.get("color") or "")[:80] or None, plate,
                    str(row.get("plate_country") or "")[:80] or None, _percent(row.get("plate_confidence")),
                    person_entity, str((person or {}).get("name") or "")[:180] or None,
                    _percent(row.get("staff_match_confidence")), known_vehicle_id,
                    str((known_vehicle or {}).get("subject_category") or ("staff" if person_entity else "unknown")),
                    str((known_vehicle or {}).get("display_name") or "")[:180] or None,
                    bool(row.get("_exact_plate_identity") and (known_vehicle or {}).get("flagged")),
                    str((known_vehicle or {}).get("flag_reason") or "")[:500] or None if row.get("_exact_plate_identity") else None,
                    confidence_pct,
                    json.dumps(event_types), crop_evidence.get(index) or evidence_id, str(outcome.get("model") or "")[:120] or None,
                    review_status, reviewer,
                    observed_at if review_status == "confirmed" else None,
                ),
            )
            inserted = cursor.rowcount > 0
            saved += int(inserted)
            if inserted and review_status == "confirmed" and known_vehicle_id:
                cursor.execute(
                    "UPDATE estate_known_vehicles SET confirmed_observations=confirmed_observations+1,"
                    "last_seen_at=GREATEST(COALESCE(last_seen_at,%s),%s) WHERE estate_id=%s AND id=%s",
                    (observed_at, observed_at, estate_id(), known_vehicle_id),
                )
        cursor.execute(
            "INSERT IGNORE INTO estate_vehicle_frame_checks "
            "(estate_id,camera_entity_id,frame_sha256,evidence_id,vehicle_visible,movement_count,source_kind) "
            "VALUES (%s,%s,%s,%s,TRUE,%s,%s)",
            (estate_id(), camera, digest, evidence_id, saved, "event" if trigger else "scheduled"),
        )
    purge_expired_evidence()
    return {
        "updated": bool(saved or plate_updates), "movements": saved, "plate_updates": plate_updates,
        "camera": camera, "evidence_id": evidence_id,
    }


def _backfill_recent_plate_evidence(limit: int = 4) -> dict[str, Any] | None:
    rows = fetch_all(
        "SELECT movement.camera_entity_id,movement.camera_name,movement.evidence_id,movement.observed_at "
        "FROM estate_vehicle_movements movement "
        "LEFT JOIN estate_vehicle_plate_reads plate ON plate.estate_id=movement.estate_id AND plate.source_key=movement.source_key "
        "JOIN estate_vehicle_frame_checks frame ON frame.estate_id=movement.estate_id AND frame.evidence_id=movement.evidence_id "
        "AND frame.camera_entity_id=movement.camera_entity_id AND frame.movement_count=1 "
        "WHERE movement.estate_id=%s AND movement.license_plate IS NULL AND movement.movement_state<>'parked' "
        "AND plate.id IS NULL ORDER BY (movement.known_vehicle_id IS NOT NULL) DESC,movement.observed_at DESC LIMIT %s",
        (estate_id(), max(1, min(int(limit), 8))),
    )
    if not rows:
        return None
    configured = {str(item["camera_entity_id"]): item for item in security_camera_sources()}
    token = home_assistant_token()
    from ..intelligence import _best_eufy_recognition_image
    results = []
    for row in rows:
        retained = read_camera_evidence(str(row["evidence_id"]))
        if not retained:
            results.append({"updated": False, "reason": "Retained plate evidence is unavailable"})
            continue
        metadata, image = retained
        camera = str(row["camera_entity_id"])
        source = configured.get(camera) or {
            "camera_entity_id": camera,
            "display_name": str(row.get("camera_name") or canonical_camera_name(camera)),
            "source_role": "supporting", "direction_rule": "none",
        }
        content_type = str(metadata.get("content_type") or "image/jpeg")
        trigger = {
            "camera_entity_id": camera,
            "camera_name": str(row.get("camera_name") or source.get("display_name") or ""),
            "detected_at": row.get("observed_at"),
        }
        if token:
            image, content_type, image_source = _best_eufy_recognition_image(
                token, trigger, image, content_type,
            )
            trigger["recognition_image_source"] = image_source
        results.append(_save_analysis(
            source, image, content_type, trigger,
        ))
    return {"updated": any(row.get("updated") for row in results), "checked": len(results), "results": results}


def _next_gate_camera(sources: list[dict[str, Any]]) -> dict[str, Any] | None:
    gates = [source for source in sources if source["source_role"] in GATE_ROLES]
    if not gates:
        return None
    latest_attempt = {}
    runs = fetch_all(
        "SELECT occurred_at,payload FROM integration_events WHERE estate_id=%s "
        "AND integration_name='camera-awareness' AND event_type='scheduled_sync' "
        "AND occurred_at>=UTC_TIMESTAMP()-INTERVAL 24 HOUR ORDER BY occurred_at DESC LIMIT 96",
        (estate_id(),),
    )
    for run in runs:
        try:
            result = json.loads(run.get("payload") or "{}").get("estate_security") or {}
        except (TypeError, ValueError, AttributeError):
            continue
        for item in result.get("results") or []:
            if isinstance(item, dict) and item.get("camera"):
                latest_attempt.setdefault(str(item["camera"]), run["occurred_at"])
    return min(gates, key=lambda source: latest_attempt.get(str(source["camera_entity_id"])) or datetime.min)


def _analyze_security_trigger(token: str, source: dict[str, Any], trigger: dict[str, Any]) -> dict[str, Any]:
    from ..intelligence import _best_eufy_recognition_image, _home_assistant_image

    camera = str(source["camera_entity_id"])
    event = dict(trigger)
    try:
        image, content_type = _home_assistant_image(token, str(event["event_image_entity_id"]), image_entity=True, timeout=10)
        image, content_type, image_source = _best_eufy_recognition_image(
            token, event, image, content_type, strict_event_match=source["source_role"] in GATE_ROLES,
        )
        event["recognition_image_source"] = image_source
        return _save_analysis(source, image, content_type, event)
    except Exception as error:
        return {"updated": False, "camera": camera, "reason": f"Event image unavailable: {type(error).__name__}"}


def _poll_recent_gate_events(seen: dict[str, str], handled_recordings: set[str]) -> None:
    from ..intelligence import _eufy_evidence_events, _retained_gate_event_triggers
    from ..process_control import process_controls
    from .camera_routes import camera_dashboard

    controls = process_controls()
    token = home_assistant_token()
    if controls["paused"] or not controls["processes"]["cameras"]["enabled"] or not token:
        return
    gates = {str(source["camera_entity_id"]): source for source in security_camera_sources(enabled_only=True)
             if source["source_role"] in GATE_ROLES}
    if not gates:
        return
    # Warm the recording index without waiting on a remote provider.
    stored = _eufy_evidence_events(wait=False)
    handled_recordings.intersection_update(str(event.get("event_id") or "") for event in stored)
    try:
        dashboard = camera_dashboard()
    except HTTPException:
        dashboard = {}
    triggers = _retained_gate_event_triggers(dashboard, set(gates), datetime.now(timezone.utc))
    for trigger in triggers:
        camera, captured = str(trigger["camera_entity_id"]), str(trigger["detected_at"])
        if seen.get(camera) == captured:
            continue
        result = _analyze_security_trigger(token, gates[camera], trigger)
        if result.get("updated") or result.get("screened") or result.get("duplicate"):
            seen[camera] = captured
    for source, image, content_type, trigger in _unseen_stored_security_frames(
        token, list(gates.values()), limit=2, events=stored, max_age=timedelta(minutes=12),
        request_timeout=8, candidate_limit=2, handled_recordings=handled_recordings,
    ):
        result = _save_analysis(source, image, content_type, trigger)
        if trigger["recording_id"] and (result.get("updated") or result.get("screened") or result.get("duplicate")):
            handled_recordings.add(trigger["recording_id"])


async def security_gate_loop() -> None:
    """Check retained gate images independently of slower estate refreshes."""
    seen: dict[str, str] = {}
    handled_recordings: set[str] = set()
    while True:
        await asyncio.sleep(30)
        try:
            await asyncio.to_thread(_poll_recent_gate_events, seen, handled_recordings)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            logger.warning("Gate event check failed: %s", type(error).__name__)


def refresh_estate_vehicle_security(
    *, event_triggers: list[dict[str, Any]] | None = None, force: bool = False,
    all_recurring: bool = False,
) -> dict[str, Any]:
    sources = security_camera_sources(enabled_only=True)
    by_entity = {str(row["camera_entity_id"]): row for row in sources}
    triggers = [
        row for row in (event_triggers or [])
        if isinstance(row, dict) and str(row.get("camera_entity_id") or "") in by_entity and row.get("event_image_entity_id")
    ]
    token = home_assistant_token()
    if not token:
        return {"configured": True, "updated": False, "reason": "Home Assistant image access is unavailable"}
    homebase = {}
    results = []
    gate_covered = False
    def trigger_priority(trigger):
        source = by_entity[str(trigger["camera_entity_id"])]
        return source["source_role"] in GATE_ROLES, str(trigger.get("detected_at") or "")

    for trigger in sorted(triggers, key=trigger_priority, reverse=True)[:4]:
        source = by_entity[str(trigger["camera_entity_id"])]
        result = _analyze_security_trigger(token, source, trigger)
        results.append(result)
        if source["source_role"] in GATE_ROLES:
            gate_covered |= bool(result.get("updated") or result.get("screened") or result.get("duplicate"))

    # A single shared index read supplies identity and retained-frame selection.
    # Handle current trigger images first; a slow Pro query cannot delay those.
    from ..intelligence import _eufy_evidence_events
    try:
        stored_events = _eufy_evidence_events(diagnostics=homebase, wait=force)
    except Exception as error:
        stored_events = []
        homebase["index_error"] = type(error).__name__
    named_people_saved = person_recordings_saved = 0
    person_records = []
    try:
        person_records = _eufy_person_records(sources, stored_events)
        homebase["person_recordings_mapped"] = len(person_records)
        homebase["recordings_with_provider_names"] = sum(bool(_eufy_reported_labels(event)) for event in stored_events)
        homebase["recordings_with_event_names"] = sum(bool(record["labels"]) for record in person_records)
        named_people_saved = _import_eufy_named_sightings(sources, events=stored_events, records=person_records)
        homebase["named_people_saved"] = named_people_saved
    except Exception as error:
        homebase["identity_import_error"] = type(error).__name__
    try:
        person_recordings_saved = _save_eufy_person_recordings(person_records)
        homebase["person_recordings_saved"] = person_recordings_saved
    except Exception as error:
        homebase["person_recording_import_error"] = type(error).__name__
    if not sources:
        return {"configured": False, "updated": bool(named_people_saved or person_recordings_saved), "homebase": homebase,
                "reason": "Add a security camera to enable vehicle analysis"}
    recurring = [source for source in sources if source.get("always_analyze")]
    if force:
        selected_sources = (recurring if all_recurring else sources[:1]) or sources[:1]
    else:
        parking = [source for source in recurring if source["source_role"] == "parking"]
        selected_sources = parking[:1] if not results else []
        if not gate_covered:
            gate = _next_gate_camera(recurring)
            if gate:
                selected_sources.append(gate)
        if not results and not selected_sources:
            selected_sources = recurring[:1]

    def analyze_source(source: dict[str, Any]) -> dict[str, Any]:
        camera = str(source["camera_entity_id"])
        try:
            image, content_type = _fresh_security_camera_image(token, camera)
            return _save_analysis(source, image, content_type, None)
        except Exception as error:
            return {"updated": False, "camera": camera, "reason": f"Camera unavailable: {type(error).__name__}"}

    if selected_sources:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(3, len(selected_sources))) as executor:
            results.extend(executor.map(analyze_source, selected_sources))
    archive_sources = [source for source in sources if source["source_role"] in GATE_ROLES] if triggers else sources
    if archive_sources:
        # A handled live event only covers that frame. Saved gate events may
        # contain a different arrival or departure that never reached HA.
        stored_frames = _unseen_stored_security_frames(
            token, archive_sources, limit=2 if gate_covered else 4, diagnostics=homebase, events=stored_events,
        )
        for source, image, content_type, trigger in stored_frames:
            try:
                result = _save_analysis(source, image, content_type, trigger)
                results.append(result)
            except Exception as error:
                results.append({"updated": False, "camera": source["camera_entity_id"], "reason": f"Retained frame failed: {type(error).__name__}"})

    return {
        "configured": True, "updated": bool(named_people_saved or person_recordings_saved) or any(row.get("updated") for row in results),
        "movements": sum(int(row.get("movements") or 0) for row in results), "results": results,
        "homebase": homebase,
        "reason": "No recurring security camera is enabled" if not results else None,
    }


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=ROME).astimezone(timezone.utc).replace(tzinfo=None)
    end = datetime.combine(day, time.max, tzinfo=ROME).astimezone(timezone.utc).replace(tzinfo=None)
    return start, end


def _recent_recognized_sightings(selected_day: date) -> list[dict[str, Any]]:
    """Return recent named-person evidence without pretending a vehicle match is facial ID."""
    start, _ = _day_bounds(selected_day - timedelta(days=6))
    _, end = _day_bounds(selected_day)
    people = fetch_all(
        "SELECT id,person_entity,observed_label,camera_entity_id,camera_name,observation_zone,observed_at,"
        "source_kind,confidence_pct,review_status,evidence FROM worker_person_observations "
        "WHERE estate_id=%s AND observed_at BETWEEN %s AND %s "
        "AND review_status<>'rejected' AND (person_entity IS NOT NULL OR observed_label IS NOT NULL) "
        "ORDER BY observed_at DESC LIMIT 250",
        (estate_id(), start, end),
    )
    vehicles = fetch_all(
        "SELECT id,staff_person_entity,staff_name,camera_entity_id,camera_name,observation_zone,observed_at,"
        "staff_match_confidence_pct,confidence_pct,review_status,review_notes,tag_label,vehicle_type,vehicle_color,vehicle_make,vehicle_model,"
        "movement_state,license_plate,subject_category,flagged,flag_reason,evidence_id,known_vehicle_id "
        "FROM estate_vehicle_movements WHERE estate_id=%s AND observed_at BETWEEN %s AND %s "
        "AND review_status<>'rejected' AND staff_person_entity IS NOT NULL ORDER BY observed_at DESC,reviewed_at DESC,id LIMIT 250",
        (estate_id(), start, end),
    )
    sightings: list[dict[str, Any]] = []
    for row in people:
        evidence = row.get("evidence")
        if isinstance(evidence, (str, bytes)):
            try:
                evidence = json.loads(evidence)
            except (ValueError, TypeError):
                evidence = {}
        supplied = not isinstance(evidence, dict) or evidence.get("provider_confidence_available") is not False
        confidence = row.get("confidence_pct") if supplied else None
        observed = row.get("observed_at")
        if isinstance(observed, datetime):
            observed = observed.replace(tzinfo=timezone.utc).astimezone(ROME)
        sightings.append({
            "id": f"person:{row['id']}", "person_entity": row.get("person_entity"),
            "name": row.get("observed_label") or str(row.get("person_entity") or "").removeprefix("person.").replace("_", " ").title(),
            "camera_entity_id": row.get("camera_entity_id"), "camera_name": row.get("camera_name"),
            "observation_zone": row.get("observation_zone"), "observed_at": observed,
            "source_kind": row.get("source_kind"), "source_label": "Familiar-person detection",
            "confidence_pct": confidence, "review_status": row.get("review_status"),
        })
    for row in _distinct_confirmed_gate_crossings(vehicles):
        observed = row.get("observed_at")
        if isinstance(observed, datetime):
            observed = observed.replace(tzinfo=timezone.utc).astimezone(ROME)
        vehicle = " ".join(str(row.get(key) or "").strip() for key in ("vehicle_color", "vehicle_make", "vehicle_model")).strip()
        sightings.append({
            "id": f"vehicle:{row['id']}", "person_entity": row.get("staff_person_entity"),
            "name": row.get("staff_name") or str(row.get("staff_person_entity") or "").removeprefix("person.").replace("_", " ").title(),
            "camera_entity_id": row.get("camera_entity_id"), "camera_name": row.get("camera_name"),
            "observation_zone": row.get("observation_zone"), "observed_at": observed,
            "source_kind": "recognized_vehicle", "source_label": f"Recognized vehicle{f' · {vehicle}' if vehicle else ''}",
            "confidence_pct": row.get("staff_match_confidence_pct") or row.get("confidence_pct"),
            "review_status": row.get("review_status"), "movement_id": row.get("id"),
            "movement": {
                key: row.get(key) for key in (
                    "id", "camera_entity_id", "camera_name", "observation_zone", "movement_state",
                    "vehicle_type", "vehicle_color", "vehicle_make", "vehicle_model", "license_plate",
                    "staff_person_entity", "staff_name", "subject_category", "tag_label", "flagged",
                    "flag_reason", "confidence_pct", "evidence_id", "review_status", "review_notes",
                )
            } | {"observed_at": observed},
        })
    return sorted(sightings, key=lambda row: row.get("observed_at") or datetime.min.replace(tzinfo=ROME), reverse=True)


def _gate_sighting_counts(movements: list[dict[str, Any]], sources: list[dict[str, Any]]) -> dict[str, int]:
    gates = {source["camera_entity_id"] for source in sources if source.get("source_role") in GATE_ROLES}
    sightings = [
        row for row in movements
        if row.get("camera_entity_id") in gates and row.get("movement_state") in {"entry", "exit"}
        and row.get("review_status") != "rejected"
    ]
    return {
        "gate_entries": sum(row["movement_state"] == "entry" for row in sightings),
        "gate_exits": sum(row["movement_state"] == "exit" for row in sightings),
        "gate_confirmed": sum(row.get("review_status") == "confirmed" for row in sightings),
    }


def _parking_gate_candidates(sightings: list[dict[str, Any]], *, include_reviewed_identity: bool = False) -> list[dict[str, Any]]:
    """List compatible gate arrivals for review only, ordered by latest entry."""
    latest = {}
    for sighting in sightings:
        plate = _plate_pattern(_plate(sighting.get("license_plate")))
        registered = _plate_pattern(_plate(sighting.get("registered_plate")))
        reviewer = str(sighting.get("reviewed_by") or "")
        reviewed_identity = (
            include_reviewed_identity and not plate and bool(registered) and bool(reviewer)
            and not reviewer.startswith("automatic_") and reviewer != "parking_evidence_reconciliation"
            and sighting.get("review_status") == "confirmed"
        )
        if (plate and plate == registered) or reviewed_identity:
            latest.setdefault(sighting["known_vehicle_id"], sighting)

    candidates = []
    for sighting in latest.values():
        if (sighting["movement_state"] != "entry" or sighting["review_status"] != "confirmed"
                or not sighting.get("evidence_id") or sighting.get("different_visit_driver")):
            continue
        reviewer = sighting.get("reviewed_by")
        if not reviewer or (
            reviewer == "automatic_known_vehicle" and float(sighting.get("plate_confidence_pct") or 0) < 85
        ):
            continue
        candidates.append({
            "known_vehicle_id": sighting["known_vehicle_id"],
            "name": sighting["display_name"],
            "camera_name": sighting["camera_name"],
            "observed_at": sighting["observed_at"].replace(tzinfo=timezone.utc).astimezone(ROME),
            "evidence_id": sighting["evidence_id"],
        })
    return candidates[:6]


def _parking_gate_context(camera_entity_id: str, observed_at: datetime) -> list[dict[str, Any]] | None:
    sources = security_camera_sources()
    if not any(source["camera_entity_id"] == camera_entity_id and source.get("source_role") == "parking" for source in sources):
        return None
    return _verified_gate_arrivals(observed_at)


def _verified_gate_arrivals(observed_at: datetime, *, include_reviewed_identity: bool = False) -> list[dict[str, Any]]:
    sightings = fetch_all(
        "SELECT m.known_vehicle_id,m.camera_name,m.observed_at,m.movement_state,m.license_plate,m.plate_confidence_pct,"
        "m.review_status,m.reviewed_by,e.id evidence_id,k.display_name,k.license_plate registered_plate,"
        "(m.edge_event_types LIKE '%%identity_source:confirmed_gate_visit%%' "
        "AND NOT (m.staff_person_entity <=> k.person_entity)) AS different_visit_driver "
        "FROM estate_vehicle_movements m "
        "JOIN estate_security_cameras c ON c.estate_id=m.estate_id AND c.camera_entity_id=m.camera_entity_id "
        "JOIN estate_known_vehicles k ON k.estate_id=m.estate_id AND k.id=m.known_vehicle_id AND k.active=1 "
        "LEFT JOIN worker_camera_evidence e ON e.estate_id=m.estate_id AND e.id=m.evidence_id "
        "AND (e.legal_hold=1 OR e.retention_until>UTC_TIMESTAMP()) "
        "WHERE m.estate_id=%s AND m.observed_at BETWEEN %s AND %s AND m.review_status<>'rejected' "
        "AND c.source_role IN ('entry_exit','doorbell') AND c.direction_rule<>'none' "
        "AND m.movement_state IN ('entry','exit') AND k.license_plate IS NOT NULL "
        "AND (m.license_plate IS NOT NULL OR (%s AND m.review_status='confirmed')) "
        "ORDER BY m.observed_at DESC,(m.movement_state='exit') DESC,m.id LIMIT 150",
        (estate_id(), observed_at - timedelta(hours=12), observed_at, include_reviewed_identity),
    )
    return _parking_gate_candidates(sightings, include_reviewed_identity=include_reviewed_identity)


def _distinct_confirmed_gate_crossings(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Display one confirmed crossing per known vehicle and camera capture."""
    seen = set()
    distinct = []
    for row in rows:
        if (row.get("review_status") == "confirmed" and row.get("known_vehicle_id")
                and row.get("observation_zone") in {"front_gate", "rear_gate"}
                and row.get("movement_state") in {"entry", "exit"} and row.get("observed_at")):
            key = (row.get("camera_entity_id"), row["known_vehicle_id"], row["movement_state"], row["observed_at"])
            if key in seen:
                continue
            seen.add(key)
        distinct.append(row)
    return distinct


def _security_review_groups(rows: list[dict[str, Any]]) -> list[list[str]]:
    groups: dict[tuple, list[str]] = {}
    for row in rows:
        if row.get("review_status") != "unreviewed":
            continue
        key = (row["id"],)
        if (row.get("movement_state") == "parked" and row.get("known_vehicle_id")
                and not row.get("flagged") and not row.get("license_plate")
                and "identity_source:reviewed_vehicle_reference" in (row.get("edge_event_types") or [])):
            key = (row.get("camera_entity_id"), row["known_vehicle_id"])
        groups.setdefault(key, []).append(row["id"])
    return list(groups.values())


@router.get("/eufy-roster", dependencies=[Depends(authorize_admin)])
def security_eufy_roster(response: Response) -> dict:
    from .eufy_roster import eufy_roster_status

    response.headers["Cache-Control"] = "private, no-store"
    return eufy_roster_status()


@router.post("/eufy-roster/refresh", dependencies=[Depends(authorize_admin)])
def security_refresh_eufy_roster(response: Response) -> dict:
    from .eufy_roster import refresh_eufy_roster

    refresh_eufy_roster()
    return security_eufy_roster(response)


@router.put("/eufy-roster/link", dependencies=[Depends(authorize_admin)])
def security_save_eufy_roster_link(request: Request, response: Response, payload: dict[str, Any]) -> dict:
    from .eufy_roster import save_eufy_roster_link

    save_eufy_roster_link(str(payload.get("name") or ""), str(payload.get("reference") or ""),
                         str(payload["person_entity"]) if payload.get("person_entity") else None,
                         request_username(request))
    return security_eufy_roster(response)


@router.get("/dashboard", dependencies=[Depends(authorize_admin)])
def security_dashboard(response: Response, day: date | None = None) -> dict[str, Any]:
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    selected_day = day or datetime.now(ROME).date()
    start, end = _day_bounds(selected_day)
    rows = fetch_all(
        "SELECT id,camera_entity_id,camera_name,observation_zone,observed_at,movement_state,front_direction,vehicle_type,vehicle_make,vehicle_model,"
        "vehicle_color,license_plate,plate_country,plate_confidence_pct,staff_person_entity,staff_name,staff_match_confidence_pct,subject_category,"
        "known_vehicle_id,tag_label,flagged,flag_reason,confidence_pct,evidence_id,review_status,reviewed_by,reviewed_at,review_notes,edge_event_types "
        "FROM estate_vehicle_movements WHERE estate_id=%s AND observed_at BETWEEN %s AND %s ORDER BY observed_at DESC,reviewed_at DESC,id LIMIT 500",
        (estate_id(), start, end),
    )
    for row in rows:
        try:
            row["edge_event_types"] = json.loads(row.get("edge_event_types") or "[]")
        except (TypeError, ValueError):
            row["edge_event_types"] = []
        observed = row.get("observed_at")
        if isinstance(observed, datetime):
            row["observed_at"] = observed.replace(tzinfo=timezone.utc).astimezone(ROME)
    rows = _distinct_confirmed_gate_crossings(rows)
    review_groups = _security_review_groups(rows)
    gate_rows = [row for row in rows if row.get("observation_zone") in {"front_gate", "rear_gate"}
                 and row.get("review_status") != "rejected"]
    entries = sum(row.get("movement_state") == "entry" for row in gate_rows)
    exits = sum(row.get("movement_state") == "exit" for row in gate_rows)
    known = _known_vehicle_candidates()
    cameras = security_camera_sources()
    camera_catalog = _camera_catalog()
    recognized_sightings = _recent_recognized_sightings(selected_day)
    selected_sightings = [
        row for row in recognized_sightings
        if isinstance(row.get("observed_at"), datetime) and row["observed_at"].date() == selected_day
    ]
    camera_event_count = int((fetch_one(
        "SELECT COUNT(*) total FROM camera_security_events WHERE estate_id=%s AND detected_at BETWEEN %s AND %s "
        "AND event_type IN ('vehicle','recognized person','person','motion','ringing')",
        (estate_id(), start, end),
    ) or {}).get("total") or 0)
    analysis_process = fetch_one(
        "SELECT status,error_message,occurred_at FROM integration_events WHERE estate_id=%s "
        "AND integration_name='camera-awareness' ORDER BY occurred_at DESC LIMIT 1",
        (estate_id(),),
    ) or {}
    if isinstance(analysis_process.get("occurred_at"), datetime):
        analysis_process["occurred_at"] = analysis_process["occurred_at"].replace(tzinfo=timezone.utc).astimezone(ROME)
    recent_checks = fetch_all(
        "SELECT camera_entity_id,vehicle_visible,movement_count,source_kind,checked_at "
        "FROM estate_vehicle_frame_checks WHERE estate_id=%s ORDER BY checked_at DESC LIMIT 100",
        (estate_id(),),
    )
    latest_by_camera: dict[str, dict[str, Any]] = {}
    for check in recent_checks:
        camera_entity_id = str(check.get("camera_entity_id") or "")
        if camera_entity_id and camera_entity_id not in latest_by_camera:
            checked_at = check.get("checked_at")
            if isinstance(checked_at, datetime):
                check["checked_at"] = checked_at.replace(tzinfo=timezone.utc).astimezone(ROME)
            latest_by_camera[camera_entity_id] = check
    return {
        "day": selected_day.isoformat(),
        "summary": {
            "entries": entries, "exits": exits, "vehicles": len(rows),
            **_gate_sighting_counts(rows, cameras),
            "known_staff": sum(bool(row.get("staff_person_entity")) for row in rows),
            "plates": sum(bool(row.get("license_plate")) for row in rows),
            "flagged": sum(bool(row.get("flagged")) for row in rows),
            "needs_review": len(review_groups),
            "known_vehicles": len(known),
            "known_flagged": sum(bool(row.get("flagged")) for row in known),
            "known_observations": sum(int(row.get("confirmed_observations") or 0) for row in known),
            "recognized_people": len({row.get("person_entity") or row.get("name") for row in selected_sightings}),
            "recognized_sightings": len(selected_sightings),
            "recent_recognized_people": len({row.get("person_entity") or row.get("name") for row in recognized_sightings}),
            "recent_recognized_sightings": len(recognized_sightings),
            "camera_events": camera_event_count,
        },
        "movements": rows, "review_groups": review_groups, "cameras": cameras, "camera_catalog": camera_catalog,
        "recent_recognized_sightings": recognized_sightings,
        "camera_audit": _camera_configuration_audit(cameras, camera_catalog),
        "camera_checks": list(latest_by_camera.values()),
        "analysis_process": analysis_process,
        "known_vehicles": known,
        "staff": _staff_candidates(),
        "policy": "Security evidence is administrator-only and retention-limited. Tags support estate auditing; payroll remains separately approved.",
    }


@router.put("/cameras", dependencies=[Depends(authorize_admin)])
def save_security_cameras(payload: dict[str, Any], request: Request) -> dict[str, Any]:
    values = payload.get("cameras")
    if not isinstance(values, list) or len(values) > 32:
        raise HTTPException(422, "Provide a list of no more than 32 cameras")
    cleaned = []
    for index, item in enumerate(values):
        if not isinstance(item, dict):
            continue
        entity_id = str(item.get("camera_entity_id") or "").strip()
        if not entity_id.startswith("camera."):
            continue
        role = str(item.get("source_role") or "supporting")
        rule = str(item.get("direction_rule") or "none")
        cleaned.append({
            "camera_entity_id": entity_id[:255],
            "display_name": str(item.get("display_name") or canonical_camera_name(entity_id))[:180],
            "source_role": role if role in SOURCE_ROLES else "supporting",
            "direction_rule": rule if rule in DIRECTION_RULES else "none",
            "enabled": bool(item.get("enabled", True)), "always_analyze": bool(item.get("always_analyze")),
            "sort_order": index * 10,
        })
    with transaction() as (_, cursor):
        keep = [row["camera_entity_id"] for row in cleaned]
        if keep:
            placeholders = ",".join(["%s"] * len(keep))
            cursor.execute(
                f"DELETE FROM estate_security_cameras WHERE estate_id=%s AND camera_entity_id NOT IN ({placeholders})",
                (estate_id(), *keep),
            )
        else:
            cursor.execute("DELETE FROM estate_security_cameras WHERE estate_id=%s", (estate_id(),))
        for row in cleaned:
            cursor.execute(
                "INSERT INTO estate_security_cameras (id,estate_id,camera_entity_id,display_name,source_role,direction_rule,enabled,always_analyze,sort_order) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE display_name=VALUES(display_name),source_role=VALUES(source_role),"
                "direction_rule=VALUES(direction_rule),enabled=VALUES(enabled),always_analyze=VALUES(always_analyze),sort_order=VALUES(sort_order)",
                (str(uuid4()), estate_id(), row["camera_entity_id"], row["display_name"], row["source_role"], row["direction_rule"],
                 row["enabled"], row["always_analyze"], row["sort_order"]),
            )
        audit(cursor, "update", "estate_security_cameras", "camera-list", {"count": len(cleaned)}, request_username(request))
    return {"saved": True, "cameras": security_camera_sources()}


@router.post("/scan", dependencies=[Depends(authorize_admin)])
def scan_security_camera(request: Request) -> dict[str, Any]:
    result = refresh_estate_vehicle_security(force=True, all_recurring=True)
    result["plate_learning"] = _backfill_recent_plate_evidence()
    with transaction() as (_, cursor):
        audit(cursor, "run", "estate_vehicle_security", "manual", result, request_username(request))
    return result


_REVIEW_CAPTURE_SQL = (
    "SELECT f.evidence_id, f.frame_sha256 FROM worker_camera_evidence e "
    "JOIN estate_vehicle_frame_checks f ON f.estate_id=e.estate_id AND f.camera_entity_id=e.camera_entity_id "
    "AND f.evidence_id=e.id WHERE e.estate_id=%s AND e.camera_entity_id=%s AND e.captured_at=%s "
    "AND SHA2(CONCAT(f.camera_entity_id,'|',f.frame_sha256,'|',%s),256)=%s LIMIT 1"
)


def _review_capture_params(estate: str, row: dict[str, Any]) -> tuple:
    return estate, row["camera_entity_id"], row["observed_at"], row["vehicle_index"], row["source_key"]


def _other_vehicles_in_frame(row: dict[str, Any], frame_digest: str | None = None) -> list[dict[str, Any]]:
    """Return separately detected vehicles from this camera capture."""
    params = (estate_id(), row["camera_entity_id"], row["observed_at"])
    frame_filter = ""
    if frame_digest:
        frame_filter = "AND source_key=SHA2(CONCAT(camera_entity_id,'|',%s,'|',vehicle_index),256) "
        params += (frame_digest,)
    vehicles = fetch_all(
        "SELECT id,vehicle_index,evidence_id,vehicle_make,vehicle_model,vehicle_color,vehicle_type,"
        "movement_state,license_plate,subject_category,staff_person_entity,staff_name,known_vehicle_id,tag_label,"
        "flagged,flag_reason,review_status,review_notes FROM estate_vehicle_movements "
        f"WHERE estate_id=%s AND camera_entity_id=%s AND observed_at=%s {frame_filter}ORDER BY vehicle_index LIMIT 13",
        params,
    )
    # Each analysis assigns consecutive indexes. Repeated indexes can indicate
    # two separate images imported with the same event timestamp.
    indexes = [item["vehicle_index"] for item in vehicles]
    if len(vehicles) > 12 or (not frame_digest and indexes != list(range(len(vehicles)))):
        return []
    if not any(item["id"] == row["id"] for item in vehicles):
        return []
    return [item for item in vehicles if item["id"] != row["id"]]


@router.get("/movements/{movement_id}", dependencies=[Depends(authorize_admin)])
def get_vehicle_movement(movement_id: str) -> dict[str, Any]:
    """Load one complete movement so a seven-day sighting can always be reviewed."""
    row = fetch_one(
        "SELECT id,source_key,vehicle_index,camera_entity_id,camera_name,observation_zone,observed_at,movement_state,front_direction,vehicle_type,vehicle_make,vehicle_model,"
        "vehicle_color,license_plate,plate_country,plate_confidence_pct,staff_person_entity,staff_name,staff_match_confidence_pct,subject_category,"
        "known_vehicle_id,tag_label,flagged,flag_reason,confidence_pct,evidence_id,review_status,reviewed_by,reviewed_at,review_notes,edge_event_types,"
        "(SELECT plate.plate_pattern FROM estate_vehicle_plate_reads plate WHERE plate.estate_id=movement.estate_id AND plate.source_key=movement.source_key "
        "ORDER BY plate.confidence_pct DESC,plate.observed_at DESC LIMIT 1) partial_plate_pattern,"
        "(SELECT plate.confidence_pct FROM estate_vehicle_plate_reads plate WHERE plate.estate_id=movement.estate_id AND plate.source_key=movement.source_key "
        "ORDER BY plate.confidence_pct DESC,plate.observed_at DESC LIMIT 1) partial_plate_confidence_pct,"
        "(SELECT plate.vehicle_identity_key FROM estate_vehicle_plate_reads plate WHERE plate.estate_id=movement.estate_id AND plate.source_key=movement.source_key "
        "ORDER BY plate.confidence_pct DESC,plate.observed_at DESC LIMIT 1) plate_identity_key "
        "FROM estate_vehicle_movements movement WHERE estate_id=%s AND id=%s",
        (estate_id(), movement_id),
    )
    if not row:
        raise HTTPException(404, "Vehicle observation not found")
    try:
        row["edge_event_types"] = json.loads(row.get("edge_event_types") or "[]")
    except (TypeError, ValueError):
        row["edge_event_types"] = []
    identity_key = str(row.pop("plate_identity_key", "") or "")
    if identity_key:
        pattern_rows = fetch_all(
            "SELECT plate_pattern,confidence_pct FROM estate_vehicle_plate_reads WHERE estate_id=%s AND vehicle_identity_key=%s "
            "AND plate_pattern IS NOT NULL AND observed_at>=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 180 DAY) "
            "ORDER BY confidence_pct DESC,observed_at DESC LIMIT 24",
            (estate_id(), identity_key),
        )
        combined = _combine_plate_patterns([item.get("plate_pattern") for item in pattern_rows])
        if combined:
            row["partial_plate_pattern"] = combined
            row["partial_plate_confidence_pct"] = max(
                (float(item.get("confidence_pct") or 0) for item in pattern_rows), default=0,
            )
            row["plate_evidence_views"] = len(pattern_rows)
    row.setdefault("plate_evidence_views", 1 if row.get("partial_plate_pattern") else 0)
    observed = row.get("observed_at")
    if isinstance(observed, datetime):
        capture = fetch_one(_REVIEW_CAPTURE_SQL, _review_capture_params(estate_id(), row))
        if capture:
            row["frame_evidence_id"] = capture["evidence_id"]
        row["other_vehicles"] = _other_vehicles_in_frame(row, (capture or {}).get("frame_sha256"))
        row["observed_at"] = observed.replace(tzinfo=timezone.utc).astimezone(ROME)
        gate_context = _parking_gate_context(str(row["camera_entity_id"]), observed)
        if gate_context is not None:
            row["gate_candidates"] = gate_context
    if _eligible_phone_review(row, datetime.now(timezone.utc)):
        row["phone_presence_people"] = sorted(_review_phone_targets())
    row.pop("source_key", None)
    return row


def _review_registered_vehicle(
    known: list[dict[str, Any]], row: dict[str, Any], requested: str | None,
    person_entity: str | None, plate: str | None,
) -> dict[str, Any] | None:
    selected = next((vehicle for vehicle in known if str(vehicle["id"]) == requested), None)
    if requested and not selected:
        raise HTTPException(422, "Choose an active known vehicle")
    key = _review_plate_key(plate)
    plate_matches = [vehicle for vehicle in known if key and key == _review_plate_key(vehicle.get("license_plate"))]
    if selected:
        if plate_matches and all(vehicle["id"] != selected["id"] for vehicle in plate_matches):
            raise HTTPException(422, "This plate already belongs to another known vehicle. Select that vehicle or correct the plate.")
        return selected
    if len(plate_matches) == 1:
        return plate_matches[0]
    if len(plate_matches) > 1:
        raise HTTPException(422, "This plate matches multiple known vehicles. Select the verified record.")
    signature = _appearance_signature(row.get("vehicle_make"), row.get("vehicle_model"), row.get("vehicle_color"))
    if not signature or not person_entity:
        return None
    appearance_matches = [vehicle for vehicle in known if vehicle.get("person_entity") == person_entity
                          and signature == _appearance_signature(vehicle.get("vehicle_make"), vehicle.get("vehicle_model"), vehicle.get("vehicle_color"))]
    if not appearance_matches:
        return None
    plated = [vehicle for vehicle in appearance_matches if vehicle.get("license_plate")]
    if plated and plate:
        raise HTTPException(422, "A vehicle with this staff member, make, model and color already exists. Select the known vehicle to review the plate difference.")
    candidates = plated or appearance_matches
    if len(candidates) != 1:
        raise HTTPException(422, "More than one known vehicle matches this sighting. Select the verified record.")
    return candidates[0]


GPS_REVIEW_WINDOW = timedelta(minutes=30)


def _review_phone_targets() -> dict[str, tuple[str, str]]:
    from ..intelligence import home_assistant_local_only_user_ids
    from .display_presence import _configured_phone_trackers

    blocked = home_assistant_local_only_user_ids()
    hidden = {entity for entity, profile in people_profiles().items()
              if isinstance(profile, dict) and profile.get("ha_user_id") in blocked}
    trackers = _configured_phone_trackers("presence_gps_phone_trackers", hidden)
    notifications = _configured_phone_trackers("presence_gps_notify_entities", hidden, "notify")
    return {entity: (trackers[entity], target) for entity, target in notifications.items()
            if entity in trackers and list(notifications.values()).count(target) == 1}


def _eligible_phone_review(row: dict[str, Any], now: datetime) -> bool:
    from .display_presence import _utc

    observed = _utc(row.get("observed_at"))
    return bool(observed and timedelta(0) <= now - observed <= GPS_REVIEW_WINDOW
                and row.get("observation_zone") in {"front_gate", "rear_gate"}
                and row.get("evidence_id") and row.get("review_status") != "rejected")


def _phone_review_position(tracker: str, earliest: datetime, now: datetime) -> dict[str, Any]:
    from ..intelligence import _ha_get
    from .display_presence import _gps_position

    states = {row["entity_id"]: row for row in _ha_get("/states") or []
              if row.get("entity_id") in {tracker, "zone.home", "sensor.uptime"}}
    zone = (states.get("zone.home") or {}).get("attributes") or {}
    position = _gps_position(now, states.get(tracker) or {}, zone, uptime=states.get("sensor.uptime"))
    if position and position[1] >= earliest:
        return {"status": position[0], "checked_at": position[1].isoformat()}
    return {"status": "waiting"}


def _phone_review_context(movement_id: str, person: str, now: datetime) -> tuple[str, str, datetime]:
    from .display_presence import _utc

    row = fetch_one(
        "SELECT observed_at,observation_zone,evidence_id,review_status FROM estate_vehicle_movements WHERE estate_id=%s AND id=%s",
        (estate_id(), movement_id),
    )
    if not row or not _eligible_phone_review(row, now):
        raise HTTPException(409, "Phone verification is available for recent retained gate sightings.")
    targets = _review_phone_targets()
    if person not in targets:
        raise HTTPException(422, "The selected person has no verified phone target.")
    tracker, target = targets[person]
    return tracker, target, _utc(row["observed_at"])


@router.get("/movements/{movement_id}/phone-presence", dependencies=[Depends(authorize_admin)])
def review_phone_presence(movement_id: str, person_entity: str, response: Response) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    tracker, _, observed = _phone_review_context(movement_id, person_entity, now)
    response.headers["Cache-Control"] = "private, no-store"
    return _phone_review_position(tracker, observed, now)


@router.post("/movements/{movement_id}/phone-presence", dependencies=[Depends(authorize_admin)])
def request_review_phone_presence(movement_id: str, payload: dict[str, Any], request: Request) -> dict[str, Any]:

    person = str(payload.get("person_entity") or "")
    now = datetime.now(timezone.utc)
    tracker, target, observed = _phone_review_context(movement_id, person, now)
    position = _phone_review_position(tracker, observed, now)
    if position["status"] != "waiting":
        return position
    request_linked_phone_fix(person, target, request, {"movement_id": movement_id})
    return {"status": "waiting"}


def request_linked_phone_fix(person: str, target: str, request: Request, evidence: dict[str, Any]) -> bool:
    """Use one audited cooldown for all location requests to the same phone."""
    from ..intelligence import _ha_post

    estate = estate_id()
    with transaction() as (_, cursor):
        cursor.execute("SELECT id FROM estates WHERE id=%s FOR UPDATE", (estate,))
        cursor.fetchone()
        cursor.execute(
            "SELECT id FROM audit_events WHERE estate_id=%s AND action='request_phone_presence' "
            "AND entity_type='phone_presence' AND entity_id=%s AND occurred_at>=NOW(6)-INTERVAL 15 MINUTE LIMIT 1",
            (estate, person),
        )
        if cursor.fetchone():
            return False
        audit(cursor, "request_phone_presence", "phone_presence", person, evidence,
              request_username(request))
    try:
        result = _ha_post("/services/notify/send_message",
                          {"entity_id": target, "message": "request_location_update"}, timeout=8)
    except (OSError, ValueError):
        raise HTTPException(503, "Home Assistant could not send the phone request.") from None
    if result is None:
        raise HTTPException(503, "Home Assistant could not send the phone request.")
    return True


def _confirm_gate_visit(
    movement_id: str, payload: dict[str, Any], movement: str, category: str,
    person_entity: str | None, staff: dict[str, Any] | None, review_actor: str,
) -> dict[str, Any]:
    estate = estate_id()
    with transaction() as (_, cursor):
        cursor.execute(
            "SELECT * FROM estate_vehicle_movements WHERE estate_id=%s AND id=%s FOR UPDATE",
            (estate, movement_id),
        )
        current = cursor.fetchone()
        if not current:
            raise HTTPException(404, "Vehicle movement not found")
        if (movement not in {"entry", "exit"}
                or current["observation_zone"] not in {"front_gate", "rear_gate"}
                or not current.get("evidence_id") or not staff):
            raise HTTPException(422, "Choose a person and an entry or exit for this gate frame.")
        try:
            tags = json.loads(current.get("edge_event_types") or "[]")
        except (TypeError, ValueError):
            tags = []
        tags = tags if isinstance(tags, list) else []
        selected_id = str(payload.get("known_vehicle_id") or "").strip() or None
        if selected_id:
            cursor.execute(
                "SELECT id FROM estate_known_vehicles WHERE estate_id=%s AND id=%s AND active=1",
                (estate, selected_id),
            )
            if not cursor.fetchone():
                raise HTTPException(422, "Choose an active known vehicle or leave it blank.")
        cursor.execute(
            "UPDATE estate_vehicle_movements SET movement_state=%s,staff_person_entity=%s,staff_name=%s,"
            "known_vehicle_id=%s,subject_category=%s,edge_event_types=%s,review_status='confirmed',"
            "reviewed_by=%s,reviewed_at=NOW(6),review_notes=%s WHERE estate_id=%s AND id=%s",
            (movement, person_entity, str(staff.get("name") or "")[:180] or None,
             selected_id, category, json.dumps(tags if GATE_VISIT_REVIEW in tags else [*tags, GATE_VISIT_REVIEW]),
             review_actor, str(payload.get("review_notes") or "")[:1000] or None, estate, movement_id),
        )
        audit(cursor, "review", "estate_vehicle_movement", movement_id,
              {"status": "confirmed", "scope": "gate_visit"}, review_actor)

    extend_evidence_review(str(current["evidence_id"]), "confirmed")
    return {"saved": True, "id": movement_id, "known_vehicle_id": selected_id, "visit_only": True}


@router.patch("/movements/{movement_id}", dependencies=[Depends(authorize_admin)])
def update_vehicle_movement(movement_id: str, payload: dict[str, Any], request: Request) -> dict[str, Any]:
    review_status = str(payload.get("review_status") or "unreviewed")
    if review_status not in {"unreviewed", "confirmed", "rejected"}:
        raise HTTPException(422, "Invalid review status")
    movement = str(payload.get("movement_state") or "unknown")
    category = str(payload.get("subject_category") or "unknown")
    if movement not in MOVEMENTS or category not in SUBJECT_CATEGORIES:
        raise HTTPException(422, "Invalid movement or category")
    person_entity = str(payload.get("staff_person_entity") or "").strip()[:255] or None
    plate = _plate(payload.get("license_plate"))
    tag_label = str(payload.get("tag_label") or "")[:180] or None
    staff_candidates = {row["person_entity"]: row for row in _staff_candidates()}
    review_actor = request_username(request)
    if payload.get("confirm_visit_only") is True:
        if review_status != "confirmed":
            raise HTTPException(422, "Choose Confirm to save this gate visit.")
        return _confirm_gate_visit(movement_id, payload, movement, category, person_entity,
                                   staff_candidates.get(person_entity or ""), review_actor)
    estate = estate_id()
    plate_disputed = False
    with transaction() as (_, cursor):
        # Serialize review-time registry matching and record creation for this estate.
        cursor.execute("SELECT id FROM estates WHERE id=%s FOR UPDATE", (estate,))
        cursor.fetchone()
        cursor.execute("SELECT * FROM estate_vehicle_movements WHERE estate_id=%s AND id=%s FOR UPDATE", (estate, movement_id))
        current = cursor.fetchone()
        if not current:
            raise HTTPException(404, "Vehicle movement not found")
        known_vehicle_id = current.get("known_vehicle_id")
        if "known_vehicle_id" in payload:
            known_vehicle_id = str(payload.get("known_vehicle_id") or "").strip() or None
        cursor.execute(
            "SELECT id,display_name,license_plate,person_entity,person_name,subject_category,vehicle_make,vehicle_model,vehicle_color "
            "FROM estate_known_vehicles WHERE estate_id=%s AND active=1",
            (estate,),
        )
        known = cursor.fetchall()
        selected = _review_registered_vehicle(
            known, current, known_vehicle_id, person_entity,
            plate if review_status == "confirmed" and payload.get("confirm_vehicle_only") is not True else None,
        ) if known_vehicle_id or review_status == "confirmed" else None
        if payload.get("confirm_vehicle_only") is True and (not selected or not known_vehicle_id):
            raise HTTPException(422, "Select a known vehicle before confirming the vehicle only.")
        if selected:
            known_vehicle_id = str(selected["id"])
            registered_plate = _review_plate_key(selected.get("license_plate"))
            if review_status == "confirmed":
                if registered_plate and plate and registered_plate != _review_plate_key(plate):
                    if payload.get("confirm_vehicle_only") is not True:
                        raise HTTPException(422, "The sighting plate differs from the registered plate. Correct the reading or confirm the vehicle only.")
                    plate_disputed = True
                    plate = None
                if selected.get("person_entity") and person_entity and person_entity != selected["person_entity"]:
                    raise HTTPException(422, "The selected known vehicle is linked to a different person")
                person_entity = selected.get("person_entity") or person_entity
                tag_label = selected.get("display_name") or tag_label
                category = str(selected.get("subject_category") or category)
            elif current.get("review_status") == "unreviewed" and not current.get("staff_person_entity"):
                person_entity = None
        if review_status == "confirmed" and selected and current.get("observation_zone") == "main_parking":
            cursor.execute(_REVIEW_CAPTURE_SQL, _review_capture_params(estate, current))
            capture = cursor.fetchone()
            if capture:
                cursor.execute(
                    "SELECT id FROM estate_vehicle_movements WHERE estate_id=%s AND camera_entity_id=%s "
                    "AND observed_at=%s AND known_vehicle_id=%s AND review_status='confirmed' AND id<>%s "
                    "AND source_key=SHA2(CONCAT(camera_entity_id,'|',%s,'|',vehicle_index),256) LIMIT 1",
                    (estate, current["camera_entity_id"], current["observed_at"], known_vehicle_id,
                     movement_id, capture["frame_sha256"]),
                )
                if cursor.fetchone():
                    raise HTTPException(409, "This vehicle is already confirmed on another detection in this frame. Review that detection first.")
        staff = staff_candidates.get(person_entity or "")
        cursor.execute(
            "UPDATE estate_vehicle_movements SET movement_state=%s,license_plate=%s,"
            "plate_confidence_pct=CASE WHEN %s THEN 0 ELSE plate_confidence_pct END,"
            "staff_person_entity=%s,staff_name=%s,subject_category=%s,"
            "tag_label=%s,flagged=%s,flag_reason=%s,review_status=%s,reviewed_by=%s,reviewed_at=NOW(6),review_notes=%s,known_vehicle_id=%s WHERE estate_id=%s AND id=%s",
            (movement, plate, plate_disputed, person_entity, str((staff or {}).get("name") or (selected or {}).get("person_name") or "")[:180] or None, category,
             tag_label, bool(payload.get("flagged")),
             str(payload.get("flag_reason") or "")[:500] or None, review_status, review_actor,
             str(payload.get("review_notes") or "")[:1000] or None, known_vehicle_id, estate, movement_id),
        )
        if review_status == "confirmed":
            identity_basis = _known_vehicle_identity_basis(
                plate, person_entity, current.get("vehicle_color"), current.get("vehicle_make"),
                current.get("vehicle_model"), current.get("vehicle_type"),
            )
            display_name = tag_label or str((staff or {}).get("name") or "").strip() or " ".join(
                str(current.get(key) or "").strip() for key in ("vehicle_color", "vehicle_make", "vehicle_model")
            ).strip() or "Known vehicle"
            grouped_tag = re.search(
                r"\b(?:[2-9]|[1-9][0-9]+|two|three|multiple)\s+(?:cars|vehicles)\b",
                tag_label or "", re.IGNORECASE,
            )
            staff_already_registered = any(vehicle.get("person_entity") == person_entity for vehicle in known)
            can_register = identity_basis and not grouped_tag and (plate or not staff_already_registered)
            observation_increment = 0 if current.get("review_status") == "confirmed" else 1
            if selected:
                cursor.execute(
                    "UPDATE estate_known_vehicles SET license_plate=COALESCE(license_plate,%s),"
                    "flagged=%s,flag_reason=%s,confirmed_observations=confirmed_observations+%s,"
                    "first_seen_at=LEAST(COALESCE(first_seen_at,%s),%s),last_seen_at=GREATEST(COALESCE(last_seen_at,%s),%s) "
                    "WHERE estate_id=%s AND id=%s",
                    (plate, bool(payload.get("flagged")), str(payload.get("flag_reason") or "")[:500] or None,
                     observation_increment, current.get("observed_at"), current.get("observed_at"),
                     current.get("observed_at"), current.get("observed_at"), estate_id(), known_vehicle_id),
                )
            elif can_register:
                identity_key = hashlib.sha256(identity_basis.encode()).hexdigest()
                known_vehicle_id = str(uuid4())
                cursor.execute(
                    "INSERT INTO estate_known_vehicles (id,estate_id,identity_key,display_name,vehicle_type,vehicle_make,vehicle_model,vehicle_color,"
                    "license_plate,plate_country,person_entity,person_name,subject_category,flagged,flag_reason,notes,first_seen_at,last_seen_at) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                    "ON DUPLICATE KEY UPDATE display_name=VALUES(display_name),vehicle_type=COALESCE(VALUES(vehicle_type),vehicle_type),"
                    "vehicle_make=COALESCE(VALUES(vehicle_make),vehicle_make),vehicle_model=COALESCE(VALUES(vehicle_model),vehicle_model),"
                    "vehicle_color=COALESCE(VALUES(vehicle_color),vehicle_color),license_plate=COALESCE(VALUES(license_plate),license_plate),"
                    "plate_country=COALESCE(VALUES(plate_country),plate_country),person_entity=COALESCE(VALUES(person_entity),person_entity),"
                    "person_name=COALESCE(VALUES(person_name),person_name),subject_category=VALUES(subject_category),flagged=VALUES(flagged),"
                    "flag_reason=VALUES(flag_reason),notes=COALESCE(VALUES(notes),notes),confirmed_observations=confirmed_observations+%s,"
                    "first_seen_at=LEAST(COALESCE(first_seen_at,VALUES(first_seen_at)),VALUES(first_seen_at)),last_seen_at=GREATEST(COALESCE(last_seen_at,VALUES(last_seen_at)),VALUES(last_seen_at)),active=1",
                    (known_vehicle_id, estate_id(), identity_key, display_name[:180], current.get("vehicle_type"), current.get("vehicle_make"),
                     current.get("vehicle_model"), current.get("vehicle_color"), plate, current.get("plate_country"), person_entity,
                     str((staff or {}).get("name") or "")[:180] or None, category, bool(payload.get("flagged")),
                     str(payload.get("flag_reason") or "")[:500] or None, str(payload.get("review_notes") or "")[:1000] or None,
                     current.get("observed_at"), current.get("observed_at"), observation_increment),
                )
                cursor.execute("SELECT id FROM estate_known_vehicles WHERE estate_id=%s AND identity_key=%s", (estate_id(), identity_key))
                saved_known = cursor.fetchone()
                if saved_known:
                    known_vehicle_id = str(saved_known["id"])
                    cursor.execute("UPDATE estate_vehicle_movements SET known_vehicle_id=%s WHERE estate_id=%s AND id=%s", (known_vehicle_id, estate_id(), movement_id))
        audit(cursor, "review", "estate_vehicle_movement", movement_id, {"status": review_status, "category": category, "flagged": bool(payload.get("flagged")), "plate_disputed": plate_disputed}, review_actor)
    if current.get("evidence_id"):
        extend_evidence_review(str(current["evidence_id"]), review_status)
    return {"saved": True, "id": movement_id, "known_vehicle_id": known_vehicle_id, "plate_disputed": plate_disputed}


@router.delete("/known-vehicles/{vehicle_id}", dependencies=[Depends(authorize_admin)])
def archive_known_vehicle(vehicle_id: str, request: Request) -> dict[str, Any]:
    with transaction() as (_, cursor):
        changed = cursor.execute(
            "UPDATE estate_known_vehicles SET active=0 WHERE estate_id=%s AND id=%s", (estate_id(), vehicle_id),
        )
        if not changed:
            raise HTTPException(404, "Known vehicle not found")
        audit(cursor, "archive", "estate_known_vehicle", vehicle_id, {}, request_username(request))
    return {"saved": True, "id": vehicle_id, "active": False}
