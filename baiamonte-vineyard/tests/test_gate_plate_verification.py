from app.domains import security


def test_gate_verifies_even_confident_plate_without_registry_context(monkeypatch):
    seen = []
    monkeypatch.setattr(security, "_plate_crop", lambda image, box: b"original-pixel-crop")
    def read(crop, camera_name):
        seen.append((crop, camera_name))
        return {"license_plate": "DP971EV", "plate_pattern": "DP971EV", "plate_confidence": .95}
    monkeypatch.setattr(security, "_read_plate_crop", read)
    rows = [{"license_plate": "DF706MZ", "plate_confidence": .9} for _ in range(3)]
    result = security._enrich_plate_reads(b"source", rows, "Front Gate Doorbell", verify_plate=True)
    assert seen == [(b"original-pixel-crop", "Front Gate Doorbell")] * 2
    assert [row["license_plate"] for row in result] == ["DP971EV", "DP971EV", "DF706MZ"]


def test_non_gate_clear_plate_keeps_existing_bounded_path(monkeypatch):
    monkeypatch.setattr(security, "_read_plate_crop", lambda *_: (_ for _ in ()).throw(AssertionError("unneeded read")))
    rows = [{"license_plate": "DP971EV", "plate_confidence": .9}]
    assert security._enrich_plate_reads(b"source", rows, "Main Parking") == rows


def test_exact_plate_corrects_silver_car_appearance_match():
    staff = [{"person_entity": "person.vincenzo", "vehicles": [{"plate": "DP971EV"}]},
             {"person_entity": "person.giancarlo", "vehicles": [{"plate": "DF706MZ"}]}]
    known = [{"id": "opel", "person_entity": "person.vincenzo", "license_plate": "DP971EV"}]
    row = {"license_plate": "DP971EV", "plate_confidence": .95,
           "staff_person_entity": "person.giancarlo", "known_vehicle_id": "golf"}
    security._resolve_exact_plate_identity(row, staff, known)
    assert row["staff_person_entity"] == "person.vincenzo"
    assert row["known_vehicle_id"] == "opel"


def test_shared_plate_configuration_never_selects_a_person():
    staff = [{"person_entity": name, "vehicles": [{"plate": "DP971EV"}]} for name in ("person.a", "person.b")]
    row = {"license_plate": "DP971EV", "plate_confidence": .95, "staff_person_entity": "person.a"}
    security._resolve_exact_plate_identity(row, staff, [])
    assert row["staff_person_entity"] is None
    assert row["known_vehicle_id"] is None


def test_parking_uses_individual_crops_and_unique_matches():
    import io
    from PIL import Image

    image = Image.new("RGB", (200, 100), "red")
    image.paste("blue", (100, 0, 200, 100))
    frame = io.BytesIO()
    image.save(frame, format="PNG")
    rows = [{"vehicle_box": [0, 0, 500, 1000]}, {"vehicle_box": [500, 0, 1000, 1000]}]
    crops = security._parking_vehicle_crops(frame.getvalue(), rows)
    assert list(crops) == [0, 1]
    first, second = (Image.open(io.BytesIO(crop)).getpixel((50, 50)) for crop in crops.values())
    assert first[0] > first[2]
    assert second[2] > second[0]

    known = [
        {"id": "golf", "vehicle_make": "Volkswagen", "vehicle_model": "Golf", "vehicle_color": "silver"},
        {"id": "opel", "vehicle_make": "Opel", "vehicle_model": "Corsa", "vehicle_color": "silver"},
    ]
    golf = {"make": "VW", "model": "Golf", "color": "silver", "appearance_confidence": .94}
    opel = {"make": "Opel", "model": "Corsa", "color": "silver", "appearance_confidence": .95}
    security._suggest_parking_matches(rows, {0: golf, 1: opel}, known)
    assert [row.get("known_vehicle_id") for row in rows] == ["golf", "opel"]
    assert not any(row.get("staff_person_entity") or row.get("_exact_plate_identity") for row in rows)

    conflicting = [{}, {}]
    security._suggest_parking_matches(conflicting, {0: golf, 1: golf}, known)
    assert not any(row.get("known_vehicle_id") for row in conflicting)
    security._suggest_parking_matches(conflicting, {0: {**opel, "model": None}, 1: {**golf, "appearance_confidence": .6}}, known)
    assert not any(row.get("known_vehicle_id") for row in conflicting)


def test_multi_car_parking_does_not_search_adjacent_body_for_plate(monkeypatch):
    monkeypatch.setattr(security, "_plate_crop", lambda *_: None)
    def unsafe_search(*args):
        raise AssertionError("A lower-body crop could include the adjacent car")
    monkeypatch.setattr(security, "_vehicle_plate_search_crop", unsafe_search)
    rows = [{"vehicle_box": [0, 0, 400, 400]}, {"vehicle_box": [500, 500, 900, 900]}]
    assert security._enrich_plate_reads(b"source", rows, "Main Parking", tight_only=True) == rows


def test_parking_review_keeps_two_arrivals_and_excludes_departed_or_uncertain_cars():
    from datetime import datetime, timedelta

    parking_at = datetime(2026, 11, 30, 9, 0)

    def gate(vehicle, minutes_before, movement="entry", status="confirmed", confidence=95, exact=True):
        plate = f"AA{vehicle:03}BB"
        return {
            "known_vehicle_id": str(vehicle), "display_name": f"Car {vehicle}", "camera_name": "Front Gate",
            "observed_at": parking_at - timedelta(minutes=minutes_before), "movement_state": movement,
            "review_status": status, "reviewed_by": "automatic_known_vehicle",
            "license_plate": plate if exact else "AA900BB", "registered_plate": plate,
            "plate_confidence_pct": confidence, "evidence_id": f"gate-frame-{vehicle}",
        }

    sightings = [
        gate(3, 1, movement="exit"), gate(1, 2), gate(4, 3, confidence=75), gate(2, 4),
        gate(3, 5), gate(5, 6, exact=False), gate(6, 7, status="unreviewed"),
    ]
    candidates = security._parking_gate_candidates(sightings)
    assert [row["known_vehicle_id"] for row in candidates] == ["1", "2"]
    assert [row["evidence_id"] for row in candidates] == ["gate-frame-1", "gate-frame-2"]
    assert all("license_plate" not in row for row in candidates)


def test_gate_counts_exclude_parking_movements_and_rejections():
    sources = [{"camera_entity_id": "gate", "source_role": "doorbell"},
               {"camera_entity_id": "parking", "source_role": "parking"}]

    def movement(camera, direction, status):
        return {"camera_entity_id": camera, "movement_state": direction, "review_status": status}

    sightings = [
        movement("gate", "entry", "confirmed"), movement("gate", "exit", "unreviewed"),
        movement("gate", "exit", "rejected"), movement("parking", "entry", "confirmed"),
    ]
    assert security._gate_sighting_counts(sightings, sources) == {
        "gate_entries": 1, "gate_exits": 1, "gate_confirmed": 1,
    }


def test_review_reuses_registered_plate_across_spelling_formats():
    known = [{"id": "golf", "license_plate": "AA-100-BB", "person_entity": "person.one"},
             {"id": "opel", "license_plate": "CC200DD", "person_entity": "person.two"}]
    assert security._review_registered_vehicle(known, {}, None, None, "AA100BB") is known[0]
    assert security._known_vehicle_identity_basis("AA 100 BB", None, None, None, None, None) == "plate:AA100BB"


def test_vehicle_only_review_links_car_without_changing_its_registered_plate(monkeypatch):
    from contextlib import contextmanager
    from fastapi import HTTPException
    import pytest

    current = {"id": "sighting", "review_status": "unreviewed", "plate_confidence_pct": 78}
    known = {"id": "golf", "license_plate": "AA100BB", "person_entity": "person.one",
             "display_name": "Silver Golf", "subject_category": "staff"}

    class Cursor:
        def __init__(self):
            self.writes = []
            self.statement = ""

        def execute(self, statement, values):
            self.statement = statement
            if statement.startswith(("UPDATE", "INSERT")):
                self.writes.append((statement, values))

        def fetchone(self):
            if "FROM worker_camera_evidence" in self.statement:
                return {"frame_sha256": "frame"}
            if "source_key=SHA2" in self.statement:
                return {"id": "another-detection"}
            return current if "estate_vehicle_movements" in self.statement else {"id": "estate"}

        def fetchall(self):
            return [known]

    cursor = Cursor()

    @contextmanager
    def transaction():
        yield None, cursor

    monkeypatch.setattr(security, "transaction", transaction)
    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "_staff_candidates", lambda: [])
    monkeypatch.setattr(security, "request_username", lambda _: "operator")
    monkeypatch.setattr(security, "audit", lambda *args: None)
    payload = {"known_vehicle_id": "golf", "license_plate": "AB100BB", "movement_state": "exit",
               "subject_category": "staff", "review_status": "confirmed"}
    with pytest.raises(HTTPException, match="registered plate"):
        security.update_vehicle_movement("sighting", payload, None)
    assert not cursor.writes

    response = security.update_vehicle_movement("sighting", {**payload, "confirm_vehicle_only": True}, None)
    assert response["plate_disputed"] is True
    assert response["known_vehicle_id"] == "golf"
    assert cursor.writes[0][1][:3] == ("exit", None, True)
    assert cursor.writes[1][1][0] is None
    assert len(cursor.writes) == 2


    current.update(observation_zone="main_parking", camera_entity_id="camera.parking",
                   observed_at="capture-time", vehicle_index=1, source_key="sighting-key")
    cursor.writes.clear()
    with pytest.raises(HTTPException, match="already confirmed"):
        security.update_vehicle_movement("sighting", {**payload, "confirm_vehicle_only": True}, None)
    assert not cursor.writes


def test_parking_uses_confirmed_reference_instead_of_changing_model_labels():
    known = [
        {"id": "golf", "vehicle_make": "Volkswagen", "vehicle_model": "Golf", "vehicle_color": "silver"},
        {"id": "corsa", "vehicle_make": "Opel", "vehicle_model": "Corsa", "vehicle_color": "silver"},
    ]
    golf = {"make": "Audi", "model": "A3", "color": "silver", "reference_id": "golf",
            "reference_confidence": .95, "reference_features": ["wheel design", "window outline"]}
    corsa = {"color": "silver", "reference_id": "corsa", "reference_confidence": .93,
             "reference_features": ["lamp outline", "door trim"]}
    unknown = {"make": "Honda", "model": "Jazz", "color": "silver", "appearance_confidence": .99}
    rows = [{}, {}, {"make": "Skoda", "model": "Fabia"}]
    security._suggest_parking_matches(rows, {0: golf, 1: corsa, 2: unknown}, known, {"golf", "corsa"})
    assert [row.get("known_vehicle_id") for row in rows] == ["golf", "corsa", None]
    assert [row["model"] for row in rows] == ["Golf", "Corsa", None]
    assert rows[0]["_reviewed_vehicle_reference"]

    ambiguous = [{}, {}, {"license_plate": "AA123BB", "plate_confidence": .85}]
    security._suggest_parking_matches(ambiguous, {0: golf, 1: golf, 2: corsa}, known, {"golf", "corsa"})
    assert all(not row.get("known_vehicle_id") for row in ambiguous)

    weak = [{}]
    security._suggest_parking_matches(
        weak, {0: {**golf, "reference_features": ["wheel design", "wheel design", "silver color"]}},
        known, {"golf", "corsa"},
    )
    assert not weak[0].get("known_vehicle_id")


def test_reviewed_reference_loader_only_uses_individual_confirmed_crops(monkeypatch):
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (64, 32), "silver").save(buf, format="JPEG")
    candidates = [
        {"known_vehicle_id": "golf", "evidence_id": "recent", "front_direction": "right"},
        {"known_vehicle_id": "golf", "evidence_id": "similar", "front_direction": "right"},
        {"known_vehicle_id": "golf", "evidence_id": "other-angle", "front_direction": "left"},
    ]
    read = []

    def fetch(query, params):
        assert "m.review_status='confirmed'" in query
        assert "automatic_known_vehicle" in query
        assert "e.source_kind='security_vehicle_crop'" in query
        assert params == ("estate", "parking", "golf")
        return candidates

    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "fetch_all", fetch)
    monkeypatch.setattr(security, "read_camera_evidence", lambda eid: (read.append(eid), buf.getvalue()))
    refs = security._reviewed_parking_references("parking", {"golf"})
    assert len(refs["golf"]) == 2
    assert read == ["recent", "other-angle"]


def test_two_parking_crops_match_different_human_references_without_using_the_gate_as_identity():
    from io import BytesIO

    from PIL import Image, ImageDraw

    def crop(shape, tone=200):
        image = Image.new("L", (160, 72), 33)
        draw = ImageDraw.Draw(image)
        draw.rectangle(shape, fill=tone)
        encoded = BytesIO()
        image.save(encoded, format="PNG")
        return encoded.getvalue()

    golf = crop((18, 12, 62, 58))
    corsa = crop((88, 8, 145, 61))
    query = {0: crop((19, 13, 63, 59), 165), 1: crop((87, 9, 144, 62), 172)}
    references = {"golf": [golf], "corsa": [corsa]}
    scores = security._parking_crop_scores(query, references)
    assert security._parking_crop_repeats(scores, set()) == {0: "golf", 1: "corsa"}
    duplicates = security._parking_crop_scores({0: query[0], 1: query[0]}, references)
    assert security._parking_crop_repeats(duplicates, {"golf"}) == {}
    assert security._parking_crop_scores(query, {"golf": [golf]}) == {}

    visit_refs = {"golf": [golf]}
    assert security._parking_visit_matches(query, references, visit_refs, {}) == {0: "golf"}
    assert security._parking_visit_matches(query, references, visit_refs, {1: "golf"}) == {}
    assert security._parking_visit_matches({0: query[0], 1: query[0]}, references, visit_refs, {}) == {}


def test_parking_visit_reference_is_bounded_by_gate_arrival_and_excludes_carried_crops(monkeypatch):
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo

    now = datetime(2026, 12, 4, 9)
    arrival = {"known_vehicle_id": "golf", "observed_at": datetime(2026, 12, 4, 8, tzinfo=ZoneInfo("Europe/Rome"))}

    def fetch(sql, args):
        assert "m.observed_at<%s" in sql
        assert "m.observed_at>=%s" in sql
        assert "rank_in_visit<=2" in sql
        assert "NOT LIKE '%%identity_source:parking_visit_repeat%%'" in sql
        assert "conflicting.known_vehicle_id<>m.known_vehicle_id" in sql
        assert args == ("estate", "camera.parking", now, "golf", datetime(2026, 12, 4, 7, tzinfo=timezone.utc).replace(tzinfo=None))
        return [{"known_vehicle_id": "golf", "evidence_id": "original"}]

    monkeypatch.setattr(security, "estate_id", lambda: "estate")
    monkeypatch.setattr(security, "fetch_all", fetch)
    monkeypatch.setattr(security, "_parking_reference_image", lambda evidence: evidence.encode())
    assert security._parking_visit_references("camera.parking", [], now) == {}
    assert security._parking_visit_references("camera.parking", [arrival], now) == {"golf": [b"original"]}



def test_parking_suggestion_requires_independent_crop_agreement_for_repeat_confirmation():
    known = [{"id": "golf"}, {"id": "corsa"}]
    corsa = {"reference_id": "corsa", "reference_confidence": .95,
             "reference_features": ["wheel design", "lamp outline"]}
    rows = [{"movement_state": "parked"} for _ in range(3)]
    security._suggest_parking_matches(
        rows, {0: corsa, 1: {**corsa, "reference_id": "golf"}}, known, {"corsa", "golf"},
        crop_scores={0: [(25, "corsa"), (34, "golf")], 1: [(26, "corsa"), (38, "golf")]},
    )
    assert rows[0]["known_vehicle_id"] == "corsa"
    assert rows[0]["_parking_reference_agreement"] is True
    assert not rows[1]["_parking_reference_agreement"]
    assert rows[2].get("known_vehicle_id") is None


def test_review_queue_groups_only_repeated_parking_suggestions():
    parked = {"movement_state": "parked", "camera_entity_id": "parking", "review_status": "unreviewed",
              "known_vehicle_id": "corsa", "edge_event_types": ["identity_source:reviewed_vehicle_reference"]}
    rows = [
        {**parked, "id": "1"}, {**parked, "id": "2"},
        {**parked, "id": "3", "known_vehicle_id": "golf"}, {**parked, "id": "4", "known_vehicle_id": None},
        {**parked, "id": "5", "flagged": True}, {**parked, "id": "6", "movement_state": "entry"},
        {**parked, "id": "7", "review_status": "confirmed"},
    ]
    assert security._security_review_groups(rows) == [["1", "2"], ["3"], ["4"], ["5"], ["6"]]
