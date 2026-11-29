"""Display-only main-lens crop; source/evidence images remain untouched."""
from functools import lru_cache
from io import BytesIO

from PIL import Image


def main_doorbell_preview(content: bytes) -> bytes | None:
    """Select the upper/main view of a portrait dual-doorbell composite."""
    if not 0 < len(content) <= 8 * 1024 * 1024:
        return None
    return _main_doorbell_crop(content)


@lru_cache(maxsize=1)
def _main_doorbell_crop(content: bytes) -> bytes | None:
    try:
        with Image.open(BytesIO(content)) as source:
            width, height = source.size
            if (width <= 0 or height <= width * 1.15 or width > 4096
                    or height > 4096 or width * height > 12_000_000):
                return None
            main = source.crop((0, 0, width, height // 2)).convert('RGB')
            output = BytesIO()
            main.save(output, format='JPEG', quality=92)
            result = output.getvalue()
            return result if len(result) <= 4 * 1024 * 1024 else None
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
