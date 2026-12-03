from pathlib import Path
from datetime import datetime
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def test_shared_data_caches_match_real_client_cadence():
    source = (ROOT / "app" / "display_data.py").read_text(encoding="utf-8")
    assert "_HA_CACHE_SECONDS = 30" in source
    assert "_DISPLAY_CACHE_SECONDS = 90" in source


def test_frontend_uses_one_visibility_aware_status_poll():
    source = (ROOT / "app" / "static" / "app.js").read_text(encoding="utf-8")
    startup = (ROOT / "app" / "static" / "assets" / "performance.js").read_text(encoding="utf-8")
    # Full refresh and phased startup are mutually exclusive paths; the third
    # occurrence is the one visibility-aware recurring poll.
    assert source.count("optionalApi('api/v1/system/status'") + startup.count("optionalApi('api/v1/system/status'") == 3
    assert "lastAssetVersionCheck" in source
    assert "},30000);" in source
    assert "},15000);" not in source
    assert "if(!document.hidden)updateAdminUptime()" in source


def test_tv_background_scrolling_stops_when_hidden_and_runs_once_per_second():
    source = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "if(document.hidden)return;scrollTvOverflowLists()},1000)" in source


def test_scheduled_tv_refresh_does_not_rebuild_the_visible_today_page():
    source = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "pendingDisplayData=null" in source
    assert "if(!force&&screen===0&&window.data&&!paused)pendingDisplayData=payload" in source
    assert "if(screen!==0&&pendingDisplayData)" in source
    assert "$('refreshNow').onclick=()=>refresh(true)" in source


def test_tv_uses_the_preferred_human_harvest_plan_date():
    source = (ROOT / "app" / "display_data.py").read_text(encoding="utf-8")
    assert "preferred_display_plans = fetch_all(" in source
    assert "(p2.approved_by IS NOT NULL) DESC,p2.updated_at DESC" in source
    assert 'row["planned_pick_date"] = preferred.get("planned_pick_date")' in source


def test_tv_self_reloads_new_release_assets_and_supports_connectivity_head():
    javascript = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    html = (ROOT / "app" / "static" / "display.html").read_text(encoding="utf-8")
    server = (ROOT / "app" / "display_server.py").read_text(encoding="utf-8")
    data = (ROOT / "app" / "display_data.py").read_text(encoding="utf-8")
    assert 'meta name="baiamonte-version" content="__ASSET_VERSION__"' in html
    assert "if(reloadForTvVersion(String(payload.version||'')))return;" in javascript
    assert '@display_app.head("/")' in server
    assert '"version": addon_version()' in data


def test_tv_reports_render_failures_and_avoids_replace_all_compatibility_gap():
    javascript = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    server = (ROOT / "app" / "display_server.py").read_text(encoding="utf-8")
    assert "replaceAll(" not in javascript
    assert "function reportDisplayError" in javascript
    assert '@display_app.post("/api/client-error")' in server
    assert "primaryBlend" not in javascript
    assert "Separate varietal wines" in javascript


def test_camera_alerts_exclude_retired_unselected_aliases():
    source = (ROOT / "app" / "intelligence.py").read_text(encoding="utf-8")
    assert "monitored_camera_entities = {" in source
    assert 'if str(row["camera_entity_id"]) in monitored_camera_entities' in source


def test_scheduler_resumes_persisted_cadence_after_addon_restart():
    from app import intelligence

    observed = datetime(2026, 8, 28, 10, 0, 0)
    with patch.object(intelligence, "fetch_all", return_value=[
        {"integration_name": "home-assistant-weather", "occurred_at": observed},
        {"integration_name": "camera-awareness", "occurred_at": observed.isoformat()},
    ]):
        last_runs = intelligence._persisted_process_last_runs()

    assert last_runs == {"weather": observed, "cameras": observed}
    source = (ROOT / "app" / "intelligence.py").read_text(encoding="utf-8")
    assert "last_run: dict[str, datetime] = _persisted_process_last_runs()" in source
    assert "async def _integration_loop_worker()" in source
    assert "Integration scheduler stopped unexpectedly; restarting" in source


def test_scheduler_staggers_remote_work_and_backs_off_failures():
    from app import intelligence

    assert intelligence._process_failure_delay({"interval_minutes": 15}, 1).total_seconds() == 30 * 60
    assert intelligence._process_failure_delay({"interval_minutes": 15}, 4).total_seconds() == 240 * 60
    assert intelligence._process_failure_delay({"interval_minutes": 60}, 8).total_seconds() == 360 * 60
    source = (ROOT / "app" / "intelligence.py").read_text(encoding="utf-8")
    assert "await asyncio.sleep(_PROCESS_STAGGER_SECONDS.get(code, 2))" in source
    assert "retry_after[code] = _scheduler_retry_deadline" in source
    assert "retry_after[code] = datetime.now()" not in source


def test_tv_serves_expired_cache_while_one_refresh_waits(monkeypatch):
    from app import display_data

    old = {"generated_at": "old"}
    new = {"generated_at": "new"}
    monkeypatch.setattr(display_data, "_display_cache", {2026: (10, old)})
    monkeypatch.setattr(display_data.time, "monotonic", lambda: 101)
    monkeypatch.setattr(display_data, "_build_display_payload", lambda year: new)
    calls = []

    class RunLater:
        def __init__(self, *, target, args, daemon):
            self.job = lambda: target(*args)

        def start(self):
            calls.append(self.job)

    monkeypatch.setattr(display_data.threading, "Thread", RunLater)
    assert display_data.display_payload(2026, allow_stale=True) is old
    assert display_data.display_payload(2026, allow_stale=True) is old
    assert len(calls) == 1
    calls.pop()()
    assert display_data.display_payload(2026, allow_stale=True) is new


def test_eufy_archive_backs_off_local_timeouts_and_keeps_local_events(monkeypatch):
    from app import intelligence

    monkeypatch.setattr(intelligence, "_eufy_evidence_cache", None)
    monkeypatch.setattr(intelligence, "_eufy_evidence_refreshing", False)
    monkeypatch.setattr(intelligence, "_eufy_evidence_retry_at", 0)
    monkeypatch.setattr(intelligence, "_eufy_local_retry_at", 0)
    monkeypatch.setattr(intelligence, "_eufy_evidence_error", None)
    now = [100.0]
    monkeypatch.setattr(intelligence.time, "monotonic", lambda: now[0])
    chosen = []
    event = {"event_id": "confirmed-local-event", "source": "homebase_pro_aic", "start": "2026-11-30"}

    def search(path, data, *, timeout):
        chosen.append(data["source"])
        return {"service_response": {"events": [event], "warnings": ["local_index: timeout"]}} if data["source"] == "hybrid" else {}

    monkeypatch.setattr(intelligence, "_ha_post", search)
    assert intelligence._eufy_evidence_events() == [event]
    now[0] += 100
    assert intelligence._eufy_evidence_events() == [event]
    assert chosen == ["hybrid", "cloud"]


def test_weather_background_reuses_recent_status_snapshot(monkeypatch):
    from app import display_data

    snapshot = {"available": True, "live_weather": {"temp_c": 15}}
    monkeypatch.setattr(display_data, "_ha_cache", (100.0, snapshot))
    monkeypatch.setattr(display_data, "_weather_cache", None)
    monkeypatch.setattr(display_data.time, "monotonic", lambda: 110.0)

    def unexpected_load():
        raise AssertionError("A recent Core snapshot already exists")

    monkeypatch.setattr(display_data, "_load_home_assistant_display_data", unexpected_load)
    display_data._refresh_weather_cache()

    cached = display_data._weather_cache_snapshot()
    assert cached is not None
    assert cached[0] == 100.0
    assert cached[3]["current"]["temp_c"] == 15


def test_saved_camera_reuses_unchanged_bytes_and_reads_replacement(monkeypatch, tmp_path):
    from datetime import timedelta, timezone

    from app import display_server

    camera = "camera.efficiency_test"
    monkeypatch.setattr(display_server, "CAMERA_CACHE_DIR", tmp_path)
    display_server._read_saved_camera_revision.cache_clear()
    capture = datetime.now(timezone.utc) - timedelta(minutes=3)
    display_server._remember_camera(camera, b"first image", capture.isoformat())

    first = display_server._saved_camera(camera)
    second = display_server._saved_camera(camera)
    assert first is not None and second is not None
    assert first[0] is second[0]
    assert display_server._read_saved_camera_revision.cache_info().hits == 1
    assert second[2] >= 180

    next_capture = capture + timedelta(minutes=1)
    display_server._remember_camera(camera, b"replacement image", next_capture.isoformat())
    replacement = display_server._saved_camera(camera)
    assert replacement is not None
    assert replacement[0] == b"replacement image"
    assert replacement[3] == next_capture.isoformat()


def test_recovery_sweep_respects_backoff_and_keeps_regular_jobs_moving(monkeypatch):
    import asyncio
    from datetime import timedelta

    import pytest

    from app import intelligence

    started = datetime(2026, 12, 3, 10)
    clock = started
    sweep_calls = []
    regular_jobs = []
    controls = {
        "paused": False,
        "processes": {
            code: {"enabled": code in {"full_refresh", "weather", "energy"}, "interval_minutes": 1}
            for code in intelligence.PROCESS_ORDER
        },
    }
    controls["processes"]["full_refresh"]["interval_minutes"] = 2

    class EndSimulation(Exception):
        pass

    async def sleep(seconds):
        nonlocal clock
        if seconds == 60:
            clock += timedelta(minutes=2)
            if clock > started + timedelta(minutes=4):
                raise EndSimulation

    async def sweep(**kwargs):
        sweep_calls.append(kwargs["only_codes"])
        return {"failed": {"home-assistant-weather": "timeout"}} if len(sweep_calls) <= 2 else {}

    async def run_job(_name, _job, *, code):
        regular_jobs.append((clock, code))

    monkeypatch.setattr(intelligence, "process_controls", lambda: controls)
    monkeypatch.setattr(intelligence, "_scheduler_utc_now", lambda: clock)
    monkeypatch.setattr(
        intelligence, "_persisted_process_last_runs",
        lambda: {"energy": started - timedelta(minutes=1)},
    )
    monkeypatch.setattr(intelligence, "harvest_refresh_pending", lambda: False)
    monkeypatch.setattr("app.domains.register.refresh_exchange_rate_if_stale", lambda _actor: None)
    monkeypatch.setattr(intelligence, "run_full_refresh", sweep)
    monkeypatch.setattr(intelligence, "_run_integration_job", run_job)
    monkeypatch.setattr(intelligence.asyncio, "sleep", sleep)

    with pytest.raises(EndSimulation):
        asyncio.run(intelligence._integration_loop_worker())

    assert sweep_calls == [{"weather"}, {"energy", "weather"}, {"energy"}]
    assert (started, "energy") in regular_jobs
    assert all(code != "weather" for _, code in regular_jobs)
