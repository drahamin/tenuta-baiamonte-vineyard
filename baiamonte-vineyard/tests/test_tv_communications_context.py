from app import display_data


def test_channel_status_is_based_on_recorded_jobs_and_does_not_claim_freshness(monkeypatch):
    queries = []

    def fetch(sql, _args):
        queries.append(sql)
        if "FROM integration_events " in sql and sql.startswith("SELECT integration_name"):
            return [
                {"integration_name": "gmail-intake", "status": "processed", "event_type": "scheduled_sync"},
                {"integration_name": "whatsapp-system", "status": "failed", "event_type": "scheduled_sync"},
            ]
        return []

    monkeypatch.setattr(display_data, "fetch_all", fetch)
    monkeypatch.setattr(display_data, "estate_id", lambda: "estate")
    result = display_data.communications_display_payload(settings=object())
    channels = {channel["code"]: channel for channel in result["channels"]}
    assert channels["gmail"]["state"] == "amber"
    assert channels["whatsapp"]["state"] == "red"
    assert channels["imessage"]["short_value"] == "Unverified"
    assert channels["personal_whatsapp"]["short_value"] == "Unverified"
    assert all("'imessage','codex'" in sql for sql in queries[:3])
    assert all(not any(key in sql for key in ("sender_name", "ai_summary", "error_message")) for sql in queries)
