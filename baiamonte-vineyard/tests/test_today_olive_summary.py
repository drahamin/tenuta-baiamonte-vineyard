from pathlib import Path
from tests.source_helpers import backend_source


ROOT = Path(__file__).resolve().parents[1]


def test_today_page_has_compact_database_backed_olive_summary():
    markup = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/assets/operations-enhancements.js").read_text(encoding="utf-8")
    assert 'id="todayOlivePanel"' in markup
    assert 'data-jump="olives"' in markup
    for node_id in ("todayOliveStrategy", "todayOliveDate", "todayOliveWindow", "todayOliveSeason", "todayOliveGuidance"):
        assert f'id="{node_id}"' in markup
    assert "const olives=state.olives" in javascript
    assert "harvest_preference" in javascript
    assert "harvest_forecast" in javascript
    assert "training_samples" in javascript
    assert "metrics.olives_kg" in javascript


def test_today_olive_summary_has_missing_data_and_readiness_guardrails():
    javascript = (ROOT / "app/static/assets/operations-enhancements.js").read_text(encoding="utf-8")
    assert "if(!olives)" in javascript
    assert "The olive dashboard did not load" in javascript
    assert "representative fruit maturity" in javascript
    assert "same-day mill capacity" in javascript


def test_today_deferred_loader_fetches_and_renders_olive_summary():
    performance = (ROOT / "app/static/assets/performance.js").read_text(encoding="utf-8")
    deferred = performance.split("async function loadDeferredData", 1)[1].split(
        "async function loadCurrentWeather", 1
    )[0]
    assert "optionalApi(`api/v1/olives/dashboard?year=${year}`,null)" in deferred
    assert "Object.assign(state,{reference,grapes,projections,olives,systemStatus})" in deferred
    assert "renderTodayOlives()" in deferred


def test_today_lists_scroll_only_when_their_content_overflows():
    css = (ROOT / "app/static/control-center.css").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/assets/operations-enhancements.js").read_text(encoding="utf-8")
    assert "#view-today .list{max-height:" in css
    assert "node.scrollHeight>node.clientHeight+2" in javascript
    assert "stepTodayAutoScroll" in javascript
    assert "prefers-reduced-motion: reduce" in javascript
    assert "touchstart" in javascript
    assert "cancelAnimationFrame(todayScrollFrame)" in javascript
    assert "todayActive&&hasScrollableList" in javascript
    assert 'button[data-view="today"]' in javascript


def test_today_alert_ticker_crosses_the_full_screen_without_early_clipping():
    css = (ROOT / "app/static/control-center.css").read_text(encoding="utf-8")
    assert "@keyframes todayAlertTicker{from{transform:translateX(100vw)}to{transform:translateX(-100%)}}" in css
    assert "animation-name:todayAlertTicker" in css


def test_today_alerts_use_the_complete_live_database_feed():
    backend = backend_source(ROOT)
    alerts = (ROOT / "app/static/assets/alerts.js").read_text(encoding="utf-8")
    application = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    dashboard_query = backend.split('"alerts": fetch_all(', 1)[1].split(", (estate_id(),)", 1)[0]
    assert "LIMIT 8" not in dashboard_query
    assert "const all=state.alerts||[]" in alerts
    assert "all.slice(0,3)" not in alerts
    assert "const shown=id==='alertList'?rows:all" in alerts
    assert "ORDER BY FIELD(severity,'critical','warning','info'),triggered_at DESC LIMIT 250" in backend
    assert "urgent=(state.alerts||[])" in application
    assert "$('openAlerts').textContent=state.alerts.length" in application


def test_today_uses_estate_timezone_and_explains_historical_context():
    application = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/assets/operations-enhancements.js").read_text(encoding="utf-8")
    assert "const currentEstateYear=()=>Number(new Intl.DateTimeFormat('en',{timeZone:'Europe/Rome'" in application
    assert "function checkYearRollover()" in application
    assert "state={year:estateYear" in application
    assert "function renderTodayContext()" in javascript
    assert "timeZone:'Europe/Rome'" in javascript
    assert "vintage review · estate systems below remain live" in javascript


def test_intelligence_alert_history_fits_without_displacing_active_alerts():
    markup = (ROOT / "app/static/display.html").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/display.js").read_text(encoding="utf-8")
    css = (ROOT / "app/static/display-extra.css").read_text(encoding="utf-8")
    assert 'class="card intelligence-alert-card"' in markup
    assert "function fitResolvedAlerts()" in javascript
    assert "if(list.scrollHeight>list.clientHeight+1)" in javascript
    assert "active=(dashboard.alerts||[]).filter(" in javascript
    assert "dashboard.resolved_alerts" in javascript
    assert """(open||'<div class="empty">No active alerts.</div>')+history""" in javascript
    assert ".tv-alert-resolved[hidden]{display:none}" in css
    assert 'id="tvAlertCycleStatus"' in markup
    assert ".intelligence-alert-card #tvAlerts" in css


def test_tv_lab_card_shows_the_latest_samples_and_flags_review():
    markup = (ROOT / "app/static/display.html").read_text(encoding="utf-8")
    javascript = (ROOT / "app/static/display.js").read_text(encoding="utf-8")
    css = (ROOT / "app/static/display-extra.css").read_text(encoding="utf-8")
    assert "Latest laboratory results" in markup
    assert "function labDecisionBrief(labs={})" in javascript
    assert "No review recorded" in javascript
    assert "sample.enologist_approval_required" in javascript
    assert "labs.samples" in javascript
    assert ".tv-lab-sample" in css


def test_tv_overflow_lists_scroll_on_today_intelligence_planning_etna_and_communications():
    javascript = (ROOT / "app/static/display.js").read_text(encoding="utf-8")
    css = (ROOT / "app/static/display-extra.css").read_text(encoding="utf-8")
    assert "0:['tvTasks','tvNextDecision']" in javascript
    assert "2:['tvLabs','tvAlerts']" in javascript
    assert "7:['tvPriorityTasks','tvUpcomingPlan','tvHospitalityPlan','tvCalendar']" in javascript
    assert "8:['tvCellarReadingReview']" in javascript
    assert "10:['tvEtnaNotices']" in javascript
    assert "11:['tvRecentCommunications','tvCommunicationReview','tvCommunicationAlerts']" in javascript
    assert "function scrollTvOverflowLists()" in javascript
    assert "replaceTvOverflowList('tvTasks',nextWork.map(" in javascript
    assert "todayCanonicalTasks=d.system_status?.planning?.work_items?.length" in javascript
    assert "replaceTvOverflowList('tvUpcomingPlan',upcoming.map(" in javascript
    assert "replaceTvOverflowList('tvEtnaNotices',notices.length?notices.map(" in javascript
    assert "replaceTvOverflowList('tvRecentCommunications',recent.map(" in javascript
    assert "replaceTvOverflowList('tvLabs',labDecisionBrief(d.labs))" in javascript
    assert "nextWork.slice(0,8)" not in javascript
    assert "upcoming.slice(0,8)" not in javascript
    assert "notices.slice(0,5)" not in javascript
    assert "recent.slice(0,7)" not in javascript
    assert "if(item.signature!==content)" in javascript
    assert "find(row=>!row.hidden&&row.getBoundingClientRect().top>top+2)" in javascript
    assert "node.scrollTop=next?Math.min(bottom,node.scrollTop+next.getBoundingClientRect().top-top):0" in javascript
    assert "item.nextAdvance=now+(next?5500:3200)" in javascript
    assert ".planning-tv-grid .rows{display:block;height:calc(100% - 2.7vh);min-height:0;overflow:hidden}" in css
    assert ".tv-etna-grid #tvEtnaNotices," in css
    assert ".communications-tv-grid .tv-communications-list{" in css
    assert ".intelligence-bottom #tvLabs," in css


def test_tv_communications_hide_message_details_and_use_compact_rows():
    javascript = (ROOT / "app/static/display.js").read_text(encoding="utf-8")
    css = (ROOT / "app/static/display-extra.css").read_text(encoding="utf-8")
    row_source = javascript.split("function communicationRow", 1)[1].split("function renderCommunicationsDisplay", 1)[0]
    assert "item.summary" not in row_source
    assert "<small>" not in row_source
    assert "grid-template-columns:1.65vw minmax(0,1fr) auto" in css
