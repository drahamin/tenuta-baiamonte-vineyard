from datetime import date

from fastapi import FastAPI
from fastapi.testclient import TestClient
import httpx

from app.config import Settings, get_settings
from app.domains import website_analytics_routes as analytics


def build_api(path, *, admin=True, search_site="sc-domain:tenutabaiamonte.com"):
    test_app = FastAPI()
    test_app.include_router(analytics.router)
    test_app.dependency_overrides[get_settings] = lambda: Settings(
        website_analytics_credentials_file=str(path), website_search_console_site=search_site,
        trust_home_assistant_ingress=False, api_key="test-key",
    )
    if admin:
        test_app.dependency_overrides[analytics.authorize_admin] = lambda: None
    return TestClient(test_app)


def query(client, report, *, page=1):
    return client.get("/api/v1/admin/analytics/report", params={
        "report": report, "start": "2026-11-06", "end": "2026-12-03", "page": page,
    })


def test_permissions_and_missing_connection(tmp_path, monkeypatch):
    def must_not_call_google(*args, **kwargs):
        raise AssertionError("Google must not be contacted")

    monkeypatch.setattr(analytics, "_access_token", must_not_call_google)
    key = tmp_path / "not-configured.json"
    assert query(build_api(key, admin=False), "overview").status_code in (401, 403)
    client = build_api(key)
    response = query(client, "overview")
    assert response.status_code == 503
    assert "not connected" in response.json()["detail"]
    assert query(client, "unknown").status_code == 404
    assert client.get("/api/v1/admin/analytics/report?report=overview&start=2024-01-01&end=2026-12-03").status_code == 422


def test_ga4_totals_do_not_sum_rows_and_real_time_is_independent(tmp_path, monkeypatch):
    key = tmp_path / "mock-key"
    key.touch()
    calls = []

    def google(url, *, json, headers, timeout):
        calls.append((url,json))
        assert headers == {"Authorization": "Bearer fixture"}
        if ":runRealtimeReport" in url:
            assert "dateRanges" not in json and "offset" not in json
            return httpx.Response(200, json={"rows":[{"metricValues":[{"value":"1"}]}]})
        assert not json["dimensions"]
        assert json["dateRanges"] == [{"startDate":"2026-11-06","endDate":"2026-12-03"}]
        return httpx.Response(200, json={"rows":[{"metricValues":[{"value":"139"},{"value":"137"}]}],
                                         "metadata":{"subjectToThresholding":True,"timeZone":"Europe/Rome"}})

    monkeypatch.setattr(analytics, "_access_token", lambda path, version, scope: "fixture" if scope == analytics.GA_SCOPE else None)
    monkeypatch.setattr(analytics.httpx, "post", google)
    client = build_api(key)
    first = query(client, "overview")
    assert first.headers["cache-control"] == "private, no-store"
    assert first.json()["rows"][0]["metrics"] == ["139","137"]
    assert first.json()["metadata"]["thresholded"]
    assert query(client, "overview").json()["fetched_at"] == first.json()["fetched_at"]
    assert query(client, "live-total").json()["rows"][0]["metrics"] == ["1"]
    assert len(calls) == 2 and analytics.PROPERTY in calls[0][0]


def test_search_console_has_its_own_scope_grain_and_pagination(tmp_path, monkeypatch):
    key = tmp_path / "mock-key"
    key.touch()

    def google(url, *, json, headers, timeout):
        assert url.endswith("/sc-domain%3Atenutabaiamonte.com/searchAnalytics/query")
        assert json["dimensions"] == ["query"]
        assert json["startRow"] == 50 and json["dataState"] == "final"
        return httpx.Response(200, json={"rows":[{"keys":["baiamonte"],"clicks":1,"impressions":2,"ctr":0.5,"position":2.3}]})

    monkeypatch.setattr(analytics, "_access_token", lambda path, version, scope: "fixture" if scope == analytics.SEARCH_SCOPE else None)
    monkeypatch.setattr(analytics.httpx, "post", google)
    response = query(build_api(key), "search-queries", page=2)
    assert response.json()["rows"] == [{"dimensions":["baiamonte"],"metrics":[1,2,0.5,2.3]}]
    assert not response.json()["has_more"]
    assert query(build_api(key, search_site=""), "search-queries").status_code == 503


def test_provider_error_never_passes_through_credentials_or_raw_diagnostics(tmp_path, monkeypatch):
    key = tmp_path / "mock-key"
    key.touch()
    monkeypatch.setattr(analytics, "_access_token", lambda *args: "fixture")
    monkeypatch.setattr(analytics.httpx,"post",lambda *args, **kwargs: httpx.Response(403,json={"debug":"not for browser"}))
    response = query(build_api(key), "countries")
    assert response.status_code == 503
    assert "denied access" in response.json()["detail"]
    assert "not for browser" not in response.text


def test_date_trend_and_cohorts_use_the_intended_grains():
    start, end = date(2026,11,6), date(2026,12,3)
    trend = analytics._ga_query("trend", start, end, 1)
    assert trend["dimensions"] == [{"name":"date"}] and trend["limit"] >= 366
    cohort = analytics._ga_query("retention-cohorts", start, end, 1)
    assert "dateRanges" not in cohort
    anchors = cohort["cohortSpec"]["cohorts"]
    assert [c["name"] for c in anchors] == ["2026-11-12","2026-11-19","2026-11-26"]
    assert cohort["cohortSpec"]["cohortsRange"]["endOffset"] == 7
