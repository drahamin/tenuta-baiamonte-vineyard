import json

from scripts.garage_tv_rotation import garage_rotation_update, migrate_inside_buildings_rotation


def options(main="camera.a,camera.b,camera.c,camera.d,camera.e,camera.east_360"):
    return {
        "tv_camera_pages_configured": True,
        "tv_camera_page_1_enabled": True,
        "tv_camera_page_2_enabled": True,
        "tv_camera_page_3_enabled": True,
        "tv_camera_page_1_entities": "camera.gate",
        "tv_camera_page_2_entities": "camera.east_360,camera.vineyard",
        "tv_camera_page_3_entities": main,
    }


def test_garage_replaces_only_duplicate_east_360():
    saved = options()
    result = garage_rotation_update(saved, "camera.garage")
    assert result == {
        "tv_camera_page_3_entities": "camera.a,camera.b,camera.c,camera.d,camera.e,camera.garage",
        "tv_camera_entities": (
            "camera.gate,camera.east_360,camera.vineyard,"
            "camera.a,camera.b,camera.c,camera.d,camera.e,camera.garage"
        ),
    }
    assert saved["tv_camera_page_3_entities"].endswith("camera.east_360")


def test_garage_uses_a_free_slot_and_preserves_full_unique_pages():
    assert garage_rotation_update(options("camera.a"), "camera.garage")[
        "tv_camera_page_3_entities"
    ] == "camera.a,camera.garage"
    assert garage_rotation_update(options("camera.garage"), "camera.garage") == {}
    assert garage_rotation_update(
        options("camera.a,camera.b,camera.c,camera.d,camera.e,camera.f"), "camera.garage"
    ) is None
    assert garage_rotation_update(
        {**options(), "tv_camera_page_2_enabled": False}, "camera.garage"
    ) is None


def test_existing_main_rotation_splits_once_and_preserves_custom_settings(tmp_path):
    saved = {
        "tv_camera_pages_configured": True,
        "tv_camera_page_1_entities": "camera.front_gate",
        "tv_camera_page_2_entities": "camera.east_360",
        "tv_camera_page_3_name": "Main cameras",
        "tv_camera_page_3_enabled": True,
        "tv_camera_page_3_entities": (
            "camera.fox_ally,camera.bbq_grill_2,camera.palmento,"
            "camera.kitchen,camera.garage,camera.rear_gate_360"
        ),
        "tv_cycle_seconds": 45,
    }
    runtime = tmp_path / "runtime-options.json"
    runtime.write_text(json.dumps(saved))
    migrate_inside_buildings_rotation(tmp_path, {})
    result = json.loads(runtime.read_text())
    assert result["tv_camera_page_3_name"] == "Inside"
    assert result["tv_camera_page_3_entities"] == "camera.palmento,camera.kitchen,camera.garage"
    assert result["tv_camera_page_4_name"] == "Buildings"
    assert result["tv_camera_page_4_enabled"] is True
    assert result["tv_camera_page_4_entities"] == "camera.fox_ally,camera.bbq_grill_2,camera.rear_gate_360"
    for key in ("tv_camera_page_1_entities", "tv_camera_page_2_entities", "tv_cycle_seconds"):
        assert result[key] == saved[key]
    assert set(result["tv_camera_entities"].split(",")) == set(
        ",".join(saved[key] for key in (
            "tv_camera_page_1_entities", "tv_camera_page_2_entities", "tv_camera_page_3_entities"
        )).split(",")
    )

    result["tv_camera_page_4_name"] = "Outbuildings"
    runtime.write_text(json.dumps(result))
    migrate_inside_buildings_rotation(tmp_path, {})
    assert json.loads(runtime.read_text()) == result


def test_existing_custom_fourth_page_is_preserved(tmp_path):
    saved = {
        "tv_camera_pages_configured": True,
        "tv_camera_page_3_name": "Main cameras",
        "tv_camera_page_3_enabled": True,
        "tv_camera_page_3_entities": (
            "camera.fox_ally,camera.bbq_grill_2,camera.palmento,"
            "camera.kitchen,camera.garage,camera.rear_gate_360"
        ),
        "tv_camera_page_4_entities": "camera.custom",
    }
    runtime = tmp_path / "runtime-options.json"
    runtime.write_text(json.dumps(saved))
    migrate_inside_buildings_rotation(tmp_path, {})
    assert json.loads(runtime.read_text()) == saved
