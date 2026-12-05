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


def test_eufy_only_counts_linked_sightings_and_combines_overlapping_sources():
    from app.domains.display_presence import _named_eufy_sightings

    event_time = NOW - timedelta(minutes=8)
    roster = [{"person_entity": "person.vincenzo", "name": "Vincenzo (part-time)"}]
    events = [
        {"camera_entity_id": "camera.kitchen", "camera_name": "Kitchen", "detected_at": event_time,
         "metadata": '{"person_name":"Vincenzo","person_name_at":"2026-12-01T12:52:44Z"}'},
        {"camera_entity_id": "camera.kitchen", "camera_name": "Kitchen", "detected_at": event_time,
         "metadata": '{"person_name":"Vincenzo","person_name_at":"2026-12-01T12:10:00Z"}'},
        {"camera_entity_id": "camera.kitchen", "camera_name": "Kitchen", "detected_at": event_time,
         "metadata": '{"person_name":"Stranger12","person_name_at":"2026-12-01T12:52:44Z"}'},
    ]
    edge = _named_eufy_sightings(NOW, [], roster, events)
    assert len(edge) == 1
    same_event = {**edge[0], "observed_at": event_time + timedelta(seconds=20), "source_kind": "eufy_familiar_person"}
    another = {**edge[0], "observed_at": event_time + timedelta(minutes=4)}
    rows = project_presence(NOW, {"person.vincenzo": roster[0]}, {}, [*edge, same_event, another], [])
    assert [(row["name"], row["status"], row["eufy_sightings"], row["eufy"]) for row in rows] == [
        ("Vincenzo", "recent_person", 2, True)
    ]


def test_tv_presence_accepts_the_existing_private_vpn_relay_only(monkeypatch):
    monkeypatch.setattr(display_server, "display_presence", lambda: {"current": []})
    client = TestClient(display_server.display_app, base_url="http://ha.dashboard.baiamonte:8101", client=("100.96.1.50", 3030))
    assert client.get("/api/estate-presence").status_code == 200
    assert client.get("/api/estate-presence", headers={"CF-Connecting-IP": "198.51.100.10"}).status_code == 404
    other = TestClient(display_server.display_app, base_url="http://ha.dashboard.baiamonte:8101", client=("100.96.1.51", 3030))
    assert other.get("/api/estate-presence").status_code == 404

def test_garage_and_bbq_use_named_and_anonymous_person_events():
    from app.domains.display_presence import _garage_bbq_activity, _named_eufy_sightings

    event_time = NOW - timedelta(minutes=4)
    cameras = [
        {"entity_id": "camera.garage", "name": "Garage", "person_name": "Vincenzo",
         "person_name_at": event_time, "detections": {"recognized person": {"active": True, "last_changed": event_time}}},
        {"entity_id": "camera.bbq_grill_2", "name": "BBQ Grill", "detections": {"person": {"active": True, "last_changed": event_time}}},
        {"entity_id": "camera.solar_wall_light_cam", "name": "BBQ Front", "detections": {"motion": {"active": True, "last_changed": event_time}}},
    ]
    roster = [{"person_entity": "person.vincenzo", "name": "Vincenzo"}]
    named = _named_eufy_sightings(NOW, cameras, roster, [])
    assert [(row["person_entity"], row["observation_zone"]) for row in named] == [("person.vincenzo", "buildings")]
    assert [row["name"] for row in _garage_bbq_activity(NOW, cameras, [], named)] == ["BBQ Grill"]
    dismissed = {"camera_entity_id": "camera.garage", "detected_at": event_time, "review_status": "dismissed"}
    assert _named_eufy_sightings(NOW, cameras, roster, [dismissed]) == []


def test_gui_presence_uses_shared_projection_and_requires_admin(monkeypatch):
    from fastapi import FastAPI
    from app.domains import dashboard_routes
    from app.access import authorize_admin

    application = FastAPI()
    application.include_router(dashboard_routes.router)
    monkeypatch.setattr(dashboard_routes, "display_presence", lambda: {"current": [{"name": "Anna"}]})
    with TestClient(application) as client:
        assert client.get("/api/v1/estate-presence").status_code == 401
        application.dependency_overrides[authorize_admin] = lambda: None
        result = client.get("/api/v1/estate-presence")
        assert result.json() == {"current": [{"name": "Anna"}]}
        assert result.headers["Cache-Control"] == "private, no-store"


def test_presence_keeps_first_vehicle_and_sighting_span_separate_from_gate_times():
    golf_arrival = car("giancarlo", 155, "entry", "rear_gate")
    parking_before_gate = car("vincenzo", 160, vehicle_id="corsa")
    corsa_arrival = car("vincenzo", 150, "entry", "front_gate", "corsa")
    corsa_exit = car("vincenzo", 13, "exit", "front_gate", "corsa")
    newest_golf = car("giancarlo", 8)
    suggestion = {**car("giancarlo", 4), "review_status": "unreviewed"}
    rows = project_presence(NOW, {}, {}, [], [
        parking_before_gate, golf_arrival, corsa_arrival, corsa_exit, newest_golf, suggestion,
    ])
    golf, corsa = rows
    assert golf["name"] == "Giancarlo" and golf["primary_vehicle"]
    assert golf["arrived_at"] == golf_arrival["observed_at"].isoformat()
    assert golf["first_seen_at"] == golf["arrived_at"]
    assert golf["last_seen_at"] == newest_golf["observed_at"].isoformat()
    assert not corsa["primary_vehicle"]
    assert corsa["first_seen_at"] == parking_before_gate["observed_at"].isoformat()
    assert corsa["departed_at"] == corsa["last_seen_at"] == corsa_exit["observed_at"].isoformat()
    fallback = project_presence(NOW, {}, {}, [], [parking_before_gate, newest_golf])[0]
    assert fallback["name"] == "Vincenzo" and fallback["primary_vehicle"] and fallback["arrived_at"] is None


def test_confirmed_parking_times_show_person_once_alongside_later_gate_departure():
    arrival = {**car("nunzio", 300, "entry"), "confirmed_parking_time": True}
    parking_exit = {**car("nunzio", 54, "exit"), "confirmed_parking_time": True}
    gate_exit = car("nunzio", 50, "exit", "rear_gate")
    for gate in ([], [gate_exit]):
        [row] = project_presence(NOW, {}, {}, [], [arrival, parking_exit, *gate])
        assert row["status"] == "earlier_exit"
        assert row["arrived_at"] is None
        assert row["parking_arrived_at"] == row["first_seen_at"] == arrival["observed_at"].isoformat()
        assert row["parking_departed_at"] == parking_exit["observed_at"].isoformat()
        assert row["departed_at"] == (gate_exit["observed_at"].isoformat() if gate else None)
    assert project_presence(NOW, {}, {}, [], [car("nunzio", 54, "exit")]) == []


def test_calendar_presence_marks_dates_with_named_and_generic_evidence(monkeypatch):
    from app.domains import display_presence

    def fetch(query, params):
        if "worker_person_observations" in query:
            assert "observation_zone NOT IN ('front_gate','rear_gate')" in query
            return [{"person_entity": "person.giancarlo",
                     "observed_at": datetime(2026, 11, 30, 23, 5, tzinfo=timezone.utc)}]
        if "estate_vehicle_movements" in query:
            assert "m.movement_state='parked' AND m.review_status='confirmed'" in query
            assert "m.observation_zone NOT IN ('front_gate','rear_gate')" in query
            assert "k.active=1 AND k.person_entity IS NOT NULL" in query
            assert "GROUP BY k.person_entity" in query
            return [{"person_entity": "person.giancarlo",
                     "observed_at": datetime(2026, 12, 2, 10, tzinfo=timezone.utc)}]
        return [
            {"camera_entity_id": "camera.rear_gate", "camera_name": "Rear Gate",
             "observed_at": datetime(2026, 11, 29, 10, tzinfo=timezone.utc)},
            {"camera_entity_id": "camera.bbq_grill_2", "camera_name": "BBQ Grill",
             "observed_at": datetime(2026, 11, 30, 10, tzinfo=timezone.utc)},
        ]

    monkeypatch.setattr(display_presence, "estate_id", lambda: "estate")
    monkeypatch.setattr(display_presence, "fetch_all", fetch)
    minute = int(datetime(2026, 12, 2, 13, tzinfo=timezone.utc).timestamp()) // 60
    display_presence.calendar_presence_days.cache_clear()
    try:
        payload = display_presence.calendar_presence_days(minute)
    finally:
        display_presence.calendar_presence_days.cache_clear()
    assert payload == {"days": {
        "2026-12-01": {"presence": True, "giancarlo": True, "giancarlo_source": "person"},
        "2026-12-02": {"presence": True, "giancarlo": True, "giancarlo_source": "vehicle"},
        "2026-11-30": {"presence": True, "giancarlo": False},
    }}


def test_daily_calendar_presence_is_private(monkeypatch):
    monkeypatch.setattr(display_server, "calendar_presence_days", lambda _: {"days": {}})
    private = TestClient(display_server.display_app, base_url="http://192.168.0.10:8101", client=("192.168.0.30", 3030))
    assert private.get("/api/work-calendar-presence").headers["Cache-Control"] == "private, no-store"
    assert private.get("/api/work-calendar-presence", headers={"X-Forwarded-For": "198.51.100.8"}).status_code == 404
    external = TestClient(display_server.display_app, base_url="http://display.example.org", client=("198.51.100.8", 3030))
    assert external.get("/api/work-calendar-presence").status_code == 404


def test_confirmed_gate_passing_can_date_a_visit_without_starting_it():
    passing = {**car("vincenzo", 90, "passing", "rear_gate", "opel"), "review_status": "confirmed"}
    parking = car("vincenzo", 10, vehicle_id="opel")
    assert project_presence(NOW, {}, {}, [], [passing]) == []
    [row] = project_presence(NOW, {}, {}, [], [passing, parking])
    assert row["status"] == "vehicle"
    assert row["first_seen_at"] == passing["observed_at"].isoformat()
    assert row["arrived_at"] is None


def test_confirmed_crossings_keep_both_camera_times_and_one_today_row():
    def gate(person, minutes, movement, zone, vehicle):
        return {**car(person, minutes, movement, zone, vehicle or f"visit:person.{person}"),
                "known_vehicle_id": vehicle, "camera_name": zone,
                "review_status": "confirmed"}

    rear_arrival = {**gate("aldo", 301, "passing", "rear_gate", "one"), "gate_support": "entry"}
    front_arrival = gate("aldo", 300, "entry", "front_gate", "one")
    rear_only = gate("bruno", 273, "entry", "rear_gate", "two")
    no_departure = gate("carla", 269, "entry", "rear_gate", None)
    front_exit = gate("aldo", 161, "exit", "front_gate", "one")
    rear_exit = {**gate("aldo", 160, "passing", "rear_gate", "one"), "gate_support": "exit"}
    first_exit = gate("bruno", 31, "exit", "front_gate", "two")
    second_exit = gate("bruno", 30, "exit", "front_gate", "two")
    corroboration = {**gate("bruno", 29, "passing", "rear_gate", "two"), "gate_support": "exit"}
    sightings = [rear_arrival, front_arrival, rear_only, no_departure, front_exit,
                 rear_exit, first_exit, second_exit, corroboration, corroboration]
    rows = project_presence(NOW, {}, {}, [], sightings)
    assert len(rows) == 3
    aldo, bruno, carla = (next(row for row in rows if row["name"] == name)
                          for name in ("Aldo", "Bruno", "Carla"))
    assert aldo["arrived_at"] == front_arrival["observed_at"].isoformat()
    assert aldo["departed_at"] == front_exit["observed_at"].isoformat()
    assert [item["camera"] for item in aldo["gate_evidence"]["arrival"]] == ["rear_gate", "front_gate"]
    assert [item["camera"] for item in aldo["gate_evidence"]["departure"]] == ["front_gate", "rear_gate"]
    assert bruno["arrived_at"] == rear_only["observed_at"].isoformat()
    assert bruno["departed_at"] == first_exit["observed_at"].isoformat()
    assert len(bruno["gate_evidence"]["departure"]) == 3
    assert carla["arrived_at"] == no_departure["observed_at"].isoformat()
    assert carla["departed_at"] is None


def test_companion_likely_left_after_quiet_period_with_no_later_activity():
    arrival = car("worker", 180, "entry", "rear_gate", "ape")
    lead_exit = {**car("lead", 45, "exit", "front_gate"), "known_vehicle_id": "golf"}
    rear_support = {**car("lead", 43, "passing", "rear_gate"), "known_vehicle_id": "golf",
                    "camera_name": "Rear Gate", "review_status": "confirmed", "gate_support": "exit"}
    parking = car("worker", 42, vehicle_id="ape")
    worker_exit = car("worker", 48, "exit", "rear_gate", "ape")
    cars = [arrival, lead_exit, rear_support]

    def worker(now=NOW, views=cars, people=(), activity=(), states=None):
        return next(row for row in project_presence(now, {}, states or {}, list(people), views, site_activity=activity,
                                         quiet_departure_people=("person.worker", "person.lead"),
                                         wifi_phone_trackers={"person.worker": "device_tracker.phone"})
                    if row["name"] == "Worker")

    inferred = worker()
    assert inferred["status"] == "earlier_inferred_exit"
    assert inferred["inferred_departed_at"] == lead_exit["observed_at"].isoformat()
    assert inferred["departed_at"] is None
    assert inferred["last_seen_at"] == arrival["observed_at"].isoformat()
    assert not worker(NOW - timedelta(minutes=14))["inferred_departed_at"]
    assert not worker(views=[*cars, parking])["inferred_departed_at"]
    assert not worker(people=[sighting("worker", 42)])["inferred_departed_at"]
    assert not worker(activity=(NOW - timedelta(minutes=42),))["inferred_departed_at"]
    phone = {"state": "home", "attributes": {"source_type": "router"}, "last_reported": NOW,
             "last_changed": NOW - timedelta(minutes=42)}
    current = worker(states={"device_tracker.phone": phone})
    assert current["status"] == "on_site"
    assert current["wifi_connected_at"] == phone["last_changed"].isoformat()
    assert current["inferred_departed_at"] is None
    gps = {**phone, "attributes": {"source_type": "gps"}}
    assert worker(states={"device_tracker.phone": gps})["wifi_connected_at"] is None
    stale = {**phone, "last_reported": NOW - timedelta(hours=3)}
    assert worker(states={"device_tracker.phone": stale})["wifi_connected_at"] is None
    confirmed = worker(views=[*cars, worker_exit])
    assert confirmed["departed_at"] == worker_exit["observed_at"].isoformat()
    assert confirmed["inferred_departed_at"] is None


def test_gps_confirms_only_fresh_accurate_fixes_inside_the_estate_boundary():
    phone_id = "device_tracker.worker_phone"
    zone = {"latitude": 40.0, "longitude": 12.0, "radius": 100}
    fix = NOW - timedelta(minutes=3)

    def projected(phone_state="Regional zone", latitude=40.0003, accuracy=10, reported=fix, radius=100, started=None):
        states = {"person.worker": {"state": "home", "attributes": {"source": phone_id}},
                  phone_id: {"state": phone_state, "last_updated": reported, "attributes": {
                      "source_type": "gps", "latitude": latitude, "longitude": 12.0, "gps_accuracy": accuracy,
                  }}}
        if started:
            states["sensor.uptime"] = {"state": started.isoformat()}
        return project_presence(NOW, {}, states, [], [], estate_zone={**zone, "radius": radius},
                                gps_phone_trackers={"person.worker": phone_id})

    [confirmed] = projected()
    assert confirmed["status"] == "on_site"
    assert confirmed["gps_confirmed_at"] == fix.isoformat()
    assert confirmed["arrived_at"] is None
    assert confirmed["departed_at"] is None
    assert not {"latitude", "longitude", "gps_accuracy"} & confirmed.keys()
    assert projected(latitude=40.0012) == []
    assert projected(phone_state="home", latitude=40.00085, accuracy=20) == []
    assert projected(phone_state="home", accuracy=75) == []
    assert projected(phone_state="home", reported=NOW - timedelta(minutes=21)) == []
    assert projected(radius=18_000) == []
    assert projected(started=fix - timedelta(minutes=2)) == []
    assert projected(started=fix + timedelta(seconds=10)) == []
    assert projected(started=fix - timedelta(minutes=6))[0]["status"] == "on_site"


def test_wifi_ssid_evidence_requires_the_linked_sensor_and_exact_estate_network():
    sensor = {"state": "Estate network", "last_reported": NOW,
              "last_changed": NOW - timedelta(minutes=6)}
    links = {"person.worker": "sensor.worker_phone_ssid"}
    networks = frozenset({"Estate network"})

    def projected(value):
        return project_presence(NOW, {}, {"sensor.worker_phone_ssid": value}, [], [],
                                wifi_ssid_sensors=links, wifi_network_names=networks)

    [row] = projected(sensor)
    assert row["status"] == "on_site"
    assert row["wifi_connected_at"] == sensor["last_changed"].isoformat()
    assert projected({**sensor, "state": "Other estate network"}) == []
    assert projected({**sensor, "last_reported": NOW - timedelta(hours=3)}) == []


def test_site_durations_count_only_adjacent_fixes_in_the_same_zone():
    from app.domains.display_presence import _zone_visit_summary

    zones = {"Estate": {"latitude": 40, "longitude": 12, "radius": 100},
             "Partner site": {"latitude": 41, "longitude": 12, "radius": 75}}

    def gps(minutes, latitude):
        return {"state": "gps", "last_updated": NOW - timedelta(minutes=minutes),
                "attributes": {"source_type": "gps", "latitude": latitude, "longitude": 12, "gps_accuracy": 8}}

    fixes = [gps(70, 40), gps(60, 40), gps(35, 40), gps(25, 41),
             gps(15, 41), gps(10, 42), gps(5, 41)]
    estate, partner = _zone_visit_summary(fixes, zones, NOW)
    assert (estate["observed_seconds"], estate["fixes"], estate["current"]) == (600, 3, False)
    assert (partner["observed_seconds"], partner["fixes"], partner["current"]) == (600, 3, True)
    [single, _] = _zone_visit_summary([gps(5, 40)], zones, NOW)
    assert single["observed_seconds"] == 0
    assert single["current"]


def test_admin_named_locations_are_person_scoped_and_distinguish_last_known(monkeypatch):
    from app.domains import display_presence

    monkeypatch.setattr(display_presence, "runtime_option", lambda key, default: (
        "person.example=zone.example_home,person.example=zone.example_work,person.other=zone.example_work"
    ))
    now = datetime(2026, 11, 24, 9, tzinfo=timezone.utc)
    work = {"latitude": 42.0, "longitude": 12.0, "radius": 100, "friendly_name": "Example office"}
    snapshot = {
        "zone.example_home": {"attributes": {**work, "latitude": 43.0, "friendly_name": "Example home"}},
        "zone.example_work": {"attributes": work},
    }
    fix = {"state": "not_home", "last_updated": now.isoformat(), "attributes": {
        "latitude": 42.0, "longitude": 12.0, "gps_accuracy": 10, "source_type": "gps",
    }}
    assert display_presence.admin_named_location(now, "person.example", fix, snapshot) == {
        "name": "Example office", "recent": True,
    }
    started = now - timedelta(minutes=2)
    assert display_presence.admin_named_location(
        now, "person.example", fix, {**snapshot, "sensor.uptime": {"state": started.isoformat()}},
    ) == {"name": "Example office", "recent": False}
    assert display_presence.admin_named_location(now, "person.unlinked", fix, snapshot) is None
    later = now + timedelta(minutes=25)
    assert display_presence.admin_named_location(later, "person.example", fix, snapshot) == {
        "name": "Example office", "recent": False,
    }
    assert display_presence.admin_named_location(now + timedelta(hours=3), "person.example", fix, snapshot) is None
