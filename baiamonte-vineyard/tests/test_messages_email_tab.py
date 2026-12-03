from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_dedicated_email_page_mounts_and_loads_the_complete_gmail_panel():
    html = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
    messaging = (ROOT / "app/static/assets/messaging.js").read_text(encoding="utf-8")

    assert 'data-view="mail" data-admin' in html
    assert 'id="view-mail"' in html
    assert 'id="mailPageMount"' in html
    assert 'id="mailInboxSummary"' in html
    assert 'id="mailNewBanner"' in html
    assert 'id="openUnreadMail"' in html
    assert "mount.append(gmail)" in messaging
    assert "renderMailboxSummary" in messaging
    assert "unread_total" in (ROOT / "app/mailbox.py").read_text(encoding="utf-8")
    assert "function setupMailPage()" in messaging
    assert "if(view==='mail')" in (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    dashboard = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    assert "channel==='gmail'?'mail':'whatsapp'" in dashboard


def test_mail_dialog_controls_bind_from_the_feature_and_startup_paths():
    messaging = (ROOT / "app/static/assets/messaging.js").read_text(encoding="utf-8")
    app = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
    bootstrap = (ROOT / "app/static/bootstrap.js").read_text(encoding="utf-8")

    assert "function bindMailDialog()" in messaging
    assert "dialog.dataset.mailBound==='1'" in messaging
    assert "setupMailPage(){bindMailDialog();" in messaging
    assert "bindMailDialog();const dialog=$('mailDialog')" in messaging
    assert "if(!dialog.open)dialog.showModal()" in messaging
    assert "if(typeof bindMailDialog==='function')bindMailDialog();" in app
    assert "if (typeof bindCommunications === 'function') bindCommunications();" in bootstrap


def test_mail_close_is_native_and_stays_outside_the_scrolling_message():
    html = (ROOT / "app/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "app/static/control-center.css").read_text(encoding="utf-8")
    messaging = (ROOT / "app/static/assets/messaging.js").read_text(encoding="utf-8")
    markup = html.split('<dialog id="mailDialog"', 1)[1].split("</dialog>", 1)[0]
    assert '<form method="dialog" class="mail-close-form"><button type="submit"' in markup
    assert markup.index("data-close-mail") < markup.index('class="mail-dialog-scroll"') < markup.index('id="mailDetail"')
    assert "grid-template-rows:auto minmax(0,1fr)" in css
    assert "if(generation!==mailOpenGeneration)return" in messaging
    assert "if(state.openMail===opened&&$('mailDialog').open)" in messaging
