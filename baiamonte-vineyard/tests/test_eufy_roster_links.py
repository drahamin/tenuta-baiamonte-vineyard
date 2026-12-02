from app.access import authorize_admin
from app.domains import eufy_roster, security


def test_explicit_link_tracks_renamed_roster_entry_by_reference(monkeypatch):
    snapshot = {"entries": [{"reference": "a" * 24, "name": "Renamed sample"}]}
    links = {"a" * 24: {"reference": "a" * 24, "name": "Old sample", "person_entity": "person.sample"}}
    monkeypatch.setattr(eufy_roster, "estate_id", lambda: "estate")
    monkeypatch.setattr(eufy_roster, "_settings",
                        lambda key, _estate: links if key == eufy_roster.LINKS_KEY else snapshot)
    assert eufy_roster.configured_eufy_labels() == {"renamed sample": "person.sample"}
    snapshot["entries"].append({"reference": "b" * 24, "name": "Renamed Sample"})
    assert eufy_roster.configured_eufy_labels() == {"renamed sample": None}
    snapshot["entries"] = []
    assert eufy_roster.configured_eufy_labels() == {}


def test_eufy_roster_controls_require_security_admin():
    routes = [route for route in security.router.routes if "/eufy-roster" in route.path]
    assert len(routes) == 3
    assert all(route.dependencies[0].dependency is authorize_admin for route in routes)


def test_partial_roster_keeps_previous_entries_and_only_name_projection(monkeypatch):
    from app import intelligence

    saved = []
    previous = {"entries": [{"reference": "a" * 24, "name": "Prior sample", "homebase": "First hub"}]}
    monkeypatch.setattr(eufy_roster, "_settings", lambda *_: previous)
    monkeypatch.setattr(eufy_roster, "estate_id", lambda: "estate")
    monkeypatch.setattr(eufy_roster, "execute", lambda *args: saved.append(args))
    monkeypatch.setattr(intelligence, "_ha_post", lambda *args, **kwargs: {
        "service_response": {"warnings": ["Source delayed"], "stations": [{
            "name": "Second hub", "roster_status": "loaded",
            "people": [{"recognized": True, "name": "New sample", "reference": "b" * 24, "face_data": "private"}],
        }]},
    })
    eufy_roster.refresh_eufy_roster()
    import json
    data = json.loads(saved[0][1][2])
    assert data["partial"]
    assert {row["name"] for row in data["entries"]} == {"Prior sample", "New sample"}
    assert all(set(row) == {"name", "reference", "homebase"} for row in data["entries"])
