from datetime import datetime, timezone

from app import display_data

NOW = datetime(2026, 11, 29, 17, tzinfo=timezone.utc)


def test_battery_runtime_uses_bank_discharge_and_current_energy():
    def state(value, at=NOW):
        return {"state": str(value), "last_reported": at.isoformat()}

    states = {
        "sensor.baiamonte_can_bank_soc": state(80),
        "sensor.baiamonte_can_bank_power": state(300),
        "sensor.baiamonte_can_bank_remaining_energy": state(12),
    }
    assert display_data.display_battery(states, NOW) == {
        "soc_pct": 80, "power_w": 300, "runtime_hours": 40,
    }
    for power in (-300, 0):
        states["sensor.baiamonte_can_bank_power"] = state(power)
        battery = display_data.display_battery(states, NOW)
        assert battery["power_w"] == power
        assert battery["runtime_hours"] is None
    states["sensor.baiamonte_can_bank_power"] = state(300, NOW.replace(hour=16))
    battery = display_data.display_battery(states, NOW)
    assert battery["power_w"] is None and battery["runtime_hours"] is None


def test_pressure_freshness_requires_both_recent_assessment_and_weather():
    assessment = {"assessed_at": "2026-11-29T16:51:00", "input_snapshot": '{"weather_latest_at":"2026-11-29T16:49:00","scouting":[]}'}
    current = display_data.display_pressure_freshness(assessment, NOW)
    assert current["current"]
    assert current["weather_at"].isoformat() == "2026-11-29T16:49:00+00:00"
    assert current["scouting_count"] == 0
    assert not display_data.display_pressure_freshness(assessment, NOW.replace(hour=19))["current"]
    assessment["input_snapshot"] = '{"weather_latest_at":"2026-11-28T16:49:00"}'
    assert not display_data.display_pressure_freshness(assessment, NOW)["current"]


def test_latest_lab_samples_keep_each_measurement_with_its_own_sample(monkeypatch):
    queries = []
    samples = [{"id": "one", "sample_name": "Tank one"}, {"id": "two", "sample_name": "Tank two"}]
    results = [{"sample_id": "two", "numeric_value": 0.1}, {"sample_id": "one", "numeric_value": 1.2}]

    def fetch(sql, params):
        queries.append((sql, params))
        return samples if len(queries) == 1 else results

    monkeypatch.setattr(display_data, "fetch_all", fetch)
    payload = display_data.display_lab_samples("estate")
    assert "MAX(lab_date)" in queries[0][0]
    assert queries[0][1] == ("estate", "estate")
    assert queries[1][1] == ("one", "two")
    assert [item["results"][0]["numeric_value"] for item in payload] == [1.2, 0.1]
