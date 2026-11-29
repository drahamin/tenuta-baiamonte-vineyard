from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class EarthquakeAlertTests(unittest.TestCase):
    def test_seismic_feed_uses_national_ingv_service_and_normalizes_time(self) -> None:
        source = (ROOT / "app/etna.py").read_text()
        self.assertIn('INGV_EVENTS = "https://webservices.ingv.it/fdsnws/event/1/query"', source)
        self.assertIn('"minlatitude": 37.3', source)
        self.assertIn('"format": "geojson"', source)
        self.assertIn("datetime.fromtimestamp(event_time / 1000, timezone.utc).isoformat()", source)
        self.assertIn("parsed_time.replace(tzinfo=timezone.utc)", source)


    def test_etna_alert_job_has_nearby_earthquake_guardrails(self) -> None:
        source = (ROOT / "app/intelligence.py").read_text()
        self.assertIn('"etna-earthquake-" + event_id', source)
        self.assertIn("magnitude >= 3.0 and distance_km <= 50", source)
        self.assertIn('rome_today = now.astimezone(rome).date()', source)
        self.assertIn('event_time.astimezone(rome).date() != rome_today', source)
        self.assertIn('alert_created = upsert_condition_alert(', source)

    def test_current_alerts_have_sirens_and_scrolling_text(self) -> None:
        app_html = (ROOT / "app/static/index.html").read_text()
        tv_html = (ROOT / "app/static/display.html").read_text()
        app_js = (ROOT / "app/static/app.js").read_text()
        tv_js = (ROOT / "app/static/display.js").read_text()
        self.assertIn('id="etnaTicker"', app_html)
        self.assertIn('id="tvEtnaTicker"', tv_html)
        self.assertIn("urgent-alert-ticker", app_js)
        self.assertIn("tv-urgent-ticker", tv_js)
        self.assertIn("SEISMIC ALERT", app_js)
        self.assertIn("SEISMIC ALERT", tv_js)

    def test_etna_alerts_resolve_when_official_condition_clears(self) -> None:
        source = (ROOT / "app/intelligence.py").read_text()
        self.assertIn("active_source_ids: set[str]", source)
        self.assertIn('resolved = 0 if payload.get("errors") else resolve_inactive_condition_alerts("etna", active_source_ids)', source)
        self.assertIn('_dismiss_ha_alert_notification(alert_type, row.get("source_id"))', source)

    def test_tv_today_keeps_three_animated_findings_visible(self) -> None:
        display_data = (ROOT / "app/display_data.py").read_text()
        tv_js = (ROOT / "app/static/display.js").read_text()
        tv_css = (ROOT / "app/static/display-extra.css").read_text()
        self.assertIn("SELECT id,alert_type,severity,title,message,source_id,status,triggered_at,resolved_at FROM alerts", display_data)
        self.assertIn("WHERE estate_id=%s AND status='open'", display_data)
        self.assertNotIn("alert_type='etna' AND triggered_at>=CURDATE()", display_data)
        self.assertIn("grouped=new Map", tv_js)
        self.assertIn("tvUrgentRotationIndex%rows.length", tv_js)
        self.assertIn("--tv-alert-ticker-seconds", tv_js)
        self.assertIn("tv-urgent-rail", tv_js)
        self.assertNotIn("tvUrgentFindingTimer=setInterval", tv_js)
        self.assertIn("grid-template-columns:repeat(3,minmax(0,1fr))", tv_css)
        self.assertIn("RECENT EVENT", tv_js)
        self.assertIn("'TODAY'", tv_js)

    def test_tv_pressure_shows_freshness_lead_risk_and_progression(self) -> None:
        tv_js = (ROOT / "app/static/display.js").read_text()
        tv_css = (ROOT / "app/static/display-extra.css").read_text()
        self.assertIn("LEAD SCREENING RISK", tv_js)
        self.assertIn("LAST SCREENING · STALE DATA", tv_js)
        self.assertIn("suggested_action", tv_js)
        self.assertIn("No recent scouting evidence", tv_js)
        self.assertIn("tv-risk-gauge", tv_css)
        self.assertNotIn("Agronomist and Enologist review pending", tv_js)
        self.assertNotIn("Sebastian review pending", tv_js)
        self.assertIn("tv-pressure-grid", tv_css)
        self.assertIn("tv-pressure-roll.rising", tv_css)
        self.assertIn('.screen[data-screen="2"].active{display:flex', tv_css)
        self.assertIn("@media(max-height:800px)", tv_css)
        self.assertIn("urgent-earthquake", tv_css)
        self.assertIn("urgent-etna", tv_css)
