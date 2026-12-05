from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from app import display_server


def test_tv_cistern_uses_newer_water_frame_and_its_timestamp(tmp_path, monkeypatch) -> None:
    entity = "camera.cisterna"
    water_image = tmp_path / "water-image"
    water_image.write_bytes(b"\xff\xd8\xffwater")
    now = datetime.now(timezone.utc)
    water_time = (now - timedelta(minutes=15)).isoformat()
    water_image.with_suffix(".json").write_text(json.dumps({"captured_at": water_time}))
    monkeypatch.setattr(display_server, "CISTERN_SNAPSHOT_PATH", water_image)
    monkeypatch.setattr(display_server, "current_cistern_camera_entity", lambda: entity)
    monkeypatch.setattr(display_server, "CAMERA_CACHE_DIR", tmp_path)
    monkeypatch.setattr(display_server, "runtime_option", lambda *args: entity)
    monkeypatch.setattr(display_server, "_camera_cache", {})
    monkeypatch.setattr(display_server, "home_assistant_token", lambda: None)

    display_server._remember_camera(entity, b"\xff\xd8\xffolder", (now - timedelta(days=3)).isoformat())
    response = display_server.camera_snapshot(entity)
    assert response.body == water_image.read_bytes()
    assert response.headers["X-Baiamonte-Camera-Captured-At"] == water_time

    display_server._remember_camera(entity, b"\xff\xd8\xffnewer", now.isoformat())
    response = display_server.camera_snapshot(entity)
    assert response.body == b"\xff\xd8\xffnewer"
    assert response.headers["X-Baiamonte-Camera-Captured-At"] == now.isoformat()


def test_tv_cache_age_comes_from_source_capture_time(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(display_server, "CAMERA_CACHE_DIR", tmp_path)
    captured_at = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()

    display_server._remember_camera("camera.example", b"\xff\xd8\xffimage", captured_at)
    saved = display_server._saved_camera("camera.example")
    assert saved is not None
    headers = display_server._camera_headers("camera.example", "scheduled-cache", captured_at=saved[3])

    assert headers["X-Baiamonte-Camera-Captured-At"] == captured_at
    assert 10_700 <= int(headers["X-Baiamonte-Camera-Age"]) <= 10_900


def test_tv_cache_without_source_time_does_not_invent_an_age(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(display_server, "CAMERA_CACHE_DIR", tmp_path)

    display_server._remember_camera("camera.example", b"\xff\xd8\xffimage")
    saved = display_server._saved_camera("camera.example")
    assert saved is not None
    headers = display_server._camera_headers("camera.example", "scheduled-cache", captured_at=saved[3])

    assert "X-Baiamonte-Camera-Captured-At" not in headers
    assert "X-Baiamonte-Camera-Age" not in headers


def test_tv_configuration_keeps_camera_pages_visible_and_save_reachable() -> None:
    html = (display_server.static_dir / "index.html").read_text()
    css = (display_server.static_dir / "control-center.css").read_text()

    assert '<section id="tvCameraPages"' in html
    assert 'id="tvConfigActions"' in html
    assert 'href="#tvConfigActions"' in html
    assert ".tv-config-camera{grid-column:1/-1;grid-row:1}" in css

