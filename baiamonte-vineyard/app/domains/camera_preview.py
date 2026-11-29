"""Display-only main-lens crop; source/evidence images remain untouched."""
from collections import OrderedDict
from hashlib import sha256
from io import BytesIO
from threading import Lock
from time import monotonic

from PIL import Image

class PreviewBusy(Exception):
    """A cold transform must be retried instead of serving the composite."""


_preview_lock = Lock()
_preview_cache: OrderedDict[str, tuple[bytes, bytes | None]] = OrderedDict()
_next_transform_at = 0.0


def main_doorbell_preview(content: bytes, entity_id: str = '') -> bytes | None:
    """Reuse each camera's last derived frame and bound all cold transforms."""
    global _next_transform_at
    if not 0 < len(content) <= 8 * 1024 * 1024:
        return None
    digest = sha256(content).digest()
    if not _preview_lock.acquire(timeout=2):
        raise PreviewBusy()
    try:
        cached = _preview_cache.get(entity_id)
        if cached and cached[0] == digest:
            _preview_cache.move_to_end(entity_id)
            return cached[1]
        now = monotonic()
        if now < _next_transform_at:
            raise PreviewBusy()
        _next_transform_at = now + 1.0
        image = _main_doorbell_crop(content)
        _preview_cache[entity_id] = (digest, image)
        _preview_cache.move_to_end(entity_id)
        while len(_preview_cache) > 8:
            _preview_cache.popitem(last=False)
        return image
    finally:
        _preview_lock.release()


def _main_doorbell_crop(content: bytes) -> bytes | None:
    try:
        with Image.open(BytesIO(content)) as source:
            width, height = source.size
            if (width <= 0 or height <= width * 1.15 or width > 4096
                    or height > 4096 or width * height > 6_000_000):
                return None
            main = source.crop((0, 0, width, height // 2)).convert('RGB')
            output = BytesIO()
            main.save(output, format='JPEG', quality=92)
            result = output.getvalue()
            return result if len(result) <= 2 * 1024 * 1024 else None
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
