from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from app.domains import security, worker_vehicle_presence as people
from app import intelligence


def test_named_events_import_without_media_and_match_only_one_exact_camera(monkeypatch):
    now = datetime.now(timezone.utc).isoformat()
    events = [
        {"event_id": "event-a", "source": "homebase_pro_aic", "device_name": "Garage", "start": now,
         "ai": {"recognized_people": ["Alice", "stranger12"]},
         "ha_persons": [{"name": "Alice", "entity_id": "person.alice"}]},
        {"event_id": "event-b", "source": "homebase_pro_aic", "device_name": "Garage", "start": now,
         "recognized_people": ["Bob"]},
        {"event_id": "missing-date", "source": "homebase_pro_aic", "device_name": "Garage", "ai": {"recognized_people": ["Alice"]}},
        {"event_id": "partial-name", "source": "homebase_pro_aic", "device_name": "Gar", "start": now, "ai": {"recognized_people": ["Alice"]}},
        {"event_id": "bad-source", "source": "other", "device_name": "Garage", "start": now, "ai": {"recognized_people": ["Alice"]}},
        {"event_id": "future", "source": "homebase_pro_aic", "device_name": "Garage", "start": (datetime.now(timezone.utc)+timedelta(days=1)).isoformat(), "ai": {"recognized_people": ["Alice"]}},
    ]
    monkeypatch.setattr(intelligence, "_eufy_evidence_events", lambda: events)
    monkeypatch.setattr(security, "_camera_catalog", lambda: [{"entity_id": "camera.garage", "name": "Garage"}])
    monkeypatch.setattr(security, "people_profiles", lambda: {})
    captured = []
    monkeypatch.setattr(people, "_record_eufy_people", lambda triggers, profiles: captured.extend(triggers) or len(triggers))
    assert security._import_eufy_named_sightings([]) == 2
    assert [row["person_name"] for row in captured] == ["Alice", "Bob"]
    assert captured[0]["ha_person_entity"] == "person.alice"
    assert captured[1]["ha_person_entity"] is None
    assert all(row["detected_at"] == now and row["camera_entity_id"] == "camera.garage" for row in captured)
    assert not any("image" in key for row in captured for key in row)
    monkeypatch.setattr(security, "_camera_catalog", lambda: [{"entity_id": "camera.a", "name": "Garage"}, {"entity_id": "camera.b", "name": "Garage"}])
    assert security._import_eufy_named_sightings([]) == 0


def test_native_event_sightings_deduplicate_by_event_and_name_without_fake_confidence(monkeypatch):
    rows = []
    seen = set()
    class Cursor:
        rowcount = 0
        def execute(self, _sql, values):
            self.rowcount = int(values[9] not in seen)
            seen.add(values[9])
            rows.append(values)
    @contextmanager
    def transaction():
        yield None, Cursor()
    from app.domains import eufy_roster

    monkeypatch.setattr(people, "transaction", transaction)
    monkeypatch.setattr(people, "estate_id", lambda: "estate")
    monkeypatch.setattr(eufy_roster, "configured_eufy_labels", lambda: {})
    trigger = {"person_name": "Alice", "camera_entity_id": "camera.garage", "camera_name": "Garage",
               "detected_at": "2026-11-30T09:00:00+00:00", "eufy_event_id": "native-event", "ha_person_entity": "person.alice"}
    assert people._record_eufy_people([trigger], []) == 1
    assert people._record_eufy_people([trigger], []) == 0
    assert rows[0][1] == "person.alice"
    assert rows[0][6] == datetime(2026, 11, 30, 9)
    assert rows[0][7:9] == ("eufy_familiar_person", 0)
    assert '"provider_confidence_available": false' in rows[0][-1]


def test_identity_and_stored_frames_share_one_query_without_an_image_request(monkeypatch):
    source = {"camera_entity_id": "camera.garage", "source_role": "supporting", "always_analyze": False}
    events = [{"event_id": "one"}]
    reads = []
    def index(**_kwargs):
        reads.append(True)
        return events
    monkeypatch.setattr(security, "security_camera_sources", lambda **_: [source])
    monkeypatch.setattr(security, "home_assistant_token", lambda: "token")
    monkeypatch.setattr(intelligence, "_eufy_evidence_events", index)
    def identities(sources, **kwargs):
        assert kwargs["events"] is events
        return 1
    def frames(_token, sources, **kwargs):
        assert kwargs["events"] is events
        return []
    monkeypatch.setattr(security, "_import_eufy_named_sightings", identities)
    monkeypatch.setattr(security, "_unseen_stored_security_frames", frames)
    outcome = security.refresh_estate_vehicle_security()
    assert outcome["updated"] and outcome["homebase"]["named_people_saved"] == 1
    assert len(reads) == 1


def test_native_metadata_import_does_not_require_vehicle_camera_configuration(monkeypatch):
    seen = []
    monkeypatch.setattr(security, "security_camera_sources", lambda **_: [])
    monkeypatch.setattr(security, "home_assistant_token", lambda: "token")
    monkeypatch.setattr(intelligence, "_eufy_evidence_events", lambda **_: [])
    monkeypatch.setattr(security, "_import_eufy_named_sightings", lambda *_, **__: seen.append(True) or 2)
    outcome = security.refresh_estate_vehicle_security()
    assert seen and outcome["updated"]
    assert outcome["homebase"]["named_people_saved"] == 2
    assert not outcome["configured"]


def test_sighting_markup_distinguishes_missing_confidence_from_a_real_zero():
    import subprocess
    script = r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('app/static/assets/security.js','utf8');
const snippet=source.slice(source.indexOf('function securityConfidenceLabel'),source.indexOf('function securityMovementMarkup'));
const list={};const ctx={$:()=>list,esc:String,bindSecurityMovements:()=>{}};
vm.runInNewContext(snippet,ctx);
for(const value of [null,undefined,'']){
 ctx.renderSecurityPersonSightings([{name:'Alice',confidence_pct:value}],'today');
 assert(list.innerHTML.includes('Confidence unavailable'));
 assert(!list.innerHTML.includes('0% confidence'));
}
for(const value of [0,82]){
 ctx.renderSecurityPersonSightings([{name:'Alice',confidence_pct:value}],'today');
 assert(list.innerHTML.includes(`${value}% confidence`));
}
'''
    subprocess.run(["node", "-e", script], check=True)


def test_sightings_api_preserves_zero_and_honors_explicit_provider_availability(monkeypatch):
    from datetime import date
    from decimal import Decimal
    rows = [
        {"id": "manual", "confidence_pct": Decimal("0"), "evidence": {}},
        {"id": "native", "confidence_pct": Decimal("0"), "evidence": '{"provider_confidence_available":false}'},
        {"id": "provided", "confidence_pct": 82, "evidence": {"provider_confidence_available": True}},
    ]
    responses = iter([rows, []])
    monkeypatch.setattr(security, "fetch_all", lambda *args: next(responses))
    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    result = {item["id"]: item for item in security._recent_recognized_sightings(date(2026, 11, 30))}
    assert result["person:manual"]["confidence_pct"] == 0
    assert result["person:native"]["confidence_pct"] is None
    assert result["person:provided"]["confidence_pct"] == 82
    assert all("evidence" not in item for item in result.values())


def test_retained_person_events_record_once_without_promoting_motion_or_inventing_names(monkeypatch):
    now = datetime.now(timezone.utc).isoformat()
    garage = {"source": "homebase_local", "device_name": "Garage", "start": now}
    events = [
        {**garage, "event_id": "night", "ai": {"categories": ["person"]}},
        {**garage, "event_id": "night", "ai_categories": ["person"]},
        {**garage, "event_id": "face", "ai_categories": ["face"]},
        {**garage, "event_id": "motion", "ai_categories": ["motion"]},
        {**garage, "event_id": "no-time", "start": "", "ai_categories": ["person"]},
    ]
    monkeypatch.setattr(security, "_camera_catalog", lambda: [{"entity_id": "camera.garage", "name": "Garage"}])
    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    ids = set()

    class Cursor:
        rowcount = 0

        def execute(self, sql, values):
            assert "INSERT IGNORE INTO camera_security_events" in sql
            assert "ended_at" in sql
            assert values[5] == "buildings"
            assert values[6] == values[7] == values[8]
            self.rowcount = int(values[2] not in ids)
            ids.add(values[2])

    @contextmanager
    def transaction():
        yield None, Cursor()

    monkeypatch.setattr(security, "transaction", transaction)
    records = security._eufy_person_records([], events)
    assert [r["eufy_event_id"] for r in records] == ["night", "face"]
    assert all(not r["labels"] for r in records)
    assert security._import_eufy_named_sightings([], records=records) == 0
    assert security._save_eufy_person_recordings(records) == 2
    assert security._save_eufy_person_recordings(records) == 0


def test_edge_name_is_recorded_at_the_person_event_time_only():
    when = datetime.now(timezone.utc) - timedelta(seconds=50)
    garage = {"entity_id": "camera.garage", "name": "Garage", "person_name": "Sample person",
              "person_name_at": (when + timedelta(seconds=8)).isoformat(),
              "detections": {"recognized person": {"active": True, "last_changed": when.isoformat()}}}
    assert intelligence._edge_named_person_trigger(garage)["detected_at"] == when.isoformat()
    assert intelligence._edge_named_person_trigger({**garage, "person_name_at": ""}) is None
    assert intelligence._edge_named_person_trigger({
        **garage, "person_name_at": (when - timedelta(minutes=5)).isoformat(),
    }) is None
