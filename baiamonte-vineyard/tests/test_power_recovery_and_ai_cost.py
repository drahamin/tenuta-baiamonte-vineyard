import unittest
from pathlib import Path
from tests.source_helpers import backend_source


ROOT = Path(__file__).resolve().parents[1]


class PowerRecoveryAndAiCostTests(unittest.TestCase):
    def test_power_recovery_is_deduplicated_and_planned_restarts_are_ignored(self):
        intelligence = (ROOT / "app" / "intelligence.py").read_text()
        main = backend_source(ROOT)
        self.assertIn('POWER_RECOVERY_GAP_SECONDS = 180', intelligence)
        self.assertIn('"graceful_stop": True', intelligence)
        self.assertIn('"graceful_stop": False', intelligence)
        self.assertIn('"power-recovery:" + last_seen', intelligence)
        self.assertIn('create_alert_once(\n            "power_recovery"', intelligence)
        self.assertIn('resolve_condition_alert("power_recovery")', intelligence)
        self.assertIn('resolve_expired_condition_alerts("power_recovery", 60)', intelligence)
        self.assertIn('mark_power_monitor_stopped()', main)
        self.assertIn('power_continuity_heartbeat(startup=True)', main)
        self.assertIn('asyncio.create_task(power_continuity_loop())', main)
        self.assertIn('and not startup', intelligence)
        self.assertIn('restart_gap_suppressed', intelligence)
        self.assertIn('if startup:\n        # A new process session', intelligence)
        self.assertNotIn('power_continuity_heartbeat()\n        except Exception', intelligence.split('async def integration_loop()', 1)[1])

    def test_power_recovery_defaults_to_email_and_manager_whatsapp(self):
        intelligence = (ROOT / "app" / "intelligence.py").read_text()
        main = backend_source(ROOT)
        self.assertIn('power_recovery = alert_type == "power_recovery"', intelligence)
        self.assertIn('settings.gmail_address if power_recovery', intelligence)
        self.assertIn('contact.get("assistant") or "").casefold() == "manager"', intelligence)
        self.assertIn('"power_recovery": "System monitoring restored"', main)

    def test_ai_cost_control_includes_today_and_compact_efficiency_detail(self):
        usage = (ROOT / "app" / "ai_usage.py").read_text()
        javascript = (ROOT / "app" / "static" / "app.js").read_text()
        css = (ROOT / "app" / "static" / "app.css").read_text()
        self.assertIn('"today": today', usage)
        self.assertIn('DATE_ADD(CURDATE(),INTERVAL 1 DAY)', usage)
        self.assertIn('<span>Today</span>', javascript)
        self.assertIn('<span>Efficiency</span>', javascript)
        self.assertIn('repeat(4,minmax(0,1fr))', css)
        self.assertIn('minimumFractionDigits:2,maximumFractionDigits:2', javascript)

    def test_ai_credit_recovery_is_checked_without_inventing_a_balance(self):
        intelligence = (ROOT / "app" / "intelligence.py").read_text()
        usage = (ROOT / "app" / "ai_usage.py").read_text()
        main = backend_source(ROOT)
        javascript = (ROOT / "app" / "static" / "assets" / "operations-enhancements.js").read_text()
        index = (ROOT / "app" / "static" / "index.html").read_text()
        self.assertIn("def check_openai_service()", intelligence)
        self.assertIn('"input": "Reply only with OK."', intelligence)
        self.assertIn('"max_output_tokens": 16', intelligence)
        self.assertIn('record_ai_usage("credit_check", result)', intelligence)
        self.assertIn('/api/v1/admin/ai-credit-check', main)
        self.assertIn('balance_available_via_api": False', usage)
        self.assertIn('status = "not_configured"', usage)
        self.assertIn('status = "unverified"', usage)
        self.assertIn('last_verified_at', usage)
        self.assertIn("integration_name='openai-api'", usage)
        self.assertIn('"detail": detail', usage)
        self.assertIn('"last_checked_at": last_checked_at', usage)
        self.assertIn('View provider balance', index)
        self.assertIn('Check provider again', index)
        self.assertIn('cannot reset or add provider credits', index)
        self.assertIn('120000', javascript)
        self.assertIn('if(aiCreditRecheckTimer)return', javascript)
        self.assertNotIn('clearTimeout(aiCreditRecheckTimer);if(blocked)', javascript)
        self.assertIn('service.detail||messages[state]', javascript)

    def test_ai_effort_and_speed_are_saved_and_applied_to_responses(self):
        usage = (ROOT / "app" / "ai_usage.py").read_text()
        intelligence = (ROOT / "app" / "intelligence.py").read_text()
        main = backend_source(ROOT)
        javascript = (ROOT / "app" / "static" / "assets" / "operations-enhancements.js").read_text()
        index = (ROOT / "app" / "static" / "index.html").read_text()
        self.assertIn('AI_SPEED_TIERS = {"economy": "flex", "standard": "default", "fast": "priority"}', usage)
        self.assertIn('"reasoning": {"effort": profile["effort"]}', usage)
        self.assertIn('def _openai_response_body(', intelligence)
        self.assertIn('/api/v1/admin/ai-profile', main)
        self.assertIn('adminAiProfileForm', index)
        self.assertIn("profileForm.elements.effort.value", javascript)
        self.assertIn("profileForm.elements.speed.value", javascript)

    def test_actionable_ai_failures_alert_and_clear_after_success(self):
        intelligence = (ROOT / "app" / "intelligence.py").read_text()
        main = backend_source(ROOT)
        self.assertIn('"quota", "billing", "credit", "insufficient_quota"', intelligence)
        self.assertIn('"maximum context", "context length", "too many tokens", "token limit"', intelligence)
        self.assertIn('upsert_condition_alert(\n        "ai_service", "critical"', intelligence)
        self.assertIn('resolve_condition_alert("ai_service")', intelligence)
        self.assertIn("integration_name='openai-api'", intelligence)
        self.assertIn("'api_request','processed'", intelligence)
        self.assertIn('"recovered": recovering', intelligence)
        self.assertIn('"ai_service": "AI service & API quota"', main)

    def test_today_error_tooltip_is_bounded_and_routes_to_recovery(self):
        javascript = (ROOT / "app" / "static" / "app.js").read_text()
        self.assertIn("open Admin → Control for the complete recovery list", javascript)
        self.assertIn("String(allDetails[0]||'').slice(0,180)", javascript)


if __name__ == "__main__":
    unittest.main()
