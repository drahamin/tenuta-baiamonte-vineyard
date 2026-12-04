"""Read-only website reporting. No credentials or Google error bodies reach the browser."""

from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import monotonic
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from ..access import authorize_admin
from ..config import Settings, get_settings


router = APIRouter(
    prefix="/api/v1/admin/analytics", tags=["website analytics"], dependencies=[Depends(authorize_admin)]
)
PROPERTY = "424146431"
GA_URL = f"https://analyticsdata.googleapis.com/v1beta/properties/{PROPERTY}"
GA_SCOPE = "https://www.googleapis.com/auth/analytics.readonly"
SEARCH_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
PAGE_SIZE = 50
ACQUISITION = ("sessions", "engagedSessions", "engagementRate", "keyEvents")
AUDIENCE = ("activeUsers", "newUsers", "engagementRate")
GEOGRAPHY = ("sessions", "activeUsers", "newUsers", "engagementRate")
SUMMARY = ("activeUsers", "newUsers", "sessions", "engagementRate", "screenPageViews", "keyEvents")
LEAD_EVENTS = ("generate_lead", "qualify_lead", "disqualify_lead", "working_lead", "close_convert_lead", "close_unconvert_lead")

# Each query has one defined reporting grain. Totals come from ungrouped queries, not
# by summing tables (users can appear in more than one row).
REPORTS = {
    "overview": ((), SUMMARY),
    "trend": (("date",), SUMMARY),
    "first-channels": (("firstUserPrimaryChannelGroup",), ("newUsers", "activeUsers", "engagedSessions", "keyEvents")),
    "first-sources": (("firstUserSourceMedium",), ("newUsers", "activeUsers", "keyEvents")),
    "channels": (("sessionPrimaryChannelGroup",), ACQUISITION),
    "sources": (("sessionSourceMedium",), ACQUISITION),
    "campaigns": (("sessionCampaignName", "sessionSourceMedium"), ACQUISITION),
    "non-google-campaigns": (("sessionManualCampaignName", "sessionManualSourceMedium"), ACQUISITION),
    "google-ads": (("sessionGoogleAdsCampaignName",), ACQUISITION),
    "leads": (("eventName",), ("eventCount", "totalUsers", "keyEvents")),
    "pages": (("pagePath",), ("screenPageViews", "activeUsers", "userEngagementDuration", "eventCount")),
    "page-titles": (("pageTitle",), ("screenPageViews", "activeUsers", "userEngagementDuration")),
    "landing-pages": (("landingPage",), ACQUISITION),
    "events": (("eventName",), ("eventCount", "totalUsers", "keyEvents")),
    "key-events": (("eventName",), ("keyEvents", "eventCount", "totalUsers")),
    "retention": (("newVsReturning",), ("activeUsers", "engagedSessions", "engagementRate")),
    "retention-cohorts": (("cohort", "cohortNthDay"), ("cohortActiveUsers", "cohortTotalUsers")),
    "countries": (("country",), GEOGRAPHY),
    "regions": (("region", "country"), GEOGRAPHY),
    "cities": (("city", "region", "country"), GEOGRAPHY),
    "languages": (("language",), AUDIENCE),
    "ages": (("userAgeBracket",), AUDIENCE),
    "genders": (("userGender",), AUDIENCE),
    "interests": (("brandingInterest",), AUDIENCE),
    "audiences": (("audienceName",), AUDIENCE),
    "devices": (("deviceCategory",), AUDIENCE),
    "browsers": (("browser",), AUDIENCE),
    "operating-systems": (("operatingSystem",), AUDIENCE),
    "screens": (("screenResolution",), AUDIENCE),
    "revenue": ((), ("totalRevenue", "purchaseRevenue", "ecommercePurchases", "totalPurchasers", "refundAmount")),
    "products": (("itemName",), ("itemsViewed", "itemsAddedToCart", "itemsPurchased", "itemRevenue")),
    "shopping": (("date",), ("addToCarts", "checkouts", "ecommercePurchases", "purchaseRevenue")),
    "live-total": ((), ("activeUsers",)),
    "live-minutes": (("minutesAgo",), ("activeUsers",)),
    "live-countries": (("country",), ("activeUsers",)),
    "live-pages": (("unifiedScreenName",), ("activeUsers",)),
    "live-events": (("eventName",), ("eventCount",)),
}
SEARCH_REPORTS = {
    "search-total": (), "search-daily": ("date",), "search-queries": ("query",),
    "search-pages": ("page",), "search-countries": ("country",), "search-devices": ("device",),
}
SEARCH_METRICS = ("clicks", "impressions", "ctr", "position")
FILTER_UNSET = {
    "google-ads": "sessionGoogleAdsCampaignName",
    "non-google-campaigns": "sessionManualCampaignName",
}


def _range(start: date | None, end: date | None, report: str) -> tuple[date | None, date | None]:
    if report.startswith("live-"):
        return None, None
    if start is None or end is None or not (0 <= (end - start).days < 366):
        raise HTTPException(422, "Choose an inclusive date range of 1–366 days.")
    return start, end


def _ga_query(report: str, start: date | None, end: date | None, page: int) -> dict:
    dimensions, metrics = REPORTS[report]
    live = report.startswith("live-")
    complete_series = report in {"trend", "shopping", "live-minutes", "retention-cohorts"}
    body = {
        "dimensions": [{"name": d} for d in dimensions],
        "metrics": [{"name": m} for m in metrics],
        "limit": 400 if complete_series else (PAGE_SIZE if dimensions else 1),
    }
    if not live:
        body["dateRanges"] = [{"startDate": str(start), "endDate": str(end)}]
        body["offset"] = 0 if complete_series or not dimensions else (page - 1) * PAGE_SIZE
    if dimensions:
        body["orderBys"] = (
            [{"dimension": {"dimensionName": d}} for d in dimensions] if complete_series else
            [{"metric": {"metricName": metrics[0]}, "desc": True},
             *[{"dimension": {"dimensionName": d}} for d in dimensions]]
        )
    if report in FILTER_UNSET:
        body["dimensionFilter"] = {"notExpression": {"filter": {
            "fieldName": FILTER_UNSET[report], "inListFilter": {"values": ["(not set)", ""]}
        }}}
    if report == "leads":
        body["dimensionFilter"] = {"filter": {"fieldName": "eventName", "inListFilter": {"values": list(LEAD_EVENTS)}}}
    if report == "key-events":
        body["metricFilter"] = {"filter": {"fieldName": "keyEvents", "numericFilter": {
            "operation": "GREATER_THAN", "value": {"int64Value": "0"}
        }}}
    if report == "retention-cohorts":
        # Up to four acquisition days, spaced seven days apart; only mature D0–D7 cohorts.
        assert start is not None and end is not None
        anchors = [end - timedelta(days=7 * i) for i in range(1, 5) if (end - start).days >= 7 * i]
        if not anchors:
            raise HTTPException(422, "Choose at least 8 days to show a complete day-7 cohort.")
        body.pop("dateRanges")
        body["cohortSpec"] = {
            "cohorts": [{"name": str(d), "dimension": "firstSessionDate",
                         "dateRange": {"startDate": str(d), "endDate": str(d)}} for d in reversed(anchors)],
            "cohortsRange": {"granularity": "DAILY", "startOffset": 0, "endOffset": 7},
        }
    return body


_token_lock = Lock()


@lru_cache(maxsize=4)
def _credentials(path: str, file_version: int, scope: str):
    from google.oauth2 import service_account

    return service_account.Credentials.from_service_account_file(path, scopes=[scope])


def _access_token(path: str, file_version: int, scope: str) -> str:
    from google.auth.transport.requests import Request as GoogleRequest

    with _token_lock:
        credentials = _credentials(path, file_version, scope)
        if not credentials.valid:
            request = GoogleRequest()
            credentials.refresh(lambda **kwargs: request(**{**kwargs, "timeout": 8}))
        return credentials.token


def _provider_error(code: int, search: bool) -> HTTPException:
    provider = "Search Console" if search else "Google Analytics"
    if code == 429:
        return HTTPException(503, f"{provider} is temporarily rate limited. Try again later.")
    if code in {401, 403}:
        return HTTPException(503, f"{provider} denied access. Check that the API is enabled and the reporting account can view this property.")
    if code == 404:
        return HTTPException(503, f"{provider} could not find the configured property.")
    if code == 400:
        return HTTPException(502, f"{provider} does not support this report for this property.")
    return HTTPException(502, f"{provider} is temporarily unavailable.")


@lru_cache(maxsize=192)
def _cached_report(path, file_version, site, report, start, end, page, cache_window):
    search = report in SEARCH_REPORTS
    if search:
        dimensions, metrics = SEARCH_REPORTS[report], SEARCH_METRICS
        size = 400 if report == "search-daily" else (PAGE_SIZE if dimensions else 1)
        url = f"https://www.googleapis.com/webmasters/v3/sites/{quote(site, safe='')}/searchAnalytics/query"
        body = {"startDate": str(start), "endDate": str(end), "dimensions": list(dimensions),
                "rowLimit": size, "startRow": (page - 1) * PAGE_SIZE if size == PAGE_SIZE else 0, "dataState": "final"}
    else:
        dimensions, metrics = REPORTS[report]
        url = f"{GA_URL}:{'runRealtimeReport' if report.startswith('live-') else 'runReport'}"
        body = _ga_query(report, start, end, page)
    try:
        token = _access_token(path, file_version, SEARCH_SCOPE if search else GA_SCOPE)
    except Exception:
        raise HTTPException(503, "Google reporting credentials could not be authenticated.") from None
    try:
        upstream = httpx.post(url, json=body, headers={"Authorization": f"Bearer {token}"}, timeout=12)
        if upstream.status_code != 200:
            raise _provider_error(upstream.status_code, search)
        payload = upstream.json()
    except (httpx.HTTPError, ValueError):
        raise _provider_error(502, search) from None

    if search:
        rows = [{"dimensions": r.get("keys", []), "metrics": [r.get(m) for m in metrics]} for r in payload.get("rows", [])]
        if report == "search-daily":
            rows.sort(key=lambda r: r["dimensions"])
        metadata = {"time_zone": "America/Los_Angeles"}
        total_rows = None
        has_more = size == PAGE_SIZE and len(rows) == PAGE_SIZE
    else:
        rows = [{"dimensions": [v.get("value") for v in r.get("dimensionValues", [])],
                 "metrics": [v.get("value") for v in r.get("metricValues", [])]} for r in payload.get("rows", [])]
        source = payload.get("metadata", {})
        metadata = {"time_zone": source.get("timeZone"), "currency": source.get("currencyCode"),
                    "thresholded": bool(source.get("subjectToThresholding")),
                    "other_row": bool(source.get("dataLossFromOtherRow")),
                    "sampled": bool(source.get("samplingMetadatas"))}
        total_rows = payload.get("rowCount", len(rows))
        has_more = body["limit"] == PAGE_SIZE and page * PAGE_SIZE < total_rows and not report.startswith("live-")
    return {"report": report, "dimensions": dimensions, "metrics": metrics, "rows": rows,
            "row_count": total_rows, "has_more": has_more and page < 200,
            "metadata": metadata, "fetched_at": datetime.now(timezone.utc).isoformat()}


@router.get("/report")
def website_report(
    response: Response, report: str = Query(max_length=45), start: date | None = None,
    end: date | None = None, page: int = Query(1, ge=1, le=200), settings: Settings = Depends(get_settings),
) -> dict:
    response.headers["Cache-Control"] = "private, no-store"
    if report not in REPORTS and report not in SEARCH_REPORTS:
        raise HTTPException(404, "Unknown website analytics report.")
    start, end = _range(start, end, report)
    path = Path(settings.website_analytics_credentials_file)
    try:
        version = path.stat().st_mtime_ns if path.is_file() else None
    except OSError:
        version = None
    if version is None:
        raise HTTPException(503, "Google reporting is not connected yet. Set up the private read-only reporting account.")
    site = settings.website_search_console_site.strip()
    if report in SEARCH_REPORTS and not site:
        raise HTTPException(503, "Search Console is not connected yet. Configure the verified website property.")
    window_seconds = 45 if report.startswith("live-") else 600
    return _cached_report(str(path), version, site, report, start, end, page, int(monotonic() // window_seconds))
