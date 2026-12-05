"""LAN-only, read-only server for the 32-inch vineyard kiosk display."""

import json
import hashlib
import logging
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from .display_data import display_payload
from .config import addon_version, get_settings, runtime_option
from .db import close_connection_pool
from .ha_auth import home_assistant_token
from .domains.display_presence import calendar_presence_days, display_presence, internal_presence_request
from .domains.camera_preview import PreviewBusy, main_doorbell_preview
from .domains.camera_snapshot_evidence import saved_snapshot_evidence, snapshot_evidence, write_saved_snapshot, source_capture_value
from .intelligence import CISTERN_SNAPSHOT_PATH, VINEYARD_VISUAL_SNAPSHOT_PATH, current_cistern_camera_entity


logger = logging.getLogger(__name__)
static_dir = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        yield
    finally:
        close_connection_pool()


display_app = FastAPI(title="Tenuta Baiamonte Display", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
display_app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)


@display_app.middleware("http")
async def cache_versioned_display_assets(request: Request, call_next):
    """Keep large, versioned TV assets on low-powered kiosk browsers."""
    response = await call_next(request)
    path = request.url.path
    content_type = response.headers.get("content-type", "").casefold()
    if path.startswith("/assets/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif path.startswith("/traffic-app/") and content_type.startswith(
        ("text/css", "application/javascript", "text/javascript", "image/", "font/")
    ):
        response.headers["Cache-Control"] = "public, max-age=86400"
    return response


# Eufy cameras are sensitive to bursts of camera-proxy requests. The estate
# scheduler refreshes one saved still at a time, so kiosk viewers should reuse
# that durable cache instead of opening fresh P2P sessions on every page visit.
CAMERA_CACHE_SECONDS = 60
CAMERA_STALE_SECONDS = 30 * 60
_camera_cache: dict[str, tuple[float, bytes, str, str | None]] = {}
_camera_failures: dict[str, tuple[int, float]] = {}
# Display-only receipt evidence; never dates pixels or replaces the verified disk image.
_camera_observations: dict[str, tuple[str, str]] = {}
_camera_capture_lock = threading.Lock()
CAMERA_CACHE_DIR = Path("/data/tv-camera-cache")
TRAFFIC_CACHE_SECONDS = 45
TRAFFIC_STALE_SECONDS = 5 * 60
_traffic_cache: dict[str, tuple[float, bytes]] = {}
_traffic_cache_lock = threading.Lock()


def _saved_camera_path(entity_id: str) -> Path:
    return CAMERA_CACHE_DIR / (re.sub(r"[^a-z0-9_.-]", "_", entity_id.casefold()) + ".image")


def _saved_camera_metadata_path(entity_id: str) -> Path:
    return _saved_camera_path(entity_id).with_suffix(".json")


def _camera_headers(entity_id: str, mode: str, *, max_age: int = 60, captured_at: str | None = None) -> dict[str, str]:
    """Describe the retained image without mistaking cache writes for capture time."""
    headers = {"Cache-Control": f"private, max-age={max_age}", "X-Baiamonte-Camera": mode}
    if captured_at:
        captured = datetime.fromisoformat(captured_at)
        headers["X-Baiamonte-Camera-Captured-At"] = captured_at
        headers["X-Baiamonte-Camera-Age"] = str(max(0, int((datetime.now(timezone.utc) - captured).total_seconds())))
    return headers


def _home_assistant_capture_time(entity_id: str, token: str) -> str | None:
    """Read the integration's source timestamp after obtaining verified pixels."""
    try:
        request = urllib.request.Request(
            "http://supervisor/core/api/states/" + urllib.parse.quote(entity_id, safe="."),
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            payload = json.loads(response.read(256 * 1024))
        attributes = payload.get("attributes") if isinstance(payload, dict) else {}
        value = source_capture_value(attributes)
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError):
        return None


def _home_assistant_received_time(entity_id: str, token: str) -> str | None:
    """Allow a recent event preview without claiming its receipt dates the pixels."""
    try:
        request = urllib.request.Request(
            "http://supervisor/core/api/states/" + urllib.parse.quote(entity_id, safe="."),
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            payload = json.loads(response.read(256 * 1024))
        attributes = payload.get("attributes") or {}
        if (attributes.get("snapshot_time_basis") != "received"
                or "push_event" not in str(attributes.get("snapshot_source") or "")
                or not attributes.get("snapshot_available")):
            return None
        evidence = snapshot_evidence(attributes.get("snapshot_updated_at"))
        if evidence["age_seconds"] is None or evidence["age_seconds"] > 86400:
            return None
        return evidence["captured_at"]
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError):
        return None


def _observed_preview(entity_id: str, content: bytes) -> bool:
    observation = _camera_observations.get(entity_id)
    return bool(observation and observation[1] == hashlib.sha256(content).hexdigest())


def _file_revision(stat: os.stat_result) -> tuple[int, int, int, int]:
    return stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


@lru_cache(maxsize=12)
def _read_saved_camera_revision(
    path: Path,
    image_revision: tuple[int, int, int, int],
    metadata_revision: tuple[int, int, int, int] | None,
) -> tuple[bytes, str, str | None]:
    """Reuse verified pixels until the scheduler replaces the image or metadata."""
    content = path.read_bytes()
    media_type = "image/png" if content.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg"
    return content, media_type, saved_snapshot_evidence(path, content=content)["captured_at"]


def _saved_camera(entity_id: str) -> tuple[bytes, str, int, str | None] | None:
    path = _saved_camera_path(entity_id)
    try:
        image_stat = path.stat()
        try:
            metadata_revision = _file_revision(_saved_camera_metadata_path(entity_id).stat())
        except FileNotFoundError:
            metadata_revision = None
        content, media_type, captured_at = _read_saved_camera_revision(
            path, _file_revision(image_stat), metadata_revision,
        )
        if not content:
            return None
        age_seconds = max(0, int(time.time() - image_stat.st_mtime))
        # Rewriting an old image must not renew its scheduler-cache lifetime.
        age_seconds = max(age_seconds, snapshot_evidence(captured_at)["age_seconds"] or 0)
        return content, media_type, age_seconds, captured_at
    except OSError:
        return None


def _remember_camera(entity_id: str, content: bytes, captured_at: str | None = None) -> None:
    try:
        write_saved_snapshot(_saved_camera_path(entity_id), content, captured_at)
    except OSError:
        pass


TRAFFIC_KIOSK_STYLE = """
<style id="baiamonte-tv-map-mode">
html,body,.shell,main,#overview,.overview-grid,.map-panel,#tv-shell,#map{width:100%!important;height:100%!important;min-height:0!important;margin:0!important;padding:0!important;overflow:hidden!important}
.shell{display:block!important;grid-template-columns:none!important;grid-template-rows:none!important}
#tv-shell{display:block!important;grid-template-columns:none!important;grid-template-rows:none!important}
#map{position:relative!important;display:block!important;height:100vh!important;min-height:100vh!important}
body{background:#071014!important}
aside,#fleet,main>header,.hero,.summary-strip,.status-column,.lower-grid,.section-head,.map-panel>.panel-head,.map-panel>.map-footer{display:none!important}
main{display:block!important;grid-column:auto!important;grid-row:auto!important;margin:0!important}
.page#overview{display:block!important}
.overview-grid{display:block!important}
.map-panel{display:block!important;border:0!important;border-radius:0!important;box-shadow:none!important;background:#071014!important}
.radar-map,.sea-map{width:100%!important;height:100vh!important;min-height:100vh!important;border:0!important;border-radius:0!important}
.map-controls{z-index:40!important}
.weather-status,.weather-attribution,.altitude-legend,.map-attribution{z-index:35!important}
.boat-icon{width:20px!important;height:29px!important;transform:translate(-10px,-14.5px) rotate(var(--heading))!important}.boat{filter:drop-shadow(0 2px 4px rgba(0,0,0,.58))!important}
.boat-label,.map-vessel-label{border:1px solid rgba(212,175,55,.72)!important;border-left:3px solid var(--vessel-color,#d4af37)!important;border-radius:6px!important;background:linear-gradient(135deg,rgba(8,18,20,.97),rgba(18,22,22,.96))!important;box-shadow:0 5px 16px rgba(0,0,0,.62)!important;color:#faf6f0!important;backdrop-filter:none!important}
.boat-label{height:20px!important;padding:4px 6px!important;font-size:8px!important;line-height:10px!important}
.boat-label b,.map-vessel-label b{color:#fffaf0!important}.boat-label span,.map-vessel-label span,.boat-label em,.map-vessel-label em{color:#bdb4a7!important}
@media (prefers-reduced-motion:reduce){.sweep,.range-ring{animation:none!important}}
</style>
"""

WEATHER_KIOSK_STYLE = """
<style id="baiamonte-tv-weather-mode">
.aircraft-marker,.aircraft-label,.aircraft-icon,.plane-marker,.plane-label,.plane,.plane-icon,.target-aircraft,
[class*="aircraft-marker"],[class*="aircraft-label"],[class*="plane-marker"],
[data-aircraft],[data-hex],.altitude-legend,#map-empty{display:none!important;visibility:hidden!important}
.estate-map-marker{display:block!important}
</style>
<script id="baiamonte-tv-weather-zoom">
document.addEventListener('DOMContentLoaded',()=>{
  const removeAircraft=()=>document.querySelectorAll('.aircraft-marker,.aircraft-label,.aircraft-icon,.plane-marker,.plane-label,.plane,.plane-icon,.target-aircraft,[class*="aircraft-marker"],[class*="aircraft-label"],[class*="plane-marker"],[data-aircraft],[data-hex]').forEach(node=>node.remove());
  const removeCredentialPrompts=()=>document.querySelectorAll('dialog,[role="dialog"],.modal,.modal-overlay,.access-prompt,.credential-prompt').forEach(node=>{const text=String(node.textContent||'').toLowerCase();if(/(?:api|access|weather|map)\\s*(?:key|token)|enter\\s+(?:a\\s+)?key|password/.test(text))node.remove()});
  removeAircraft();new MutationObserver(removeAircraft).observe(document.documentElement,{childList:true,subtree:true});
  removeCredentialPrompts();new MutationObserver(removeCredentialPrompts).observe(document.documentElement,{childList:true,subtree:true});
  const zoom=()=>document.querySelector('button[aria-label="Zoom in"]')?.click();
  const steps=__WEATHER_ZOOM_STEPS__;
  for(let index=0;index<steps;index+=1)window.setTimeout(zoom,900+(index*350));
});
</script>
"""


def _traffic_origin(value: str) -> str:
    """Normalize saved /tv or query URLs to the traffic application's web origin."""
    parts = urllib.parse.urlsplit(str(value or "").strip())
    if parts.scheme and parts.netloc:
        return urllib.parse.urlunsplit((parts.scheme, parts.netloc, "", "", "")).rstrip("/")
    return str(value or "").split("?", 1)[0].split("#", 1)[0].removesuffix("/tv").rstrip("/")


def _traffic_map_reconnect(service: str, *, weather: bool = False) -> HTMLResponse:
    """Keep a transient traffic-service restart from becoming raw JSON on a TV."""
    label = "Weather map" if weather else ("ADS-B aircraft map" if service == "adsb" else "AIS vessel map")
    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{label} reconnecting</title><style>
html,body{{width:100%;height:100%;margin:0;background:radial-gradient(circle at 50% 35%,#19303a,#071014 58%);color:#faf6f0;font-family:Inter,system-ui,sans-serif}}
body{{display:grid;place-items:center;text-align:center}}main{{max-width:620px;padding:8vh 8vw}}i{{display:block;width:42px;height:42px;margin:0 auto 24px;border:4px solid rgba(212,175,55,.25);border-top-color:#d4af37;border-radius:50%;animation:spin 1.1s linear infinite}}
small{{color:#d4af37;font-weight:800;letter-spacing:.16em}}h1{{margin:12px 0;font:700 clamp(28px,4vw,52px) Georgia,serif}}p{{color:#bdb4a7;font-size:clamp(15px,1.5vw,22px);line-height:1.5}}button{{margin-top:14px;padding:12px 18px;border:1px solid #d4af37;border-radius:10px;background:#171614;color:#faf6f0;font-weight:750}}@keyframes spin{{to{{transform:rotate(360deg)}}}}
</style></head><body><main><i></i><small>LIVE BAIAMONTE TRAFFIC</small><h1>{label} reconnecting</h1><p>The receiver may be restarting. This map will retry automatically while the rest of the display continues normally.</p><button onclick="location.reload()">Retry now</button></main><script>setTimeout(()=>location.reload(),15000)</script></body></html>"""
    return HTMLResponse(
        document,
        headers={"Cache-Control": "no-store", "Retry-After": "15", "X-Baiamonte-Traffic": "reconnecting"},
    )


def _scope_ais_payload(payload: dict, area_id: str = "baiamonte") -> dict:
    """Keep the kiosk AIS list in the same configured area as its map."""
    config = dict(payload.get("config") or {})
    areas = config.get("map_areas") or []
    area = next(
        (item for item in areas if str(item.get("id") or "").lower() == area_id),
        None,
    )
    bounds = dict((area or {}).get("bounds") or config.get("bounds") or {})

    def belongs(vessel: dict) -> bool:
        vessel_area = str(vessel.get("area_id") or "").strip().lower()
        if vessel_area:
            return vessel_area == area_id
        try:
            latitude = float(vessel.get("latitude"))
            longitude = float(vessel.get("longitude"))
            return (
                float(bounds["south"]) <= latitude <= float(bounds["north"])
                and float(bounds["west"]) <= longitude <= float(bounds["east"])
            )
        except (KeyError, TypeError, ValueError):
            return False

    vessels = [item for item in payload.get("vessels") or [] if isinstance(item, dict) and belongs(item)]
    nearest = [item for item in payload.get("nearest_vessels") or [] if isinstance(item, dict) and belongs(item)]

    def distance(vessel: dict) -> float:
        try:
            return float(vessel.get("distance_km"))
        except (TypeError, ValueError):
            return float("inf")

    config["area_id"] = area_id
    if bounds:
        config["bounds"] = bounds
    # The upstream status also contains receiver histories and diagnostics used
    # by its own full-page UI. The Baiamonte TV overlay needs only current local
    # vessels and connection metadata; omitting the rest avoids transferring a
    # roughly 400 KB document on each refresh.
    return {
        "connection": payload.get("connection"),
        "generated_at": payload.get("generated_at"),
        "last_error": payload.get("last_error"),
        "config": config,
        "vessels": vessels,
        "nearest_vessels": nearest or sorted(vessels, key=distance)[:10],
    }


TV_PAGE_SETS = {"original", "estate-default"}


def _display_page_set(request: Request) -> tuple[str, str]:
    device_id = str(request.query_params.get("device") or "").strip().lower()
    preview_set = str(request.query_params.get("page_set") or "").strip().lower()
    assignments = runtime_option("tv_display_assignments", {})
    if isinstance(assignments, str):
        try:
            assignments = json.loads(assignments)
        except (TypeError, ValueError):
            assignments = {}
    page_set = preview_set if preview_set in TV_PAGE_SETS else ""
    if not page_set and device_id and isinstance(assignments, dict):
        page_set = str(assignments.get(device_id) or "").strip().lower()
    if not page_set and device_id == "office-samsung":
        page_set = "estate-default"
    if page_set not in TV_PAGE_SETS:
        page_set = "original"
    return device_id, page_set


@lru_cache(maxsize=1)
def _display_document(root: Path) -> str:
    """Deliver all kiosk layout styles in the same response as the page."""
    document = (root / "display.html").read_text(encoding="utf-8")
    for filename in ("display.css", "display-theme.css", "display-extra.css", "assets/display-estate-default.css"):
        link = f'<link rel="stylesheet" href="assets/{filename}?v=__ASSET_VERSION__">'
        css = (root / filename).read_text(encoding="utf-8")
        document = document.replace(link, f'<style data-tv-source="{filename}">\n{css}\n</style>', 1)
    return document


def _display_home(request: Request) -> HTMLResponse:
    document = _display_document(static_dir).replace("__ASSET_VERSION__", addon_version())
    device_id, page_set = _display_page_set(request)
    document = document.replace("__TV_PAGE_SET__", page_set).replace("__TV_DEVICE_ID__", device_id)
    user_agent = request.headers.get("user-agent", "").casefold()
    if "cog" in user_agent or "wpe" in user_agent:
        document = document.replace('<html lang="en"', '<html lang="en" data-low-power="true"', 1)
        document = document.replace('loading="eager"', 'loading="lazy"')
    document = re.sub(
        r'(<iframe\b[^>]*?)\s+src="([^"]+)"',
        r'\1 src="about:blank" data-src="\2"',
        document,
    )
    return HTMLResponse(document, headers={
        "Cache-Control": "no-cache",
        "X-Baiamonte-TV-Page-Set": page_set,
        "X-Baiamonte-TV-Device": device_id or "unassigned",
    })


@display_app.get("/api/display-profile")
def display_profile(request: Request) -> dict:
    device_id, page_set = _display_page_set(request)
    return {
        "device_id": device_id or None,
        "page_set": page_set,
        "page_set_name": "Estate default" if page_set == "estate-default" else "Original",
        "rollback_page_set": "original",
    }


@display_app.get("/")
def display_home(request: Request) -> HTMLResponse:
    return _display_home(request)


@display_app.head("/")
def display_health_probe() -> Response:
    """Support kiosk connectivity checks without rendering the full page."""
    return Response(status_code=200, headers={"Cache-Control": "no-cache"})


@display_app.get("/display")
def display_alias(request: Request) -> HTMLResponse:
    return _display_home(request)


@display_app.get("/tv")
def tv_alias(request: Request) -> HTMLResponse:
    """Keep the memorable kiosk path working alongside the port root."""
    return _display_home(request)


@display_app.get("/api/display-data")
def display_data(response: Response) -> dict:
    started = time.perf_counter()
    payload = display_payload(allow_stale=True)
    response.headers["Server-Timing"] = f"display;dur={(time.perf_counter() - started) * 1000:.1f}"
    return payload


@display_app.get("/api/estate-presence")
def estate_presence(request: Request, response: Response) -> dict:
    if not internal_presence_request(request):
        raise HTTPException(404, "Not found", headers={"Cache-Control": "no-store"})
    response.headers["Cache-Control"] = "private, no-store"
    return display_presence()


@display_app.get("/api/work-calendar-presence")
def work_calendar_presence(request: Request, response: Response) -> dict:
    if not internal_presence_request(request):
        raise HTTPException(404, "Not found", headers={"Cache-Control": "no-store"})
    response.headers["Cache-Control"] = "private, no-store"
    return calendar_presence_days(int(time.time()) // 60)


@display_app.get("/api/cistern/snapshot")
def cistern_snapshot() -> Response:
    """Serve the latest saved cistern finding to the LAN-only TV display."""
    if not CISTERN_SNAPSHOT_PATH.is_file():
        raise HTTPException(404, "No cistern camera finding is available")
    media_type = "image/jpeg"
    try:
        metadata = json.loads(CISTERN_SNAPSHOT_PATH.with_suffix(".json").read_text(encoding="utf-8"))
        media_type = str(metadata.get("media_type") or media_type)
    except (OSError, ValueError, TypeError):
        pass
    return FileResponse(CISTERN_SNAPSHOT_PATH, media_type=media_type, headers={"Cache-Control": "private, max-age=300"})


@display_app.get("/api/vineyard-visual/snapshot")
def vineyard_visual_snapshot() -> Response:
    if not VINEYARD_VISUAL_SNAPSHOT_PATH.is_file():
        raise HTTPException(404, "No Vineyard North observation is available")
    return FileResponse(VINEYARD_VISUAL_SNAPSHOT_PATH, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=900"})


@display_app.get("/api/traffic/{service}")
def traffic_status(service: str) -> Response:
    """Proxy the local ADS-B and AIS status feeds for the kiosk display."""
    settings = get_settings()
    service_urls = {
        "adsb": _traffic_origin(runtime_option("tv_adsb_url", settings.tv_adsb_url)),
        "ais": _traffic_origin(runtime_option("tv_ais_url", settings.tv_ais_url)),
    }
    if service not in service_urls:
        raise HTTPException(404, "Traffic service is not available")
    now = time.monotonic()
    with _traffic_cache_lock:
        cached = _traffic_cache.get(service)
    if cached and now - cached[0] < TRAFFIC_CACHE_SECONDS:
        return Response(
            cached[1],
            media_type="application/json",
            headers={"Cache-Control": "private, max-age=30", "X-Baiamonte-Traffic": "cached"},
        )
    status_url = service_urls[service] + "/api/status"
    if service == "ais":
        status_url += "?area=baiamonte"
    request = urllib.request.Request(
        status_url,
        headers={"Accept": "application/json", "User-Agent": "Baiamonte-Vineyard-TV/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as upstream:
            content = upstream.read(2 * 1024 * 1024)
        payload = json.loads(content)
        if service == "ais":
            payload = _scope_ais_payload(payload, "baiamonte")
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        with _traffic_cache_lock:
            _traffic_cache[service] = (now, body)
    except Exception as error:
        if cached and now - cached[0] < TRAFFIC_STALE_SECONDS:
            return Response(
                cached[1],
                media_type="application/json",
                headers={"Cache-Control": "private, max-age=15", "X-Baiamonte-Traffic": "stale-cache"},
            )
        raise HTTPException(502, f"{service.upper()} status is temporarily unavailable") from error
    return Response(
        body,
        media_type="application/json",
        headers={"Cache-Control": "private, max-age=30", "X-Baiamonte-Traffic": "fresh"},
    )


@display_app.get("/traffic-app/{service}/{path:path}")
def traffic_app_proxy(service: str, path: str, request: Request) -> Response:
    """Serve the native traffic-app map under the TV origin for reliable iframe use."""
    settings = get_settings()
    service_urls = {
        "adsb": _traffic_origin(runtime_option("tv_adsb_url", settings.tv_adsb_url)),
        "ais": _traffic_origin(runtime_option("tv_ais_url", settings.tv_ais_url)),
    }
    base_url = service_urls.get(service)
    if not base_url:
        raise HTTPException(404, "Traffic service is not available")
    safe_path = urllib.parse.quote(path or "", safe="/@:._~!$&'()*+,;=-")
    upstream_url = f"{base_url}/{safe_path}"
    if request.url.query:
        upstream_url += "?" + request.url.query
    upstream_request = urllib.request.Request(
        upstream_url,
        headers={
            "Accept": request.headers.get("accept", "*/*"),
            "Accept-Encoding": "identity",
            "User-Agent": "Baiamonte-Vineyard-Samsung-TV/1.0",
        },
    )
    try:
        with urllib.request.urlopen(upstream_request, timeout=15) as upstream:
            content = upstream.read(12 * 1024 * 1024)
            media_type = upstream.headers.get_content_type() or "application/octet-stream"
    except Exception as error:
        if path.strip("/") in {"", "display"}:
            return _traffic_map_reconnect(
                service,
                weather=service == "adsb" and request.query_params.get("weather") == "1",
            )
        raise HTTPException(502, f"{service.upper()} map is temporarily unavailable") from error
    if media_type == "text/html":
        document = content.decode("utf-8", errors="replace")
        kiosk_style = TRAFFIC_KIOSK_STYLE
        configured_target_size = runtime_option(
            "tv_adsb_target_size_percent" if service == "adsb" else "tv_ais_target_size_percent",
            settings.tv_adsb_target_size_percent if service == "adsb" else settings.tv_ais_target_size_percent,
        )
        try:
            target_size = min(180, max(30, int(request.query_params.get("target_size", configured_target_size))))
        except (TypeError, ValueError):
            target_size = 100
        kiosk_style += (
            "<style>:root{--baiamonte-target-scale:" + str(round(target_size / 100, 2)) + "}"
            ".leaflet-marker-icon:not(.leaflet-div-icon),.maplibregl-marker,.mapboxgl-marker,.aircraft-marker,.vessel-marker,.ship-marker{"
            "scale:var(--baiamonte-target-scale)!important;transform-origin:center center!important}"
            ".leaflet-marker-icon img,.leaflet-marker-icon svg,.maplibregl-marker img,.maplibregl-marker svg{max-width:none!important}</style>"
        )
        if service == "adsb" and request.query_params.get("weather") == "1":
            configured_zoom = runtime_option("tv_weather_zoom_level", settings.tv_weather_zoom_level)
            try:
                zoom_steps = int(request.query_params.get("zoom", configured_zoom))
            except (TypeError, ValueError):
                zoom_steps = int(configured_zoom)
            zoom_steps = min(6, max(0, zoom_steps))
            kiosk_style += WEATHER_KIOSK_STYLE.replace("__WEATHER_ZOOM_STEPS__", str(zoom_steps))
        elif request.query_params.get("map_zoom"):
            try:
                zoom_steps = min(20, max(-6, int(request.query_params.get("map_zoom", "0"))))
            except (TypeError, ValueError):
                zoom_steps = 0
            if service == "adsb":
                apply_zoom = (
                    "if(typeof geoMap==='undefined'||!geoMap.currentView)return false;"
                    f"geoMap.manualCenter=geoMap.currentView.center;geoMap.manualZoom=Math.max(5,Math.min(18,geoMap.currentView.zoom+({zoom_steps})));"
                    "geoMap.notifyViewChange();return true;"
                )
            else:
                apply_zoom = (
                    "if(typeof latest==='undefined'||!latest||typeof currentTvView!=='function')return false;"
                    f"manualZoom=Math.max(2,Math.min(18,currentTvView().zoom+({zoom_steps})));"
                    "if(typeof rerenderMap==='function')rerenderMap();return true;"
                )
            kiosk_style += (
                "<script id='baiamonte-saved-map-zoom'>window.addEventListener('load',function(){var attempts=0;var timer=setInterval(function(){attempts++;try{if((function(){"
                + "if(window.BaiamonteNativeMapControls)return true;" + apply_zoom +
                "})())clearInterval(timer)}catch(error){}if(attempts>=20)clearInterval(timer)},250)});</script>"
            )
        document = document.replace("</head>", kiosk_style + "</head>", 1)
        content = document.encode("utf-8")
    cache_control = "no-store" if media_type in {"text/html", "application/json"} else "public, max-age=300"
    return Response(
        content,
        media_type=media_type,
        headers={"Cache-Control": cache_control, "X-Content-Type-Options": "nosniff"},
    )


@display_app.get("/api/camera/{entity_id}")
def camera_snapshot(entity_id: str, view: str | None = None) -> Response:
    if view not in (None, "main"):
        raise HTTPException(400, "Unsupported camera view")
    response = _camera_snapshot(entity_id)
    if view == "main":
        try:
            image = main_doorbell_preview(response.body, entity_id)
        except PreviewBusy:
            raise HTTPException(503, "Main camera preview is being prepared",
                                headers={"Retry-After": "1", "X-Baiamonte-Camera-View": "pending"})
        if image is not None:
            headers = {key: value for key, value in response.headers.items()
                       if key.casefold() not in {"content-length", "content-type"}}
            headers["X-Baiamonte-Camera-View"] = "main"
            return Response(image, media_type="image/jpeg", headers=headers)
    return response


def _camera_snapshot(entity_id: str) -> Response:
    """Serve a gentle, cached still without opening parallel Eufy sessions."""
    entity_id = urllib.parse.unquote(entity_id)
    camera_setting = str(runtime_option("tv_camera_entities", get_settings().tv_camera_entities))
    allowed = {value.strip() for value in camera_setting.split(",") if value.strip().startswith("camera.")}
    if entity_id not in allowed:
        raise HTTPException(404, "Camera not available on this display")
    now = time.monotonic()
    cached = _camera_cache.get(entity_id)
    saved = _saved_camera(entity_id)
    if entity_id == current_cistern_camera_entity():
        # Water uses a separate capture path. The Eufy proxy can still hold a
        # much older still even after the water inspection has a newer image.
        try:
            metadata = json.loads(CISTERN_SNAPSHOT_PATH.with_suffix(".json").read_text(encoding="utf-8"))
            source = metadata.get("camera_entity_id") or "camera.cisterna"
            taken = snapshot_evidence(metadata.get("captured_at"))["captured_at"]
            if (source == entity_id and taken and (not saved or not saved[3] or taken >= saved[3])
                    and (not cached or not cached[3] or taken >= cached[3])):
                content = CISTERN_SNAPSHOT_PATH.read_bytes()
                if content:
                    return Response(
                        content,
                        media_type=str(metadata.get("media_type") or "image/jpeg"),
                        headers=_camera_headers(entity_id, "cistern-cache", captured_at=taken),
                    )
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    # The scheduler is another process: its verified disk frame may advance
    # while this worker still holds older pixels in memory.
    if saved and saved[3] and (not cached or (not cached[3] and not _observed_preview(entity_id, cached[1])) or (cached[3] and saved[3] > cached[3])):
        cached = (now - min(saved[2], CAMERA_CACHE_SECONDS), saved[0], saved[1], saved[3])
        _camera_cache[entity_id] = cached
    if cached and now - cached[0] < CAMERA_CACHE_SECONDS:
        return Response(cached[1], media_type=cached[2], headers=_camera_headers(entity_id, "cache", captured_at=cached[3]))
    newer_available = False
    source_time = None
    if saved and saved[2] < CAMERA_STALE_SECONDS:
        token = home_assistant_token()
        source_time = snapshot_evidence(_home_assistant_capture_time(entity_id, token))["captured_at"] if token else None
        newer_available = bool(source_time and (not saved[3] or source_time > saved[3]))
    if saved and saved[2] < CAMERA_STALE_SECONDS and not newer_available:
        content, media_type, age_seconds, captured_at = saved
        return Response(
            content,
            media_type=media_type,
            headers={**_camera_headers(entity_id, "scheduled-cache", captured_at=saved[3]), "X-Baiamonte-Camera": "scheduled-cache"},
        )
    failure = _camera_failures.get(entity_id)
    if failure and now < failure[1]:
        if cached:
            return Response(cached[1], media_type=cached[2], headers=_camera_headers(entity_id, "stale-backoff", captured_at=cached[3]))
        saved = _saved_camera(entity_id)
        if saved:
            content, media_type, age_seconds, captured_at = saved
            return Response(content, media_type=media_type, headers=_camera_headers(entity_id, "saved-backoff", captured_at=saved[3]))
        raise HTTPException(503, "Camera is in a temporary retry delay")

    # If another tile/viewer is already obtaining a frame, immediately serve
    # the last good frame. With no prior frame, wait briefly instead of adding
    # another simultaneous request to Home Assistant/Eufy.
    acquired = _camera_capture_lock.acquire(timeout=2)
    if not acquired:
        if cached:
            return Response(cached[1], media_type=cached[2], headers=_camera_headers(entity_id, "stale-busy", max_age=30, captured_at=cached[3]))
        saved = _saved_camera(entity_id)
        if saved:
            content, media_type, age_seconds, captured_at = saved
            return Response(content, media_type=media_type, headers=_camera_headers(entity_id, "saved-stale", max_age=30, captured_at=saved[3]))
        raise HTTPException(503, "Camera refresh is busy; retry shortly")
    try:
        # A frame may have been refreshed while this request waited for the
        # lock, so check the cache again before touching Home Assistant.
        now = time.monotonic()
        cached = _camera_cache.get(entity_id)
        if cached and now - cached[0] < CAMERA_CACHE_SECONDS:
            return Response(cached[1], media_type=cached[2], headers=_camera_headers(entity_id, "cache-after-wait", captured_at=cached[3]))
        token = home_assistant_token()
        if not token:
            raise RuntimeError("Home Assistant camera access is unavailable")
        before_time = source_time or _home_assistant_capture_time(entity_id, token)
        before_received = _home_assistant_received_time(entity_id, token) if before_time is None else None
        request = urllib.request.Request(
            "http://supervisor/core/api/camera_proxy/" + urllib.parse.quote(entity_id, safe="."),
            headers={"Authorization": f"Bearer {token}", "Accept": "image/jpeg,image/png"},
        )
        with urllib.request.urlopen(request, timeout=8) as upstream:
            content = upstream.read(8 * 1024 * 1024)
            media_type = upstream.headers.get_content_type() or "image/jpeg"
        if not content:
            raise RuntimeError("Camera returned an empty image")
        after_time = _home_assistant_capture_time(entity_id, token)
        # A slow state request must not quarantine a verified new frame for
        # another full cache interval. Retry only missing metadata, not a
        # conflicting timestamp, and never invent a capture time.
        if after_time is None and before_time is not None:
            after_time = _home_assistant_capture_time(entity_id, token)
        captured_at = snapshot_evidence(after_time if before_time == after_time else None)["captured_at"]
        retained = _saved_camera(entity_id)
        if retained and retained[3] and (not captured_at or retained[3] > captured_at):
            received = _home_assistant_received_time(entity_id, token) if before_received and after_time is None else None
            # A stable, recently received event preview can be useful on a TV when
            # the last dated image is over a day old. Keep the verified disk frame
            # intact, and provide no capture timestamp or freshness claim.
            retained_evidence = snapshot_evidence(retained[3])
            if (before_time is None and after_time is None and received == before_received
                    and received is not None and received > retained[3]
                    and (retained_evidence["age_seconds"] or 0) > 86400
                    and content != retained[0]):
                _camera_failures.pop(entity_id, None)
                _camera_observations[entity_id] = (received, hashlib.sha256(content).hexdigest())
                _camera_cache[entity_id] = (time.monotonic(), content, media_type, None)
                return Response(content, media_type=media_type, headers={
                    **_camera_headers(entity_id, "latest-observed"),
                    "X-Baiamonte-Camera-Received-At": received,
                })
            _camera_cache[entity_id] = (time.monotonic() - CAMERA_CACHE_SECONDS + 15, retained[0], retained[1], retained[3])
            return Response(retained[0], media_type=retained[1], headers=_camera_headers(entity_id, "saved-newer", captured_at=retained[3]))
        _camera_cache[entity_id] = (time.monotonic(), content, media_type, captured_at)
        _camera_failures.pop(entity_id, None)
        _remember_camera(entity_id, content, captured_at)
        return Response(content, media_type=media_type, headers=_camera_headers(entity_id, "fresh", captured_at=captured_at))
    except Exception as error:
        failures = (_camera_failures.get(entity_id) or (0, 0))[0] + 1
        _camera_failures[entity_id] = (failures, time.monotonic() + min(15 * 60, 60 * (2 ** min(failures - 1, 4))))
        cached = _camera_cache.get(entity_id)
        if cached:
            return Response(cached[1], media_type=cached[2], headers=_camera_headers(entity_id, "stale-error", max_age=30, captured_at=cached[3]))
        saved = _saved_camera(entity_id)
        if saved:
            content, media_type, age_seconds, captured_at = saved
            return Response(content, media_type=media_type, headers=_camera_headers(entity_id, "saved-stale", max_age=30, captured_at=saved[3]))
        raise HTTPException(502, "Camera image is temporarily unavailable") from error
    finally:
        _camera_capture_lock.release()


@display_app.get("/health")
def display_health() -> dict[str, bool]:
    return {"ok": True, "read_only": True}


@display_app.post("/api/client-error")
async def display_client_error(request: Request) -> dict[str, bool]:
    """Record bounded LAN-kiosk render failures without persisting client data."""
    try:
        payload = await request.json()
    except Exception:
        payload = {}
    message = str(payload.get("message") or "Unknown kiosk render error")[:1800]
    user_agent = str(payload.get("user_agent") or request.headers.get("user-agent") or "unknown")[:500]
    version = str(payload.get("version") or "unknown")[:80]
    logger.error("Vineyard kiosk client error version=%s user_agent=%s error=%s", version, user_agent, message)
    return {"saved": True}


display_app.mount("/assets", StaticFiles(directory=static_dir), name="display-assets")
