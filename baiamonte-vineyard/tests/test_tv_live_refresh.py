from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_tv_data_refresh_ignores_window_focus_and_bypasses_cache():
    script = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "url.searchParams.set('_live'" in script
    assert "{cache:'no-store'}" in script
    assert "async function refresh(force=false){\n  if(refreshInFlight)return;" in script
    assert "async function refreshTraffic(kind){if(trafficRefreshInFlight[kind])return" in script
    assert "if(document.hidden||refreshInFlight)" not in script
    assert "if(document.hidden||trafficRefreshInFlight" not in script
    assert "if(screen!==page||document.hidden)" not in script
    assert "||document.hidden||cameraRefreshInFlight" not in script


def test_camera_pages_do_not_force_refresh_on_every_rotation_or_focus():
    script = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "cameraRefreshSeconds=Math.max(300,refreshSeconds)" in script
    assert "cameraScreens=[3,4,12,13,14]" in script
    assert "cameraPageNext={3:0,4:0,12:0,13:0,14:0}" in script
    assert "image.dataset.loadedSourceVersion" in script
    assert "cameraPageNext[page]=(index+1)%images.length" in script
    assert "if(cameraScreens.includes(screen)&&(screen!==page||sourceChanged))setTimeout(()=>refreshCameras(),0)" in script
    assert "refreshCameras(true)" not in script


def test_failed_tv_cameras_back_off_without_discarding_the_last_image():
    script = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "cameraFailureState=new Map()" in script
    assert "failure?.retryAt>Date.now()" in script
    assert "Math.min(1800,Math.max(60,cameraRefreshSeconds)*Math.pow(2,failures-1))" in script
    assert "LAST IMAGE · RETRY IN" in script


def test_low_power_tv_keeps_cached_camera_pages_available():
    script = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "dataset.cameraMode='scheduled-cache'" in script
    assert "[3,4,10].forEach" not in script


def test_tv_traffic_overlay_uses_a_one_minute_refresh_interval():
    script = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "if(screen===6)refreshTraffic('ais')},60000)" in script
    assert "if(screen===6)refreshTraffic('ais')},20000)" not in script


def test_etna_camera_reloads_after_each_successful_source_check():
    script = (ROOT / "app" / "static" / "display.js").read_text(encoding="utf-8")
    assert "[camera.image_url,e.webcam_updated_utc,e.webcam_checked_at]" in script
    assert "if(image.dataset.cameraVersion!==cameraVersion)" in script
    assert "t=${Date.now()}" not in script
