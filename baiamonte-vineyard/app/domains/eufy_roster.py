"""Administrator-managed relationships between Eufy roster entries and estate people."""

from __future__ import annotations

import json
import logging
import re
import threading
from datetime import datetime, timezone
from time import monotonic
from typing import Any

from fastapi import HTTPException

from ..access import people_profiles
from ..db import execute, fetch_one, transaction
from ..service import audit, estate_id

LINKS_KEY = "eufy_person_links"
SNAPSHOT_KEY = "eufy_person_roster"
REFERENCE = re.compile(r"[a-f0-9]{24}")
PERSON = re.compile(r"person\.[a-z0-9_]+")
_refresh_lock = threading.Lock()
_next_sync = 0.0
_log = logging.getLogger(__name__)


def _settings(key: str, estate: str) -> dict:
    row = fetch_one("SELECT setting_value FROM app_settings WHERE estate_id=%s AND setting_key=%s", (estate, key)) or {}
    return json.loads(row.get("setting_value") or "{}")


def _label(name: Any) -> str:
    return " ".join(str(name or "").split())[:128]


def _people() -> dict[str, str]:
    from ..intelligence import home_assistant_people

    people = {entity: _label(profile.get("name")) for entity, profile in people_profiles().items()
              if PERSON.fullmatch(entity) and isinstance(profile, dict)}
    for state in home_assistant_people():
        entity = str(state.get("entity_id") or "")
        if PERSON.fullmatch(entity):
            people[entity] = people.get(entity) or _label((state.get("attributes") or {}).get("friendly_name"))
    return {entity: name or entity.removeprefix("person.").replace("_", " ").title()
            for entity, name in people.items()}


def eufy_roster_status() -> dict:
    estate = estate_id()
    provider = _settings(SNAPSHOT_KEY, estate)
    links = _settings(LINKS_KEY, estate)
    entries = {entry["reference"]: entry for entry in provider.get("entries", [])}
    return {"refreshed_at": provider.get("refreshed_at"), "partial": bool(provider.get("partial")),
            "entries": list(entries.values()), "links": list(links.values()), "people": _people()}


def refresh_eufy_roster() -> None:
    """Refresh only the protected HomeBase roster projection. Preserve a last good copy."""
    from ..intelligence import _ha_post

    if not _refresh_lock.acquire(blocking=False):
        raise HTTPException(409, "An Eufy roster refresh is already running.")
    try:
        response = _ha_post("/services/eufy_security/homebase_tables?return_response", {"days": 1}, timeout=75)
        payload = response.get("service_response", response) if isinstance(response, dict) else {}
        stations = payload.get("stations") or []
        entries = {}
        complete = bool(stations) and not payload.get("warnings")
        for station in stations:
            complete = complete and station.get("roster_status") == "loaded"
            for person in station.get("people") or []:
                name, reference = _label(person.get("name")), str(person.get("reference") or "")
                if person.get("recognized") and name and REFERENCE.fullmatch(reference):
                    entries[reference] = {"reference": reference, "name": name, "homebase": _label(station.get("name"))}
        previous = _settings(SNAPSHOT_KEY, estate_id())
        if not complete:
            for entry in previous.get("entries") or []:
                entries.setdefault(entry["reference"], entry)
        if not entries and not complete:
            raise HTTPException(503, "Eufy did not return a usable roster. Existing links are available below.")
        updated = {"entries": list(entries.values()), "partial": not complete,
                   "refreshed_at": datetime.now(timezone.utc).isoformat()}
        execute("INSERT INTO app_settings (estate_id,setting_key,setting_value) VALUES (%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)",
                (estate_id(), SNAPSHOT_KEY, json.dumps(updated)))
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(503, "Home Assistant could not refresh the Eufy roster. Check the Eufy connection.") from error
    finally:
        _refresh_lock.release()


def schedule_eufy_roster_refresh() -> None:
    """Refresh saved rosters periodically without blocking the camera worker."""
    global _next_sync
    now = monotonic()
    if now < _next_sync:
        return
    _next_sync = now + 6 * 3600
    estate = estate_id()
    if not (_settings(SNAPSHOT_KEY, estate) or _settings(LINKS_KEY, estate)):
        return

    def run():
        try:
            refresh_eufy_roster()
        except HTTPException as error:
            _log.info("Eufy roster refresh deferred (%s)", error.status_code)

    threading.Thread(target=run, name="eufy-roster-sync", daemon=True).start()


def save_eufy_roster_link(name: str, reference: str, person: str | None, actor: str) -> None:
    estate = estate_id()
    name, reference = _label(name), reference.strip()
    if reference:
        if not REFERENCE.fullmatch(reference):
            raise HTTPException(422, "Invalid Eufy roster reference.")
        row = next((entry for entry in _settings(SNAPSHOT_KEY, estate).get("entries", [])
                    if entry["reference"] == reference), None)
        if row:
            name = row["name"]
        elif person:
            raise HTTPException(404, "Refresh the Eufy roster before using this entry.")
    if not name or re.fullmatch(r"stranger\d+|unknown|unrecognized", name, re.I):
        raise HTTPException(422, "Provide the exact name from Eufy Familiar Faces.")
    if person and (not PERSON.fullmatch(person) or person not in _people()):
        raise HTTPException(422, "Choose an existing Home Assistant person.")
    key = reference or "name:" + name.casefold()
    with transaction() as (_, cursor):
        cursor.execute("INSERT IGNORE INTO app_settings (estate_id,setting_key,setting_value) VALUES (%s,%s,'{}')",
                       (estate, LINKS_KEY))
        cursor.execute("SELECT setting_value FROM app_settings WHERE estate_id=%s AND setting_key=%s FOR UPDATE",
                       (estate, LINKS_KEY))
        links = json.loads(cursor.fetchone()["setting_value"])
        if person:
            links[key] = {"reference": reference, "name": name, "person_entity": person}
        else:
            links.pop(key, None)
        cursor.execute("UPDATE app_settings SET setting_value=%s WHERE estate_id=%s AND setting_key=%s",
                       (json.dumps(links), estate, LINKS_KEY))
        audit(cursor, "update", "eufy_person_link", reference or name,
              {"name": name, "person_entity": person}, actor)


def configured_eufy_labels() -> dict[str, str | None]:
    """Only a unique configured provider name can override a received event label."""
    estate = estate_id()
    links = _settings(LINKS_KEY, estate)
    if not links:
        return {}
    entries = {row["reference"]: row["name"] for row in _settings(SNAPSHOT_KEY, estate).get("entries", [])}
    references_by_name: dict[str, set[str]] = {}
    for reference, name in entries.items():
        references_by_name.setdefault(name.casefold(), set()).add(reference)
    expected: dict[str, set[str]] = {}
    linked_references: dict[str, set[str]] = {}
    for link in links.values():
        reference = link["reference"]
        name = entries.get(reference) if reference else link["name"]
        if name:
            key = name.casefold()
            expected.setdefault(key, set()).add(link["person_entity"])
            linked_references.setdefault(key, set()).add(reference)
    return {
        key: next(iter(entities)) if len(entities) == 1 and (
            len(references_by_name.get(key, ())) <= 1 or references_by_name[key] <= linked_references[key]
        ) else None
        for key, entities in expected.items()
    }
