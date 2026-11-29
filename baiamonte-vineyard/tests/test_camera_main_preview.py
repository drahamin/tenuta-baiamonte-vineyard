from io import BytesIO

import pytest
from PIL import Image
from fastapi import HTTPException
from fastapi.responses import Response

from app import display_server
from app.domains.camera_preview import main_doorbell_preview
from app.domains import camera_preview


@pytest.fixture(autouse=True)
def reset_preview_budget(monkeypatch):
    from collections import OrderedDict
    monkeypatch.setattr(camera_preview, "_preview_cache", OrderedDict())
    monkeypatch.setattr(camera_preview, "_next_transform_at", 0.0)


def composite():
    image = Image.new('RGB', (200, 400), 'green')
    image.paste('red', (0, 0, 200, 200))
    data = BytesIO()
    image.save(data, format='PNG')
    return data.getvalue()


def test_main_view_excludes_package_lens_and_leaves_source_bytes_intact():
    original = composite()
    result = main_doorbell_preview(original)
    with Image.open(BytesIO(result)) as image:
        assert image.size == (200, 200)
        for point in [(10,10), (100,100), (190,190)]:
            red, green, blue = image.getpixel(point)
            assert red > 200 and green < 40 and blue < 40
    assert composite() == original


def test_landscape_invalid_and_oversized_images_are_not_cropped():
    data = BytesIO()
    Image.new('RGB', (400,200), 'blue').save(data, format='PNG')
    assert main_doorbell_preview(data.getvalue()) is None
    camera_preview._next_transform_at = 0
    assert main_doorbell_preview(b'not an image') is None
    assert main_doorbell_preview(b'x' * (8*1024*1024+1)) is None


def test_main_preview_preserves_capture_evidence_headers_but_does_not_change_default(monkeypatch):
    original = composite()
    captured = '2026-11-28T20:06:57+00:00'
    response = Response(original, media_type='image/png', headers={
        'X-Baiamonte-Camera-Captured-At':captured, 'X-Baiamonte-Camera':'scheduled-cache'})
    calls=[]
    monkeypatch.setattr(display_server, '_camera_snapshot', lambda entity:(calls.append(entity) or response))
    assert display_server.camera_snapshot('camera.doorbell') is response
    main = display_server.camera_snapshot('camera.doorbell', view='main')
    assert main.body != original
    assert main.headers['X-Baiamonte-Camera-Captured-At'] == captured
    assert main.headers['X-Baiamonte-Camera-View'] == 'main'
    assert main.headers['Content-Type'] == 'image/jpeg'
    assert int(main.headers['Content-Length']) == len(main.body)
    assert response.body == original
    with pytest.raises(HTTPException) as error:
        display_server.camera_snapshot('camera.doorbell', view='unsupported')
    assert error.value.status_code == 400 and len(calls) == 2


def test_simultaneous_kiosks_share_one_bounded_transform(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Lock
    import time
    from app.domains import camera_preview
    source = composite()
    original_open = camera_preview.Image.open
    count, guard = [], Lock()
    def open_image(*args, **kwargs):
        with guard:
            count.append(1)
        time.sleep(.025)
        return original_open(*args, **kwargs)
    monkeypatch.setattr(camera_preview.Image, 'open', open_image)
    with ThreadPoolExecutor(max_workers=8) as pool:
        images = list(pool.map(camera_preview.main_doorbell_preview, [source] * 8))
    assert images[0] is not None and all(image == images[0] for image in images)
    assert len(count) == 1


def test_alternating_cameras_cannot_bypass_transform_budget(monkeypatch):
    clock = [1.0]
    monkeypatch.setattr(camera_preview, 'monotonic', lambda: clock[0])
    image = composite()
    first = main_doorbell_preview(image, 'camera.first')
    assert first is not None
    with pytest.raises(camera_preview.PreviewBusy):
        main_doorbell_preview(image, 'camera.second')
    # A retained result remains available even while cold work is throttled.
    assert main_doorbell_preview(image, 'camera.first') == first
    clock[0] += 1
    assert main_doorbell_preview(image, 'camera.second') == first
    for index in range(20):
        clock[0] += 1
        assert main_doorbell_preview(image, f'camera.test_{index}') == first
    assert len(camera_preview._preview_cache) == 8


def test_budget_exhaustion_is_retryable_not_a_successful_composite(monkeypatch):
    response = Response(composite(), media_type='image/png')
    monkeypatch.setattr(display_server, '_camera_snapshot', lambda entity: response)
    assert display_server.camera_snapshot('camera.first', view='main').headers['X-Baiamonte-Camera-View'] == 'main'
    with pytest.raises(HTTPException) as error:
        display_server.camera_snapshot('camera.second', view='main')
    assert error.value.status_code == 503
    assert error.value.headers == {'Retry-After':'1', 'X-Baiamonte-Camera-View':'pending'}
