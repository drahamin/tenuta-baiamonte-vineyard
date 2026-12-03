from __future__ import annotations

import json
import hashlib
from html.parser import HTMLParser
import io
import os
from pathlib import Path
import secrets
import time
import zipfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from typing import Any

from .config import get_settings
from .db import fetch_all, fetch_one, transaction
from .service import estate_id, json_ready


GRAPH_ROOT = "https://graph.facebook.com/v24.0"
SOCIAL_CACHE_PATH = Path(os.getenv("SOCIAL_CACHE_PATH", "/data/social-cache.json"))
SOCIAL_MEDIA_CACHE_DIR = Path(os.getenv("SOCIAL_MEDIA_CACHE_DIR", "/data/social-media"))
SOCIAL_CACHE_LIMIT = 50
SOCIAL_CACHE_MAX_AGE_SECONDS = 6 * 60 * 60
SOCIAL_MEDIA_MAX_BYTES = 20 * 1024 * 1024
SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS = 10


class MetaGraphError(RuntimeError):
    """A useful, token-safe error returned by Meta Graph."""


def _graph(path: str, token: str, fields: dict[str, Any] | None = None, post: bool = False) -> dict[str, Any]:
    values = {**(fields or {}), "access_token": token}
    encoded = urllib.parse.urlencode(values).encode()
    request = urllib.request.Request(
        GRAPH_ROOT + "/" + path.lstrip("/"), data=encoded if post else None,
        headers={"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST" if post else "GET",
    )
    if not post:
        request.full_url += "?" + encoded.decode()
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        try:
            payload = json.loads(error.read() or b"{}")
            detail = payload.get("error") or {}
            message = str(detail.get("message") or "Meta rejected the request")
            code, subcode = detail.get("code"), detail.get("error_subcode")
            suffix = ", ".join(item for item in (f"code {code}" if code else "", f"subcode {subcode}" if subcode else "") if item)
            raise MetaGraphError(message + (f" ({suffix})" if suffix else "")) from error
        except (ValueError, AttributeError):
            raise MetaGraphError(f"Meta returned HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise MetaGraphError("Meta could not be reached: " + str(error.reason)[:180]) from error
    if payload.get("error"):
        raise MetaGraphError(str(payload["error"].get("message") or "Meta rejected the request"))
    return payload


def _graph_multipart(path: str, token: str, fields: dict[str, Any], filename: str, content_type: str, data: bytes) -> dict[str, Any]:
    """Upload one image without exposing a temporary public URL."""
    boundary = "----Baiamonte" + secrets.token_hex(12)
    parts: list[bytes] = []
    for key, value in {**fields, "access_token": token}.items():
        parts.extend([
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n".encode(),
            str(value).encode(), b"\r\n",
        ])
    safe_name = Path(filename or "social-photo.jpg").name.replace('"', "")[:180]
    parts.extend([
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"{safe_name}\"\r\nContent-Type: {content_type}\r\n\r\n".encode(),
        data, b"\r\n", f"--{boundary}--\r\n".encode(),
    ])
    request = urllib.request.Request(
        GRAPH_ROOT + "/" + path.lstrip("/"), data=b"".join(parts),
        headers={"Accept": "application/json", "Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        try:
            detail = (json.loads(error.read() or b"{}").get("error") or {})
            raise MetaGraphError(str(detail.get("message") or f"Meta returned HTTP {error.code}")) from error
        except (ValueError, AttributeError):
            raise MetaGraphError(f"Meta returned HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise MetaGraphError("Meta could not be reached: " + str(error.reason)[:180]) from error
    if payload.get("error"):
        raise MetaGraphError(str(payload["error"].get("message") or "Meta rejected the upload"))
    return payload


def _read_cache() -> dict[str, Any]:
    try:
        payload = json.loads(SOCIAL_CACHE_PATH.read_text())
        return payload if isinstance(payload, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _write_cache(payload: dict[str, Any]) -> None:
    try:
        SOCIAL_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary = SOCIAL_CACHE_PATH.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, default=str))
        temporary.replace(SOCIAL_CACHE_PATH)
    except OSError:
        # A read-only cache must never make social publishing fail.
        return


def _cache_is_fresh(payload: dict[str, Any]) -> bool:
    try:
        checked = datetime.fromisoformat(str(payload.get("last_checked_at") or "").replace("Z", "+00:00"))
        if checked.tzinfo is None:
            checked = checked.replace(tzinfo=timezone.utc)
        return 0 <= (datetime.now(timezone.utc) - checked).total_seconds() < SOCIAL_CACHE_MAX_AGE_SECONDS
    except (TypeError, ValueError):
        return False


def _merge_posts(current: list[dict[str, Any]], incoming: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for row in [*incoming, *current]:
        key = str(row.get("id") or row.get("permalink_url") or row.get("permalink") or "")
        if key and key not in merged:
            merged[key] = row
    return sorted(
        merged.values(), key=lambda row: str(row.get("created_time") or row.get("timestamp") or ""), reverse=True,
    )[:SOCIAL_CACHE_LIMIT]


def _download_social_image(source_url: str) -> tuple[bytes, str]:
    parsed = urllib.parse.urlparse(source_url)
    host = (parsed.hostname or "").casefold()
    allowed = host in {"facebook.com", "instagram.com", "lookaside.fbsbx.com"} or host.endswith(
        (".facebook.com", ".instagram.com", ".fbcdn.net", ".cdninstagram.com", ".fbsbx.com")
    )
    if parsed.scheme != "https" or not allowed:
        raise ValueError("A current Meta image is not available for this post")
    request = urllib.request.Request(
        source_url, headers={"Accept": "image/*", "User-Agent": "Mozilla/5.0 BaiamonteSocial/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content_type = str(response.headers.get_content_type() or "application/octet-stream").casefold()
            content = response.read(SOCIAL_MEDIA_MAX_BYTES + 1)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
        raise ValueError("Meta post image could not be refreshed") from error
    if not content_type.startswith("image/") or not content or len(content) > SOCIAL_MEDIA_MAX_BYTES:
        raise ValueError("Meta returned an invalid or oversized post image")
    return content, content_type


def _instagram_embed_image(permalink: str) -> str:
    """Resolve the current image exposed by Instagram's public embed document."""
    parsed = urllib.parse.urlparse(permalink)
    if parsed.scheme != "https" or (parsed.hostname or "").casefold() not in {"instagram.com", "www.instagram.com"}:
        return ""
    if not parsed.path.startswith(("/p/", "/reel/")):
        return ""
    embed_url = urllib.parse.urljoin(permalink.rstrip("/") + "/", "embed/captioned/")
    request = urllib.request.Request(embed_url, headers={"Accept": "text/html", "User-Agent": "Mozilla/5.0 BaiamonteSocial/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            document = response.read(2 * 1024 * 1024).decode("utf-8", errors="ignore")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return ""

    class EmbedImageParser(HTMLParser):
        source = ""
        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            values = dict(attrs)
            if tag == "img" and "EmbeddedMediaImage" in str(values.get("class") or "").split():
                self.source = str(values.get("src") or "")

    parser = EmbedImageParser()
    parser.feed(document)
    return parser.source


def social_media(network: str, post_id: str) -> tuple[bytes, str]:
    """Return a persistent local copy of media belonging to a cached Meta post."""
    channel = network.strip().casefold()
    identifier = post_id.strip()
    if channel not in {"facebook", "instagram"} or not identifier or len(identifier) > 190:
        raise ValueError("Invalid social post identifier")
    digest = hashlib.sha256(f"{channel}:{identifier}".encode()).hexdigest()
    media_path = SOCIAL_MEDIA_CACHE_DIR / f"{digest}.bin"
    metadata_path = SOCIAL_MEDIA_CACHE_DIR / f"{digest}.json"
    try:
        metadata = json.loads(metadata_path.read_text())
        content_type = str(metadata.get("content_type") or "")
        if media_path.exists() and content_type.startswith("image/"):
            return media_path.read_bytes(), content_type
    except (OSError, ValueError, TypeError):
        pass

    def find_post(payload: dict[str, Any]) -> dict[str, Any]:
        posts = ((payload.get(channel) or {}).get("posts") or []) if isinstance(payload, dict) else []
        return next((item for item in posts if str(item.get("id") or "") == identifier), None) or {}

    def find_url(row: dict[str, Any]) -> str:
        keys = ("thumbnail_url", "media_url", "full_picture") if str(row.get("media_type") or "").upper() == "VIDEO" else ("media_url", "thumbnail_url", "full_picture")
        return next((str(row.get(key) or "") for key in keys if row.get(key)), "")

    cached_row = find_post(_read_cache())
    source_url = find_url(cached_row)
    try:
        if not source_url:
            cached_row = find_post(social_dashboard(refresh=True))
            source_url = find_url(cached_row)
        content, content_type = _download_social_image(source_url)
    except ValueError:
        refreshed_row = find_post(social_dashboard(refresh=True))
        refreshed_url = find_url(refreshed_row)
        try:
            content, content_type = _download_social_image(refreshed_url)
        except ValueError:
            embed_url = _instagram_embed_image(str(refreshed_row.get("permalink") or cached_row.get("permalink") or "")) if channel == "instagram" else ""
            content, content_type = _download_social_image(embed_url)
    SOCIAL_MEDIA_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    temporary = media_path.with_suffix(".tmp")
    temporary.write_bytes(content)
    temporary.replace(media_path)
    metadata_path.write_text(json.dumps({"content_type": content_type, "source": channel, "post_id": identifier}))
    return content, content_type


def _post_stats(posts: list[dict[str, Any]], *, engagement_limited: bool = False) -> dict[str, Any]:
    images = sum(1 for row in posts if row.get("full_picture") or str(row.get("media_type") or "").upper() in {"IMAGE", "CAROUSEL_ALBUM"})
    videos = sum(1 for row in posts if "VIDEO" in str(row.get("media_type") or row.get("status_type") or "").upper())
    reactions = sum(int(((row.get("reactions") or {}).get("summary") or {}).get("total_count") or row.get("like_count") or 0) for row in posts)
    comments = sum(int(((row.get("comments") or {}).get("summary") or {}).get("total_count") or row.get("comments_count") or 0) for row in posts)
    shares = sum(int((row.get("shares") or {}).get("count") or 0) for row in posts)
    recent = 0
    newest: datetime | None = None
    now = datetime.now(timezone.utc)
    for row in posts:
        try:
            created = datetime.fromisoformat(str(row.get("created_time") or row.get("timestamp") or "").replace("Z", "+00:00"))
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            if (now - created).total_seconds() <= 30 * 86400:
                recent += 1
            if newest is None or created > newest:
                newest = created
        except (TypeError, ValueError):
            continue
    total_engagements = reactions + comments + shares
    return {
        "cached_posts": len(posts), "images": images, "videos": videos,
        "reactions": None if engagement_limited else reactions,
        "comments": None if engagement_limited else comments, "shares": shares,
        "total_engagements": None if engagement_limited else total_engagements,
        "average_engagements": None if engagement_limited else (round(total_engagements / len(posts), 1) if posts else 0),
        "posts_30d": recent,
        "last_post_at": newest.isoformat() if newest else None,
    }


def _account_insights(platform: str, external_id: str, token: str) -> dict[str, Any]:
    """Collect supported aggregate insights without making them a hard dependency.

    Meta varies insight availability by account type, granted permissions and API
    version. A missing optional insight must not break post refresh or publishing.
    """
    metrics = {
        "instagram": ("views", "reach", "profile_views", "accounts_engaged", "total_interactions"),
        "facebook": ("page_media_view", "page_total_media_view_unique", "page_post_engagements", "page_views_total"),
    }.get(platform)
    if not metrics or not external_id:
        return {"available": False, "metrics": {}, "reason": "No supported account identity"}
    now = int(time.time())
    period_days = 28 if platform == "facebook" else 30
    # Facebook returns rolling 28-day values. Fetch recent window endpoints
    # and choose the latest reported value, including for unique viewers.
    if platform == "facebook":
        params = {"period": "days_28", "since": now - 7 * 86400, "until": now}
    else:
        params = {"period": "day", "since": now - period_days * 86400, "until": now}

    def collect(result: dict[str, Any], values: dict[str, Any]) -> None:
        for row in result.get("data") or []:
            name = str(row.get("name") or "")
            if not name:
                continue
            total = ((row.get("total_value") or {}).get("value"))
            if total is None:
                samples = [item for item in (row.get("values") or []) if isinstance(item.get("value"), (int, float))]
                if samples:
                    if platform == "facebook":
                        latest = max(reversed(samples), key=lambda item: item.get("end_time") or "")
                        total = latest["value"]
                    else:
                        total = sum(item["value"] for item in samples)
            if total is not None:
                values[name] = total

    values: dict[str, Any] = {}
    errors: list[str] = []
    try:
        collect(_graph(f"{external_id}/insights", token, {**params, "metric": ",".join(metrics)}), values)
    except Exception as error:
        errors.append(str(error)[:160])
        # Meta can retire one metric while the others remain valid. Only after a
        # bundled request fails do we isolate metrics so supported data continues
        # to update on the normal six-hour refresh without a separate scraper.
        for metric in metrics:
            try:
                collect(_graph(f"{external_id}/insights", token, {**params, "metric": metric}), values)
            except Exception as metric_error:
                errors.append(f"{metric}: {str(metric_error)[:100]}")
    return {
        "available": bool(values), "metrics": values, "period_days": period_days,
        "requested_metrics": list(metrics), "missing_metrics": [metric for metric in metrics if metric not in values],
        "reason": None if values else ("; ".join(errors)[:240] or "No insight values returned"),
    }


def _publishing_stats() -> dict[str, Any]:
    try:
        rows = fetch_all(
            "SELECT integration_name,status,COUNT(*) total,MAX(created_at) last_at FROM integration_events "
            "WHERE estate_id=%s AND integration_name IN ('social-facebook','social-instagram') "
            "AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY) GROUP BY integration_name,status",
            (estate_id(),),
        )
    except Exception:
        rows = []
    result = {"published_30d": 0, "failed_30d": 0, "last_publish_at": None}
    for row in rows:
        key = "published_30d" if row.get("status") == "processed" else "failed_30d"
        result[key] += int(row.get("total") or 0)
        if row.get("last_at") and (not result["last_publish_at"] or str(row["last_at"]) > str(result["last_publish_at"])):
            result["last_publish_at"] = row["last_at"]
    return result


def _accounts(token: str, page_id: str, instagram_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    pages = (_graph("me/accounts", token, {
        "fields": "id,name,access_token,instagram_business_account{id,username,name,profile_picture_url}", "limit": 100,
    }).get("data") or [])
    page = next((item for item in pages if str(item.get("id")) == page_id), None)
    if page is None and len(pages) == 1:
        page = pages[0]
    if page is None:
        if page_id:
            page = _graph(page_id, token, {"fields": "id,name,access_token,instagram_business_account{id,username,name,profile_picture_url}"})
        else:
            raise ValueError("No Facebook Page is available to this Meta token")
    instagram = page.get("instagram_business_account") or {}
    if instagram_id and str(instagram.get("id") or "") != instagram_id:
        instagram = _graph(instagram_id, token, {"fields": "id,username,name,profile_picture_url"})
    return page, instagram


def _social_events() -> list[dict[str, Any]]:
    try:
        rows = fetch_all(
            "SELECT integration_name,status,created_at,error_message,payload FROM integration_events "
            "WHERE estate_id=%s AND integration_name IN ('social-facebook','social-instagram') "
            "ORDER BY created_at DESC LIMIT 12", (estate_id(),),
        )
        for row in rows:
            try:
                row["details"] = json.loads(row.pop("payload") or "{}")
            except Exception:
                row["details"] = {}
        return rows
    except Exception:
        return []


def _audience_value(value: Any) -> int | None:
    try:
        return max(0, int(value)) if value is not None else None
    except (TypeError, ValueError):
        return None


def _store_audience_snapshot(platform: str, account: dict[str, Any]) -> None:
    """Persist one immutable aggregate snapshot and its net change.

    Meta does not expose the identities of followers/unfollowers for professional
    accounts.  These rows therefore record only counts returned by Meta and never
    imply that an aggregate delta identifies a person.
    """
    external_id = str(account.get("id") or "").strip()
    followers = _audience_value(account.get("followers_count"))
    if platform not in {"facebook", "instagram"} or not external_id or followers is None:
        return
    following = _audience_value(account.get("follows_count"))
    media = _audience_value(account.get("media_count"))
    with transaction() as (_, cursor):
        cursor.execute(
            "SELECT followers_count FROM social_account_snapshots "
            "WHERE estate_id=%s AND platform=%s AND external_account_id=%s "
            "ORDER BY captured_at DESC,id DESC LIMIT 1",
            (estate_id(), platform, external_id),
        )
        previous = cursor.fetchone()
        cursor.execute(
            "INSERT INTO social_account_snapshots "
            "(estate_id,platform,external_account_id,account_name,account_username,followers_count,following_count,media_count,raw_metrics) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                estate_id(), platform, external_id, str(account.get("name") or "")[:255] or None,
                str(account.get("username") or "")[:190] or None, followers, following, media,
                json.dumps({key: account.get(key) for key in ("id", "name", "username", "profile_picture_url", "followers_count", "fan_count", "follows_count", "media_count")}),
            ),
        )
        snapshot_id = cursor.lastrowid
        prior_count = _audience_value((previous or {}).get("followers_count"))
        if prior_count is not None and prior_count != followers:
            cursor.execute(
                "INSERT INTO social_audience_events "
                "(estate_id,platform,external_account_id,event_type,audience_change,previous_count,current_count,snapshot_id) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    estate_id(), platform, external_id,
                    "net_follow" if followers > prior_count else "net_unfollow",
                    abs(followers - prior_count), prior_count, followers, snapshot_id,
                ),
            )


def _audience_history() -> dict[str, Any]:
    """Return durable account history without overstating Meta's identity access."""
    try:
        latest = fetch_all(
            "SELECT s.platform,s.external_account_id,s.account_name,s.account_username,s.followers_count,s.following_count,s.media_count,s.captured_at "
            "FROM social_account_snapshots s JOIN ("
            "SELECT platform,external_account_id,MAX(id) id FROM social_account_snapshots WHERE estate_id=%s GROUP BY platform,external_account_id"
            ") current ON current.id=s.id ORDER BY s.platform,s.account_name",
            (estate_id(),),
        )
        changes = fetch_all(
            "SELECT platform,event_type,SUM(audience_change) total FROM social_audience_events "
            "WHERE estate_id=%s AND detected_at>=DATE_SUB(NOW(),INTERVAL 30 DAY) GROUP BY platform,event_type",
            (estate_id(),),
        )
        events = fetch_all(
            "SELECT platform,event_type,audience_change,previous_count,current_count,detected_at "
            "FROM social_audience_events WHERE estate_id=%s ORDER BY detected_at DESC,id DESC LIMIT 100",
            (estate_id(),),
        )
        history = fetch_all(
            "SELECT platform,followers_count,captured_at FROM social_account_snapshots "
            "WHERE estate_id=%s AND captured_at>=DATE_SUB(NOW(),INTERVAL 90 DAY) ORDER BY captured_at,id",
            (estate_id(),),
        )
        coverage = fetch_one(
            "SELECT COUNT(*) snapshot_count,MIN(captured_at) first_captured_at,MAX(captured_at) last_captured_at "
            "FROM social_account_snapshots WHERE estate_id=%s",
            (estate_id(),),
        ) or {}
        totals = {"net_follows_30d": 0, "net_unfollows_30d": 0, "net_change_30d": 0}
        for row in changes:
            value = int(row.get("total") or 0)
            if row.get("event_type") == "net_follow":
                totals["net_follows_30d"] += value
                totals["net_change_30d"] += value
            else:
                totals["net_unfollows_30d"] += value
                totals["net_change_30d"] -= value
        platform_history: dict[str, list[dict[str, Any]]] = {}
        for row in history:
            platform_history.setdefault(str(row.get("platform") or "unknown"), []).append(row)
        trends = []
        for platform, rows in platform_history.items():
            start = int(rows[0].get("followers_count") or 0)
            current = int(rows[-1].get("followers_count") or 0)
            change = current - start
            trends.append({
                "platform": platform,
                "start_count": start,
                "current_count": current,
                "change_90d": change,
                "growth_percent_90d": round((change / start) * 100, 1) if start else None,
                "samples_90d": len(rows),
                "first_captured_at": rows[0].get("captured_at"),
                "last_captured_at": rows[-1].get("captured_at"),
            })
        return {
            "accounts": latest, "events": events, "history": history, "summary": totals,
            "trends": trends,
            "coverage": {
                "snapshot_count": int(coverage.get("snapshot_count") or 0),
                "first_captured_at": coverage.get("first_captured_at"),
                "last_captured_at": coverage.get("last_captured_at"),
            },
            "identity_access": False,
            "identity_note": "Meta provides audience totals, not the identities of individual followers or unfollowers. Changes shown here are verified net account changes.",
        }
    except Exception:
        # The page remains usable while a new migration is being installed.
        return {
            "accounts": [], "events": [], "history": [], "trends": [],
            "coverage": {"snapshot_count": 0, "first_captured_at": None, "last_captured_at": None},
            "summary": {"net_follows_30d": 0, "net_unfollows_30d": 0, "net_change_30d": 0},
            "identity_access": False,
            "identity_note": "Audience history will begin after the database migration and first successful Meta refresh.",
        }


def _relationship_rows(payload: Any, relationship_type: str) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        candidates = payload.get("relationships_following") or payload.get("relationships_followers") or []
    elif isinstance(payload, list):
        candidates = payload
    else:
        candidates = []
    rows: dict[str, dict[str, Any]] = {}
    for item in candidates:
        if not isinstance(item, dict):
            continue
        values = item.get("string_list_data") or []
        detail = values[0] if values and isinstance(values[0], dict) else {}
        username = str(detail.get("value") or item.get("title") or "").strip().lstrip("@").casefold()
        if not username:
            continue
        rows[username] = {
            "relationship_type": relationship_type, "username": username,
            "profile_url": str(detail.get("href") or "")[:500] or None,
            "relationship_timestamp": _audience_value(detail.get("timestamp")),
        }
    return list(rows.values())


def _read_relationship_export(data: bytes, filename: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    documents: list[tuple[str, Any]] = []
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            relevant = [member for member in archive.infolist() if member.filename.casefold().endswith(".json") and ("followers" in member.filename.casefold() or "following" in member.filename.casefold())]
            if len(relevant) > 20 or sum(member.file_size for member in relevant) > 50 * 1024 * 1024:
                raise ValueError("This Meta export contains too much relationship data to import safely")
            for member in relevant:
                lowered = member.filename.casefold()
                if member.file_size > 20 * 1024 * 1024 or not lowered.endswith(".json"):
                    continue
                try:
                    documents.append((lowered, json.loads(archive.read(member))))
                except (ValueError, UnicodeDecodeError):
                    continue
    else:
        try:
            documents.append((filename.casefold(), json.loads(data)))
        except (ValueError, UnicodeDecodeError) as error:
            raise ValueError("Choose the Instagram followers/following JSON file or the Meta ZIP export") from error
    return _relationship_documents(documents)


def _read_relationship_export_file(path: Path, filename: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Read only relationship JSON members from a potentially media-heavy export.

    Official Meta exports can contain hundreds of megabytes of photos. ZipFile's
    central directory lets us ignore those members and keeps memory bounded to
    the small follower/following JSON documents.
    """
    documents: list[tuple[str, Any]] = []
    if not zipfile.is_zipfile(path):
        return _read_relationship_export(path.read_bytes(), filename)
    with zipfile.ZipFile(path) as archive:
        relevant = [
            member for member in archive.infolist()
            if member.filename.casefold().endswith(".json")
            and ("followers" in member.filename.casefold() or "following" in member.filename.casefold())
        ]
        if len(relevant) > 20 or sum(member.file_size for member in relevant) > 50 * 1024 * 1024:
            raise ValueError("This Meta export contains too much relationship data to import safely")
        for member in relevant:
            if member.file_size > 20 * 1024 * 1024:
                continue
            try:
                documents.append((member.filename.casefold(), json.loads(archive.read(member))))
            except (ValueError, UnicodeDecodeError, zipfile.BadZipFile):
                continue
    return _relationship_documents(documents)


def _relationship_documents(documents: list[tuple[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    followers: dict[str, dict[str, Any]] = {}
    following: dict[str, dict[str, Any]] = {}
    for name, payload in documents:
        is_following = "following.json" in name or (isinstance(payload, dict) and "relationships_following" in payload)
        is_followers = "followers_" in name or "followers.json" in name or (isinstance(payload, dict) and "relationships_followers" in payload)
        if is_following:
            following.update({row["username"]: row for row in _relationship_rows(payload, "following")})
        elif is_followers:
            followers.update({row["username"]: row for row in _relationship_rows(payload, "follower")})
    if not followers and not following:
        raise ValueError("No Instagram follower or following records were found in this export")
    return list(followers.values()), list(following.values())


def import_relationship_export(data: bytes, filename: str, imported_by: str) -> dict[str, Any]:
    followers, following = _read_relationship_export(data, filename)
    return _store_relationship_export(followers, following, filename, imported_by)


def import_relationship_export_file(path: Path, filename: str, imported_by: str) -> dict[str, Any]:
    followers, following = _read_relationship_export_file(path, filename)
    return _store_relationship_export(followers, following, filename, imported_by)


def _validate_relationship_totals(follower_count: int, following_count: int) -> None:
    """Reject date-limited Meta exports before they become false unfollows."""
    snapshot = fetch_one(
        "SELECT followers_count,following_count FROM social_account_snapshots "
        "WHERE estate_id=%s AND platform='instagram' ORDER BY captured_at DESC,id DESC LIMIT 1",
        (estate_id(),),
    ) or {}
    expected_followers = int(snapshot.get("followers_count") or 0)
    expected_following = int(snapshot.get("following_count") or 0)
    follower_tolerance = max(10, round(expected_followers * 0.10))
    following_tolerance = max(25, round(expected_following * 0.10))
    incomplete_followers = expected_followers and follower_count < expected_followers - follower_tolerance
    incomplete_following = expected_following and following_count < expected_following - following_tolerance
    if incomplete_followers or incomplete_following:
        raise ValueError(
            "This looks like a partial Instagram export "
            f"({follower_count} followers and {following_count} following; the account has about "
            f"{expected_followers or '—'} and {expected_following or '—'}). "
            "In Accounts Center choose Followers and following, JSON, and the All time date range."
        )


def _store_relationship_export(
    followers: list[dict[str, Any]], following: list[dict[str, Any]], filename: str, imported_by: str,
) -> dict[str, Any]:
    _validate_relationship_totals(len(followers), len(following))
    with transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO social_relationship_imports (estate_id,platform,source_filename,followers_count,following_count,imported_by) "
            "VALUES (%s,'instagram',%s,%s,%s,%s)",
            (estate_id(), Path(filename).name[:255], len(followers), len(following), imported_by[:190] or None),
        )
        import_id = cursor.lastrowid
        cursor.executemany(
            "INSERT INTO social_relationship_members (import_id,relationship_type,username,profile_url,relationship_timestamp) VALUES (%s,%s,%s,%s,%s)",
            [
                (import_id, row["relationship_type"], row["username"], row["profile_url"], row["relationship_timestamp"])
                for row in [*followers, *following]
            ],
        )
        cursor.execute(
            "UPDATE alerts SET status='resolved',resolved_at=NOW() WHERE estate_id=%s "
            "AND alert_type='social_export_due' AND status IN ('open','acknowledged')",
            (estate_id(),),
        )
    return {"imported": True, "import_id": import_id, "followers": len(followers), "following": len(following), "relationships": _relationship_history()}


def _relationship_history() -> dict[str, Any]:
    try:
        imports = fetch_all(
            "SELECT id,source_filename,followers_count,following_count,imported_by,imported_at,"
            f"DATE_ADD(imported_at,INTERVAL {SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS} DAY) next_export_due_at "
            "FROM social_relationship_imports "
            "WHERE estate_id=%s AND platform='instagram' AND validation_status='accepted' ORDER BY imported_at DESC,id DESC LIMIT 20",
            (estate_id(),),
        )
        quarantined_imports = fetch_all(
            "SELECT id,source_filename,followers_count,following_count,validation_note,imported_at "
            "FROM social_relationship_imports WHERE estate_id=%s AND platform='instagram' "
            "AND validation_status='quarantined' ORDER BY imported_at DESC,id DESC LIMIT 5",
            (estate_id(),),
        )
        if not imports:
            return {
                "imports": [], "not_following_back": [], "not_followed_back": [], "recent_unfollowers": [],
                "recent_followers": [], "all_time_unfollowers": [],
                "summary": {"mutual": 0, "follow_back_rate": None, "follower_change": 0, "following_change": 0, "import_count": 0},
                "export_interval_days": SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS, "export_due": True,
                "next_export_due_at": None,
                "quarantined_imports": quarantined_imports,
            }
        current_id = int(imports[0]["id"])
        not_following_back = fetch_all(
            "SELECT f.username,f.profile_url FROM social_relationship_members f LEFT JOIN social_relationship_members r "
            "ON r.import_id=f.import_id AND r.relationship_type='follower' AND r.username=f.username "
            "WHERE f.import_id=%s AND f.relationship_type='following' AND r.id IS NULL ORDER BY f.username",
            (current_id,),
        )
        not_followed_back = fetch_all(
            "SELECT f.username,f.profile_url FROM social_relationship_members f LEFT JOIN social_relationship_members r "
            "ON r.import_id=f.import_id AND r.relationship_type='following' AND r.username=f.username "
            "WHERE f.import_id=%s AND f.relationship_type='follower' AND r.id IS NULL ORDER BY f.username",
            (current_id,),
        )
        recent_unfollowers: list[dict[str, Any]] = []
        recent_followers: list[dict[str, Any]] = []
        all_time_unfollowers: list[dict[str, Any]] = []
        if len(imports) > 1:
            prior_id = int(imports[1]["id"])
            recent_unfollowers = fetch_all(
                "SELECT old.username,old.profile_url FROM social_relationship_members old LEFT JOIN social_relationship_members current "
                "ON current.import_id=%s AND current.relationship_type='follower' AND current.username=old.username "
                "WHERE old.import_id=%s AND old.relationship_type='follower' AND current.id IS NULL ORDER BY old.username",
                (current_id, prior_id),
            )
            recent_followers = fetch_all(
                "SELECT current.username,current.profile_url FROM social_relationship_members current LEFT JOIN social_relationship_members old "
                "ON old.import_id=%s AND old.relationship_type='follower' AND old.username=current.username "
                "WHERE current.import_id=%s AND current.relationship_type='follower' AND old.id IS NULL ORDER BY current.username",
                (prior_id, current_id),
            )
            all_time_unfollowers = fetch_all(
                "WITH timeline AS ("
                "SELECT id,LEAD(id) OVER (ORDER BY imported_at,id) next_id,"
                "LEAD(imported_at) OVER (ORDER BY imported_at,id) next_at "
                "FROM social_relationship_imports WHERE estate_id=%s AND platform='instagram' AND validation_status='accepted'"
                "), losses AS ("
                "SELECT prior.username,MIN(t.next_at) first_detected_at,MAX(t.next_at) last_detected_at,"
                "COUNT(*) times_detected "
                "FROM timeline t JOIN social_relationship_members prior ON prior.import_id=t.id AND prior.relationship_type='follower' "
                "LEFT JOIN social_relationship_members later ON later.import_id=t.next_id "
                "AND later.relationship_type='follower' AND later.username=prior.username "
                "WHERE t.next_id IS NOT NULL AND later.id IS NULL GROUP BY prior.username"
                ") SELECT l.*, (current.id IS NOT NULL) follows_now FROM losses l "
                "LEFT JOIN social_relationship_members current ON current.import_id=%s "
                "AND current.relationship_type='follower' AND current.username=l.username "
                "ORDER BY l.last_detected_at DESC,l.username",
                (estate_id(), current_id),
            )
        mutual_row = fetch_one(
            "SELECT COUNT(*) mutual FROM social_relationship_members follower JOIN social_relationship_members following "
            "ON following.import_id=follower.import_id AND following.relationship_type='following' AND following.username=follower.username "
            "WHERE follower.import_id=%s AND follower.relationship_type='follower'",
            (current_id,),
        ) or {}
        import_count_row = fetch_one(
            "SELECT COUNT(*) import_count,MIN(imported_at) history_started_at FROM social_relationship_imports "
            "WHERE estate_id=%s AND platform='instagram' AND validation_status='accepted'",
            (estate_id(),),
        ) or {}
        follower_count = int(imports[0].get("followers_count") or 0)
        following_count = int(imports[0].get("following_count") or 0)
        mutual = int(mutual_row.get("mutual") or 0)
        prior_followers = int(imports[1].get("followers_count") or 0) if len(imports) > 1 else follower_count
        prior_following = int(imports[1].get("following_count") or 0) if len(imports) > 1 else following_count
        due_row = fetch_one(
            f"SELECT NOW() >= DATE_ADD(MAX(imported_at),INTERVAL {SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS} DAY) due "
            "FROM social_relationship_imports WHERE estate_id=%s AND platform='instagram' AND validation_status='accepted'", (estate_id(),),
        ) or {}
        return {
            "imports": imports, "not_following_back": not_following_back,
            "not_followed_back": not_followed_back, "recent_unfollowers": recent_unfollowers,
            "recent_followers": recent_followers, "all_time_unfollowers": all_time_unfollowers,
            "unfollowers_history_started_at": import_count_row.get("history_started_at"),
            "summary": {
                "followers": follower_count, "following": following_count, "mutual": mutual,
                "follow_back_rate": round((mutual / following_count) * 100, 1) if following_count else None,
                "audience_reciprocity_rate": round((mutual / follower_count) * 100, 1) if follower_count else None,
                "follower_change": follower_count - prior_followers,
                "following_change": following_count - prior_following,
                "new_followers": len(recent_followers), "recent_unfollowers": len(recent_unfollowers),
                "all_time_unfollowers": len(all_time_unfollowers),
                "not_following_back": len(not_following_back), "not_followed_back": len(not_followed_back),
                "import_count": int(import_count_row.get("import_count") or 0),
            },
            "export_interval_days": SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS,
            "export_due": bool(due_row.get("due")),
            "next_export_due_at": imports[0].get("next_export_due_at"),
            "quarantined_imports": quarantined_imports,
        }
    except Exception:
        return {
            "imports": [], "not_following_back": [], "not_followed_back": [], "recent_unfollowers": [],
            "recent_followers": [], "all_time_unfollowers": [],
            "summary": {"mutual": 0, "follow_back_rate": None, "follower_change": 0, "following_change": 0, "import_count": 0},
            "export_interval_days": SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS, "export_due": False,
            "next_export_due_at": None,
        }


def _update_relationship_export_reminder() -> dict[str, Any]:
    """Maintain one non-urgent reminder for the manual Meta export step.

    Meta's supported API exposes aggregate audience metrics, but not the named
    follower/following export. The scheduler therefore automates cadence and
    comparison while leaving the account-authenticated export request to a human.
    """
    relationships = _relationship_history()
    due = bool(relationships.get("export_due"))
    with transaction() as (_, cursor):
        if due:
            cursor.execute(
                "SELECT id FROM alerts WHERE estate_id=%s AND alert_type='social_export_due' "
                "AND status IN ('open','acknowledged') LIMIT 1", (estate_id(),),
            )
            if not cursor.fetchone():
                cursor.execute(
                    "INSERT INTO alerts (id,estate_id,alert_type,severity,title,message,source,source_id,status,triggered_at,metadata) "
                    "VALUES (%s,%s,'social_export_due','info','Instagram relationship export due',%s,"
                    "'social-audience','instagram-relationship-export','open',NOW(),%s)",
                    (
                        str(uuid.uuid4()), estate_id(),
                        "Request the official Instagram Followers and following JSON export in Accounts Center, then import it in Admin → Social. The comparison runs automatically.",
                        json.dumps({"interval_days": SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS, "supported_automation": "reminder_and_import"}),
                    ),
                )
        else:
            cursor.execute(
                "UPDATE alerts SET status='resolved',resolved_at=NOW() WHERE estate_id=%s "
                "AND alert_type='social_export_due' AND status IN ('open','acknowledged')", (estate_id(),),
            )
    return relationships


def _facebook_published_posts(page_id: str, token: str) -> tuple[list[dict[str, Any]], bool]:
    path = f"{page_id}/published_posts"
    basic_fields = "id,message,created_time,permalink_url,full_picture,status_type,shares"
    try:
        result = _graph(path, token, {
            "fields": basic_fields + ",reactions.limit(0).summary(true),comments.limit(0).summary(true)",
            "limit": 25,
        })
    except MetaGraphError as error:
        if "pages_read_user_content" not in str(error):
            raise
        result = _graph(path, token, {"fields": basic_fields, "limit": 25})
        return result.get("data") or [], True
    return result.get("data") or [], False


def social_dashboard(refresh: bool = False) -> dict[str, Any]:
    settings = get_settings()
    token = settings.meta_page_access_token or settings.whatsapp_access_token
    activity = _social_events()
    cached = _read_cache()
    facebook_ready = bool(token and settings.facebook_page_id) or any(row.get("integration_name") == "social-facebook" and row.get("status") == "processed" for row in activity)
    instagram_ready = bool(token and settings.instagram_business_account_id) or any(row.get("integration_name") == "social-instagram" and row.get("status") == "processed" for row in activity)
    cached_channel_status = cached.get("channel_status") if isinstance(cached.get("channel_status"), dict) else {}
    base_cache_fresh = bool(cached and _cache_is_fresh(cached))
    cache_fresh = base_cache_fresh and all(
        not cached_channel_status.get(channel) or bool(cached_channel_status[channel].get("success"))
        for channel in ("facebook", "instagram")
    )
    output: dict[str, Any] = {
        "facebook": {"configured": bool(token), "publishing_ready": facebook_ready, "connected": False, "live_connected": False, "posts": [], "error": None, "account": {}, "insights": {}},
        "instagram": {"configured": bool(token), "publishing_ready": instagram_ready, "connected": False, "live_connected": False, "posts": [], "error": None, "account": {}, "insights": {}},
        "recent_activity": activity, "cache": {
            "available": bool(cached), "last_checked_at": cached.get("last_checked_at"), "new_posts": 0,
            "stale": bool(cached) and not cache_fresh, "refresh_attempted": False,
            "refresh_succeeded": cache_fresh, "refresh_error": None, "channels": cached_channel_status,
        },
        "stats": _publishing_stats(), "audience": _audience_history(), "relationships": _relationship_history(),
    }
    for channel in ("facebook", "instagram"):
        saved = cached.get(channel) if isinstance(cached.get(channel), dict) else {}
        if saved:
            saved_insights = (cached.get("insights") or {}).get(channel) if isinstance(cached.get("insights"), dict) else {}
            channel_status = cached_channel_status.get(channel) or {}
            channel_fresh = base_cache_fresh and (not channel_status or bool(channel_status.get("success")))
            output[channel].update({
                "connected": True, "live_connected": channel_fresh,
                "posts": saved.get("posts") or [], "account": saved.get("account") or {}, "insights": saved_insights or {},
                "engagement_limited": bool(saved.get("engagement_limited")),
                "error": None if channel_fresh else channel_status.get("error"),
            })
            output["stats"][channel] = _post_stats(output[channel]["posts"], engagement_limited=output[channel]["engagement_limited"])
    if not token:
        message = "Add the permanent Meta system-user token in the protected app configuration"
        output["facebook"]["error"] = message
        output["instagram"]["error"] = message
        return json_ready(output)
    if cached and not refresh and cache_fresh:
        return json_ready(output)
    output["cache"]["refresh_attempted"] = True
    refreshed_channels: list[str] = []
    refresh_errors: dict[str, str] = {}
    page: dict[str, Any] = {}
    instagram: dict[str, Any] = {}
    page_token = token
    try:
        page, instagram = _accounts(token, settings.facebook_page_id, settings.instagram_business_account_id)
        page_token = page.get("access_token") or token
    except Exception as error:
        message = str(error)[:500]
        refresh_errors = {"facebook": message, "instagram": message}

    if page:
        try:
            page_metrics = _graph(str(page["id"]), page_token, {"fields": "id,name,fan_count,followers_count"})
            output["facebook"]["account"] = {
                "id": page_metrics.get("id") or page.get("id"), "name": page_metrics.get("name") or page.get("name"),
                "followers_count": page_metrics.get("followers_count", page_metrics.get("fan_count")),
                "fan_count": page_metrics.get("fan_count"),
            }
            facebook_new, engagement_limited = _facebook_published_posts(str(page["id"]), page_token)
            output["facebook"].update({"connected": True, "live_connected": True,
                                       "posts": _merge_posts(output["facebook"]["posts"], facebook_new),
                                       "engagement_limited": engagement_limited, "error": None})
            output["facebook"]["insights"] = _account_insights("facebook", str(page["id"]), page_token)
            output["cache"]["new_posts"] += len([row for row in facebook_new if row.get("id") not in {old.get("id") for old in (cached.get("facebook", {}).get("posts") or [])}])
            _store_audience_snapshot("facebook", output["facebook"]["account"])
            refreshed_channels.append("facebook")
        except Exception as error:
            refresh_errors["facebook"] = str(error)[:500]

        if instagram:
            try:
                instagram_metrics = _graph(str(instagram["id"]), page_token, {"fields": "id,username,name,profile_picture_url,followers_count,follows_count,media_count"})
                output["instagram"]["account"] = {key: instagram_metrics.get(key) for key in ("id", "username", "name", "profile_picture_url", "followers_count", "follows_count", "media_count")}
                instagram_fields: dict[str, Any] = {"fields": "id,caption,media_type,media_product_type,media_url,thumbnail_url,permalink,timestamp,like_count,comments_count", "limit": 25}
                result = _graph(f"{instagram['id']}/media", page_token, instagram_fields)
                instagram_new = result.get("data") or []
                output["instagram"].update({"connected": True, "live_connected": True, "posts": _merge_posts(output["instagram"]["posts"], instagram_new), "error": None})
                output["instagram"]["insights"] = _account_insights("instagram", str(instagram["id"]), page_token)
                output["cache"]["new_posts"] += len([row for row in instagram_new if row.get("id") not in {old.get("id") for old in (cached.get("instagram", {}).get("posts") or [])}])
                _store_audience_snapshot("instagram", output["instagram"]["account"])
                refreshed_channels.append("instagram")
            except Exception as error:
                refresh_errors["instagram"] = str(error)[:500]
        else:
            refresh_errors["instagram"] = "The Facebook Page is not linked to an Instagram professional account"

    for channel, message in refresh_errors.items():
        output[channel].update({"live_connected": False, "error": message})
    output["audience"] = _audience_history()
    refreshed = bool(refreshed_channels)
    refresh_succeeded = len(refreshed_channels) == 2
    combined_error = " · ".join(f"{channel.title()}: {message}" for channel, message in refresh_errors.items()) or None
    output["cache"].update({
        "stale": not refresh_succeeded, "refresh_succeeded": refresh_succeeded,
        "refresh_error": combined_error, "refreshed_channels": refreshed_channels,
        "channels": {
            channel: {"success": channel in refreshed_channels, "error": refresh_errors.get(channel)}
            for channel in ("facebook", "instagram")
        },
    })
    if refreshed:
        checked = datetime.now(timezone.utc).isoformat()
        output["cache"].update({"available": True, "last_checked_at": checked})
        _write_cache({
            "last_checked_at": checked,
            "facebook": {"account": output["facebook"]["account"], "posts": output["facebook"]["posts"],
                         "engagement_limited": bool(output["facebook"].get("engagement_limited"))},
            "instagram": {"account": output["instagram"]["account"], "posts": output["instagram"]["posts"]},
            "insights": {"facebook": output["facebook"].get("insights") or {}, "instagram": output["instagram"].get("insights") or {}},
            "channel_status": {
                channel: {"success": channel in refreshed_channels, "error": refresh_errors.get(channel), "attempted_at": checked}
                for channel in ("facebook", "instagram")
            },
        })
    for channel in ("facebook", "instagram"):
        output["stats"][channel] = _post_stats(output[channel]["posts"],
                                               engagement_limited=bool(output[channel].get("engagement_limited")))
    return json_ready(output)


def refresh_social_audience() -> dict[str, Any]:
    dashboard = social_dashboard(refresh=True)
    cache = dashboard.get("cache") or {}
    refreshed_channels = list(cache.get("refreshed_channels") or [])
    if not cache.get("refresh_succeeded") and not refreshed_channels:
        raise MetaGraphError(str((dashboard.get("cache") or {}).get("refresh_error") or "Meta refresh did not complete"))
    accounts = (dashboard.get("audience") or {}).get("accounts") or []
    connected = [name for name in ("facebook", "instagram") if (dashboard.get(name) or {}).get("connected")]
    relationships = _update_relationship_export_reminder()
    if not connected:
        errors = [str((dashboard.get(name) or {}).get("error") or "") for name in ("facebook", "instagram")]
        raise MetaGraphError(next((message for message in errors if message), "No Meta social account connected"))
    insight_metrics = {
        name: len(((dashboard.get(name) or {}).get("insights") or {}).get("metrics") or {})
        for name in connected
    }
    return {
        "connected": connected, "account_snapshots": len(accounts),
        "partial": not bool(cache.get("refresh_succeeded")),
        "warnings": {
            name: ((cache.get("channels") or {}).get(name) or {}).get("error")
            for name in ("facebook", "instagram")
            if ((cache.get("channels") or {}).get(name) or {}).get("error")
        },
        "refreshed_channels": refreshed_channels,
        "automatic_insight_metrics": insight_metrics,
        "checked_at": cache.get("last_checked_at"),
        "relationship_export_due": relationships.get("export_due"),
        "next_relationship_export_due_at": relationships.get("next_export_due_at"),
    }


def _publishing_identity() -> tuple[dict[str, Any], dict[str, Any], str]:
    settings = get_settings()
    token = settings.meta_page_access_token or settings.whatsapp_access_token
    if not token:
        raise ValueError("Meta publishing is not configured")
    page, instagram = _accounts(token, settings.facebook_page_id, settings.instagram_business_account_id)
    return page, instagram, page.get("access_token") or token


def publish_facebook(message: str, link: str | None = None, image_url: str | None = None) -> dict[str, Any]:
    clean, image = message.strip(), (image_url or "").strip()
    if not clean:
        raise ValueError("A Facebook message is required")
    if image and not image.startswith("https://"):
        raise ValueError("A Facebook image must use a public HTTPS URL")
    metadata = {"preview": clean[:180], "link": link, "image_url": image or None}
    try:
        page, _, page_token = _publishing_identity()
        if image:
            result = _graph(f"{page['id']}/photos", page_token, {"url": image, "caption": clean[:63206]}, post=True)
        else:
            result = _graph(f"{page['id']}/feed", page_token, {"message": clean[:63206], **({"link": link.strip()} if link and link.strip() else {})}, post=True)
    except Exception as error:
        _audit("facebook", None, metadata, "failed", error)
        raise
    _audit("facebook", result.get("post_id") or result.get("id"), metadata)
    return {"published": True, "id": result.get("post_id") or result.get("id")}


def publish_instagram(image_url: str, caption: str) -> dict[str, Any]:
    image, text = image_url.strip(), caption.strip()
    if not image.startswith("https://") or not text:
        raise ValueError("Instagram requires a public HTTPS image URL and caption")
    metadata = {"preview": text[:180], "image_url": image}
    try:
        _, instagram, page_token = _publishing_identity()
        if not instagram:
            raise ValueError("The Facebook Page is not linked to an Instagram professional account")
        container = _graph(f"{instagram['id']}/media", page_token, {"image_url": image, "caption": text[:2200]}, post=True)
        creation_id = container.get("id")
        if not creation_id:
            raise ValueError("Instagram did not create the media container")
        status = {}
        for attempt in range(5):
            status = _graph(str(creation_id), page_token, {"fields": "status_code,status"})
            if status.get("status_code") in {"FINISHED", "ERROR", "EXPIRED"}:
                break
            if attempt < 4:
                time.sleep(2)
        if status.get("status_code") != "FINISHED":
            raise MetaGraphError("Instagram media preparation failed: " + str(status.get("status") or status.get("status_code") or "not ready"))
        result = _graph(f"{instagram['id']}/media_publish", page_token, {"creation_id": creation_id}, post=True)
    except Exception as error:
        _audit("instagram", None, metadata, "failed", error)
        raise
    _audit("instagram", result.get("id"), metadata)
    return {"published": True, "id": result.get("id"), "creation_id": creation_id}


def publish_social_photo(channel: str, data: bytes, filename: str, content_type: str, caption: str, link: str | None = None) -> dict[str, Any]:
    network, text = channel.casefold(), caption.strip()
    if network not in {"facebook", "instagram"}:
        raise ValueError("Choose Facebook or Instagram")
    if not text:
        raise ValueError("Enter a caption")
    if content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise ValueError("Choose a JPG, PNG or WebP photo")
    page, instagram, page_token = _publishing_identity()
    metadata = {"preview": text[:180], "filename": Path(filename).name[:180], "upload": True}
    try:
        if network == "facebook":
            fields = {"caption": text[:63206]}
            if link and link.strip():
                fields["link"] = link.strip()
            result = _graph_multipart(f"{page['id']}/photos", page_token, fields, filename, content_type, data)
            external_id = result.get("post_id") or result.get("id")
        else:
            if not instagram:
                raise ValueError("The Facebook Page is not linked to an Instagram professional account")
            staged = _graph_multipart(f"{page['id']}/photos", page_token, {"published": "false"}, filename, content_type, data)
            photo_id = staged.get("id")
            if not photo_id:
                raise MetaGraphError("Meta did not stage the uploaded photo")
            detail = _graph(str(photo_id), page_token, {"fields": "images"})
            images = detail.get("images") or []
            image_url = next((row.get("source") for row in images if row.get("source")), None)
            if not image_url:
                raise MetaGraphError("Meta did not return a usable staged photo URL")
            result = publish_instagram(str(image_url), text)
            external_id = result.get("id")
            # publish_instagram already audits the final Instagram publication.
            social_dashboard(refresh=True)
            return result
    except Exception as error:
        _audit(network, None, metadata, "failed", error)
        raise
    _audit(network, external_id, metadata)
    social_dashboard(refresh=True)
    return {"published": True, "id": external_id}


def _audit(channel: str, external_id: str | None, metadata: dict[str, Any], status: str = "processed", error: Exception | None = None) -> None:
    with transaction() as (_, cursor):
        cursor.execute(
            "INSERT INTO integration_events (estate_id,integration_name,direction,event_type,external_id,status,payload,error_message) VALUES (%s,%s,'outbound','social_publish',%s,%s,%s,%s)",
            (estate_id(), f"social-{channel}", str(external_id or "")[:190] or None, status, json.dumps(metadata), str(error)[:1000] if error else None),
        )
