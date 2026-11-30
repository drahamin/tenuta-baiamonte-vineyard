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
