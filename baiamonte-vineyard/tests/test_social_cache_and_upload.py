from pathlib import Path
from datetime import datetime, timezone
import io
import json
import sqlite3
import zipfile
from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import social as social_module
from app.access import authorize_admin
from app.domains import social_routes


ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text()


def test_social_api_exposes_cached_refresh_and_photo_upload():
    routes = read("app/domains/social_routes.py")
    social = read("app/social.py")
    assert "def social_center(refresh: bool = Query(False))" in routes
    assert '@router.post("/photo"' in routes
    assert "publish_social_photo" in routes
    assert "SOCIAL_CACHE_PATH" in social
    assert "SOCIAL_CACHE_MAX_AGE_SECONDS" in social
    assert "_cache_is_fresh(cached)" in social
    assert "def social_dashboard(refresh: bool = False)" in social


def test_social_refresh_replaces_expiring_meta_media_urls_for_visible_posts():
    social = read("app/social.py")
    assert 'reactions.limit(0).summary(true)' in social
    assert 'comments.limit(0).summary(true)' in social
    assert 'like_count,comments_count' in social
    assert 'facebook_fields["since"]' not in social
    assert 'instagram_fields["since"]' not in social


def test_expired_social_cache_retries_without_marking_failed_refresh_fresh(tmp_path, monkeypatch):
    cache = tmp_path / "social.json"
    old_checked = "2026-08-18T16:18:38+00:00"
    cache.write_text(json.dumps({"last_checked_at": old_checked, "facebook": {"posts": [{"id": "1", "full_picture": "https://expired.invalid/photo.jpg"}]}}))
    monkeypatch.setattr(social_module, "SOCIAL_CACHE_PATH", cache)
    monkeypatch.setattr(social_module, "get_settings", lambda: SimpleNamespace(meta_page_access_token="token", whatsapp_access_token="", facebook_page_id="page", instagram_business_account_id="ig"))
    monkeypatch.setattr(social_module, "_social_events", lambda: [])
    monkeypatch.setattr(social_module, "_publishing_stats", lambda: {})
    monkeypatch.setattr(social_module, "_accounts", lambda *_: (_ for _ in ()).throw(RuntimeError("offline")))
    result = social_module.social_dashboard()
    assert result["cache"]["last_checked_at"] == old_checked
    assert result["cache"]["stale"] is True
    assert result["cache"]["refresh_attempted"] is True
    assert result["cache"]["refresh_succeeded"] is False
    assert result["cache"]["refresh_error"] == "Facebook: offline · Instagram: offline"
    assert result["facebook"]["connected"] is True
    assert result["facebook"]["live_connected"] is False
    assert result["facebook"]["error"] == "offline"
    assert json.loads(cache.read_text())["last_checked_at"] == old_checked


@pytest.mark.parametrize("engagement_permission_denied", [False, True])
def test_facebook_permission_failure_does_not_block_instagram_refresh(tmp_path, monkeypatch, engagement_permission_denied):
    cache = tmp_path / "social.json"
    cache.write_text(json.dumps({
        "last_checked_at": "2026-08-29T21:36:21+00:00",
        "facebook": {"account": {"id": "page"}, "posts": [{"id": "old-fb"}]},
        "instagram": {"account": {"id": "ig"}, "posts": [{"id": "old-ig"}]},
    }))
    monkeypatch.setattr(social_module, "SOCIAL_CACHE_PATH", cache)
    monkeypatch.setattr(social_module, "get_settings", lambda: SimpleNamespace(meta_page_access_token="token", whatsapp_access_token="", facebook_page_id="page", instagram_business_account_id="ig"))
    monkeypatch.setattr(social_module, "_social_events", lambda: [])
    monkeypatch.setattr(social_module, "_publishing_stats", lambda: {})
    monkeypatch.setattr(social_module, "_audience_history", lambda: {})
    monkeypatch.setattr(social_module, "_relationship_history", lambda: {})
    monkeypatch.setattr(social_module, "_store_audience_snapshot", lambda *_args: None)
    monkeypatch.setattr(social_module, "_account_insights", lambda *_args: {})
    monkeypatch.setattr(social_module, "_accounts", lambda *_args: ({"id": "page", "access_token": "page-token"}, {"id": "ig"}))

    paths = []
    def graph(path, _token, fields):
        paths.append(path)
        if path == "page":
            return {"id": "page", "name": "Baiamonte"}
        if path == "page/published_posts":
            if engagement_permission_denied:
                if "comments." in fields["fields"]:
                    raise social_module.MetaGraphError("Requires pages_read_user_content (code 10)")
                assert "reactions." not in fields["fields"]
                return {"data": [{"id": "new-fb", "created_time": "2026-09-27T09:00:00+0000", "shares": {"count": 2}}]}
            raise social_module.MetaGraphError("missing Facebook permission")
        if path == "ig":
            return {"id": "ig", "username": "tenuta", "followers_count": 318, "follows_count": 1061, "media_count": 89}
        if path == "ig/media":
            return {"data": [{"id": "new-ig", "timestamp": "2026-09-27T10:00:00+0000"}]}
        raise AssertionError(path)
    monkeypatch.setattr(social_module, "_graph", graph)

    result = social_module.social_dashboard(refresh=True)
    assert "page/published_posts" in paths
    assert result["facebook"]["live_connected"] is engagement_permission_denied
    assert result["facebook"]["error"] == (None if engagement_permission_denied else "missing Facebook permission")
    assert result["instagram"]["live_connected"] is True
    assert result["instagram"]["account"]["followers_count"] == 318
    assert result["instagram"]["posts"][0]["id"] == "new-ig"
    assert result["cache"]["refreshed_channels"] == (["facebook", "instagram"] if engagement_permission_denied else ["instagram"])
    assert result["cache"]["refresh_succeeded"] is engagement_permission_denied
    saved = json.loads(cache.read_text())
    assert saved["channel_status"]["facebook"]["success"] is engagement_permission_denied
    assert saved["channel_status"]["instagram"]["success"] is True
    if engagement_permission_denied:
        assert paths.count("page/published_posts") == 2
        assert result["facebook"]["posts"][0]["id"] == "new-fb"
        assert saved["facebook"]["engagement_limited"] is True
        assert result["stats"]["facebook"]["reactions"] is None
        assert result["stats"]["facebook"]["comments"] is None
        assert result["stats"]["facebook"]["total_engagements"] is None
        assert result["stats"]["facebook"]["shares"] == 2
        cached = social_module.social_dashboard()
        assert cached["facebook"]["engagement_limited"] is True
        assert cached["stats"]["facebook"]["reactions"] is None
        assert paths.count("page/published_posts") == 2


def test_scheduled_social_refresh_fails_when_only_stale_cache_is_available(monkeypatch):
    monkeypatch.setattr(social_module, "social_dashboard", lambda refresh=False: {
        "cache": {"refresh_succeeded": False, "refresh_error": "token expired"},
        "facebook": {"connected": True},
        "instagram": {"connected": True},
    })
    with pytest.raises(social_module.MetaGraphError, match="token expired"):
        social_module.refresh_social_audience()


def test_scheduled_social_refresh_accepts_one_live_channel_and_reports_warning(monkeypatch):
    monkeypatch.setattr(social_module, "social_dashboard", lambda refresh=False: {
        "cache": {
            "refresh_succeeded": False,
            "refresh_error": "Facebook permission missing",
            "refreshed_channels": ["instagram"],
            "last_checked_at": "2026-10-01T12:00:00+00:00",
            "channels": {
                "facebook": {"success": False, "error": "Facebook permission missing"},
                "instagram": {"success": True, "error": None},
            },
        },
        "audience": {"accounts": [{"platform": "instagram"}]},
        "facebook": {"connected": True, "insights": {}},
        "instagram": {"connected": True, "insights": {"metrics": {"reach": 12}}},
    })
    monkeypatch.setattr(social_module, "_update_relationship_export_reminder", lambda: {"export_due": False, "next_export_due_at": None})
    result = social_module.refresh_social_audience()
    assert result["partial"] is True
    assert result["refreshed_channels"] == ["instagram"]
    assert result["warnings"] == {"facebook": "Facebook permission missing"}
    assert result["automatic_insight_metrics"]["instagram"] == 1


def test_social_cache_freshness_expires_temporary_meta_links():
    assert social_module._cache_is_fresh({"last_checked_at": datetime.now(timezone.utc).isoformat()})
    assert not social_module._cache_is_fresh({"last_checked_at": "2020-01-01T00:00:00+00:00"})


def test_social_post_audit_combines_supported_engagement_counts():
    stats = social_module._post_stats([
        {"timestamp": datetime.now(timezone.utc).isoformat(), "media_type": "IMAGE", "like_count": 12, "comments_count": 3},
        {"created_time": datetime.now(timezone.utc).isoformat(), "status_type": "VIDEO", "reactions": {"summary": {"total_count": 8}}, "comments": {"summary": {"total_count": 2}}, "shares": {"count": 1}},
    ])
    assert stats["total_engagements"] == 26
    assert stats["posts_30d"] == 2
    assert stats["average_engagements"] == 13


def test_social_admin_uses_cache_stats_and_local_photo_uploads():
    html = read("app/static/index.html")
    js = read("app/static/app.js")
    assert 'id="socialStats"' in html
    assert 'accept="image/jpeg,image/png,image/webp"' in html
    assert "?refresh=true" in js
    assert "api/v1/social/photo" in js
    assert "Cached posts" in js
    social_audience = read("app/static/assets/social-audience.js")
    assert "socialInstagramImage" in social_audience
    assert "api/v1/social/media/instagram/" in social_audience
    assert "media/?size=m" not in social_audience
    assert "assets/baiamonte-logo.png" in social_audience
    assert "instagramImages.get(socialCaptionKey(row))" in js


def test_social_media_proxy_persists_a_verified_meta_image(tmp_path, monkeypatch):
    cache = tmp_path / "social.json"
    cache.write_text(json.dumps({"instagram": {"posts": [{
        "id": "17841475097812302_1",
        "media_type": "IMAGE",
        "media_url": "https://scontent.cdninstagram.com/photo.jpg",
    }]}}))
    monkeypatch.setattr(social_module, "SOCIAL_CACHE_PATH", cache)
    monkeypatch.setattr(social_module, "SOCIAL_MEDIA_CACHE_DIR", tmp_path / "media")

    class Headers:
        @staticmethod
        def get_content_type():
            return "image/jpeg"

    class Download:
        headers = Headers()
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        @staticmethod
        def read(_limit): return b"jpeg-image"

    calls = []
    monkeypatch.setattr(social_module.urllib.request, "urlopen", lambda request, timeout: calls.append(request.full_url) or Download())
    first = social_module.social_media("instagram", "17841475097812302_1")
    second = social_module.social_media("instagram", "17841475097812302_1")
    assert first == second == (b"jpeg-image", "image/jpeg")
    assert calls == ["https://scontent.cdninstagram.com/photo.jpg"]


def test_instagram_embed_recovers_a_current_image_when_graph_url_expired(monkeypatch):
    document = b'''<html><img class="EmbeddedMediaImage" src="https://scontent-mia3-1.cdninstagram.com/current.jpg?a=1&amp;b=2"></html>'''

    class Page:
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def read(self, _limit): return document

    requested = []
    monkeypatch.setattr(social_module.urllib.request, "urlopen", lambda request, timeout: requested.append(request.full_url) or Page())
    image = social_module._instagram_embed_image("https://www.instagram.com/p/DcoYe7vIpbf/")
    assert requested == ["https://www.instagram.com/p/DcoYe7vIpbf/embed/captioned/"]
    assert image == "https://scontent-mia3-1.cdninstagram.com/current.jpg?a=1&b=2"


def test_social_media_route_is_authenticated_and_cacheable(monkeypatch):
    monkeypatch.setattr(social_routes, "social_media", lambda network, post_id: (b"image", "image/webp"))
    test_app = FastAPI()
    test_app.include_router(social_routes.router)
    test_app.dependency_overrides[authorize_admin] = lambda: None
    response = TestClient(test_app).get("/api/v1/social/media/instagram/17841475097812302_1")
    assert response.status_code == 200
    assert response.content == b"image"
    assert response.headers["content-type"] == "image/webp"
    assert "max-age=86400" in response.headers["cache-control"]


def test_instagram_export_parser_compares_official_relationship_data():
    followers = [
        {"string_list_data": [{"href": "https://instagram.com/alice", "value": "Alice", "timestamp": 1}]},
        {"string_list_data": [{"href": "https://instagram.com/bob", "value": "bob", "timestamp": 2}]},
    ]
    following = {"relationships_following": [
        {"title": "bob", "string_list_data": [{"href": "https://instagram.com/bob", "value": "Bob", "timestamp": 3}]},
        {"title": "carol", "string_list_data": [{"href": "https://instagram.com/carol", "value": "Carol", "timestamp": 4}]},
    ]}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("connections/followers_and_following/followers_1.json", json.dumps(followers))
        archive.writestr("connections/followers_and_following/following.json", json.dumps(following))
    parsed_followers, parsed_following = social_module._read_relationship_export(buffer.getvalue(), "instagram.zip")
    assert {row["username"] for row in parsed_followers} == {"alice", "bob"}
    assert {row["username"] for row in parsed_following} == {"bob", "carol"}


def test_media_heavy_meta_export_reads_relationship_members_from_disk(tmp_path):
    archive_path = tmp_path / "instagram-export.zip"
    followers = [{"string_list_data": [{"value": "alice"}]}]
    following = {"relationships_following": [{"title": "bob", "string_list_data": [{"value": "bob"}]}]}
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("media/other/large-photo.jpg", b"not relationship data" * 1000)
        archive.writestr("connections/followers_and_following/followers_1.json", json.dumps(followers))
        archive.writestr("connections/followers_and_following/following.json", json.dumps(following))
    parsed_followers, parsed_following = social_module._read_relationship_export_file(archive_path, archive_path.name)
    assert [row["username"] for row in parsed_followers] == ["alice"]
    assert [row["username"] for row in parsed_following] == ["bob"]


def test_partial_meta_export_is_rejected_against_verified_account_total(monkeypatch):
    monkeypatch.setattr(social_module, "fetch_one", lambda *_args, **_kwargs: {"followers_count": 313, "following_count": 1055})
    with pytest.raises(ValueError, match="partial Instagram export"):
        social_module._validate_relationship_totals(151, 1063)
    social_module._validate_relationship_totals(308, 1063)


def test_social_admin_explains_meta_identity_limit_and_supports_export_import():
    html = read("app/static/index.html")
    javascript = read("app/static/assets/social-audience.js")
    routes = read("app/domains/social_routes.py")
    social = read("app/social.py")
    migration = read("db/migrations/129_social_audience_history.sql")
    assert 'id="socialAudienceImport"' in html
    assert 'class="panel social-followers-archive"' in html
    assert 'id="socialAuditMetrics"' in html
    assert "New followers" in html
    assert "Recent unfollowers" in html
    assert "api/v1/social/audience-import" in javascript
    assert "MAX_RELATIONSHIP_EXPORT_BYTES = 512 * 1024 * 1024" in routes
    assert "NamedTemporaryFile" in routes
    assert "audience-import-chunk" in routes
    assert "audience-import-part" in routes
    assert "audience-import-finalize" in routes
    assert "file.slice" in javascript
    assert "Promise.all" in javascript
    assert "Processing relationships" in javascript
    assert "socialFormWithRetry" in javascript
    assert "quarantined_imports" in social
    assert "Latest valid import" in javascript
    assert "currentInstagram.followers_count" in javascript
    assert "preferImport" in javascript
    assert "await loadSocial(false, true)" in javascript
    assert "refresh_error" in javascript
    assert "Meta refresh incomplete" in javascript
    assert "attention needed" in read("app/static/app.js")
    assert "named in latest valid export" in javascript
    assert "social_account_snapshots" in migration
    assert "social_relationship_members" in migration


def test_large_social_export_is_assembled_from_ingress_safe_chunks(tmp_path, monkeypatch):
    imported = {}

    def fake_import(path, filename, username):
        imported.update(data=path.read_bytes(), filename=filename, username=username)
        return {"followers": 2, "following": 3, "relationships": {"imports": []}}

    monkeypatch.setattr(social_routes, "RELATIONSHIP_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(social_routes, "import_relationship_export_file", fake_import)
    test_app = FastAPI()
    test_app.include_router(social_routes.router)
    test_app.dependency_overrides[authorize_admin] = lambda: None
    client = TestClient(test_app)
    upload_id = "12345678-1234-1234-1234-123456789abc"
    first = client.post(
        "/api/v1/social/audience-import-chunk",
        data={"upload_id": upload_id, "filename": "instagram.zip", "chunk_index": "0", "total_chunks": "2", "offset": "0", "total_size": "6"},
        files={"file": ("part-0", b"abc")},
    )
    second = client.post(
        "/api/v1/social/audience-import-chunk",
        data={"upload_id": upload_id, "filename": "instagram.zip", "chunk_index": "1", "total_chunks": "2", "offset": "3", "total_size": "6"},
        files={"file": ("part-1", b"def")},
        headers={"X-Remote-User-Name": "David"},
    )
    assert first.status_code == 200 and first.json()["complete"] is False
    assert second.status_code == 200 and second.json()["complete"] is True
    assert imported == {"data": b"abcdef", "filename": "instagram.zip", "username": "David"}
    assert not list(tmp_path.glob("*.part"))


def test_parallel_social_export_parts_are_finalized_once(tmp_path, monkeypatch):
    imported = {}

    def fake_import(path, filename, username):
        imported.update(data=path.read_bytes(), filename=filename, username=username)
        return {"followers": 313, "following": 1055, "relationships": {"imports": []}}

    monkeypatch.setattr(social_routes, "RELATIONSHIP_UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(social_routes, "import_relationship_export_file", fake_import)
    test_app = FastAPI()
    test_app.include_router(social_routes.router)
    test_app.dependency_overrides[authorize_admin] = lambda: None
    client = TestClient(test_app)
    upload_id = "87654321-4321-4321-4321-cba987654321"
    common = {"upload_id": upload_id, "total_chunks": "2", "total_size": "6"}
    second = client.post(
        "/api/v1/social/audience-import-part",
        data={**common, "chunk_index": "1", "offset": "3"}, files={"file": ("part-1", b"def")},
    )
    first = client.post(
        "/api/v1/social/audience-import-part",
        data={**common, "chunk_index": "0", "offset": "0"}, files={"file": ("part-0", b"abc")},
    )
    final = client.post(
        "/api/v1/social/audience-import-finalize",
        data={**common, "filename": "instagram.zip"}, headers={"X-Remote-User-Name": "David"},
    )
    assert second.status_code == 200 and first.status_code == 200
    assert final.status_code == 200 and final.json()["complete"] is True
    assert imported == {"data": b"abcdef", "filename": "instagram.zip", "username": "David"}
    assert not list(tmp_path.glob("*.chunk"))
    repeated = client.post(
        "/api/v1/social/audience-import-finalize",
        data={**common, "filename": "instagram.zip"}, headers={"X-Remote-User-Name": "David"},
    )
    assert repeated.status_code == 200 and repeated.json()["followers"] == 313


def test_social_audit_adds_supported_automatic_meta_statistics():
    social = read("app/social.py")
    html = read("app/static/index.html")
    javascript = read("app/static/assets/social-audience.js")
    assert "def _account_insights(" in social
    assert "page_post_engagements" in social
    assert "accounts_engaged" in social
    assert "total_engagements" in social
    assert "Audience, reciprocity & data quality" in html
    assert "follow_back_rate" in javascript
    assert "Audit source health" in javascript
    assert "No background profile scraping is used" in html


def test_social_insights_isolate_retired_metric_without_losing_supported_data(monkeypatch):
    def graph(_path, _token, params):
        if "," in params["metric"]:
            raise RuntimeError("one bundled metric is unavailable")
        if params["metric"] == "reach":
            return {"data": [{"name": "reach", "values": [{"value": 12}, {"value": 8}]}]}
        raise RuntimeError("unsupported")

    monkeypatch.setattr(social_module, "_graph", graph)
    result = social_module._account_insights("instagram", "ig-id", "token")
    assert result["available"] is True
    assert result["metrics"]["reach"] == 20
    assert "views" in result["missing_metrics"]



def test_facebook_insights_use_latest_rolling_value_without_summing(monkeypatch):
    def graph(_path, _token, params):
        assert params["period"] == "days_28"
        assert "page_total_media_view_unique" in params["metric"]
        assert "page_impressions_unique" not in params["metric"]
        return {"data": [
            {"name": "page_total_media_view_unique", "values": [
                {"end_time": "2026-12-02T08:00:00+0000", "value": 52},
                {"end_time": "2026-12-03T08:00:00+0000", "value": 0},
                {"end_time": "2026-12-01T08:00:00+0000", "value": 40},
            ]},
            {"name": "page_views_total", "values": []},
        ]}

    monkeypatch.setattr(social_module, "_graph", graph)
    result = social_module._account_insights("facebook", "page-id", "token")

    assert result["available"] is True
    assert result["period_days"] == 28
    assert result["metrics"] == {"page_total_media_view_unique": 0}
    assert "page_views_total" in result["missing_metrics"]


def test_social_relationship_exports_use_safe_ten_day_cadence():
    social = read("app/social.py")
    html = read("app/static/index.html")
    javascript = read("app/static/assets/social-audience.js")
    assert "SOCIAL_RELATIONSHIP_EXPORT_INTERVAL_DAYS = 10" in social
    assert "alert_type='social_export_due'" in social
    assert "Accounts Center" in html
    assert "Automatic 10-day check is current" in javascript
    assert "accountscenter.instagram.com/info_and_permissions/dyi/" in javascript


def test_social_relationship_due_state_starts_without_scraping(monkeypatch):
    monkeypatch.setattr(social_module, "fetch_all", lambda *_args, **_kwargs: [])
    result = social_module._relationship_history()
    assert result["export_due"] is True
    assert result["export_interval_days"] == 10
    assert result["next_export_due_at"] is None


def test_all_time_unfollowers_tracks_old_losses_and_refollows_across_valid_exports(monkeypatch):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE social_relationship_imports
            (id INTEGER,estate_id TEXT,platform TEXT,imported_at TEXT,validation_status TEXT);
        CREATE TABLE social_relationship_members
            (id INTEGER,import_id INTEGER,relationship_type TEXT,username TEXT);
        INSERT INTO social_relationship_imports VALUES
            (1,'estate','instagram','2026-08-01','accepted'),
            (2,'estate','instagram','2026-08-02','quarantined'),
            (3,'estate','instagram','2026-08-03','accepted'),
            (4,'estate','instagram','2026-08-04','accepted'),
            (5,'estate','instagram','2026-08-05','accepted');
        INSERT INTO social_relationship_members VALUES
            (1,1,'follower','stays'),(2,1,'follower','old_loss'),(3,1,'follower','returns'),
            (4,3,'follower','stays'),(5,4,'follower','stays'),(6,4,'follower','returns'),
            (7,5,'follower','stays'),(8,5,'follower','returns');
    """)
    def fetch(query, params):
        if "WITH timeline" in query:
            return [dict(row) for row in db.execute(query.replace("%s", "?"), params)]
        if "DATE_ADD(imported_at" in query:
            return [{"id": 5}, {"id": 4}]
        return []

    monkeypatch.setattr(social_module, "estate_id", lambda: "estate")
    monkeypatch.setattr(social_module, "fetch_all", fetch)
    monkeypatch.setattr(social_module, "fetch_one", lambda *_: {"import_count": 4, "history_started_at": "2026-08-01"})
    data = social_module._relationship_history()
    rows = {row["username"]: row for row in data["all_time_unfollowers"]}
    assert set(rows) == {"old_loss", "returns"}
    assert all(row["first_detected_at"] == "2026-08-03" for row in rows.values())
    assert rows["old_loss"]["follows_now"] == 0
    assert rows["returns"]["follows_now"] == 1
    assert data["recent_unfollowers"] == []
    assert data["summary"]["all_time_unfollowers"] == 2
    assert data["unfollowers_history_started_at"] == "2026-08-01"
