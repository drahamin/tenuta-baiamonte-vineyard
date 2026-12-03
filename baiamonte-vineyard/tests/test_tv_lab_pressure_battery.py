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
    telemetry = display_data.display_battery(states, NOW)
    assert {key: telemetry[key] for key in ("soc_pct", "power_w", "runtime_hours")} == {
        "soc_pct": 80, "power_w": 300, "runtime_hours": 40,
    }
    assert telemetry["charge_at"] == NOW.isoformat()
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


def test_recent_lab_samples_keep_each_measurement_with_its_own_sample(monkeypatch):
    queries = []
    samples = [{"id": "one", "sample_name": "Tank one", "lab_date": "2026-11-16"},
               {"id": "two", "sample_name": "Tank two", "lab_date": "2026-11-08"}]
    results = [{"sample_id": "two", "numeric_value": 0.1}, {"sample_id": "one", "numeric_value": 1.2}]

    def fetch(sql, params):
        queries.append((sql, params))
        return samples if len(queries) == 1 else results

    monkeypatch.setattr(display_data, "fetch_all", fetch)
    payload = display_data.display_lab_samples("estate")
    assert "ORDER BY s.lab_date DESC,s.sample_name,s.id LIMIT 16" in queries[0][0]
    assert queries[0][1] == ("estate",)
    assert [item["lab_date"] for item in payload] == ["2026-11-16", "2026-11-08"]
    assert queries[1][1] == ("one", "two")
    assert [item["results"][0]["numeric_value"] for item in payload] == [1.2, 0.1]



def test_slow_charge_reports_require_online_bank_and_fresh_power():
    slow = NOW.replace(minute=48, hour=16).isoformat()
    telemetry = {
        "sensor.baiamonte_can_bank_soc": {"state": "61", "last_updated": slow},
        "sensor.baiamonte_can_bank_remaining_energy": {"state": "9.37", "last_updated": slow},
        "sensor.baiamonte_can_bank_power": {"state": "300", "last_reported": NOW.isoformat()},
    }
    assert display_data.display_battery(telemetry, NOW)["runtime_hours"] is None
    telemetry["binary_sensor.baiamonte_can_bank_all_batteries_online"] = {"state": "on"}
    snapshot = display_data.display_battery(telemetry, NOW)
    assert snapshot["soc_pct"] == 61 and snapshot["runtime_hours"] > 31
    assert snapshot["charge_at"] == slow


def test_tv_feed_omits_admin_diagnostics_and_private_alert_details():
    status = {
        "inventory": {"unavailable": ["internal entity"]},
        "services": [
            {"code": "errors", "state": "red", "error_count": 1, "detail": "private subject", "details": ["raw error"]},
            {"code": "publisher", "state": "red", "detail": "private details"},
        ],
    }
    public = display_data.tv_system_status(status)
    assert "inventory" not in public
    assert "private" not in str(public) and "raw error" not in str(public)
    assert public["services"][0]["error_count"] == 1
    alert = display_data.tv_alerts([{"alert_type": "mail", "title": "private subject", "message": "private", "source_id": "id"}])[0]
    assert alert["title"] == "Processing issue"
    assert alert["source_id"] is None
    assert display_data.ai_service_indicator(True, {"status": "failed"})["state"] == "red"
    assert display_data.ai_service_indicator(True, {})["state"] == "amber"


def test_recent_resolved_tv_alerts_are_bounded_and_strip_private_details(monkeypatch):
    def fetch(sql, params):
        assert "status='resolved'" in sql and "INTERVAL 30 DAY" in sql
        assert "ORDER BY resolved_at DESC,id LIMIT 12" in sql
        assert params == ("estate",)
        return [{"title": "private subject", "alert_type": "mail", "resolved_at": NOW},
                {"title": "Weather station restored", "alert_type": "weather", "resolved_at": NOW}]

    monkeypatch.setattr(display_data, "fetch_all", fetch)
    assert display_data.display_resolved_alerts("estate") == [
        {"title": "Processing issue", "resolved_at": NOW},
        {"title": "Weather station restored", "resolved_at": NOW},
    ]


def test_tv_screening_uses_fresh_vineyard_weather_and_stops_when_it_expires(monkeypatch):
    from app import intelligence

    monkeypatch.setattr(intelligence, "closest_treatment_weather_learning", lambda _: None)
    assessment = {
        "id": "latest", "disease_code": "powdery_mildew", "disease_name": "Powdery mildew",
        "risk_level": "low", "risk_score": 32, "assessed_at": NOW,
        "input_snapshot": {"weather_latest_at": NOW.replace(minute=0), "weather_observation_count": 3, "temp_avg_c": 8},
    }
    stale = {**assessment, "id": "old", "risk_score": 90, "risk_level": "high", "disease_code": "botrytis",
             "input_snapshot": {**assessment["input_snapshot"], "weather_latest_at": NOW.replace(hour=14)}}
    incomplete = {**assessment, "id": "incomplete", "risk_score": 95, "risk_level": "high",
                  "disease_code": "downy_mildew", "input_snapshot": {"weather_latest_at": NOW}}
    current = display_data.display_treatment_decision([], [stale, incomplete, assessment], NOW.date(), NOW)
    assert current["type"] == "monitor"
    assert current["source_assessment_id"] == "latest"
    assert current["screening_evidence"]["target_name"] == "Powdery mildew"
    assert current["screening_evidence"]["expires_at"] == NOW.replace(hour=19)
    expired = display_data.display_treatment_decision([], [assessment], NOW.date(), NOW.replace(hour=20))
    assert expired["headline"] == "Screening update needed"
    assert expired["window_start"] is None
    assert not expired["screening_evidence"]["current"]
    plan = {"status": "planned", "application_date": NOW.date(), "purpose": "Review recorded plan"}
    assert display_data.display_treatment_decision([plan], [stale], NOW.date(), NOW)["type"] == "recorded_plan"


def test_tv_weather_keeps_per_sensor_clocks_and_excludes_yesterdays_rain():
    from zoneinfo import ZoneInfo

    now = datetime(2026, 12, 2, 23, 30, tzinfo=timezone.utc)
    history = [
        {"observed_at": "2026-12-02T22:55:00", "rain_mm": 3, "humidity_pct": 89},
        {"observed_at": "2026-12-02T23:10:00", "temp_c": 4.8, "solar_wm2": 0},
    ]
    live = {"observed_at": now, "temp_c": None, "wind_kph": 3.6}
    reports = {"metrics": {
        "wind_kph": {"reported_at": now.replace(minute=28), "value": 3.6},
        "temp_c": {"reported_at": now.replace(minute=15), "value": 5.0},
        "pressure_hpa": {"reported_at": now.replace(hour=18), "value": 910},
        "rain_mm": {"reported_at": now.replace(minute=8), "value": 0},
    }}
    current = display_data.display_current_weather(history, live, reports, now, ZoneInfo("Europe/Rome"))
    assert current["temp_c"] == 5
    assert current["humidity_pct"] == 89
    assert current["wind_kph"] == 3.6
    assert current["rain_mm"] == current["solar_wm2"] == 0
    assert current["observed_at"] == now.replace(minute=28)
    assert set(current["older_fields"]) == {"temp_c", "humidity_pct", "rain_mm", "solar_wm2"}
    assert "pressure_hpa" not in current
    del reports["metrics"]["rain_mm"]
    current = display_data.display_current_weather(history, live, reports, now, ZoneInfo("Europe/Rome"))
    assert "rain_mm" not in current
    assert history[-1]["temp_c"] == 4.8 and history[0]["rain_mm"] == 3


def test_tv_weather_projects_gateway_zeroes_and_only_same_day_max_gust():
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo

    now = datetime(2026, 12, 3, 23, 30, tzinfo=timezone.utc)
    history = [
        {"observed_at": "2026-12-03T22:59:00Z", "gust_max_today_kph": 42},
        {"observed_at": "2026-12-03T23:01:00Z", "soil_temp_c": 8.4},
    ]
    reports = {"metrics": {"gust_max_today_kph": {"reported_at": "2026-12-03T22:59:00Z", "value": 42}}}
    gateway = {"observed_at": now, "solar_wm2": 0, "uv_index": 0, "rain_rate_mm_h": 0, "soil_moisture_pct": 40}
    weather = display_data.display_current_weather(history, {}, reports, now, ZoneInfo("Europe/Rome"), gateway)

    assert weather["solar_wm2"] == weather["uv_index"] == weather["rain_rate_mm_h"] == 0
    assert weather["soil_moisture_pct"] == 40 and weather["soil_temp_c"] == 8.4
    assert "gust_max_today_kph" not in weather
    assert weather["field_times"]["solar_wm2"] == now
    assert "soil_temp_c" in weather["older_fields"]
    assert "leaf_wetness_pct" not in weather


def test_tv_weather_gateway_parses_only_valid_commissioned_channels():
    from app.weather_gateway import parse_weather_gateway

    readings = parse_weather_gateway({
        "common_list": [
            {"id": "0x19", "val": "2.5 m/s"},
            {"id": "0x15", "val": "0.00 W/m2"},
            {"id": "0x17", "val": "0"},
        ],
        "piezoRain": [{"id": "0x0E", "val": "0.0 mm/Hr"}],
        "ch_soil": [{"channel": "2", "humidity": "14%"}, {"channel": "1", "humidity": "40%"}],
    })
    assert readings == {"gust_max_today_kph": 9, "solar_wm2": 0, "uv_index": 0, "rain_rate_mm_h": 0, "soil_moisture_pct": 40}
    assert parse_weather_gateway({"ch_soil": [{"channel": "1", "humidity": "140%"}]}) == {}
