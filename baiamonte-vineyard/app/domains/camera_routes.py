from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse, StreamingResponse

from ..access import authorize, authorize_admin, authorize_write, request_username
from ..config import get_settings
from ..db import fetch_all, transaction
from ..ha_auth import home_assistant_token
from ..intelligence import CISTERN_SNAPSHOT_PATH, _capture_rtsp_frame, _ha_get, _ha_post, current_cistern_camera_entity
from ..service import estate_id
from .camera_naming import canonical_camera_name
from .worker_evidence_archive import read_camera_evidence
from .vineyard_visual import SNAPSHOT_PATH as VINEYARD_VISUAL_SNAPSHOT_PATH


router = APIRouter(prefix="/api/v1/cameras", tags=["cameras"])
snapshot_router = APIRouter(tags=["camera snapshots"])

DETECTION_SUFFIXES = {
    "motion": "motion_detected",
    "person": "person_detected",
    "recognized person": "identity_person_detected",
    "unrecognized person": "stranger_person_detected",
    "vehicle": "vehicle_detected",
    "pet": "pet_detected",
    "dog": "dog_detected",
    "dog licking": "dog_lick_detected",
    "dog waste": "dog_poop_detected",
    "sound": "sound_detected",
    "crying": "crying_detected",
    "ringing": "ringing",
}
CONTROL_SUFFIXES = {
    "camera_enabled": "camera_enabled",
    "light": "light",
    "motion_detection": "motion_detection",
    "motion_tracking": "motion_tracking",
    "auto_nightvision": "auto_nightvision",
    "audio_recording": "audio_recording",
}
SENSOR_SUFFIXES = {
    "battery": "battery",
    "charging": "charging_status",
    "wifi": "wifi_rssi",
    "stream": "stream_status",
    "person_name": "person_name",
}
PTZ_DIRECTIONS = {"up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT", "rotate360": "ROTATE360"}
_image_cache: dict[str, tuple[float, bytes, str]] = {}
CAMERA_IMAGE_CACHE_DIR = Path(os.environ.get("CAMERA_IMAGE_CACHE_DIR", "/data/tv-camera-cache"))


def _saved_image_path(entity_id: str) -> Path:
    safe_name = re.sub(r"[^a-z0-9_.-]", "_", entity_id.casefold())
    return CAMERA_IMAGE_CACHE_DIR / f"{safe_name}.image"


def _image_media_type(content: bytes, declared: str | None = None) -> str | None:
    """Accept only real image payloads before they can replace last-good evidence."""
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return "image/webp"
    if declared and declared.casefold().startswith("image/") and len(content) >= 512:
        return declared.split(";", 1)[0].strip()
    return None


def _saved_image(entity_id: str) -> tuple[bytes, str, int] | None:
    path = _saved_image_path(entity_id)
    try:
        content = path.read_bytes()
        media_type = _image_media_type(content)
        if not media_type:
            return None
        return content, media_type, max(0, int(time.time() - path.stat().st_mtime))
    except OSError:
        return None


def _remember_image(entity_id: str, content: bytes) -> None:
    """Atomically preserve the last verified frame across app restarts."""
    target = _saved_image_path(entity_id)
    temporary = target.with_suffix(target.suffix + ".tmp")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_bytes(content)
        temporary.replace(target)
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


@snapshot_router.get("/api/v1/cistern/snapshot", dependencies=[Depends(authorize)])
def cistern_snapshot() -> Response:
    if not CISTERN_SNAPSHOT_PATH.is_file():
        raise HTTPException(status_code=404, detail="No cistern camera finding has been captured yet")
    media_type = "image/jpeg"
    try:
        media_type = str(
            json.loads(CISTERN_SNAPSHOT_PATH.with_suffix(".json").read_text(encoding="utf-8")).get("media_type")
            or media_type
        )
    except (OSError, ValueError, TypeError):
        pass
    return FileResponse(CISTERN_SNAPSHOT_PATH, media_type=media_type, headers={"Cache-Control": "private, max-age=300"})


@router.get("/vineyard-north/visual-watch/snapshot", dependencies=[Depends(authorize)])
def vineyard_visual_snapshot() -> Response:
    if not VINEYARD_VISUAL_SNAPSHOT_PATH.is_file():
        raise HTTPException(status_code=404, detail="No Vineyard North observation has been captured yet")
    return FileResponse(
        VINEYARD_VISUAL_SNAPSHOT_PATH,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=900"},
    )


def _event_time(value: Any) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
        return parsed
    except (TypeError, ValueError):
        return datetime.utcnow()


def _event_source_key(camera: dict[str, Any], event_type: str, detected_at: datetime) -> str:
    raw = f"{camera['entity_id']}|{event_type}|{detected_at.isoformat(timespec='seconds')}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _state_on(row: dict[str, Any] | None) -> bool:
    return str((row or {}).get("state") or "").casefold() in {"on", "true", "detected", "ringing"}


def _entity(index: dict[str, dict[str, Any]], domain: str, base: str, suffix: str) -> dict[str, Any] | None:
    return index.get(f"{domain}.{base}_{suffix}")


def _related_entity(
    index: dict[str, dict[str, Any]],
    domain: str,
    base: str,
    suffix: str,
    device_key: str | None,
) -> dict[str, Any] | None:
    """Resolve a related entity by stable device key, with legacy ID fallback."""
    if device_key:
        candidates = [
            row for entity_id, row in index.items()
            if entity_id.startswith(f"{domain}.")
            and str((row.get("attributes") or {}).get("baiamonte_device_key") or "") == device_key
        ]
        exact_property = next(
            (
                row for row in candidates
                if str((row.get("attributes") or {}).get("baiamonte_property") or "").casefold()
                == suffix.casefold()
            ),
            None,
        )
        if exact_property:
            return exact_property
        suffix_match = next(
            (row for row in candidates if str(row.get("entity_id") or "").endswith(f"_{suffix}")),
            None,
        )
        if suffix_match:
            return suffix_match
    return _entity(index, domain, base, suffix)


def _area(name: str) -> str:
    value = name.casefold()
    if any(word in value for word in ("gate", "entrance", "driveway", "parking", "road")):
        return "access"
    if any(word in value for word in ("vineyard", "etna", "fox", "giangreco")):
        return "vineyard"
    if any(word in value for word in ("cistern", "solar", "generator", "kitchen", "palmento", "bbq")):
        return "buildings"
    return "estate"


def _capabilities(camera: dict[str, Any]) -> dict[str, bool]:
    attrs = camera.get("attributes") or {}
    raw = attrs.get("capabilities") if isinstance(attrs.get("capabilities"), dict) else {}
    return {
        "streaming": bool(raw.get("streaming")),
        "rtsp": bool(raw.get("rtsp")),
        "ptz": bool(raw.get("ptz")),
        "rotate_360": bool(raw.get("rotate_360")),
        "presets": bool(raw.get("presets")),
        "save_presets": bool(raw.get("save_presets")),
        "delete_presets": bool(raw.get("delete_presets")),
        "calibrate": bool(raw.get("calibrate")),
        "quick_response": bool(raw.get("quick_response")),
    }


def _recognized_person_name(value: Any) -> str | None:
    """Keep real Eufy familiar-person labels and discard idle/unknown sentinels."""
    label = re.sub(r"\s+", " ", str(value or "").replace("_", " ").replace("-", " ")).strip()
    if label.casefold() in {"", "none", "no person", "unknown", "unavailable", "not detected", "not recognized"}:
        return None
    return label


def _camera_row(camera: dict[str, Any], index: dict[str, dict[str, Any]]) -> dict[str, Any]:
    entity_id = str(camera.get("entity_id") or "")
    base = entity_id.partition(".")[2]
    attrs = camera.get("attributes") or {}
    device_key = str(attrs.get("baiamonte_device_key") or "") or None
    detections: dict[str, dict[str, Any]] = {}
    for key, suffix in DETECTION_SUFFIXES.items():
        related = _related_entity(index, "binary_sensor", base, suffix, device_key)
        detections[key] = {
            "active": _state_on(related),
            "last_changed": (related or {}).get("last_changed"),
        }
    battery_low = _related_entity(index, "binary_sensor", base, "battery_low", device_key)
    connected = _related_entity(index, "binary_sensor", base, "connected", device_key)
    sensor_entities = {
        key: _related_entity(index, "sensor", base, suffix, device_key) or {}
        for key, suffix in SENSOR_SUFFIXES.items()
    }
    sensors = {key: value.get("state") for key, value in sensor_entities.items()}
    controls: dict[str, dict[str, Any]] = {}
    for key, suffix in CONTROL_SUFFIXES.items():
        related = _related_entity(index, "switch", base, suffix, device_key)
        controls[key] = {
            "available": bool(related and related.get("state") not in {"unavailable", "unknown"}),
            "on": _state_on(related),
            "entity_id": (related or {}).get("entity_id"),
        }
    event_image = _related_entity(index, "image", base, "camera", device_key) or index.get(f"image.{base}_event_image")
    camera_available = camera.get("state") not in {"unavailable", "unknown"}
    connected_state = str((connected or {}).get("state") or "").casefold()
    # Battery Eufy cameras intentionally sleep between events.  A sleeping
    # device remains healthy and must not be presented as an outage.
    sleeping = camera_available and connected is not None and connected_state in {"off", "false"}
    availability = "unavailable" if not camera_available else "sleeping" if sleeping else "online"
    event_attrs = (event_image or {}).get("attributes") or {}
    event_image_available = bool(
        event_image
        and (
            event_attrs.get("event_image_available") is True
            or event_image.get("state") not in {"unavailable", "unknown", None, ""}
        )
    )
    original_name = str(attrs.get("friendly_name") or "").strip()
    display_name = canonical_camera_name(entity_id, original_name)
    try:
        battery_value = float(str(sensors["battery"]).strip())
    except (TypeError, ValueError):
        battery_value = None
    low_battery = _state_on(battery_low) or (battery_value is not None and battery_value <= 10)
    return {
        "entity_id": entity_id,
        "name": display_name,
        "home_assistant_name": original_name or None,
        "model": attrs.get("model"),
        "snapshot_source": attrs.get("snapshot_source"),
        "snapshot_updated_at": attrs.get("snapshot_updated_at"),
        "area": _area(display_name),
        "online": camera_available,
        "availability": availability,
        "sleeping": sleeping,
        "last_updated": camera.get("last_updated"),
        "capabilities": _capabilities(camera),
        "detections": detections,
        "battery": sensors["battery"],
        "battery_low": low_battery,
        "battery_low_changed_at": (battery_low or {}).get("last_changed"),
        "charging": sensors["charging"],
        "wifi": sensors["wifi"],
        "stream_status": sensors["stream"],
        "person_name": _recognized_person_name(sensors["person_name"]),
        "person_name_at": sensor_entities["person_name"].get("last_updated"),
        "controls": controls,
        "event_image_available": event_image_available,
        "event_image_entity_id": (event_image or {}).get("entity_id"),
        "event_image_captured_at": (
            event_attrs.get("image_timestamp") or event_attrs.get("snapshot_updated_at")
            or (event_image or {}).get("state")
        ),
        "event_image_updated_at": (
            event_attrs.get("snapshot_updated_at")
            or event_attrs.get("image_timestamp")
            or (event_image or {}).get("last_updated")
            or (event_image or {}).get("state")
        ),
        "event_image_url": f"api/v1/cameras/{urllib.parse.quote(entity_id, safe='')}/event-image",
        "snapshot_url": f"api/v1/cameras/{urllib.parse.quote(entity_id, safe='')}/snapshot",
    }


def camera_dashboard() -> dict[str, Any]:
    try:
        states = _ha_get("/states") or []
    except Exception as error:
        raise HTTPException(503, f"Home Assistant camera data is unavailable: {error}") from error
    index = {str(row.get("entity_id")): row for row in states if isinstance(row, dict)}
    bridge = next(
        (row for entity_id, row in index.items() if entity_id.startswith("binary_sensor.") and "bridge_connection" in entity_id),
        None,
    )
    catalog = next(
        (
            row for entity_id, row in index.items()
            if entity_id.startswith("sensor.")
            and ("catalog_coverage" in entity_id or "catalog_research_coverage" in entity_id)
        ),
        None,
    )
    # Union current tagged entities with registered Eufy devices inferred from
    # their companion motion sensor. This keeps migrated or unavailable cameras
    # visible in the audit instead of silently dropping them from the dashboard.
    camera_ids = {
        str(row.get("entity_id") or "")
        for row in states
        if str(row.get("entity_id") or "").startswith("camera.")
        and bool((row.get("attributes") or {}).get("baiamonte_eufy"))
    }
    eufy_bases = {
        entity_id.removeprefix("binary_sensor.").removesuffix("_motion_detected")
        for entity_id in index
        if entity_id.startswith("binary_sensor.") and entity_id.endswith("_motion_detected")
    }
    camera_ids.update(f"camera.{base}" for base in eufy_bases if f"camera.{base}" in index)
    cameras = [_camera_row(index[entity_id], index) for entity_id in sorted(camera_ids)]
    cameras.sort(key=lambda row: (row["area"], row["name"].casefold()))
    active = [(camera, kind) for camera in cameras for kind, value in camera["detections"].items() if value["active"]]
    attention = [camera for camera in cameras if camera["availability"] == "unavailable" or camera["battery_low"]]
    if active:
        names = ", ".join(f"{camera['name']} ({kind})" for camera, kind in active[:4])
        finding = {"level": "active", "title": "Camera activity detected", "message": names}
    elif attention:
        names = ", ".join(camera["name"] for camera in attention[:4])
        finding = {"level": "attention", "title": "Camera attention needed", "message": names}
    else:
        finding = {"level": "clear", "title": "No active camera finding", "message": "All reporting cameras are quiet and no low-battery condition is active."}
    unavailable = [
        {"entity_id": camera["entity_id"], "name": camera["name"]}
        for camera in cameras if camera["availability"] == "unavailable"
    ]
    renamed = [
        {"entity_id": camera["entity_id"], "name": camera["name"], "home_assistant_name": camera["home_assistant_name"]}
        for camera in cameras
        if camera["home_assistant_name"] and camera["home_assistant_name"] != camera["name"]
    ]
    return {
        "summary": {
            "total": len(cameras),
            "online": sum(camera["online"] for camera in cameras),
            "sleeping": sum(camera["sleeping"] for camera in cameras),
            "offline": sum(camera["availability"] == "unavailable" for camera in cameras),
            "active": len({camera["entity_id"] for camera, _ in active}),
            "low_battery": sum(camera["battery_low"] for camera in cameras),
            "ptz": sum(camera["capabilities"]["ptz"] for camera in cameras),
        },
        "finding": finding,
        "cameras": cameras,
        "integration": {
            "bridge_online": _state_on(bridge) if bridge else None,
            "catalog_coverage": (catalog or {}).get("state"),
            "bridge_schema": ((catalog or {}).get("attributes") or {}).get("schema_version"),
            "bridge_updated_at": ((catalog or {}).get("attributes") or {}).get("updated_at"),
            "mega_authenticated": ((catalog or {}).get("attributes") or {}).get("mega_authenticated"),
            "native_catalogs": ((catalog or {}).get("attributes") or {}).get("effective_native_catalogs"),
            "structured_ai_fields": ((catalog or {}).get("attributes") or {}).get("ai_structured_diagnostic_fields"),
        },
        "configuration_audit": {
            "status": "attention" if unavailable or (bridge is not None and not _state_on(bridge)) else "healthy",
            "inventory_total": len(cameras),
            "unavailable": unavailable,
            "standardized_names": renamed,
            "event_evidence_available": sum(camera["event_image_available"] for camera in cameras),
            "sleeping_is_healthy": True,
        },
        "updated_at": max((camera["last_updated"] or "" for camera in cameras), default=None),
        "privacy": "On-device Eufy classifications only; no new identity or facial inference is performed.",
    }


def sync_camera_security_events(payload: dict[str, Any]) -> dict[str, int]:
    """Persist edge classifications and durable health transitions idempotently."""
    active_keys: set[tuple[str, str]] = set()
    inserted = 0
    updated = 0
    with transaction() as (_, cursor):
        for camera in payload.get("cameras") or []:
            observations: list[tuple[str, bool, Any, str]] = []
            for kind, detection in (camera.get("detections") or {}).items():
                observations.append((kind, bool(detection.get("active")), detection.get("last_changed"), "info"))
            observations.extend(
                [
                    ("camera_unavailable", camera.get("availability") == "unavailable", camera.get("last_updated"), "warning"),
                    ("battery_low", bool(camera.get("battery_low")), camera.get("battery_low_changed_at") or camera.get("last_updated"), "warning"),
                ]
            )
            for event_type, active, changed_at, severity in observations:
                pair = (str(camera["entity_id"]), event_type)
                if not active:
                    cursor.execute(
                        "UPDATE camera_security_events SET ended_at=COALESCE(ended_at,%s),last_seen_at=GREATEST(last_seen_at,%s) "
                        "WHERE estate_id=%s AND camera_entity_id=%s AND event_type=%s AND ended_at IS NULL",
                        (_event_time(changed_at), _event_time(changed_at), estate_id(), camera["entity_id"], event_type),
                    )
                    updated += int(cursor.rowcount or 0)
                    continue
                active_keys.add(pair)
                detected_at = _event_time(changed_at)
                source_key = _event_source_key(camera, event_type, detected_at)
                evidence_url = camera.get("event_image_url") if camera.get("event_image_available") else None
                metadata = {
                    "model": camera.get("model"),
                    "availability": camera.get("availability"),
                    "battery": camera.get("battery"),
                    "wifi": camera.get("wifi"),
                    "edge_classification": event_type not in {"camera_unavailable", "battery_low"},
                    "person_name": camera.get("person_name") if event_type == "recognized person" else None,
                    "person_name_at": camera.get("person_name_at") if event_type == "recognized person" else None,
                }
                cursor.execute(
                    "INSERT INTO camera_security_events "
                    "(id,estate_id,source_key,camera_entity_id,camera_name,area,event_type,severity,detected_at,last_seen_at,evidence_url,metadata) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(6),%s,%s) "
                    "ON DUPLICATE KEY UPDATE last_seen_at=NOW(6),ended_at=NULL,evidence_url=COALESCE(VALUES(evidence_url),evidence_url),metadata=VALUES(metadata)",
                    (
                        str(uuid4()), estate_id(), source_key, camera["entity_id"], camera["name"], camera["area"],
                        event_type, severity, detected_at, evidence_url, json.dumps(metadata),
                    ),
                )
                if cursor.rowcount == 1:
                    inserted += 1
                else:
                    updated += 1
        # Only close disappeared states after receiving a complete, connected
        # inventory.  A bridge restart must not falsely resolve open incidents.
        if payload.get("cameras") and (payload.get("integration") or {}).get("bridge_online") is not False:
            cursor.execute(
                "SELECT id,camera_entity_id,event_type FROM camera_security_events WHERE estate_id=%s AND ended_at IS NULL",
                (estate_id(),),
            )
            for row in cursor.fetchall():
                pair = (str(row["camera_entity_id"]), str(row["event_type"]))
                if pair not in active_keys:
                    cursor.execute("UPDATE camera_security_events SET ended_at=NOW(6) WHERE id=%s", (row["id"],))
                    updated += 1
    return {"inserted": inserted, "updated": updated}


def recent_camera_events(limit: int = 24) -> list[dict[str, Any]]:
    safe_limit = min(100, max(1, int(limit)))
    return fetch_all(
        "SELECT id,camera_entity_id,camera_name,area,event_type,severity,detected_at,last_seen_at,ended_at,"
        "review_status,reviewed_by,reviewed_at,evidence_url,linked_type,linked_id "
        "FROM camera_security_events WHERE estate_id=%s ORDER BY detected_at DESC LIMIT %s",
        (estate_id(), safe_limit),
    )


def _camera_from_dashboard(entity_id: str) -> dict[str, Any]:
    camera = next((row for row in camera_dashboard()["cameras"] if row["entity_id"] == entity_id), None)
    if not camera:
        raise HTTPException(404, "Eufy camera not found")
    return camera


def _proxy_image(entity_id: str, cache_seconds: int) -> Response:
    cached = _image_cache.get(entity_id)
    if cached and time.monotonic() - cached[0] < cache_seconds:
        return Response(cached[1], media_type=cached[2], headers={"Cache-Control": f"private, max-age={cache_seconds}", "X-Baiamonte-Camera": "cache"})
    saved = _saved_image(entity_id)
    token = home_assistant_token()
    if not token:
        if saved:
            content, media_type, age_seconds = saved
            return Response(content, media_type=media_type, headers={"Cache-Control": "private, max-age=60, stale-if-error=86400", "X-Baiamonte-Camera": "saved-no-auth", "X-Baiamonte-Camera-Age": str(age_seconds)})
        raise HTTPException(503, "Home Assistant camera access is unavailable")
    request = urllib.request.Request(
        "http://supervisor/core/api/"
        + ("image_proxy/" if entity_id.startswith("image.") else "camera_proxy/")
        + urllib.parse.quote(entity_id, safe="."),
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as upstream:
            content = upstream.read()
            declared_type = upstream.headers.get_content_type() or "image/jpeg"
            media_type = _image_media_type(content, declared_type)
            if not media_type:
                raise ValueError("Camera returned an invalid image payload")
    except Exception as error:
        if cached:
            return Response(cached[1], media_type=cached[2], headers={"Cache-Control": "private, max-age=60, stale-if-error=86400", "X-Baiamonte-Camera": "stale-cache"})
        if saved:
            content, media_type, age_seconds = saved
            return Response(content, media_type=media_type, headers={"Cache-Control": "private, max-age=60, stale-if-error=86400", "X-Baiamonte-Camera": "saved-stale", "X-Baiamonte-Camera-Age": str(age_seconds)})
        raise HTTPException(503, f"Camera image is unavailable: {error}") from error
    _image_cache[entity_id] = (time.monotonic(), content, media_type)
    _remember_image(entity_id, content)
    return Response(content, media_type=media_type, headers={"Cache-Control": f"private, max-age={cache_seconds}, stale-if-error=86400", "X-Baiamonte-Camera": "fresh"})


@router.get("/dashboard", dependencies=[Depends(authorize)])
def get_camera_dashboard() -> dict[str, Any]:
    payload = camera_dashboard()
    try:
        payload["recent_events"] = recent_camera_events()
        payload["event_summary"] = {
            "new": sum(row.get("review_status") == "new" for row in payload["recent_events"]),
            "active": sum(row.get("ended_at") is None for row in payload["recent_events"]),
        }
    except Exception:
        # The camera inventory remains useful during first boot before migrations.
        payload["recent_events"] = []
        payload["event_summary"] = {"new": 0, "active": 0}
    try:
        from .fox_watch import fox_watch_summary
        payload["wildlife"] = fox_watch_summary()
    except Exception:
        payload["wildlife"] = {
            "camera_name": "West Etna View", "month_sightings": 0, "recent": [],
            "policy": "Fox-watch history is not available yet.",
        }
    return payload


@router.get("/fox-watch/latest", dependencies=[Depends(authorize)])
def latest_fox_image() -> Response:
    row = fetch_all(
        "SELECT evidence_id FROM wildlife_observations WHERE estate_id=%s AND fox_visible=1 "
        "AND confidence_pct>=75 AND evidence_id IS NOT NULL ORDER BY observed_at DESC LIMIT 1",
        (estate_id(),),
    )
    if not row:
        raise HTTPException(404, "No confirmed fox image is available")
    evidence = read_camera_evidence(str(row[0].get("evidence_id") or ""))
    if not evidence:
        raise HTTPException(404, "The latest fox image has expired")
    metadata, content = evidence
    return Response(
        content, media_type=str(metadata.get("content_type") or "image/jpeg"),
        headers={"Cache-Control": "private, max-age=60"},
    )


@router.get("/events", dependencies=[Depends(authorize)])
def list_camera_events(limit: int = 50) -> list[dict[str, Any]]:
    return recent_camera_events(limit)


@router.patch("/events/{event_id}", dependencies=[Depends(authorize_write)])
def review_camera_event(event_id: str, payload: dict[str, Any], request: Request) -> dict[str, bool]:
    status = str(payload.get("status") or "").casefold()
    if status not in {"reviewed", "dismissed"}:
        raise HTTPException(422, "Status must be reviewed or dismissed")
    with transaction() as (_, cursor):
        changed = cursor.execute(
            "UPDATE camera_security_events SET review_status=%s,reviewed_by=%s,reviewed_at=NOW(6) "
            "WHERE id=%s AND estate_id=%s",
            (status, request_username(request), event_id, estate_id()),
        )
    if not changed:
        raise HTTPException(404, "Camera event not found")
    return {"ok": True}


@router.get("/{entity_id:path}/event-image", dependencies=[Depends(authorize)])
def event_image(entity_id: str) -> Response:
    camera = _camera_from_dashboard(entity_id)
    if not camera["event_image_available"]:
        raise HTTPException(404, "No cached event image is available")
    image_entity_id = camera.get("event_image_entity_id")
    if not image_entity_id:
        raise HTTPException(404, "No cached event image entity is available")
    return _proxy_image(str(image_entity_id), 120)


@router.get("/{entity_id:path}/snapshot", dependencies=[Depends(authorize)])
def camera_snapshot(entity_id: str) -> Response:
    _camera_from_dashboard(entity_id)
    return _proxy_image(entity_id, 30)


@router.get("/{entity_id:path}/live", dependencies=[Depends(authorize)])
def camera_live(entity_id: str) -> StreamingResponse:
    camera = _camera_from_dashboard(entity_id)
    if not camera["capabilities"]["streaming"]:
        raise HTTPException(422, "This camera does not advertise live streaming")
    token = home_assistant_token()
    if not token:
        raise HTTPException(503, "Home Assistant camera access is unavailable")

    def stream():
        try:
            _ha_post("/services/eufy_security/start_p2p_livestream", {"entity_id": entity_id})
            request = urllib.request.Request(
                "http://supervisor/core/api/camera_proxy_stream/" + urllib.parse.quote(entity_id, safe="."),
                headers={"Authorization": f"Bearer {token}"},
            )
            with urllib.request.urlopen(request, timeout=45) as upstream:
                while True:
                    chunk = upstream.read(64 * 1024)
                    if not chunk:
                        break
                    yield chunk
        finally:
            try:
                _ha_post("/services/eufy_security/stop_p2p_livestream", {"entity_id": entity_id})
            except Exception:
                pass

    return StreamingResponse(stream(), media_type="multipart/x-mixed-replace; boundary=frame", headers={"Cache-Control": "no-store"})


@router.post("/{entity_id:path}/admin-action", dependencies=[Depends(authorize_admin)])
def camera_admin_action(entity_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    camera = _camera_from_dashboard(entity_id)
    action = str(payload.get("action") or "").strip().casefold()
    capabilities = camera["capabilities"]
    service_payload: dict[str, Any] = {"entity_id": entity_id}
    if action in {"save_preset", "delete_preset"}:
        capability = "save_presets" if action == "save_preset" else "delete_presets"
        if not capabilities[capability]:
            raise HTTPException(422, "This camera does not advertise that preset capability")
        position = int(payload.get("position", -1))
        if position not in range(4):
            raise HTTPException(422, "Preset must be 0, 1, 2 or 3")
        service_payload["position"] = position
        service = f"eufy_security/{'save' if action == 'save_preset' else 'delete'}_preset_position"
    elif action == "quick_response":
        if not capabilities["quick_response"]:
            raise HTTPException(422, "This camera does not advertise quick responses")
        voice_id = int(payload.get("voice_id", -1))
        if voice_id < 0 or voice_id > 255:
            raise HTTPException(422, "Quick-response voice ID is invalid")
        service_payload["voice_id"] = voice_id
        service = "eufy_security/quick_response"
    else:
        raise HTTPException(422, "Unsupported administrator camera action")
    try:
        result = _ha_post(f"/services/{service}", service_payload)
    except Exception as error:
        raise HTTPException(503, f"Camera administrator command failed: {error}") from error
    return {"ok": True, "entity_id": entity_id, "action": action, "result_count": len(result or []) if isinstance(result, list) else 0}


@router.post("/{entity_id:path}/action", dependencies=[Depends(authorize_write)])
def camera_action(entity_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    camera = _camera_from_dashboard(entity_id)
    action = str(payload.get("action") or "").strip().casefold()
    capabilities = camera["capabilities"]
    service: str
    service_payload: dict[str, Any] = {"entity_id": entity_id}
    requires_p2p = False
    if action in PTZ_DIRECTIONS:
        if not capabilities["ptz"]:
            raise HTTPException(422, "This camera does not advertise PTZ support")
        requires_p2p = True
        service = "eufy_security/ptz"
        service_payload["direction"] = PTZ_DIRECTIONS[action]
    elif action == "preset":
        if not capabilities["presets"]:
            raise HTTPException(422, "This camera does not advertise preset support")
        position = int(payload.get("position", -1))
        if position not in range(4):
            raise HTTPException(422, "Preset must be 0, 1, 2 or 3")
        requires_p2p = True
        service = "eufy_security/preset_position"
        service_payload["position"] = position
    elif action == "calibrate":
        if not capabilities["calibrate"]:
            raise HTTPException(422, "This camera does not advertise calibration support")
        requires_p2p = True
        service = "eufy_security/calibrate"
    elif action == "refresh_snapshot":
        settings = get_settings()
        rtsp_url = str(getattr(settings, "cistern_rtsp_url", "") or "").strip()
        if entity_id == current_cistern_camera_entity(settings) and rtsp_url:
            try:
                content, media_type = _capture_rtsp_frame(rtsp_url, timeout=18)
                if not _image_media_type(content, media_type):
                    raise RuntimeError("Cistern source returned an invalid image")
                _remember_image(entity_id, content)
                _image_cache[entity_id] = (time.monotonic(), content, media_type)
                return {
                    "ok": True,
                    "entity_id": entity_id,
                    "action": action,
                    "service": "local_rtsp.snapshot",
                    "result_count": 1,
                }
            except Exception:
                # Keep the protected source and its diagnostics private, then
                # fall through to the bounded Eufy capture service.
                pass
        # This is an explicit button action, never part of TV/dashboard polling.
        # Ask the companion integration for one bounded frame so cameras with no
        # retained HomeBase event can establish a durable last-good image.
        service = "eufy_security/capture_snapshot"
        _image_cache.pop(entity_id, None)
    elif action == "stop_stream":
        if not capabilities["streaming"]:
            raise HTTPException(422, "This camera does not advertise streaming support")
        # Compatibility for a browser/Companion page that was already open
        # during an upgrade. The /live generator owns the real stop in its
        # finally block; acknowledging this legacy action avoids a second Eufy
        # command while allowing the cached client to close its dialog.
        return {"ok": True, "entity_id": entity_id, "action": action, "service": "stream.owner", "result_count": 0}
    elif action == "start_stream":
        if not capabilities["streaming"]:
            raise HTTPException(422, "This camera does not advertise streaming support")
        service = "eufy_security/start_p2p_livestream"
    elif action.startswith("set_"):
        control = action.removeprefix("set_")
        control_state = camera["controls"].get(control)
        if not control_state or not control_state["available"] or not control_state["entity_id"]:
            raise HTTPException(422, "This camera does not expose that safe control")
        service = f"homeassistant/turn_{'on' if bool(payload.get('value')) else 'off'}"
        service_payload = {"entity_id": control_state["entity_id"]}
    else:
        raise HTTPException(422, "Unsupported camera action")
    try:
        # Eufy movement and position commands are carried by the camera's P2P
        # session. Starting it here makes the API safe for touch screens and old
        # clients that issue a movement command before opening the live view.
        # The bridge owns the bounded session timeout and releases it.
        if requires_p2p:
            _ha_post(
                "/services/eufy_security/start_p2p_livestream",
                {"entity_id": entity_id},
            )
        result = _ha_post(f"/services/{service}", service_payload)
    except Exception as error:
        raise HTTPException(503, f"Camera command failed: {error}") from error
    return {"ok": True, "entity_id": entity_id, "action": action, "service": service.replace("/", "."), "result_count": len(result or []) if isinstance(result, list) else 0}
