from datetime import date, datetime
import io
from unittest.mock import patch

from PIL import Image

from app.domains.security import (
    _camera_configuration_audit,
    _combine_plate_patterns,
    _day_bounds,
    _known_vehicle_identity_basis,
    _merge_plate_patterns,
    _plate_crop,
    _vehicle_plate_search_crop,
    _plate,
    _recent_recognized_sightings,
    _review_status_for_finding,
    configured_security_camera_ids,
    _stored_event_source,
)
from app.intelligence import _best_eufy_recognition_image


def test_security_migration_keeps_camera_pipeline_movement_ledger_and_known_cars():
    migration = open("db/migrations/139_estate_security_vehicle_pipeline.sql", encoding="utf-8").read()
    assert "CREATE TABLE IF NOT EXISTS estate_security_cameras" in migration
    assert "CREATE TABLE IF NOT EXISTS estate_vehicle_movements" in migration
    assert "CREATE TABLE IF NOT EXISTS estate_known_vehicles" in migration
    assert "license_plate" in migration
    assert "front_right_entry" in migration
    assert "camera.vineyard_north','Main Parking'" in migration


def test_plate_normalization_never_invents_characters():
    assert _plate(" ab-123 cd ") == "AB-123 CD"
    assert _plate("IT • XY 42!") == "IT  XY 42"
    assert _plate(None) is None


def test_known_vehicle_identity_uses_stable_evidence_not_free_text_tags():
    golf = _known_vehicle_identity_basis(None, "person.giancarlo", "silver", "Volkswagen", "Golf", "hatchback")
    assert golf == "appearance:person.giancarlo|silver|volkswagen|golf|hatchback"
    assert _known_vehicle_identity_basis("AB123CD", "person.giancarlo", None, None, None, None) == "plate:AB123CD"
    assert _known_vehicle_identity_basis(None, "person.giancarlo", "white", "unknown", "unknown", "vehicle") is None
    assert _known_vehicle_identity_basis(None, "person.giancarlo", "black", None, None, "SUV") is None
    assert _known_vehicle_identity_basis(None, None, "silver", "Volkswagen", "Golf", "hatchback") is None


def test_plate_crop_uses_original_frame_and_enlarges_the_plate_region():
    source = Image.new("RGB", (1600, 900), "navy")
    buffer = io.BytesIO()
    source.save(buffer, format="JPEG", quality=95)

    cropped = _plate_crop(buffer.getvalue(), [400, 600, 600, 680])

    assert cropped is not None
    result = Image.open(io.BytesIO(cropped))
    assert result.width >= 1200
    assert result.height > 100
    assert _plate_crop(buffer.getvalue(), [500, 500, 500, 600]) is None


def test_vehicle_box_provides_a_lower_vehicle_plate_search_crop():
    source = Image.new("RGB", (1600, 900), "navy")
    buffer = io.BytesIO()
    source.save(buffer, format="JPEG", quality=95)

    cropped = _vehicle_plate_search_crop(buffer.getvalue(), [200, 150, 800, 850])

    assert cropped is not None
    result = Image.open(io.BytesIO(cropped))
    assert result.width >= 1200
    assert result.height > 200


def test_recognition_prefers_larger_stored_homebase_frame_and_carries_ai_metadata():
    fallback_buffer = io.BytesIO()
    Image.new("RGB", (640, 360), "gray").save(fallback_buffer, format="JPEG")
    homebase_buffer = io.BytesIO()
    Image.new("RGB", (1920, 1080), "green").save(homebase_buffer, format="JPEG")

    class Headers:
        @staticmethod
        def get_content_type():
            return "image/jpeg"

    class Response:
        headers = Headers()

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self, _limit):
            return homebase_buffer.getvalue()

    trigger = {
        "camera_entity_id": "camera.front_gate_doorbell",
        "camera_name": "Front Gate Doorbell",
        "detected_at": "2026-10-25T08:00:00Z",
        "event_types": ["vehicle"],
    }
    events = [{
        "device_name": "Front Gate Doorbell", "start": "2026-10-25T08:00:12Z",
        "recognition_image_url": "/api/baiamonte_eufy/evidence/abc/recognition-image",
        "source": "homebase_pro_aic", "storage": "emmc", "trigger_type": 2,
        "ai_categories": ["person", "vehicle"], "recognized_faces": 1,
        "ai": {"categories": ["face"], "crops": [{"has_image": True}]},
    }]
    with patch("app.intelligence._eufy_evidence_events", return_value=events), patch(
        "app.intelligence.urllib.request.urlopen", return_value=Response()
    ):
        image, content_type, source = _best_eufy_recognition_image(
            "token", trigger, fallback_buffer.getvalue(), "image/jpeg", strict_event_match=True,
        )

    assert Image.open(io.BytesIO(image)).size == (1920, 1080)
    assert content_type == "image/jpeg"
    assert source == "homebase_stored_recording"
    assert trigger["homebase_ai_categories"] == ["person", "vehicle", "face"]
    assert "homebase_ai:vehicle" in trigger["event_types"]
    assert "eufy_source:homebase_pro_aic" in trigger["event_types"]
    assert "image_source:homebase_stored_recording" in trigger["event_types"]
    assert "timestamp_source:homebase_recording" in trigger["event_types"]
    assert trigger["detected_at"] == "2026-10-25T08:00:12Z"


def test_gate_frame_replacement_rejects_nearby_cameras_and_other_events():
    from app.intelligence import _best_eufy_recognition_image

    trigger = {"camera_name": "Rear Gate", "detected_at": "2026-12-03T08:00:00Z"}
    frames = [
        {"device_name": "Rear Gate 360", "start": "2026-12-03T08:00:00Z"},
        {"device_name": "Rear Gate", "start": "2026-12-03T08:02:00Z"},
    ]
    for frame in frames:
        frame["recognition_image_url"] = "/api/baiamonte_eufy/evidence/test/recognition-image"
    with patch("app.intelligence._eufy_evidence_events", return_value=frames), patch(
        "app.intelligence.urllib.request.urlopen",
    ) as request:
        assert _best_eufy_recognition_image("token", trigger, b"event", "image/jpeg", strict_event_match=True) == (
            b"event", "image/jpeg", "home_assistant_event_image",
        )
    request.assert_not_called()


def test_retained_gate_capture_survives_expired_alert_without_using_stale_images():
    from datetime import datetime, timezone
    from app.intelligence import _retained_gate_event_triggers

    now = datetime(2026, 12, 3, 8, 15, tzinfo=timezone.utc)
    camera = {
        "entity_id": "camera.rear_gate",
        "event_image_entity_id": "image.rear_gate_camera",
        "event_image_available": True,
        "event_image_captured_at": "2026-12-03T08:02:00Z",
        "detections": {"vehicle": {"active": False}},
    }
    rows = _retained_gate_event_triggers({"cameras": [
        camera,
        {**camera, "entity_id": "camera.rear_gate_360", "event_image_captured_at": "2026-12-03T07:42:00Z"},
        {**camera, "entity_id": "camera.kitchen"},
    ]}, {"camera.rear_gate", "camera.rear_gate_360"}, now)
    assert [(row["camera_entity_id"], row["detected_at"]) for row in rows] == [
        ("camera.rear_gate", "2026-12-03T08:02:00+00:00"),
    ]


def test_fast_gate_poll_uses_new_retained_images_once_without_refreshing_other_cameras(monkeypatch):
    from app import intelligence, process_control
    from app.domains import camera_routes, security

    camera = {"camera_entity_id": "camera.front_gate", "source_role": "doorbell"}
    trigger = {"camera_entity_id": "camera.front_gate", "detected_at": "2026-12-03T08:02:00Z"}
    recording = {"event_id": "clip1"}
    monkeypatch.setattr(process_control, "process_controls",
                        lambda: {"paused": False, "processes": {"cameras": {"enabled": True}}})
    monkeypatch.setattr(security, "home_assistant_token", lambda: "token")
    monkeypatch.setattr(security, "security_camera_sources", lambda **_: [camera, {"source_role": "parking"}])
    monkeypatch.setattr(intelligence, "_eufy_evidence_events", lambda **_: [recording])
    monkeypatch.setattr(camera_routes, "camera_dashboard", lambda: {})
    monkeypatch.setattr(intelligence, "_retained_gate_event_triggers", lambda *_: [trigger])
    analyzed = []
    monkeypatch.setattr(security, "_analyze_security_trigger",
                        lambda _, source, event: analyzed.append((source, event)) or {"updated": True})
    def stored(_, sources, *, handled_recordings, **kwargs):
        assert sources == [camera]
        assert kwargs["candidate_limit"] == 2
        return [] if "clip1" in handled_recordings else [(camera, b"frame", "image/jpeg", {"recording_id": "clip1"})]
    monkeypatch.setattr(security, "_unseen_stored_security_frames", stored)
    monkeypatch.setattr(security, "_save_analysis",
                        lambda source, _frame, _type, event: analyzed.append((source, event)) or {"updated": True})
    seen, handled = {}, set()
    security._poll_recent_gate_events(seen, handled)
    security._poll_recent_gate_events(seen, handled)
    assert analyzed == [(camera, trigger), (camera, {"recording_id": "clip1"})]


def test_parking_references_prefer_latest_human_review_and_exclude_conflicting_crops(monkeypatch):
    import io
    from PIL import Image
    from app.domains import security

    records = [
        {"known_vehicle_id": "golf", "evidence_id": "golf-new", "front_direction": "left"},
        {"known_vehicle_id": "opel", "evidence_id": "opel-new", "front_direction": "left"},
        {"known_vehicle_id": "golf", "evidence_id": "ambiguous", "front_direction": "right"},
        {"known_vehicle_id": "opel", "evidence_id": "ambiguous", "front_direction": "right"},
        {"known_vehicle_id": "golf", "evidence_id": "golf-side", "front_direction": "right"},
        {"known_vehicle_id": "opel", "evidence_id": "opel-side", "front_direction": "right"},
    ]
    loaded = []
    def fetch(query, params):
        assert "PARTITION BY m.known_vehicle_id,m.evidence_id" in query
        assert "PARTITION BY known_vehicle_id" in query
        assert "ORDER BY reviewed_at DESC,observed_at DESC,id" in query
        assert "automatic_parking_repeat" in query
        assert params == ("estate", "camera.parking", "golf", "opel")
        return records

    def read(evidence_id):
        loaded.append(evidence_id)
        content = io.BytesIO()
        Image.new("RGB", (100, 50), "gray").save(content, "JPEG")
        return {}, content.getvalue()

    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "fetch_all", fetch)
    monkeypatch.setattr(security, "read_camera_evidence", read)
    result = security._reviewed_parking_references("camera.parking", {"golf", "opel"})
    assert {vehicle: len(crops) for vehicle, crops in result.items()} == {"golf": 2, "opel": 2}
    assert loaded == ["golf-new", "opel-new", "golf-side", "opel-side"]



def test_parking_references_keep_different_capture_periods_after_batch_review(monkeypatch):
    from datetime import datetime, timedelta

    from app.domains import security

    observed = datetime(2026, 1, 10, 15)
    records = [
        {"known_vehicle_id": "car", "evidence_id": evidence, "front_direction": "unclear",
         "observed_at": observed - timedelta(minutes=minutes)}
        for evidence, minutes in (("latest", 0), ("same-lighting", 4), ("earlier", 90), ("morning", 360))
    ]

    def fetch(query, params):
        assert "ORDER BY period_rank,reviewed_at DESC,observed_at DESC,id" in query
        assert "e.width_px>=75" in query
        return records

    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "fetch_all", fetch)
    monkeypatch.setattr(security, "_parking_reference_image", lambda key: key.encode())

    assert security._reviewed_parking_references(
        "camera.parking", {"car"}, observed, samples_per_vehicle=3,
    ) == {"car": [b"latest", b"earlier", b"morning"]}


def test_plate_learning_combines_only_consistent_multi_frame_patterns():
    assert _merge_plate_patterns(["AB?23CD", "A?123CD"]) == "AB123CD"
    assert _merge_plate_patterns(["AB?23CD"]) is None
    assert _merge_plate_patterns(["AB?23CD", "AX123CD"]) is None
    assert _merge_plate_patterns(["AB?????", "??123CD"]) is None
    assert _combine_plate_patterns(["AB?23CD", "A?123CD"]) == "AB123CD"
    assert _combine_plate_patterns(["AB?23CD", "AX123CD"]) == "A?123CD"
    assert _combine_plate_patterns(["AB?????", "??123CD"]) is None


def test_plate_learning_migration_retains_distinct_frame_evidence():
    migration = open("db/migrations/219_vehicle_plate_learning.sql", encoding="utf-8").read()
    assert "CREATE TABLE IF NOT EXISTS estate_vehicle_plate_reads" in migration
    assert "frame_sha256 CHAR(64)" in migration
    assert "vehicle_identity_key VARCHAR(128)" in migration
    assert "UNIQUE KEY uq_estate_vehicle_plate_source" in migration
    retry = open("db/migrations/222_retry_unreadable_plate_frames.sql", encoding="utf-8").read()
    assert "plate_pattern IS NULL" in retry
    assert "confidence_pct < 45" in retry


def test_only_routine_high_confidence_known_vehicles_clear_automatically():
    known = {"id": "vehicle-1", "flagged": False}
    assert _review_status_for_finding(known, "entry", 94) == "confirmed"
    assert _review_status_for_finding(known, "unknown", 99) == "unreviewed"
    assert _review_status_for_finding(known, "parked", 89.99) == "unreviewed"
    assert _review_status_for_finding({**known, "flagged": True}, "entry", 99) == "unreviewed"
    assert _review_status_for_finding(None, "entry", 99) == "unreviewed"


def test_security_day_uses_rome_bounds_converted_to_utc():
    start, end = _day_bounds(date(2026, 8, 31))
    assert start.isoformat().startswith("2026-08-30T22:00")
    assert end.isoformat().startswith("2026-08-31T21:59:59")


def test_security_camera_audit_reports_unavailable_and_renamed_sources():
    sources = [{"camera_entity_id": "camera.gate", "display_name": "Old Gate", "enabled": 1}]
    catalog = [{"entity_id": "camera.gate", "name": "Front Gate", "available": False}]
    audit = _camera_configuration_audit(sources, catalog)
    assert audit["status"] == "attention"
    assert len(audit["unavailable"]) == 1
    assert audit["name_drift"][0]["current_name"] == "Front Gate"


@patch("app.domains.security.security_camera_sources", return_value=[
    {"camera_entity_id": "camera.main_parking"},
    {"camera_entity_id": "camera.rear_gate_360"},
])
def test_configured_security_cameras_feed_event_trigger_selection(_sources):
    assert configured_security_camera_ids() == {"camera.main_parking", "camera.rear_gate_360"}


def test_admin_security_ui_has_stats_review_camera_and_known_car_controls():
    page = open("app/static/index.html", encoding="utf-8").read()
    script = open("app/static/assets/security.js", encoding="utf-8").read()
    styles = open("app/static/assets/security.css", encoding="utf-8").read()
    assert 'data-view="admin-security"' in page
    assert 'id="securityKnownStats"' in page
    assert 'id="securityReviewList"' in page
    assert 'id="securityPrimaryKpis"' in page
    assert "Camera pipeline configuration" in page
    assert 'id="securityMovementDialog"' in page
    assert "known_observations" in script
    assert "View frame" in script
    assert "Confirm and learn" in page
    assert "always_analyze" in script
    assert "renderSecurityReviewQueue" in script
    assert "saveSecurityReview" in script
    assert "502|503|504" in script
    assert "cache:'no-store'" in script
    assert "securityActionStatus" in page
    assert "Analyze cameras" in page
    assert 'id="securityPersonSightings"' in page
    assert "renderSecurityPersonSightings" in script
    assert "recent_recognized_sightings" in script
    assert "api/v1/admin/security/movements/${encodeURIComponent(id)}" in script
    assert "async function openSecurityReview" in script
    assert "loadSecurityReviewEvidence(row)" in script
    assert "admin/vehicle-learning/evidence/${encodeURIComponent(evidenceId)}" in script
    assert "#securityMovementDialog{" in styles
    assert ".security-review-evidence" in styles
    assert "option.value===linkedPerson" in script
    assert "staffSelect.dispatchEvent(new Event('change'" in script


def test_security_dashboard_combines_familiar_people_and_recognized_vehicles():
    source = open("app/domains/security.py", encoding="utf-8").read()
    assert "def _recent_recognized_sightings" in source
    assert "worker_person_observations" in source
    assert '"source_kind": "recognized_vehicle"' in source
    assert '"recognized_sightings"' in source
    assert '"recent_recognized_sightings"' in source
    assert '@router.get("/movements/{movement_id}"' in source


@patch("app.domains.security.estate_id", return_value="estate-1")
@patch("app.domains.security.fetch_all")
def test_recent_recognized_sightings_labels_vehicle_identity_as_vehicle_evidence(fetch_all, _estate_id):
    fetch_all.side_effect = [[], [{
        "id": "movement-1", "staff_person_entity": "person.giancarlo", "staff_name": "Giancarlo Pefumi",
        "camera_entity_id": "camera.gate_doorbell_2", "camera_name": "Front Gate Doorbell",
        "observation_zone": "front_gate", "observed_at": datetime(2026, 10, 24, 20, 53),
        "staff_match_confidence_pct": None, "confidence_pct": 87, "review_status": "unreviewed",
        "tag_label": "Giancarlo · silver Volkswagen Golf", "vehicle_color": "silver",
        "vehicle_make": "Volkswagen", "vehicle_model": "Golf",
    }]]

    rows = _recent_recognized_sightings(date(2026, 10, 25))

    assert rows[0]["name"] == "Giancarlo Pefumi"
    assert rows[0]["source_kind"] == "recognized_vehicle"
    assert rows[0]["source_label"] == "Recognized vehicle · silver Volkswagen Golf"
    assert rows[0]["confidence_pct"] == 87
    assert rows[0]["observed_at"].isoformat().startswith("2026-10-24T22:53:00+02:00")
    assert rows[0]["movement"]["id"] == "movement-1"
    assert rows[0]["movement"]["observed_at"].isoformat().startswith("2026-10-24T22:53:00+02:00")


def test_camera_refresh_pipeline_runs_estate_security_in_parallel_with_attendance():
    source = open("app/intelligence.py", encoding="utf-8").read()
    assert "configured_security_camera_ids" in source
    assert "refresh_estate_vehicle_security" in source
    assert '"estate_security": estate_security' in source


def test_staff_vehicle_profiles_accept_an_optional_deliberately_recorded_plate():
    main = open("app/main.py", encoding="utf-8").read()
    people = open("app/static/assets/people.js", encoding="utf-8").read()
    assert '("make", "model", "type", "color", "plate", "notes")' in main
    assert "Plate · optional" in people
    assert "vehicle_${index}_plate" in people


def test_presence_coverage_migration_adds_front_gate_dedup_and_owner_vehicle_corrections():
    migration = open("db/migrations/217_presence_camera_coverage.sql", encoding="utf-8").read()
    assert "CREATE TABLE IF NOT EXISTS estate_vehicle_frame_checks" in migration
    assert "camera.gate_doorbell_2','Front Gate Doorbell'" in migration
    assert "Giancarlo · silver Volkswagen Golf" in migration
    assert "Nunzio · blue Fiat 160 truck" in migration
    assert "Historical rental · white Peugeot 4000 wagon" in migration


def test_giancarlo_duplicate_vehicle_correction_preserves_the_rental_history():
    migration = open("db/migrations/218_reconcile_giancarlo_vehicle_duplicate.sql", encoding="utf-8").read()
    assert "person_entity='person.giancarlo'" in migration
    assert "LOWER(COALESCE(vehicle_color,''))='white'" in migration
    assert "Historical rental · white Peugeot 4000 wagon" in migration
    assert "movement.staff_person_entity='person.david_rahamin'" in migration
    assert "SET active=0" in migration


def test_security_scheduler_uses_recurring_sources_and_frame_deduplication():
    source = open("app/domains/security.py", encoding="utf-8").read()
    assert "_next_gate_camera(recurring)" in source
    assert 'source.get("always_analyze")' in source
    assert "estate_vehicle_frame_checks" in source
    assert "known_candidates = {str(row[\"id\"]): row for row in _known_vehicle_candidates()}" in source
    assert "all_recurring=True" in source
    assert 'response.headers["Cache-Control"] = "private, no-store, max-age=0"' in source


def test_retained_homebase_event_matches_one_configured_security_camera():
    sources = [
        {"camera_entity_id": "camera.gate_doorbell_2", "display_name": "Front Gate Doorbell"},
        {"camera_entity_id": "camera.vineyard_north", "display_name": "Main Parking"},
    ]

    matched = _stored_event_source({"device_name": "Front Gate Doorbell"}, sources)

    assert matched is sources[0]


def test_security_pipeline_recovers_saved_events_and_reports_last_checks():
    source = open("app/domains/security.py", encoding="utf-8").read()
    script = open("app/static/assets/security.js", encoding="utf-8").read()
    assert "_unseen_stored_security_frames" in source
    assert "image_source:homebase_stored_recording" in source
    assert "_fresh_security_camera_image" in source
    assert '"camera_checks": list(latest_by_camera.values())' in source
    assert '"camera_events": camera_event_count' in source
    assert '"analysis_process": analysis_process' in source
    assert "Last camera analysis" in script
    assert "Camera events today" in script


def test_security_event_ingestion_cannot_be_scheduled_more_than_fifteen_minutes_apart():
    controls = open("app/process_control.py", encoding="utf-8").read()
    source = open("app/domains/security.py", encoding="utf-8").read()
    assert 'PROCESS_MAX_MINUTES["cameras"] = 15' in controls
    assert "_fresh_security_camera_image" in source
    assert 'source["source_role"] == "parking"' in source
    assert "selected_sources.append(gate)" in source
    assert "ThreadPoolExecutor" in source
    assert "max_workers=min(3, len(selected_sources))" in source


def test_access_rotation_uses_last_attempt_and_never_selects_supporting_camera(monkeypatch):
    import json
    from datetime import datetime
    from app.domains import security

    supporting = {"camera_entity_id": "front_yard", "source_role": "supporting"}
    rear = {"camera_entity_id": "rear_gate", "source_role": "entry_exit"}
    front = {"camera_entity_id": "front_doorbell", "source_role": "doorbell"}
    checked = {"camera": "rear_gate", "duplicate": True}
    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "fetch_all", lambda *_: [{
        "occurred_at": datetime(2026, 11, 30, 14),
        "payload": json.dumps({"estate_security": {"results": [checked]}}),
    }])
    assert security._next_gate_camera([supporting, rear, front]) is front


def test_parking_triggers_do_not_prevent_gate_archive_or_fallback(monkeypatch):
    from app import intelligence
    from app.domains import security

    parking = {"camera_entity_id": "parking", "source_role": "parking", "always_analyze": True}
    gate = {"camera_entity_id": "gate", "source_role": "entry_exit", "always_analyze": True}
    searched = []
    monkeypatch.setattr(security, "security_camera_sources", lambda **_: [parking, gate])
    monkeypatch.setattr(security, "home_assistant_token", lambda: "token")
    monkeypatch.setattr(intelligence, "_home_assistant_image", lambda *_, **__: (b"event", "image/jpeg"))
    monkeypatch.setattr(intelligence, "_best_eufy_recognition_image",
                        lambda *args, **_: (args[2], args[3], "test"))
    monkeypatch.setattr(security, "_unseen_stored_security_frames", lambda _, sources, **__: searched.extend(sources) or [])
    monkeypatch.setattr(security, "_next_gate_camera", lambda _: gate)
    monkeypatch.setattr(security, "_fresh_security_camera_image", lambda *_: (b"still", "image/jpeg"))
    monkeypatch.setattr(security, "_save_analysis", lambda source, *args: {
        "camera": source["camera_entity_id"], "screened": True,
    })
    outcome = security.refresh_estate_vehicle_security(event_triggers=[
        {"camera_entity_id": "parking", "event_image_entity_id": "image.parking"},
    ])
    assert searched == [gate]
    assert [row["camera"] for row in outcome["results"]] == ["parking", "gate"]
    searched.clear()
    outcome = security.refresh_estate_vehicle_security(event_triggers=[
        {"camera_entity_id": "gate", "event_image_entity_id": "image.gate"},
    ])
    assert searched == [gate]
    assert [row["camera"] for row in outcome["results"]] == ["gate"]


def test_review_loads_sibling_detections_from_the_exact_camera_capture(monkeypatch):
    from datetime import datetime
    from app.domains import security

    at = datetime(2026, 11, 30, 11, 27, 34, 640041)
    first = {"id": "first", "vehicle_index": 0, "evidence_id": "crop-a", "staff_name": "First staff member"}
    second = {"id": "second", "vehicle_index": 1, "evidence_id": "crop-b", "staff_name": "Second staff member"}
    row = {**first, "camera_entity_id": "camera.vineyard_north", "observed_at": at}
    monkeypatch.setattr(security, "estate_id", lambda: "estate")

    def fetch(query, values):
        assert "camera_entity_id=%s AND observed_at=%s" in query
        assert values == ("estate", "camera.vineyard_north", at)
        return [first, second]

    monkeypatch.setattr(security, "fetch_all", fetch)
    assert security._other_vehicles_in_frame(row) == [second]

    monkeypatch.setattr(security, "fetch_all", lambda *_: [first, {**second, "vehicle_index": 0}])
    assert security._other_vehicles_in_frame(row) == []


def test_reviewed_gate_identity_can_support_parking_without_treating_it_as_a_plate_read():
    from datetime import datetime
    from app.domains.security import _parking_gate_candidates

    entry = dict(known_vehicle_id="opel", movement_state="entry", review_status="confirmed",
                 reviewed_by="operator", observed_at=datetime(2026, 12, 4, 8),
                 evidence_id="frame", display_name="Opel", camera_name="Gate", registered_plate="AB123CD")
    assert _parking_gate_candidates([entry]) == []
    assert [row["known_vehicle_id"] for row in _parking_gate_candidates([entry], include_reviewed_identity=True)] == ["opel"]
    assert _parking_gate_candidates([{**entry, "reviewed_by": "automatic_known_vehicle"}], include_reviewed_identity=True) == []
    assert _parking_gate_candidates([{**entry, "movement_state": "exit"}, entry], include_reviewed_identity=True) == []


def test_exact_duplicate_confirmed_gate_crossings_display_once():
    from app.domains.security import _distinct_confirmed_gate_crossings

    a = dict(id="first", camera_entity_id="camera.gate", known_vehicle_id="opel",
             observed_at="2026-12-04T13:26:58Z", review_status="confirmed",
             observation_zone="front_gate", movement_state="exit")
    duplicate = {**a, "id": "duplicate"}
    different_car = {**a, "id": "different_car", "known_vehicle_id": "golf"}
    unreviewed = {**a, "id": "unreviewed", "review_status": "unreviewed"}
    assert _distinct_confirmed_gate_crossings([a, duplicate, different_car, unreviewed]) == [a, different_car, unreviewed]


def test_gate_visit_review_can_confirm_an_unregistered_vehicle_without_learning(monkeypatch):
    from contextlib import nullcontext
    from app.domains import security

    statements = []
    retained = []

    class Cursor:
        def execute(self, query, params):
            statements.append((query, params))

        def fetchone(self):
            return {"observation_zone": "rear_gate", "evidence_id": "rear-frame",
                    "edge_event_types": '["retained_gate_event"]'}

    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "transaction", lambda: nullcontext((None, Cursor())))
    monkeypatch.setattr(security, "audit", lambda *args: None)
    monkeypatch.setattr(security, "extend_evidence_review", lambda *args: retained.append(args))
    result = security._confirm_gate_visit(
        "arrival", {}, "entry", "staff", "person.worker", {"name": "Worker"}, "reviewer",
    )
    assert result["visit_only"] and result["known_vehicle_id"] is None
    assert len(statements) == 2
    assert all("estate_known_vehicles" not in query for query, _ in statements)
    assert "identity_source:confirmed_gate_visit" in statements[1][1][5]
    assert retained == [("rear-frame", "confirmed")]


def test_phone_location_request_uses_only_mapped_entitlement_and_throttles_repeats(monkeypatch):
    from contextlib import nullcontext
    from datetime import datetime, timezone

    from app import intelligence
    from app.domains import security
    from starlette.requests import Request

    recorded = []
    sent = []

    class Cursor:
        def execute(self, query, params):
            if "FROM audit_events" in query:
                assert "occurred_at>=NOW(6)-INTERVAL 15 MINUTE" in query
            self.query = query

        def fetchone(self):
            return {"id": 1} if "FROM estates" in self.query or recorded else None

    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "transaction", lambda: nullcontext((None, Cursor())))
    monkeypatch.setattr(security, "audit", lambda *values: recorded.append(values))
    monkeypatch.setattr(security, "_phone_review_context", lambda *_: (
        "device_tracker.phone", "notify.verified_phone", datetime.now(timezone.utc),
    ))
    monkeypatch.setattr(security, "_phone_review_position", lambda *_: {"status": "waiting"})
    monkeypatch.setattr(intelligence, "_ha_post", lambda path, body, **_: sent.append((path, body)) or [])
    request = Request({"type": "http", "headers": []})
    payload = {"person_entity": "person.worker", "entity_id": "notify.other_phone"}

    assert security.request_review_phone_presence("sighting", payload, request) == {"status": "waiting"}
    assert security.request_review_phone_presence("sighting", payload, request) == {"status": "waiting"}
    assert sent == [("/services/notify/send_message",
                     {"entity_id": "notify.verified_phone", "message": "request_location_update"})]
    assert len(recorded) == 1
    monkeypatch.setattr(security, "_phone_review_position", lambda *_: {"status": "on_site"})
    assert security.request_review_phone_presence("sighting", payload, request) == {"status": "on_site"}
    assert len(sent) == 1


def test_people_location_update_reports_only_new_verified_phone_fix(monkeypatch):
    from datetime import datetime, timedelta, timezone

    from fastapi import Response

    from app import intelligence
    from app.domains import dashboard_routes

    fix_at = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
    monkeypatch.setattr(dashboard_routes, "_people_phone_target", lambda person: (
        "device_tracker.example_phone", "notify.example_phone",
    ))
    phone = {"state": "not_home", "last_updated": fix_at.isoformat(), "attributes": {
        "source_type": "gps", "latitude": 40, "longitude": 10, "gps_accuracy": 12,
    }}
    monkeypatch.setattr(intelligence, "_ha_get", lambda path: phone)
    response = Response()
    assert dashboard_routes.person_location_update_status(
        "person.example", fix_at - timedelta(seconds=1), response
    ) == {"updated": True}
    assert response.headers["Cache-Control"] == "private, no-store"
    assert dashboard_routes.person_location_update_status(
        "person.example", fix_at, Response()
    ) == {"updated": False}
    phone["attributes"]["source_type"] = "router"
    assert dashboard_routes.person_location_update_status(
        "person.example", fix_at - timedelta(seconds=1), Response()
    ) == {"updated": False}



def test_overlapping_vehicle_detections_keep_the_stronger_box_without_merging_neighbors():
    from app.domains.security import _deduplicate_vehicle_boxes

    weak = {"vehicle_box": [100, 100, 300, 260], "confidence": 0.70}
    strong = {"vehicle_box": [104, 102, 303, 262], "confidence": 0.89}
    neighbor = {"vehicle_box": [235, 125, 420, 280], "confidence": 0.84}
    missing_box = {"confidence": 0.81}
    assert _deduplicate_vehicle_boxes([weak, neighbor, strong, missing_box]) == [
        neighbor, strong, missing_box,
    ]
