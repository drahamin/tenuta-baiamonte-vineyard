from pathlib import Path
import unittest

from app.domains.payroll import consolidate_labor_people
from tests.source_helpers import backend_source, frontend_source


ROOT = Path(__file__).resolve().parents[1]


class AdminPeopleLaborTests(unittest.TestCase):
    def test_giancarlo_and_carmela_do_not_share_surname_identity_matching(self):
        source = backend_source(ROOT)
        intelligence = (ROOT / "app" / "intelligence.py").read_text(encoding="utf-8")
        self.assertIn('"name_aliases": ("giancarlo", "giancarlo pafumi")', source)
        self.assertIn('"name_aliases": ("carmela", "carmella", "carmela pafumi")', source)
        self.assertNotIn('("giancarlo", "pafumi", "pefumi")', source)
        self.assertNotIn('("giancarlo", "pafumi", "pefumi")', intelligence)
        self.assertIn("LOWER(TRIM(person_or_crew)) = %s", source)
        self.assertNotIn("LOWER(person_or_crew) LIKE %s", source)

    def test_labor_endpoint_supports_fixed_jobs_and_expenses(self):
        quick_entry = (ROOT / "app" / "quick_entry.py").read_text(encoding="utf-8")
        self.assertIn('"expense_amount_eur"', quick_entry)
        self.assertIn('"expense_category"', quick_entry)
        self.assertIn('"expense_notes"', quick_entry)
        self.assertIn('"manual_job"', quick_entry)
        self.assertIn('"water_delivery"', quick_entry)
        self.assertIn('"contractor_job"', quick_entry)

    def test_invalid_labor_record_can_be_converted_to_one_multi_job_invoice(self):
        source = (ROOT / "app" / "domains" / "payroll.py").read_text(encoding="utf-8")
        route_source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn('lines = payload.get("job_lines")', source)
        self.assertIn('"kind": "contractor_job_lines"', source)
        self.assertIn('"work_category": "one_off_charge"', source)
        self.assertIn("normalize_contractor_job_lines(payload)", route_source)
        self.assertIn("Jobs billed in this record", javascript)
        self.assertIn("data-add-job-line", javascript)
        self.assertIn("laborJobLines", javascript)
        self.assertIn(".labor-job-line", css)

    def test_admin_correction_updates_exact_record_and_explicitly_releases_verification(self):
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        self.assertIn("SELECT id record_id,work_date", source)
        self.assertIn('String(row.id)===String(day.record_id)', javascript)
        self.assertIn("Date needs correction", javascript)
        self.assertIn('resolve_verification = payload.get("resolve_verification") is True', source)
        self.assertIn('values["payment_status"] = "unpaid"', source)
        self.assertIn('"reconcile_payment_status" if reconcile_payment_status else "correct"', source)
        self.assertIn('name="resolve_verification"', javascript)

    def test_admin_correction_can_set_an_audited_payment_due_date(self):
        source = (ROOT / "app" / "domains" / "payroll_admin_routes.py").read_text(encoding="utf-8")
        self.assertIn('"expense_notes", "pay_due_date"', source)
        self.assertIn('date.fromisoformat(str(values["pay_due_date"])).isoformat()', source)
        self.assertIn('"Use a valid payment due date"', source)

    def test_admin_can_reconcile_payment_status_from_the_payment_ledger(self):
        source = (ROOT / "app" / "domains" / "payroll_admin_routes.py").read_text(encoding="utf-8")
        self.assertIn('reconcile_payment_status = payload.get("reconcile_payment_status") is True', source)
        self.assertIn('MAX(payment_date) last_payment_date', source)
        self.assertIn('"paid" if completed else "part_paid" if amount_paid > 0 else "unpaid"', source)
        self.assertIn('audit(cursor, action, "labor", record_id', source)
        self.assertIn('@router.get("/labor/{record_id}/payments"', source)
        self.assertIn('@router.post("/labor-payments/{payment_id}/void"', source)
        self.assertIn('audit(cursor, "void_payment", "labor_payment", payment_id', source)
        self.assertIn('remaining_paid_eur', source)

    def test_finance_shows_labor_balances_and_inventory_snapshot_age(self):
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        javascript = frontend_source(ROOT)
        quick_entry = (ROOT / "app" / "quick_entry.py").read_text(encoding="utf-8")
        finance = (ROOT / "app" / "domains" / "finance.py").read_text(encoding="utf-8")
        register = (ROOT / "app" / "domains" / "register.py").read_text(encoding="utf-8")
        self.assertIn('id="openPayroll"', html)
        self.assertIn('class="finance-payroll-column"', html)
        self.assertIn('Fatture in Cloud stock minus unposted local sales', html)
        self.assertIn('id="financeInventorySnapshots"', html)
        self.assertIn('const payrollGroups=new Map()', javascript)
        self.assertIn('function renderCurrentFinanceInventory', javascript)
        self.assertIn('live Fatture stock', javascript)
        self.assertIn('def current_inventory()', register)
        self.assertIn('"inventory": synchronized_inventory or inventory_snapshots', finance)
        self.assertIn('"inventory_snapshots": inventory_snapshots', finance)
        self.assertIn('if record_type == "inventory_count":', quick_entry)
        self.assertIn('ON DUPLICATE KEY UPDATE {updates}', quick_entry)
        self.assertIn('SELECT id FROM inventory_snapshots', quick_entry)

    def test_admin_can_delete_one_labor_record_with_audit_history(self):
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn('@router.delete("/labor/{record_id}"', source)
        self.assertIn('audit(cursor, "delete", "labor", record_id', source)
        self.assertIn('DELETE FROM labor_entries WHERE id=%s AND estate_id=%s', source)
        self.assertIn("data-delete-labor", javascript)
        self.assertIn("Its prior contents remain in the administrator audit log", javascript)
        self.assertIn(".labor-correction-actions", css)

    def test_labor_correction_dialog_fits_and_scrolls_on_tablets(self):
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn("#recordDialog:has(.labor-correction-form)", css)
        self.assertIn("grid-template-rows:auto minmax(0,1fr) auto", css)
        self.assertIn("#recordDialogList{min-width:0;min-height:0;overflow:auto", css)
        self.assertIn(".labor-correction-actions{position:sticky", css)

    def test_approved_worker_cards_use_a_compact_responsive_grid(self):
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn("#adminLaborPeople.labor-reconciliation", css)
        self.assertIn("repeat(auto-fit,minmax(min(100%,300px),1fr))", css)
        self.assertIn(".labor-person-card .labor-days{max-height:260px;overflow:auto", css)

    def test_admin_people_and_labor_surfaces_are_present(self) -> None:
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        javascript = frontend_source(ROOT)
        self.assertIn('id="adminPeopleDirectory"', html)
        self.assertIn('id="personDialog"', html)
        self.assertIn('data-admin-labor-log', html)
        self.assertIn('id="adminTimesheetReviews"', html)
        self.assertIn('data-admin-view="inbox"', html)
        self.assertIn("people_directory", javascript)
        self.assertIn("uses / 30d", javascript)
        self.assertIn("saved?", javascript)
        self.assertIn("openAdminPerson", javascript)
        self.assertIn("openAdminLaborLog", javascript)
        self.assertIn("Daily history", javascript)
        self.assertIn("Approve ${esc(worker||'employee')} only", javascript)
        self.assertIn("Check presence", javascript)
        self.assertIn("openLaborCorrection", javascript)
        self.assertIn("openMonthlyLaborEntry", javascript)
        monthly_handler = javascript.split("function openMonthlyLaborEntry", 1)[1].split("\n", 1)[0]
        self.assertIn("monthly-labor-inline", monthly_handler)
        self.assertIn("data-month-choice", monthly_handler)
        self.assertNotIn("document.body.appendChild", monthly_handler)
        self.assertNotIn("monthly-labor-sheet-open", monthly_handler)
        self.assertNotIn("showModal", monthly_handler)
        self.assertIn("openLaborHistories", javascript)
        self.assertIn("baiamonte-timesheet-drafts", javascript)
        self.assertIn("hasTimesheetDrafts()", javascript)
        self.assertIn("Identity & rights profile", javascript)
        self.assertIn("Register / Cashier", javascript)
        self.assertIn("Track for hourly labor", javascript)

    def test_each_person_card_has_private_ivr_stats_and_configuration(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        self.assertIn('"whatsapp_ivr": _person_whatsapp_ivr', source)
        self.assertIn('/api/v1/admin/people/{person_entity:path}/whatsapp-ivr', source)
        self.assertIn("ivr_route_learning", source)
        self.assertIn("structured_submission_pending", source)
        self.assertIn("WhatsApp field IVR", javascript)
        self.assertIn("Automatic learning", javascript)
        self.assertIn("Personalized menu shortcuts", javascript)
        self.assertIn("AI for open-ended questions", javascript)
        self.assertIn("Match is recommended: text receives text; voice receives voice.", javascript)
        self.assertIn("Conversation text is not shown", javascript)
        self.assertIn("person-ivr-summary", javascript)
        self.assertIn("ivr_learning_min_completed", javascript)


    def test_admin_backend_returns_full_named_labor_history(self) -> None:
        source = backend_source(ROOT)
        self.assertIn('"people_directory": people_directory', source)
        self.assertIn('"years": years', source)
        self.assertIn('"entries": entries', source)
        self.assertIn('"labor_history": all_labor_entries', source)
        self.assertIn('"unassigned_labor": unassigned_labor', source)
        self.assertIn('"timesheet_reviews": timesheet_reviews', source)
        self.assertIn('/timesheets/{record_id}/approve', source)
        self.assertIn('/timesheets/{record_id}/presence', source)
        self.assertIn('/labor/{record_id}', source)
        self.assertIn('/labor/monthly', source)
        self.assertIn('Monthly total {month_text}', source)
        self.assertIn('"presence_evidence": presence', source)
        self.assertIn('person.giancarlo', source)
        self.assertIn('device_tracker.luca_iphone', source)
        self.assertIn('home_assistant_people()', source)
        self.assertIn('/api/v1/admin/people/{person_entity:path}/profile', source)
        self.assertIn('"reporter": item.get("sender_name")', source)
        self.assertNotIn("CURDATE()-INTERVAL 62 DAY", source)
        self.assertIn("ORDER BY work_date DESC,id DESC LIMIT 1000", source)

    def test_year_round_and_seasonal_labor_are_classified(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('"pay_model": "year_round_hourly"', source)
        self.assertGreaterEqual(source.count('"pay_model": "seasonal_hourly"'), 5)
        for name in ("Carmela Pafumi", "Mattia", "Nunzio", "Unidentified part-time worker 1", "Unidentified part-time worker 2"):
            self.assertIn(f'"name": "{name}"', source)
        self.assertIn("YEAR-ROUND HOURLY", javascript)
        self.assertIn("SEASONAL HOURLY", javascript)
        self.assertIn("Time & timesheet control", html)

    def test_person_detail_dialog_is_responsive_and_compact(self) -> None:
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn("person-summary-grid", javascript)
        self.assertIn("person-technical-details", javascript)
        self.assertIn("#personDialog{width:min(760px,calc(100vw - 24px))", css)
        self.assertIn("max-height:90vh;overflow:auto", css)
        self.assertIn("position:sticky", css)
        self.assertIn("overflow-x:hidden", css)
        self.assertIn("person-access-card", css)

    def test_people_location_uses_person_authority_and_loads_map_on_demand(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        self.assertIn("location_item = person_item if valid_location(person_item)", source)
        self.assertIn('"location_source_entity": location_source_entity', source)
        self.assertIn("async function renderAdminPersonLocationMap", javascript)
        self.assertIn("await ensureLeaflet()", javascript)
        self.assertIn("person.location_source_entity||person.person_entity", javascript)

    def test_user_tracking_map_shows_current_positions_without_zone_or_history_drift(self) -> None:
        dashboard = (ROOT / "dashboards" / "admin.yaml").read_text(encoding="utf-8")
        tracking = dashboard.split("title: User Tracking", 1)[1]
        self.assertIn("fit_zones: false", tracking)
        self.assertIn("hours_to_show: 0", tracking)
        self.assertIn("person.carmela_pafumi", tracking)
        self.assertIn("person.nunzio_testa", tracking)

    def test_people_refresh_is_visible_strict_and_preserves_existing_data(self) -> None:
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn('data-admin-refresh="people"', html)
        self.assertIn("async function refreshAdminControl", javascript)
        self.assertIn("const previous=state.adminControl", javascript)
        self.assertIn("state.adminControl=previous", javascript)
        self.assertIn("Home Assistant ${count===1?'person':'people'} refreshed", javascript)
        self.assertIn("Refresh failed:", javascript)
        self.assertIn("#view-admin-people,#view-admin-labor{width:100%", css)
        self.assertIn("@media(max-width:480px){.people-directory{grid-template-columns:1fr}", css)

    def test_person_access_levels_do_not_expand_finance(self) -> None:
        source = backend_source(ROOT)
        self.assertIn('profile_access_level(username)', source)
        self.assertIn('level in {"admin", "operations"}', source)
        self.assertIn('"finance": normalized in finance_usernames(settings)', source)
        self.assertNotIn('level == "admin" or normalized in finance_usernames', source)

    def test_home_assistant_people_and_timesheet_workers_stay_linked(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        self.assertIn('attributes.get("friendly_name")', source)
        self.assertIn('spec["ha_person_synced"] = bool(ha_person)', source)
        self.assertIn("_match_home_assistant_person", source)
        self.assertIn('"ha_user_id": ha_attributes.get("user_id")', source)
        self.assertIn('attributes.get("friendly_name") or profile.get("name")', source)
        self.assertIn('"name": "Carmela Pafumi"', source)
        self.assertIn('timesheetWorkerOptions', javascript)
        self.assertIn('name="timesheet_worker"', javascript)
        self.assertIn('data-timesheet-worker-label', javascript)
        self.assertIn("current_home_assistant_presence(person_item)", source)
        self.assertIn("current_home_assistant_presence(gps_item)", source)
        self.assertIn("resolve_timesheet_presence_entities", source)

    def test_local_only_service_accounts_are_excluded_from_admin_people(self) -> None:
        source = backend_source(ROOT)
        self.assertIn("home_assistant_local_only_user_ids", source)
        self.assertIn("not in local_only_user_ids", source)
        intelligence = (ROOT / "app" / "intelligence.py").read_text(encoding="utf-8")
        self.assertIn('"type": "config/auth/list"', intelligence)
        self.assertIn('bool(user.get("local_only"))', intelligence)

    def test_stale_phone_location_does_not_assert_on_site_presence(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        self.assertIn("source_is_stale", source)
        self.assertIn("gps_is_fresh", source)
        self.assertIn('"presence_note": "Location update is stale; presence is not asserted."', source)
        self.assertIn("person?.presence_note", javascript)

    def test_home_assistant_full_name_replaces_seeded_short_worker_once(self) -> None:
        source = backend_source(ROOT)
        self.assertIn("def consolidate_labor_people", source)
        self.assertIn('raw_key.startswith(f"{normalized_key}_")', source)
        self.assertIn('existing["name"] = person.get("name")', source)
        self.assertIn("canonical_labor_keys", source)

    def test_payroll_identity_merge_keeps_ha_full_names_and_history_aliases(self) -> None:
        people = [
            {
                "key": "luca", "name": "Luca Schiliro Cognato",
                "name_aliases": ("luca", "schiliro", "cognato"),
                "pay_model": "year_round_hourly",
            },
            {
                "key": "nunzio", "name": "Nunzio",
                "name_aliases": ("nunzio",), "pay_model": "seasonal_hourly",
            },
            {
                "key": "nunzio_testa", "name": "Nunzio Testa",
                "person_entity": "person.nunzio_testa", "ha_person_synced": True,
                "name_aliases": ("nunzio testa", "nunzio", "testa"),
            },
        ]
        merged = consolidate_labor_people(people, {"luca", "nunzio"})
        self.assertEqual([person["key"] for person in merged], ["luca", "nunzio"])
        luca = merged[0]
        nunzio = merged[1]
        self.assertIn("luca schiliro cognato", luca["name_aliases"])
        self.assertEqual(nunzio["name"], "Nunzio Testa")
        self.assertEqual(nunzio["person_entity"], "person.nunzio_testa")
        self.assertTrue(nunzio["ha_person_synced"])
        self.assertIn("nunzio", nunzio["name_aliases"])
        self.assertIn("nunzio testa", nunzio["name_aliases"])

    def test_unidentified_workers_can_be_assigned_without_losing_history(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        self.assertIn('/labor/reassign-worker', source)
        self.assertIn('Unidentified part-time worker', source)
        self.assertIn('Identify worker', javascript)
        self.assertIn('records assigned to', javascript)
        self.assertIn('data-labor-person="${esc(person.key)}"', javascript)
        self.assertIn('people.find(item=>String(item.key)===String(card.dataset.laborPerson))', javascript)
        self.assertIn('person.identified===false', javascript)
        self.assertNotIn('const person=people[index]', javascript)

    def test_identified_payroll_worker_can_be_linked_after_ha_person_exists(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        self.assertIn("def labor_identity_links", source)
        self.assertIn("setting_key='labor_identity_links'", source)
        self.assertIn('/labor-identities/{worker_key}/home-assistant-person', source)
        self.assertIn('Choose an existing Home Assistant Person', source)
        self.assertIn('"labor_identity_links": labor_identity_links', source)
        self.assertIn('function openLaborIdentityLink(person)', javascript)
        self.assertIn("person.identified===true&&!person.home_assistant_linked", javascript)
        self.assertIn('Link Home Assistant', javascript)
        self.assertIn('Existing labor, approvals, and payments remain unchanged.', javascript)

    def test_timesheet_reimbursements_remain_separate_and_enter_payment_queue(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn("def _normalize_timesheet_expenses", source)
        self.assertIn('"reimbursable_expenses": expenses', source)
        self.assertIn("'reimbursable_expense'", source)
        self.assertIn("'approved','unpaid'", source)
        self.assertIn("worker_accounts(settings)", source)
        self.assertIn("data-add-expense", javascript)
        self.assertIn("data-expense-row", javascript)
        self.assertIn("expenses_inserted", javascript)
        self.assertIn(".timesheet-reimbursements", css)
        self.assertIn(".expense-row", css)

    def test_timesheets_support_month_totals_and_an_audited_pay_step(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn('name="timesheet_period"', javascript)
        self.assertIn('Month total', javascript)
        self.assertIn('data-timesheet-grand-total', javascript)
        self.assertIn('Total payable:', javascript)
        self.assertIn('name="month_number"', javascript)
        self.assertIn('name="month_year"', javascript)
        self.assertNotIn('type="month"', javascript)
        self.assertIn('name="timesheet_month_part"', javascript)
        self.assertIn('name="timesheet_year_part"', javascript)
        self.assertIn('Mark paid', javascript)
        self.assertIn('data-worker-pay', javascript)
        self.assertIn("work_category = \"monthly_total\"", source)
        self.assertIn("payment_status IN ('unpaid','unknown','part_paid')", source)
        self.assertIn("worker_payment_holds", source)
        self.assertIn("Verification holds", javascript)
        self.assertIn(".timesheet-grand-total", css)

    def test_inbound_timesheets_remain_one_payment_block(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        self.assertIn("def worker_payment_batch_key", source)
        self.assertIn('/labor-payment-batches/pay', source)
        self.assertIn('mark_paid_batch', source)
        self.assertIn('groupWorkerPaymentQueue', javascript)
        self.assertIn('Mark block paid', javascript)
        self.assertIn('Included records', javascript)
        self.assertIn('data-worker-payment-ids', javascript)
        self.assertIn('.worker-payment-batch', css)

    def test_system_documentation_reports_exact_social_and_mac_requirements(self) -> None:
        source = backend_source(ROOT)
        self.assertIn('"name": "Mac / Codex intake"', source)
        self.assertIn("_configured(settings.api_key) or _configured(settings.mcp_server_token)", source)
        self.assertIn('"name": "Facebook"', source)
        self.assertIn("meta_page_access_token or settings.whatsapp_access_token", source)
        self.assertIn("facebook_page_id", source)
        self.assertIn('"name": "Instagram"', source)
        self.assertIn("instagram_business_account_id", source)

    def test_labor_invoices_accept_multiple_audited_payments(self) -> None:
        source = backend_source(ROOT)
        javascript = frontend_source(ROOT)
        css = (ROOT / "app" / "static" / "app.css").read_text(encoding="utf-8")
        migration = (ROOT / "db" / "migrations" / "040_labor_invoice_payments.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS labor_invoice_payments", migration)
        self.assertIn("'part_paid'", migration)
        self.assertIn('payment_type ENUM(\'deposit\',\'payment\')', migration)
        self.assertIn('audit(cursor, "record_payment"', source)
        self.assertIn('"part_paid"', source)
        self.assertIn("workerPaymentControls", javascript)
        self.assertIn("Add payment or deposit", javascript)
        self.assertIn("Payment history", javascript)
        self.assertIn("balance_due_eur", javascript)
        self.assertIn(".worker-payment-progress", css)

    def test_paid_invoices_have_a_durable_ledger_and_cannot_reappear(self) -> None:
        source = backend_source(ROOT)
        payroll = (ROOT / "app" / "domains" / "payroll.py").read_text(encoding="utf-8")
        migration = (ROOT / "db" / "migrations" / "047_backfill_paid_labor_ledger.sql").read_text(encoding="utf-8")
        self.assertIn("MIGRATED-PAID-STATUS", migration)
        self.assertIn("paid.amount_paid>=ROUND", migration)
        self.assertIn("INSERT INTO labor_invoice_payments", source)
        self.assertIn("The complete approved payment block was not persisted", source)
        self.assertIn('"payment_integrity": payment_integrity', source)
        self.assertIn("The invoice payment status was not persisted", payroll)
        self.assertIn("reconcile_paid", payroll)

    def test_approved_worker_cards_sort_by_year_hours_descending(self) -> None:
        javascript = frontend_source(ROOT)
        self.assertIn("Number(b.totals?.year_hours||0)-Number(a.totals?.year_hours||0)", javascript)

    def test_payment_form_is_not_replaced_while_being_edited(self) -> None:
        javascript = frontend_source(ROOT)
        self.assertIn("function hasActiveWorkerPaymentEntry()", javascript)
        self.assertIn("form.contains(document.activeElement)", javascript)
        self.assertIn("!hasActiveWorkerPaymentEntry()", javascript)


def test_people_card_uses_fresh_verified_phone_when_person_source_is_old(monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app import main
    from app.domains import display_presence, security

    now = datetime.now(timezone.utc)
    old = (now - timedelta(hours=18)).isoformat()
    fresh = (now - timedelta(minutes=1)).isoformat()
    person = "person.example"
    linked = "device_tracker.linked"
    selected = "device_tracker.selected"
    spec = {"key": "example", "person_entity": person, "gps_entity": linked}
    phone = {"entity_id": linked, "state": "not_home", "last_updated": fresh,
             "attributes": {"source_type": "gps", "latitude": 40, "longitude": 10, "gps_accuracy": 10}}
    states = {
        person: {"state": "not_home", "last_updated": fresh, "attributes":
                 {"source": selected, "latitude": 42, "longitude": 12}},
        selected: {"entity_id": selected, "state": "not_home", "last_updated": old,
                   "attributes": {"source_type": "gps", "latitude": 42, "longitude": 12, "gps_accuracy": 10}},
        linked: phone,
    }

    monkeypatch.setattr(security, "_review_phone_targets", lambda: {})
    monkeypatch.setattr(display_presence, "_configured_phone_trackers", lambda *_: {person: linked})
    directory = {}
    monkeypatch.setattr(main, "cached_home_assistant_directory", lambda: {"states": directory})
    monkeypatch.setattr(main, "_person_whatsapp_ivr", lambda *_: {})

    row = main._admin_people_directory([spec], states, set(), {})[0][0]
    assert (row["location_source_entity"], row["last_updated"], row["latitude"]) == (linked, fresh, 40)
    directory["sensor.uptime"] = {"state": (now - timedelta(minutes=3)).isoformat()}
    states[selected]["last_updated"] = fresh
    row = main._admin_people_directory([spec], states, set(), {})[0][0]
    assert row["location_unconfirmed_after_restart"]
    assert (row["presence"], row["last_updated"], row["latitude"]) == ("uncertain", None, None)

    directory.clear()
    states[selected]["last_updated"] = old
    phone["attributes"]["source_type"] = "router"
    row = main._admin_people_directory([spec], states, set(), {})[0][0]
    assert (row["location_source_entity"], row["last_updated"], row["latitude"]) == (selected, old, None)


def test_phone_refresh_does_not_accept_startup_report(monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app import intelligence
    from app.domains import dashboard_routes

    now = datetime.now(timezone.utc)
    started = now - timedelta(minutes=10)
    states = {
        "/states/sensor.uptime": {"state": started.isoformat()},
        "/states/device_tracker.example": {
            "state": "not_home",
            "last_updated": (started + timedelta(minutes=2)).isoformat(),
            "attributes": {"source_type": "gps", "latitude": 40, "longitude": 12, "gps_accuracy": 10},
        },
    }
    monkeypatch.setattr(intelligence, "_ha_get", states.get)

    assert dashboard_routes._people_phone_fix_time("device_tracker.example") is None
    states["/states/device_tracker.example"]["last_updated"] = now.isoformat()
    assert dashboard_routes._people_phone_fix_time("device_tracker.example") == now
