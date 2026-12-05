"""Read-only presence projection for the estate TV and authenticated Today page."""

from __future__ import annotations

import base64
from datetime import datetime, time, timedelta, timezone
from functools import lru_cache
from io import BytesIO
import json
import ipaddress
import math
import re
import threading
from time import monotonic
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
from zoneinfo import ZoneInfo

from PIL import Image, ImageOps

from ..access import people_profiles
from ..config import runtime_option
from ..db import fetch_all
from ..ha_auth import home_assistant_token
from ..intelligence import (
    cached_home_assistant_directory, current_home_assistant_presence, home_assistant_local_only_user_ids, home_assistant_people,
)
from ..service import estate_id
from .camera_naming import canonical_camera_name
from .camera_routes import _camera_row
from .people_presence import TIMESHEET_PRESENCE_SPECS
from .worker_vehicle_presence import _camera_zone, _match_person_label

ROME = ZoneInfo("Europe/Rome")
LAN = tuple(ipaddress.ip_network(block) for block in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7"))
# Existing private CloudConnexa relay observed serving the estate kiosks.
ESTATE_DISPLAY_VPN_RELAY = ipaddress.ip_address("100.96.1.50")
ESTATE_DISPLAY_VPN_HOST = "ha.dashboard.baiamonte"
PERSON_ID = re.compile(r"person\.[a-z0-9_]+")
PORTRAIT_PATH = re.compile(
    r"(?:/api/image/serve/[a-f0-9]{32}/[0-9]{1,4}x[0-9]{1,4}"
    r"|/local/(?:[\w-]+/)*[\w-]+\.(?:jpe?g|png|webp))", re.IGNORECASE,
)
CONFIGURED_TRACKERS = {
    entities[0]: tuple(entity for entity in entities[1:] if entity.startswith("device_tracker."))
    for _, _, entities in TIMESHEET_PRESENCE_SPECS
}
LOCATION_RECENT = timedelta(hours=2)
GPS_RECENT = timedelta(minutes=20)
CAMERA_RECENT = timedelta(minutes=25)
PARKING_RECENT = timedelta(minutes=45)
GATE_RECENT = timedelta(minutes=90)
GATE_CROSSING_WINDOW = timedelta(minutes=3)
QUIET_AFTER_EXIT = timedelta(minutes=30)
CACHE_SECONDS = 45
_cache_lock = threading.Lock()
_cached_payload = (0.0, None)


def _internal_address(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    address = getattr(address, "ipv4_mapped", None) or address
    return address == ESTATE_DISPLAY_VPN_RELAY or address.is_loopback or any(address in block for block in LAN)


def internal_presence_request(request) -> bool:
    """A display ID selects a page set and is never proof of access."""
    if any(header in request.headers for header in (
        "cf-connecting-ip", "cf-access-jwt-assertion", "forwarded", "x-forwarded-for",
        "x-forwarded-host", "x-real-ip",
    )):
        return False
    host = request.url.hostname or ""
    local_host = host in {"localhost", ESTATE_DISPLAY_VPN_HOST} or host.endswith(".local") or _internal_address(host)
    return bool(local_host and request.client and _internal_address(request.client.host))


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@lru_cache(maxsize=48)
def _portrait(path: str, hour: int) -> str | None:
    """Use only assigned HA pictures, resized once, without proxying arbitrary URLs."""
    if not PORTRAIT_PATH.fullmatch(path) or not (token := home_assistant_token()):
        return None
    try:
        request = Request("http://supervisor/core" + path, headers={"Authorization": f"Bearer {token}"})
        with build_opener(_NoRedirect()).open(request, timeout=0.8) as response:
            image = response.read(768 * 1024 + 1)
        if len(image) > 768 * 1024:
            return None
        with Image.open(BytesIO(image)) as picture:
            if picture.width * picture.height > 4_000_000:
                return None
            avatar = ImageOps.fit(ImageOps.exif_transpose(picture).convert("RGB"), (96, 96), Image.Resampling.LANCZOS)
            output = BytesIO()
            avatar.save(output, format="JPEG", quality=82)
        return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode("ascii")
    except (ValueError, OSError, URLError, Image.DecompressionBombError):
        return None


def _utc(value) -> datetime | None:
    if not isinstance(value, datetime):
        try:
            value = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
        except ValueError:
            return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _presence_rows(now: datetime) -> tuple[list[dict], list[dict], list[dict]]:
    local_day_start = datetime.combine(now.astimezone(ROME).date(), time.min, tzinfo=ROME)
    today = local_day_start.astimezone(timezone.utc).replace(tzinfo=None)
    start = today - GATE_RECENT
    through = now.replace(tzinfo=None)
    params = (estate_id(), start, through)
    people = fetch_all(
        "WITH sightings AS (SELECT person_entity,observed_at,observation_zone,camera_entity_id,source_kind,"
        "ROW_NUMBER() OVER (PARTITION BY person_entity,(observed_at >= %s) ORDER BY observed_at) AS earliest,"
        "ROW_NUMBER() OVER (ORDER BY observed_at DESC) AS recent FROM worker_person_observations "
        "WHERE estate_id=%s AND observed_at BETWEEN %s AND %s AND person_entity IS NOT NULL "
        "AND (source_kind='eufy_familiar_person' OR review_status='confirmed') AND review_status<>'rejected') "
        "SELECT person_entity,observed_at,observation_zone,camera_entity_id,source_kind FROM sightings "
        "WHERE earliest=1 OR recent<=160 ORDER BY observed_at DESC",
        (today, *params),
    )
    cars = fetch_all(
        "WITH movements AS (SELECT m.*, "
        "(m.review_status='confirmed' AND m.observation_zone IN ('front_gate','rear_gate') "
        "AND m.edge_event_types LIKE '%%identity_source:confirmed_gate_visit%%') AS visit_review "
        "FROM estate_vehicle_movements m WHERE m.estate_id=%s AND m.observed_at BETWEEN %s AND %s),"
        "eligible AS (SELECT IF(m.visit_review,m.staff_person_entity,k.person_entity) AS person_entity,"
        "IF(m.visit_review,m.staff_name,k.person_name) AS person_name,"
        "COALESCE(k.id,CONCAT('visit:',m.staff_person_entity)) AS vehicle_id,k.id AS known_vehicle_id,"
        "COALESCE(k.vehicle_make,m.vehicle_make) AS vehicle_make,COALESCE(k.vehicle_model,m.vehicle_model) AS vehicle_model,"
        "m.observed_at,m.movement_state,m.observation_zone,m.review_status,m.camera_name,m.camera_entity_id,"
        "CASE WHEN m.edge_event_types LIKE '%%gate_support:entry%%' THEN 'entry' "
        "WHEN m.edge_event_types LIKE '%%gate_support:exit%%' THEN 'exit' END AS gate_support,"
        "(m.observation_zone='main_parking' AND m.review_status='confirmed' "
        "AND m.edge_event_types LIKE '%%timestamp_source:owner_confirmed_recording%%') AS confirmed_parking_time "
        "FROM movements m "
        "LEFT JOIN estate_known_vehicles k ON k.estate_id=m.estate_id AND k.id=m.known_vehicle_id AND k.active=1 "
        "LEFT JOIN estate_security_cameras c ON c.estate_id=m.estate_id AND c.camera_entity_id=m.camera_entity_id "
        "WHERE ((m.visit_review AND m.staff_person_entity IS NOT NULL AND m.movement_state IN ('entry','exit')) "
        "OR (NOT COALESCE(m.visit_review,0) AND k.person_entity IS NOT NULL AND (m.movement_state='parked' "
        "OR (m.movement_state='passing' AND m.review_status='confirmed' "
        "AND m.observation_zone IN ('front_gate','rear_gate') AND c.source_role IN ('entry_exit','doorbell')) "
        "OR (m.movement_state IN ('entry','exit') "
        "AND ((c.source_role IN ('entry_exit','doorbell') AND c.direction_rule<>'none') "
        "OR (m.observation_zone='main_parking' AND m.review_status='confirmed' "
        "AND m.edge_event_types LIKE '%%timestamp_source:owner_confirmed_recording%%')))))) "
        "AND (m.review_status='confirmed' OR "
        "(m.review_status='unreviewed' AND m.movement_state='parked' "
        "AND m.edge_event_types LIKE '%%identity_source:reviewed_vehicle_reference%%'))),"
        "sightings AS (SELECT eligible.*,"
        "ROW_NUMBER() OVER (PARTITION BY person_entity,vehicle_id,movement_state,review_status,(observed_at >= %s) "
        "ORDER BY observed_at) AS earliest,"
        "ROW_NUMBER() OVER (PARTITION BY person_entity,vehicle_id,movement_state,review_status "
        "ORDER BY observed_at DESC) AS latest,"
        "ROW_NUMBER() OVER (ORDER BY observed_at DESC,(movement_state='exit') DESC) AS recent FROM eligible) "
        "SELECT * FROM sightings WHERE earliest=1 OR latest=1 OR recent<=240 "
        "ORDER BY observed_at DESC,(movement_state='exit') DESC",
        (*params, today),
    )
    camera_events = fetch_all(
        "SELECT camera_entity_id,camera_name,detected_at,event_type,metadata,review_status FROM camera_security_events "
        "WHERE estate_id=%s AND detected_at BETWEEN %s AND %s "
        "AND (event_type='recognized person' OR (event_type='person' "
        "AND camera_entity_id IN ('camera.garage','camera.bbq_grill_2','camera.solar_wall_light_cam'))) "
        "ORDER BY detected_at DESC LIMIT 160",
        params,
    )
    return people, cars, camera_events


def _named_eufy_sightings(now: datetime, cameras: list[dict], roster: list[dict], events: list[dict]) -> list[dict]:
    """Treat a label as a sighting only when it was reported next to the event."""
    dismissed = {(row["camera_entity_id"], _utc(row["detected_at"]))
                 for row in events if row.get("review_status") == "dismissed"}
    candidates = []
    for row in events:
        if row.get("review_status") == "dismissed" or row.get("event_type", "recognized person") != "recognized person":
            continue
        try:
            metadata = json.loads(row.get("metadata") or "{}")
        except (TypeError, ValueError):
            continue
        candidates.append((row["camera_entity_id"], row["camera_name"], row["detected_at"],
                           metadata.get("person_name"), metadata.get("person_name_at")))
    for camera in cameras:
        recognition = camera["detections"].get("recognized person", {})
        if recognition.get("active"):
            candidates.append((camera["entity_id"], camera["name"], recognition.get("last_changed"),
                               camera.get("person_name"), camera.get("person_name_at")))
    result = []
    for camera, camera_name, detected, label, reported in candidates:
        when, label_time = _utc(detected), _utc(reported)
        if not when or not label_time or when > now or (camera, when) in dismissed or abs(when - label_time) > timedelta(minutes=2):
            continue
        entity = _match_person_label(str(label or ""), roster)
        if entity:
            result.append({"person_entity": entity, "camera_entity_id": camera, "observed_at": when,
                           "observation_zone": _camera_zone(camera, camera_name), "source_kind": "eufy_edge"})
    return result


def _garage_bbq_activity(now: datetime, cameras: list[dict], events: list[dict], named: list[dict]) -> list[dict]:
    """Report recent person detections without inferring identity from activity."""
    areas = {"camera.garage", "camera.bbq_grill_2", "camera.solar_wall_light_cam"}
    dismissed = {(row["camera_entity_id"], _utc(row["detected_at"]))
                 for row in events if row.get("review_status") == "dismissed"}
    candidates = [(row["camera_entity_id"], row.get("camera_name"), _utc(row["detected_at"]))
                  for row in events if row.get("review_status") != "dismissed"]
    for camera in cameras:
        for event_type in ("person", "recognized person"):
            event = camera["detections"].get(event_type, {})
            if event.get("active"):
                candidates.append((camera["entity_id"], camera["name"], _utc(event.get("last_changed"))))
    recent = {}
    for entity, label, observed in candidates:
        if entity not in areas or observed is None or not timedelta(0) <= now - observed <= CAMERA_RECENT:
            continue
        if (entity, observed) in dismissed or any(
            row["camera_entity_id"] == entity and abs(_utc(row["observed_at"]) - observed) <= timedelta(seconds=90)
            for row in named if row.get("camera_entity_id") and _utc(row.get("observed_at"))
        ):
            continue
        if entity not in recent or observed > recent[entity][0]:
            recent[entity] = (observed, canonical_camera_name(entity, label))
    return [{"name": name, "at": observed.isoformat()} for observed, name in sorted(recent.values(), reverse=True)]


def _gate_crossing(rows: list[tuple[datetime, dict]], direction: str) -> tuple[datetime | None, list[dict]]:
    ordered = sorted(rows, key=lambda item: item[0], reverse=True)
    for index, (observed, row) in enumerate(ordered):
        if row["movement_state"] != direction:
            continue
        matching = [(observed, row)]
        vehicle = row.get("known_vehicle_id")
        if vehicle:
            for at, other in ordered[index + 1:]:
                if observed - at > GATE_CROSSING_WINDOW:
                    break
                if other.get("known_vehicle_id") != vehicle:
                    continue
                if other["movement_state"] == "passing":
                    continue
                if other["movement_state"] != direction:
                    break
                matching.append((at, other))
        matching.reverse()
        chosen = next((at for at, item in matching if item["observation_zone"] == "front_gate"), matching[0][0])
        if vehicle:
            support = [(at, item) for at, item in ordered
                       if item.get("known_vehicle_id") == vehicle and item.get("gate_support") == direction
                       and abs(chosen - at) <= GATE_CROSSING_WINDOW]
            matching = sorted([*matching, *support], key=lambda item: item[0])
        evidence = [
            {"at": at.isoformat(), "camera": item.get("camera_name") or canonical_camera_name(
                item.get("camera_entity_id") or "", item["observation_zone"].replace("_", " ").title()
            )}
            for at, item in matching if item.get("camera_name") or item.get("camera_entity_id")
        ]
        unique = list({(item["camera"], item["at"]): item for item in evidence}.values())
        return chosen, unique
    return None, []


def _core_startup_report(observed: datetime | None, uptime: dict | None) -> bool:
    started_at = _utc((uptime or {}).get("state"))
    # Mobile App can publish restored positions during Core setup with a new
    # state timestamp. The Uptime sensor itself can initialize before or after it.
    return bool(observed and started_at and abs(observed - started_at) <= timedelta(minutes=5))


def _gps_startup_state(tracker: dict, uptime: dict | None) -> bool:
    return (tracker.get("attributes") or {}).get("source_type") == "gps" and _core_startup_report(
        _utc(tracker.get("last_updated") or tracker.get("last_changed")), uptime,
    )


def _gps_position(
    now: datetime, tracker: dict, estate_zone: dict, *, uptime: dict | None = None,
) -> tuple[str, datetime] | None:
    attributes = tracker.get("attributes") or {}
    if attributes.get("source_type") != "gps" or tracker.get("state") in {None, "unknown", "unavailable"}:
        return None
    reported = _utc(tracker.get("last_updated") or tracker.get("last_reported"))
    if not reported or _core_startup_report(reported, uptime) or not timedelta(0) <= now - reported <= GPS_RECENT:
        return None
    try:
        latitude, longitude, accuracy = (float(attributes[key]) for key in ("latitude", "longitude", "gps_accuracy"))
        zone_lat, zone_lon, radius = (float(estate_zone[key]) for key in ("latitude", "longitude", "radius"))
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= latitude <= 90 and -90 <= zone_lat <= 90 and -180 <= longitude <= 180
            and -180 <= zone_lon <= 180 and 0 < accuracy <= 50 and 0 < radius <= 250):
        return None
    lat1, lat2 = math.radians(zone_lat), math.radians(latitude)
    lon_delta = math.radians(longitude - zone_lon)
    arc = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(lon_delta / 2) ** 2
    distance = 12_742_000 * math.asin(math.sqrt(min(1, arc)))
    if distance + accuracy <= radius:
        return "on_site", reported
    if distance - accuracy > radius:
        return "away", reported
    return None


def project_presence(
    now: datetime, profiles: dict, states: dict, people: list[dict], cars: list[dict], *,
    site_activity: tuple = (), quiet_departure_people: tuple[str, str] | None = None,
    wifi_phone_trackers: dict[str, str] | None = None, gps_phone_trackers: dict[str, str] | None = None,
    estate_zone: dict | None = None, wifi_ssid_sensors: dict[str, str] | None = None,
    wifi_network_names: frozenset[str] = frozenset(),
) -> list[dict]:
    day = now.astimezone(ROME).date()
    uptime = states.get("sensor.uptime")
    latest_people = {}
    day_spans: dict[str, tuple[datetime, datetime]] = {}
    eufy_sightings = {}
    for row in people:
        observed = _utc(row.get("observed_at"))
        if observed and observed <= now:
            entity = row.get("person_entity")
            prior = latest_people.get(entity)
            if not prior or observed > prior[0]:
                latest_people[entity] = (observed, row)
            if observed.astimezone(ROME).date() == day:
                first, last = day_spans.get(entity, (observed, observed))
                day_spans[entity] = (min(first, observed), max(last, observed))
                if row.get("source_kind") in {"eufy_edge", "eufy_familiar_person"}:
                    key = (entity, row.get("camera_entity_id"))
                    eufy_sightings.setdefault(key, set()).add(observed)
    counts = {}
    for (entity, _), times in eufy_sightings.items():
        prior = None
        for observed in sorted(times):
            if prior is None or observed - prior > timedelta(seconds=90):
                counts[entity] = counts.get(entity, 0) + 1
                prior = observed

    latest_cars = {}
    today_cars = {}
    gate_crossings: dict[str, list[tuple[datetime, dict]]] = {}
    parking_times: dict[str, dict[str, datetime]] = {}
    first_arrival = None
    first_confirmed_parking = None
    for row in cars:
        observed = _utc(row.get("observed_at"))
        if not observed or observed > now:
            continue
        movement, zone = row.get("movement_state"), row.get("observation_zone")
        is_gate = zone in {"front_gate", "rear_gate"}
        if movement == "passing":
            # A confirmed gate sighting can date a visit established separately.
            if is_gate and row.get("review_status") == "confirmed" and observed.astimezone(ROME).date() == day:
                entity = row.get("person_entity")
                first, last = day_spans.get(entity, (observed, observed))
                day_spans[entity] = (min(first, observed), max(last, observed))
                if row.get("gate_support"):
                    gate_crossings.setdefault(entity, []).append((observed, row))
            continue
        confirmed_parking = bool(row.get("confirmed_parking_time"))
        if movement in {"entry", "exit"} and not (is_gate or confirmed_parking):
            continue
        key = (row.get("person_entity"), row.get("vehicle_id"))
        rank = (observed, movement == "exit")
        if key not in latest_cars or rank > latest_cars[key][0]:
            latest_cars[key] = (rank, row)
        if observed.astimezone(ROME).date() == day:
            if row.get("review_status", "confirmed") == "confirmed":
                first, last = day_spans.get(key[0], (observed, observed))
                day_spans[key[0]] = (min(first, observed), max(last, observed))
                if movement in {"entry", "exit"}:
                    if is_gate:
                        gate_crossings.setdefault(key[0], []).append((observed, row))
                    else:
                        times = parking_times.setdefault(key[0], {})
                        times[movement] = max(observed, times.get(movement, observed))
                if movement == "entry" and is_gate and (first_arrival is None or observed < first_arrival[0]):
                    first_arrival = (observed, key)
                if movement == "parked" and (first_confirmed_parking is None or observed < first_confirmed_parking[0]):
                    first_confirmed_parking = (observed, key)
            if key[0] not in today_cars or rank > (today_cars[key[0]][0], today_cars[key[0]][1]["movement_state"] == "exit"):
                today_cars[key[0]] = (observed, row)

    primary_car = first_arrival or first_confirmed_parking
    active_cars = {}
    for (entity, _), ((observed, _exit), row) in latest_cars.items():
        movement = row["movement_state"]
        limit = GATE_RECENT if movement == "entry" and row.get("observation_zone") in {"front_gate", "rear_gate"} else PARKING_RECENT
        prior = active_cars.get(entity)
        if movement != "exit" and now - observed <= limit and (not prior or observed > prior[0]):
            active_cars[entity] = (observed, row)

    wifi_connections = {}
    for entity, tracker_id in (wifi_phone_trackers or {}).items():
        tracker = states.get(tracker_id) or {}
        if (tracker.get("attributes") or {}).get("source_type") != "router" or tracker.get("state") != "home":
            continue
        reported = _utc(tracker.get("last_reported") or tracker.get("last_updated"))
        if reported and timedelta(0) <= now - reported <= LOCATION_RECENT:
            wifi_connections[entity] = (reported, _utc(tracker.get("last_changed")) or reported)
    for entity, sensor_id in (wifi_ssid_sensors or {}).items():
        sensor = states.get(sensor_id) or {}
        if sensor.get("state") not in wifi_network_names:
            continue
        reported = _utc(sensor.get("last_reported") or sensor.get("last_updated"))
        previous = wifi_connections.get(entity)
        if (reported and not _core_startup_report(_utc(sensor.get("last_updated")), uptime)
                and timedelta(0) <= now - reported <= LOCATION_RECENT and (not previous or reported > previous[0])):
            wifi_connections[entity] = (reported, _utc(sensor.get("last_changed")) or reported)
    gps_positions = {
        entity: position for entity, tracker_id in (gps_phone_trackers or {}).items()
        if (position := _gps_position(now, states.get(tracker_id) or {}, estate_zone or {}, uptime=uptime))
    }

    companion, last_out = quiet_departure_people or ("", "")
    last_out_exit, exit_evidence = _gate_crossing(gate_crossings.get(last_out, []), "exit")
    quiet_departure = None
    if last_out_exit:
        exit_finished = max((_utc(item["at"]) for item in exit_evidence), default=last_out_exit)
        last_other_activity = max((
            last_out_exit,
            *(span[1] for entity, span in day_spans.items() if entity != last_out),
            *(entry[0] for entity, entry in today_cars.items() if entity != last_out),
            *(at for activity in site_activity if (at := _utc(activity)) and at <= now),
            *(connection[0] for entity, connection in wifi_connections.items() if entity in {companion, last_out}),
            *(position[1] for entity, position in gps_positions.items()
              if entity in {companion, last_out} and position[0] == "on_site"),
        ))
        if (last_other_activity == last_out_exit and day_spans[last_out][1] <= exit_finished
                and now - exit_finished >= QUIET_AFTER_EXIT):
            quiet_departure = last_out_exit
    last_out_name = ((profiles.get(last_out) or {}).get("name")
                     or ((states.get(last_out) or {}).get("attributes") or {}).get("friendly_name")
                     or last_out.removeprefix("person.").replace("_", " ").title()).split()

    # Only established estate identities or HA Persons with an assigned tracker.
    candidates = set(profiles) | set(latest_people) | set(wifi_connections) | set(gps_positions) | {entity for entity, _ in latest_cars}
    candidates.update(entity for entity, state in states.items() if (state.get("attributes") or {}).get("source"))
    rows = []
    for entity in candidates:
        if not PERSON_ID.fullmatch(str(entity or "")):
            continue
        profile = profiles.get(entity) or {}
        state = states.get(entity) or {}
        attrs = state.get("attributes") or {}
        car = active_cars.get(entity) or today_cars.get(entity)
        person = latest_people.get(entity)
        crossings = gate_crossings.get(entity, [])
        arrived, arrival_evidence = _gate_crossing(crossings, "entry")
        departed, departure_evidence = _gate_crossing(crossings, "exit")
        parking = parking_times.get(entity, {})
        span = day_spans.get(entity)
        source = str(attrs.get("source") or "")
        tracker_ids = (source, *CONFIGURED_TRACKERS.get(entity, ()), *(attrs.get("device_trackers") or ()))
        tracker = states.get(source) or {}
        tracker_time = _utc(tracker.get("last_reported") or tracker.get("last_updated"))
        location_state = state if (tracker_time and timedelta(0) <= now - tracker_time <= LOCATION_RECENT
                                   and not _gps_startup_state(tracker, uptime)) else {}
        if not current_home_assistant_presence(location_state):
            for tracker_id in tracker_ids:
                if not isinstance(tracker_id, str) or not tracker_id.startswith("device_tracker."):
                    continue
                candidate = states.get(tracker_id) or {}
                checked = _utc(candidate.get("last_reported") or candidate.get("last_updated"))
                if (checked and timedelta(0) <= now - checked <= LOCATION_RECENT
                        and not _gps_startup_state(candidate, uptime) and current_home_assistant_presence(candidate)):
                    location_state = candidate
                    break
        location = current_home_assistant_presence(location_state)
        changed = _utc(location_state.get("last_changed"))
        gps = gps_positions.get(entity)
        if entity in (gps_phone_trackers or {}):
            location, changed = gps or (None, None)
        wifi = wifi_connections.get(entity)
        name = str(profile.get("name") or attrs.get("friendly_name") or (car and car[1].get("person_name"))
                   or entity.removeprefix("person.").replace("_", " ").title()).strip()
        name = re.sub(r"\s+\([^()]+\)$", "", name)
        name = " ".join(name.split()[:2])[:44] or entity.removeprefix("person.").title()
        recent_person = person and now - person[0] <= CAMERA_RECENT and (
            location != "away" or (changed is not None and person[0] > changed)
        )
        assumed_departure = (
            quiet_departure if entity == companion and quiet_departure
            and span and span[1] <= quiet_departure and not departed and not parking.get("exit")
            and location != "on_site" else None
        )
        if wifi:
            status, observed = "on_site", wifi[1]
        elif location == "on_site":
            status, observed = "on_site", changed or now
        elif assumed_departure:
            status, observed = "earlier_inferred_exit", span[1]
        elif recent_person and person[1].get("observation_zone") not in {"front_gate", "rear_gate", None, ""}:
            status, observed = "recent_person", person[0]
        elif entity in active_cars:
            status, observed = "vehicle", active_cars[entity][0]
        else:
            earlier = [item for item in (person, today_cars.get(entity)) if item and item[0].astimezone(ROME).date() == day]
            if not earlier:
                continue
            observed, evidence = max(earlier, key=lambda item: item[0])
            status = (
                "earlier_person" if "vehicle_id" not in evidence else
                "earlier_exit" if evidence["movement_state"] == "exit" else "earlier_vehicle"
            )
        vehicle = ""
        if car and status != "earlier_person" and (entity in active_cars or status.startswith("earlier")):
            vehicle = " ".join(str(car[1].get(key) or "").strip() for key in ("vehicle_make", "vehicle_model")).strip()[:42]
        eufy = bool(person and person[1].get("source_kind") in {"eufy_edge", "eufy_familiar_person"})
        primary = bool(primary_car and entity == primary_car[1][0])
        rows.append({"name": name, "status": status, "at": observed.isoformat(), "vehicle": vehicle,
                     "picture_path": attrs.get("entity_picture"), "eufy_sightings": counts.get(entity, 0),
                     "eufy": eufy and status in {"recent_person", "earlier_person"},
                     "arrived_at": arrived.isoformat() if arrived else None,
                     "departed_at": departed.isoformat() if departed else None,
                     "inferred_departed_at": assumed_departure.isoformat() if assumed_departure else None,
                     "inferred_departed_with": last_out_name[0] if assumed_departure and last_out_name else None,
                     "wifi_connected_at": wifi[1].isoformat() if wifi else None,
                     "gps_confirmed_at": gps[1].isoformat() if gps and gps[0] == "on_site" else None,
                     "gate_evidence": {"arrival": arrival_evidence, "departure": departure_evidence},
                     "parking_arrived_at": parking["entry"].isoformat() if "entry" in parking else None,
                     "parking_departed_at": parking["exit"].isoformat() if "exit" in parking else None,
                     "primary_vehicle": primary,
                     "first_seen_at": span[0].isoformat() if span else None,
                     "last_seen_at": span[1].isoformat() if span else None})
    rank = {"on_site": 0, "recent_person": 1, "vehicle": 2, "earlier_person": 3, "earlier_vehicle": 3,
            "earlier_exit": 3, "earlier_inferred_exit": 3}
    return sorted(rows, key=lambda row: (not row["primary_vehicle"], rank[row["status"]], -datetime.fromisoformat(row["at"]).timestamp(), row["name"]))


def _configured_phone_trackers(option: str, hidden: set[str], domain: str = "device_tracker") -> dict[str, str]:
    links = {}
    for link in str(runtime_option(option, "")).split(","):
        entity, _, tracker = link.partition("=")
        if (PERSON_ID.fullmatch(entity) and entity not in hidden
                and re.fullmatch(rf"{domain}\.[a-z0-9_]+", tracker)):
            links[entity] = tracker
    return links


def admin_visit_zones(snapshot: dict) -> dict[str, dict]:
    return {
        label: (snapshot.get(entity) or {}).get("attributes") or {}
        for label, entity in (("Baiamonte", "zone.home"), ("Cantina Quantico", "zone.cantina_quantico"))
    }


def _confirmed_gps_zone(at: datetime, tracker: dict, zones: dict[str, dict], *, uptime: dict | None = None) -> str | None:
    return next((label for label, zone in zones.items()
                 if (result := _gps_position(at, tracker, zone, uptime=uptime)) and result[0] == "on_site"), None)


def admin_named_location(now: datetime, person: str, fix: dict, snapshot: dict) -> dict | None:
    """Resolve private places only for the person explicitly linked to each zone."""
    observed = _utc(fix.get("last_updated") or fix.get("last_reported"))
    if not observed or not timedelta(0) <= now - observed <= timedelta(hours=2):
        return None
    zones = {}
    for link in str(runtime_option("admin_people_location_zones", "")).split(","):
        owner, _, entity = link.strip().partition("=")
        if owner != person or not re.fullmatch(r"zone\.[a-z0-9_]+", entity) or entity == "zone.home":
            continue
        attrs = (snapshot.get(entity) or {}).get("attributes") or {}
        label = str(attrs.get("friendly_name") or "").strip()
        if label:
            zones[label] = attrs
    label = _confirmed_gps_zone(observed, fix, zones)
    if label:
        return {"name": label, "recent": now - observed <= GPS_RECENT
                and not _core_startup_report(observed, snapshot.get("sensor.uptime"))}
    return None


def _zone_visit_summary(
    fixes: list[dict], zones: dict[str, dict], now: datetime, *, uptime: dict | None = None,
) -> list[dict]:
    rows = {label: {"name": label, "observed_seconds": 0, "fixes": 0,
                    "first_fix_at": None, "last_fix_at": None, "current": False} for label in zones}
    ordered = sorted(
        ((at, event) for event in fixes if (at := _utc(event.get("last_updated") or event.get("last_changed")))),
        key=lambda entry: entry[0],
    )
    last_at = None
    last_zone = None
    for at, event in ordered:
        zone = _confirmed_gps_zone(at, {**event, "last_updated": at}, zones, uptime=uptime) if at <= now else None
        if zone:
            row = rows[zone]
            if zone == last_zone and last_at and at - last_at <= GPS_RECENT:
                row["observed_seconds"] += int((at - last_at).total_seconds())
            row["fixes"] += 1
            row["first_fix_at"] = row["first_fix_at"] or at.isoformat()
            row["last_fix_at"] = at.isoformat()
        last_at, last_zone = at, zone
    if last_at and last_zone and now - last_at <= GPS_RECENT:
        rows[last_zone]["current"] = True
    return list(rows.values())


@lru_cache(maxsize=64)
def admin_phone_visit_times(tracker: str, day: date, minute: int) -> dict:
    now = datetime.fromtimestamp(minute * 60 + 59, timezone.utc)
    snapshot = cached_home_assistant_directory()["states"]
    zones = admin_visit_zones(snapshot)
    start = datetime.combine(day, time.min, tzinfo=ROME).astimezone(timezone.utc)
    end = min(start.astimezone(ROME) + timedelta(days=1), now)
    token = home_assistant_token()
    if not token or end < start:
        raise ValueError("Home Assistant GPS history is unavailable.")
    query = urlencode({"end_time": end.isoformat(), "filter_entity_id": tracker,
                       "significant_changes_only": "0", "skip_initial_state": "1"})
    request = Request("http://supervisor/core/api/history/period/" + quote(start.isoformat(), safe="") + "?" + query,
                      headers={"Authorization": f"Bearer {token}"})
    with urlopen(request, timeout=8) as response:
        result = json.loads(response.read(2 * 1024 * 1024))
    fixes = result[0] if isinstance(result, list) and result and isinstance(result[0], list) else []
    return {"day": day.isoformat(), "zones": _zone_visit_summary(
        fixes, zones, end if day == now.astimezone(ROME).date() else now, uptime=snapshot.get("sensor.uptime"),
    )}


def display_presence() -> dict:
    global _cached_payload
    with _cache_lock:
        cached_at, cached = _cached_payload
        if cached is not None and monotonic() - cached_at < CACHE_SECONDS:
            return cached
        now = datetime.now(timezone.utc)
        profiles = {entity: profile for entity, profile in people_profiles().items() if isinstance(profile, dict)}
        home_assistant_people()  # Refresh the shared snapshot. An expired fallback cannot count as live.
        blocked = home_assistant_local_only_user_ids()
        snapshot = cached_home_assistant_directory()["states"]
        wifi_ssid_sensors = _configured_phone_trackers("presence_wifi_ssid_sensors", set(), "sensor")
        states = {entity: item for entity, item in snapshot.items()
                  if PERSON_ID.fullmatch(entity) or entity.startswith("device_tracker.")
                  or entity == "sensor.uptime" or entity in wifi_ssid_sensors.values()}
        hidden = {entity for entity, item in states.items() if (item.get("attributes") or {}).get("user_id") in blocked}
        hidden.update(entity for entity, profile in profiles.items() if profile.get("ha_user_id") in blocked)
        people, cars, camera_events = _presence_rows(now)
        directory = {str(car["person_entity"]): {"name": car.get("person_name")} for car in cars}
        directory.update({entity: {"name": (item.get("attributes") or {}).get("friendly_name")}
                          for entity, item in states.items() if PERSON_ID.fullmatch(entity)})
        for entity, profile in profiles.items():
            directory[entity] = {**directory.get(entity, {}), **profile}
        roster = [{**profile, "person_entity": entity} for entity, profile in directory.items() if entity not in hidden]
        cameras = [_camera_row(item, snapshot) for entity, item in snapshot.items() if entity.startswith("camera.")]
        people.extend(_named_eufy_sightings(now, cameras, roster, camera_events))
        departure_people = tuple(str(runtime_option("presence_quiet_departure_people", "")).split(","))
        departure_pair = departure_people if (
            len(departure_people) == 2 and len(set(departure_people)) == 2
            and all(PERSON_ID.fullmatch(entity) and entity not in hidden for entity in departure_people)
        ) else None
        rows = project_presence(now, {key: value for key, value in profiles.items() if key not in hidden},
                                {key: value for key, value in states.items() if key not in hidden},
                                [row for row in people if row["person_entity"] not in hidden],
                                [row for row in cars if row["person_entity"] not in hidden],
                                site_activity=tuple(row["detected_at"] for row in camera_events
                                                    if row.get("review_status") != "dismissed"),
                                quiet_departure_people=departure_pair,
                                wifi_phone_trackers=_configured_phone_trackers("presence_wifi_phone_trackers", hidden),
                                gps_phone_trackers=_configured_phone_trackers("presence_gps_phone_trackers", hidden),
                                estate_zone=(snapshot.get("zone.home") or {}).get("attributes"),
                                wifi_ssid_sensors={entity: sensor for entity, sensor in wifi_ssid_sensors.items()
                                                   if entity not in hidden},
                                wifi_network_names=frozenset(name.strip() for name in
                                    str(runtime_option("presence_wifi_network_names", "")).split(",") if name.strip()))
        groups = {"current": [], "earlier": []}
        counts = {"current": 0, "earlier": 0}
        for row in rows:
            group = "earlier" if row["status"].startswith("earlier") else "current"
            counts[group] += 1
            if len(groups[group]) == 5:
                continue
            path = row.pop("picture_path") or ""
            row["avatar"] = _portrait(path, int(now.timestamp() // 3600)) if isinstance(path, str) and path else None
            groups[group].append(row)
        payload = {"checked_at": now.isoformat(), **groups, "counts": counts,
                   "camera_activity": _garage_bbq_activity(now, cameras, camera_events, people)}
        _cached_payload = (monotonic(), payload)
        return payload


@lru_cache(maxsize=2)
def calendar_presence_days(minute: int) -> dict:
    """Publish date-level on-estate signals for the current and previous estate month."""
    now = datetime.fromtimestamp(minute * 60, timezone.utc)
    current_month = now.astimezone(ROME).date().replace(day=1)
    previous_month = (current_month - timedelta(days=1)).replace(day=1)
    start = datetime.combine(previous_month, time.min, ROME).astimezone(timezone.utc).replace(tzinfo=None)
    params = (estate_id(), start, (now + timedelta(minutes=1)).replace(tzinfo=None))
    named = fetch_all(
        "SELECT person_entity,MIN(observed_at) observed_at FROM worker_person_observations "
        "WHERE estate_id=%s AND observed_at BETWEEN %s AND %s AND review_status<>'rejected' "
        "AND observation_zone NOT IN ('front_gate','rear_gate') "
        "AND (review_status='confirmed' OR source_kind='eufy_familiar_person') "
        "GROUP BY person_entity,DATE(observed_at),HOUR(observed_at)",
        params,
    )
    detections = fetch_all(
        "SELECT camera_entity_id,MAX(camera_name) camera_name,MIN(detected_at) observed_at "
        "FROM camera_security_events WHERE estate_id=%s AND detected_at BETWEEN %s AND %s "
        "AND event_type IN ('person','recognized person') AND review_status<>'dismissed' "
        "GROUP BY camera_entity_id,DATE(detected_at),HOUR(detected_at)",
        params,
    )
    parking = fetch_all(
        "SELECT k.person_entity,MIN(m.observed_at) observed_at FROM estate_vehicle_movements m "
        "JOIN estate_known_vehicles k ON k.estate_id=m.estate_id AND k.id=m.known_vehicle_id "
        "WHERE m.estate_id=%s AND m.observed_at BETWEEN %s AND %s "
        "AND m.movement_state='parked' AND m.review_status='confirmed' "
        "AND m.observation_zone NOT IN ('front_gate','rear_gate') "
        "AND k.active=1 AND k.person_entity IS NOT NULL "
        "GROUP BY k.person_entity,DATE(m.observed_at),HOUR(m.observed_at)",
        params,
    )
    days: dict[str, dict[str, bool | str]] = {}
    parking = [{**row, "presence_source": "vehicle"} for row in parking]
    accepted = named + parking + [
        row for row in detections
        if _camera_zone(row["camera_entity_id"], row["camera_name"]) not in {"front_gate", "rear_gate"}
    ]
    for row in accepted:
        observed = _utc(row["observed_at"])
        if not observed:
            continue
        day = observed.astimezone(ROME).date()
        if not previous_month <= day <= now.astimezone(ROME).date():
            continue
        flags = days.setdefault(day.isoformat(), {"presence": True, "giancarlo": False})
        if row.get("person_entity") == "person.giancarlo":
            flags["giancarlo"] = True
            if flags.get("giancarlo_source") != "person":
                flags["giancarlo_source"] = row.get("presence_source") or "person"
    return {"days": days}
