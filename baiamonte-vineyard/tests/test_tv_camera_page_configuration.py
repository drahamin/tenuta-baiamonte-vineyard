from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_admin_configures_five_independent_camera_pages():
    html = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    backend = (ROOT / "app/main.py").read_text(encoding="utf-8")
    assert html.count('data-tv-camera-page="') == 5
    for page in range(1, 6):
        assert f'name="tv_camera_page_{page}_name"' in html
        assert f'name="tv_camera_page_{page}_entities"' in html
        assert f'name="tv_camera_page_{page}_enabled"' in html
        assert f'name="tv_camera_page_{page}_slots"' in html
        assert f'name="tv_camera_page_{page}_featured"' in html
    assert "This page has ${slots.value} camera slots" in javascript
    assert 'payload["tv_camera_pages_configured"] = True' in backend
    assert "can contain no more than six cameras" in backend


def test_tv_display_supports_inside_buildings_and_spaces_camera_pages():
    html = (ROOT / "app/static/display.html").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/display.js").read_text(encoding="utf-8")
    display_data = (ROOT / "app/display_data.py").read_text(encoding="utf-8")
    assert 'data-screen="12"' in html
    assert 'id="additionalCameraWall"' in html
    assert 'data-screen="13"' in html
    assert 'id="buildingsCameraWall"' in html
    assert 'data-screen="14"' in html
    assert 'id="spacesCameraWall"' in html
    assert "cameraScreens=[3,4,12,13,14]" in javascript
    assert "function setCameraPages" in javascript
    assert '"camera_pages": camera_pages' in display_data
    assert "range(1, 6)" in display_data


def test_admin_saves_fourth_page_and_keeps_it_when_an_older_form_saves(monkeypatch):
    from contextlib import nullcontext

    import pytest
    from fastapi import HTTPException

    from app import main

    saved = {"tv_camera_pages_configured": True, "tv_camera_page_3_entities": "camera.kitchen"}
    monkeypatch.setattr(main, "_read_addon_options", lambda: dict(saved))
    monkeypatch.setattr(main, "_write_runtime_options", saved.update)
    monkeypatch.setattr(main, "transaction", lambda: nullcontext((None, None)))
    monkeypatch.setattr(main, "audit", lambda *args: None)
    monkeypatch.setattr(main, "home_assistant_manager_camera_catalog", lambda: [])
    monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)

    main.update_tv_config({
        "tv_camera_page_4_name": "Buildings",
        "tv_camera_page_4_entities": "camera.bbq_grill_2, camera.fox_ally, camera.fox_ally",
        "tv_camera_page_4_enabled": True,
        "tv_camera_page_4_slots": 3,
        "tv_camera_page_4_featured": "camera.fox_ally",
    })
    main.update_tv_config({"tv_camera_page_3_name": "Inside cameras"})
    values = main.get_tv_config(main.get_settings())["values"]
    assert values["tv_camera_page_3_name"] == "Inside cameras"
    assert values["tv_camera_page_4_name"] == "Buildings"
    assert values["tv_camera_page_4_enabled"] is True
    assert values["tv_camera_page_4_entities"] == "camera.bbq_grill_2,camera.fox_ally"
    assert values["tv_camera_entities"] == "camera.kitchen,camera.bbq_grill_2,camera.fox_ally"

    assert values["tv_camera_page_4_slots"] == 3
    assert values["tv_camera_page_4_featured"] == "camera.fox_ally"

    with pytest.raises(HTTPException, match="1 slots and 2 cameras"):
        main.update_tv_config({"tv_camera_page_4_slots": 1})

    main.update_tv_config({
        "tv_camera_page_4_slots": 1,
        "tv_camera_page_4_entities": "camera.bbq_grill_2",
    })
    assert main.get_tv_config(main.get_settings())["values"]["tv_camera_page_4_featured"] == ""
