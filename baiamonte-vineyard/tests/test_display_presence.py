from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app import display_server
from app.domains.display_presence import project_presence

NOW = datetime(2026, 12, 1, 13, 0, tzinfo=timezone.utc)


def car(person, minutes, movement="parked", zone="main_parking", vehicle_id="golf"):
    return {"person_entity": f"person.{person}", "vehicle_id": vehicle_id,
            "observed_at": NOW - timedelta(minutes=minutes), "movement_state": movement,
            "observation_zone": zone, "vehicle_make": "Volkswagen", "vehicle_model": "Golf"}


def sighting(person, minutes, zone="buildings"):
    return {"person_entity": f"person.{person}", "observed_at": NOW - timedelta(minutes=minutes), "observation_zone": zone}


def test_presence_distinguishes_location_person_and_vehicle_observations():
    states = {
        "person.anna": {"state": "home", "last_changed": NOW - timedelta(days=1),
                        "attributes": {"source": "device_tracker.anna"}},
        "person.carla": {"state": "not_home", "last_changed": NOW - timedelta(minutes=5), "attributes": {"source": "device_tracker.carla"}},
        "device_tracker.anna": {"state": "home", "last_updated": NOW - timedelta(minutes=1)},
        "device_tracker.carla": {"state": "not_home", "last_updated": NOW - timedelta(minutes=5)},
        "person.fabio": {"state": "home", "attributes": {"source": "device_tracker.fabio"}},
        "device_tracker.fabio": {"state": "home", "last_updated": NOW - timedelta(hours=3)},
    }
    people = [sighting("bruno", 10), sighting("carla", 15), sighting("elena", 1, "front_gate")]
    cars = [car("daniele", 5), car("carla", 50), car("anna", 6)]
    rows = {row["name"]: row for row in project_presence(NOW, {}, states, people, cars)}
    assert {name: item["status"] for name, item in rows.items()} == {
        "Anna": "on_site", "Bruno": "recent_person", "Carla": "earlier_person",
        "Daniele": "vehicle", "Elena": "earlier_person",
    }
    assert rows["Anna"]["vehicle"] == "Volkswagen Golf"


def test_newer_gate_exit_closes_that_vehicle_and_preserves_earlier_activity():
    sightings = [car("giancarlo", 10, "exit", "front_gate"), car("giancarlo", 15),
                 car("vincenzo", 110, "entry", "rear_gate", "opel"),
                 car("nunzio", 10, "exit", "buildings", "fiat"), car("nunzio", 16, vehicle_id="fiat")]
    rows = {row["name"]: row["status"] for row in project_presence(NOW, {}, {}, [], sightings)}
    assert rows == {"Giancarlo": "earlier_exit", "Vincenzo": "earlier_vehicle", "Nunzio": "vehicle"}


def test_earlier_activity_uses_rome_day_and_does_not_extend_stale_parking():
    now = datetime(2026, 11, 30, 23, 10, tzinfo=timezone.utc)
    car_row = {**car("giancarlo", 0), "observed_at": now - timedelta(minutes=12)}
    assert project_presence(now, {}, {}, [], [car_row])[0]["status"] == "vehicle"
    assert project_presence(now + timedelta(minutes=35), {}, {}, [], [car_row]) == []


def test_tv_presence_endpoint_only_serves_private_direct_requests(monkeypatch):
    monkeypatch.setattr(display_server, "display_presence", lambda: {"current": [{"name": "Anna"}]})
    private = TestClient(display_server.display_app, base_url="http://192.168.0.10:8101", client=("192.168.0.30", 3030))
    response = private.get("/api/estate-presence")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "private, no-store"
    assert private.get("/api/estate-presence", headers={"X-Forwarded-For": "198.51.100.8"}).status_code == 404
    assert private.get("/api/estate-presence", headers={"Host": "public.example.org"}).status_code == 404
    external = TestClient(display_server.display_app, base_url="http://192.168.0.10:8101", client=("198.51.100.8", 3030))
    assert external.get("/api/estate-presence?device=office-samsung").status_code == 404
