import json
import os
import re
import signal
import secrets
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

with open("/data/options.json", "r", encoding="utf-8") as handle:
    options = json.load(handle)

# The mobile session table is a separately approved additive action. Merely
# installing or restarting an image while the feature is off cannot create it.
approved_migrations = [
    "232_mobile_intake_source_drafts.sql",
    "233_mobile_intake_result_upgrade.sql",
    # Schema only: retired 235 is preserved for audit and never replayed.
    "236_enology_mlf_schema_only.sql",
    "237_separate_grecanico_demijohn_placements.sql",
    "238_enology_snapshot_retention_index.sql",
]
if options.get("mobile_site_session_schema_enabled") is True:
    approved_migrations.append("234_direct_mobile_sessions.sql")
os.environ["BAIAMONTE_MIGRATION_ALLOWLIST"] = ",".join(approved_migrations)

# entrypoint.py is installed at / while the application modules live in the
# image work directory. Add that directory explicitly before importing them.
sys.path.insert(0, "/opt/baiamonte")
from scripts.dashboard_manager import deploy_dashboards
from scripts.solar_dashboard_alignment import deploy_storage_camera_location_alignment, deploy_storage_garage_alignment, deploy_storage_solar_alignment
from scripts.garage_tv_rotation import assign_garage_camera, migrate_tv_camera_pages
from scripts.integration_manager import deploy_integrations, deploy_mobile_gateway_runtime
from app.fully_kiosk import ensure_installer


def ensure_new_defaults(values: dict) -> dict:
    """Backfill new options without replacing any saved credentials or choices."""
    defaults = {
        "tv_map_brightness_percent": 125,
        "tv_weather_zoom_level": 2,
        "tv_adsb_zoom_level": 0,
        "tv_ais_zoom_level": 0,
        "tv_adsb_target_size_percent": 115,
        "tv_ais_target_size_percent": 100,
        "tv_theme": "auto",
        "tv_controls_enabled": True,
        "tv_home_airport_enabled": True,
        "tv_home_airport_icao": "LICC",
        "full_refresh_minutes": 60,
        "prediction_sources_minutes": 180,
        "external_public_location_queries_enabled": False,
        "sentinel_public_processing_enabled": False,
        "mcp_allowed_hosts": "localhost:*,127.0.0.1:*,homeassistant.local:*,192.168.0.10:*",
        "cistern_camera_entity": "camera.cisterna",
        "cistern_camera_light_entity": "",
        "cistern_rtsp_url": "",
        "vineyard_north_rtsp_url": "",
        "cistern_level_ai_enabled": True,
        "cistern_level_initial_percent": 5.0,
        "etna_enabled": True,
        "etna_refresh_minutes": 5,
        "etna_webcam_codes": "Ecv,Emv,Ent,Env",
        "cellar_mode": "demo",
        "cellar_demo_tanks": "Fermenter 1|1200|Nerello Mascalese|fermentation|82|24.2|1.068|18.5|3.42,Fermenter 2|1200|Nerello Cappuccio|fermentation|76|23.6|1.074|19.8|3.38,Tank 3|750|Grecanico|settling|68|18.4|0.998|5.2|3.25,Tank 4|750|Carricante|aging|61|17.8|0.995|3.6|3.31",
        "cellar_temp_min_c": 8.0,
        "cellar_temp_max_c": 30.0,
        "cellar_level_min_pct": 5.0,
        "cellar_level_max_pct": 98.0,
        "cellar_ph_min": 2.8,
        "cellar_ph_max": 4.2,
        "cellar_density_min_sg": 0.98,
        "cellar_density_max_sg": 1.2,
        "manage_ha_dashboards": True,
        "remote_erp_enabled": False,
        "mobile_site_gateway_enabled": False,
        "mobile_site_session_schema_enabled": False,
        "mobile_site_identity_policy": "{}",
        "mobile_site_exchange_hmac_key": "",
        "mobile_site_session_audience": "com.cantinabaiamonte.vineyard",
        "mobile_site_session_ttl_seconds": 3600,
        "display_gateway_enabled": False,
        "display_gateway_origin_token": "",
        "display_gateway_public_host": "displays.rhmproxy.com",
        "remote_erp_url": "https://cantinabaiamonte.com/erp",
        "remote_erp_key_id": "baiamonte-vineyard-1",
        "remote_erp_hmac_key": "",
        "remote_erp_snapshot_minutes": 15,
        "remote_camera_enabled": False,
        "remote_camera_key_id": "baiamonte-camera-1",
        "remote_camera_hmac_key": "",
        "remote_camera_poll_seconds": 5,
        "system_whatsapp_enabled": True,
    }
    legacy_paypal_environment = str(values.get("paypal_environment") or "sandbox").casefold()
    if legacy_paypal_environment not in {"sandbox", "live"}:
        legacy_paypal_environment = "sandbox"
    defaults["paypal_us_environment"] = legacy_paypal_environment
    defaults["paypal_it_environment"] = legacy_paypal_environment
    paypal_migration_marker = "/data/.paypal_account_environments_migrated"
    migrate_paypal_environments = "paypal_environment" in values and not os.path.exists(paypal_migration_marker)
    cleaned = {key: value for key, value in values.items() if key != "paypal_environment"}
    if migrate_paypal_environments:
        cleaned["paypal_us_environment"] = legacy_paypal_environment
        cleaned["paypal_it_environment"] = legacy_paypal_environment
    missing = {key: value for key, value in defaults.items() if key not in cleaned}
    allowed_hosts = str(values.get("mcp_allowed_hosts") or defaults["mcp_allowed_hosts"])
    amendments = {}
    if "192.168.0.10:" not in allowed_hosts:
        amendments["mcp_allowed_hosts"] = allowed_hosts.rstrip(",") + ",192.168.0.10:*"
    if str(values.get("cistern_camera_entity") or "").strip() == "camera.192_168_0_54":
        amendments["cistern_camera_entity"] = "camera.cisterna"
    tv_cameras = str(values.get("tv_camera_entities") or "")
    migrated_tv_cameras = tv_cameras
    for retired, current in {
        "camera.gate_doorbell": "camera.gate_doorbell_2",
        "camera.driveway_entrance": "camera.front_yard",
        "camera.rear_entrance_path_360": "camera.top_vineyard_360",
        "camera.entrance_road": "camera.mid_vineyard_north",
    }.items():
        migrated_tv_cameras = re.sub(
            rf"(?<![\w.]){re.escape(retired)}(?![\w])",
            current,
            migrated_tv_cameras,
        )
    if migrated_tv_cameras != tv_cameras:
        amendments["tv_camera_entities"] = migrated_tv_cameras
    if not missing and not amendments and "paypal_environment" not in values:
        return values
    merged = {**cleaned, **missing, **amendments}
    token = os.environ.get("SUPERVISOR_TOKEN")
    if token:
        request = urllib.request.Request(
            "http://supervisor/addons/self/options",
            data=json.dumps({"options": merged}).encode("utf-8"),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15):
                pass
            if migrate_paypal_environments:
                with open(paypal_migration_marker, "w", encoding="utf-8") as marker:
                    marker.write(legacy_paypal_environment + "\n")
        except Exception:
            pass
    return merged


options = ensure_new_defaults(options)


deploy_mobile_gateway_runtime(options)

deploy_integrations()

if options.get("manage_ha_dashboards", True):
    deploy_dashboards()
    deploy_storage_solar_alignment(Path("/data"))
    deploy_storage_garage_alignment(Path("/data"))
    deploy_storage_camera_location_alignment(Path("/data"))

mapping = {
    "db_host": "DB_HOST",
    "db_port": "DB_PORT",
    "db_name": "DB_NAME",
    "db_user": "DB_USER",
    "db_password": "DB_PASSWORD",
    "api_key": "API_KEY",
    "public_feed_token": "PUBLIC_FEED_TOKEN",
    "public_publish_url": "PUBLIC_PUBLISH_URL",
    "public_publish_token": "PUBLIC_PUBLISH_TOKEN",
    "public_publish_minutes": "PUBLIC_PUBLISH_MINUTES",
    "mcp_server_token": "MCP_SERVER_TOKEN",
    "mcp_allow_writes": "MCP_ALLOW_WRITES",
    "mcp_allowed_hosts": "MCP_ALLOWED_HOSTS",
    "crew_entry_token": "CREW_ENTRY_TOKEN",
    "crew_default_name": "CREW_DEFAULT_NAME",
    "admin_usernames": "ADMIN_USERNAMES",
    "finance_usernames": "FINANCE_USERNAMES",
    "operations_usernames": "OPERATIONS_USERNAMES",
    "viewer_usernames": "VIEWER_USERNAMES",
    "worker_usernames": "WORKER_USERNAMES",
    "dedicated_worker_usernames": "DEDICATED_WORKER_USERNAMES",
    "openai_api_key": "OPENAI_API_KEY",
    "openai_model": "OPENAI_MODEL",
    "gmail_address": "GMAIL_ADDRESS",
    "gmail_app_password": "GMAIL_APP_PASSWORD",
    "gmail_folder": "GMAIL_FOLDER",
    "gmail_allowed_senders": "GMAIL_ALLOWED_SENDERS",
    "gmail_poll_minutes": "GMAIL_POLL_MINUTES",
    "full_refresh_minutes": "FULL_REFRESH_MINUTES",
    "cistern_camera_entity": "CISTERN_CAMERA_ENTITY",
    "cistern_camera_light_entity": "CISTERN_CAMERA_LIGHT_ENTITY",
    "cistern_rtsp_url": "CISTERN_RTSP_URL",
    "vineyard_north_rtsp_url": "VINEYARD_NORTH_RTSP_URL",
    "cistern_level_ai_enabled": "CISTERN_LEVEL_AI_ENABLED",
    "cistern_level_initial_percent": "CISTERN_LEVEL_INITIAL_PERCENT",
    "weather_history_url": "WEATHER_HISTORY_URL",
    "weather_sync_minutes": "WEATHER_SYNC_MINUTES",
    "prediction_sources_minutes": "PREDICTION_SOURCES_MINUTES",
    "external_public_location_queries_enabled": "EXTERNAL_PUBLIC_LOCATION_QUERIES_ENABLED",
    "sentinel_public_processing_enabled": "SENTINEL_PUBLIC_PROCESSING_ENABLED",
    "gw2000_entity_prefix": "GW2000_ENTITY_PREFIX",
    "whatsapp_verify_token": "WHATSAPP_VERIFY_TOKEN",
    "whatsapp_access_token": "WHATSAPP_ACCESS_TOKEN",
    "whatsapp_test_access_token": "WHATSAPP_TEST_ACCESS_TOKEN",
    "whatsapp_app_secret": "WHATSAPP_APP_SECRET",
    "whatsapp_phone_number_id": "WHATSAPP_PHONE_NUMBER_ID",
    "whatsapp_test_phone_number_id": "WHATSAPP_TEST_PHONE_NUMBER_ID",
    "whatsapp_test_display_phone_number": "WHATSAPP_TEST_DISPLAY_PHONE_NUMBER",
    "whatsapp_business_account_id": "WHATSAPP_BUSINESS_ACCOUNT_ID",
    "whatsapp_test_business_account_id": "WHATSAPP_TEST_BUSINESS_ACCOUNT_ID",
    "whatsapp_graph_api_version": "WHATSAPP_GRAPH_API_VERSION",
    "whatsapp_allowed_numbers": "WHATSAPP_ALLOWED_NUMBERS",
    "whatsapp_native_groups_enabled": "WHATSAPP_NATIVE_GROUPS_ENABLED",
    "system_whatsapp_enabled": "SYSTEM_WHATSAPP_ENABLED",
    "meta_page_access_token": "META_PAGE_ACCESS_TOKEN",
    "facebook_page_id": "FACEBOOK_PAGE_ID",
    "instagram_business_account_id": "INSTAGRAM_BUSINESS_ACCOUNT_ID",
    "ha_notifications_enabled": "HA_NOTIFICATIONS_ENABLED",
    "ha_notify_service": "HA_NOTIFY_SERVICE",
    "tv_time_zone": "TV_TIME_ZONE",
    "tv_cycle_seconds": "TV_CYCLE_SECONDS",
    "tv_refresh_seconds": "TV_REFRESH_SECONDS",
    "tv_camera_entities": "TV_CAMERA_ENTITIES",
    "tv_vineyard_camera_page_enabled": "TV_VINEYARD_CAMERA_PAGE_ENABLED",
    "tv_adsb_url": "TV_ADSB_URL",
    "tv_ais_url": "TV_AIS_URL",
    "tv_map_brightness_percent": "TV_MAP_BRIGHTNESS_PERCENT",
    "tv_weather_zoom_level": "TV_WEATHER_ZOOM_LEVEL",
    "tv_adsb_zoom_level": "TV_ADSB_ZOOM_LEVEL",
    "tv_ais_zoom_level": "TV_AIS_ZOOM_LEVEL",
    "tv_adsb_target_size_percent": "TV_ADSB_TARGET_SIZE_PERCENT",
    "tv_ais_target_size_percent": "TV_AIS_TARGET_SIZE_PERCENT",
    "tv_theme": "TV_THEME",
    "tv_controls_enabled": "TV_CONTROLS_ENABLED",
    "tv_home_airport_enabled": "TV_HOME_AIRPORT_ENABLED",
    "tv_home_airport_icao": "TV_HOME_AIRPORT_ICAO",
    "etna_enabled": "ETNA_ENABLED",
    "etna_refresh_minutes": "ETNA_REFRESH_MINUTES",
    "etna_webcam_codes": "ETNA_WEBCAM_CODES",
    "cellar_mode": "CELLAR_MODE",
    "cellar_demo_tanks": "CELLAR_DEMO_TANKS",
    "cellar_live_sensors": "CELLAR_LIVE_SENSORS",
    "cellar_label_public_origin": "CELLAR_LABEL_PUBLIC_ORIGIN",
    "cellar_label_enrollment_key": "CELLAR_LABEL_ENROLLMENT_KEY",
    "cellar_ipad_dashboard_url": "CELLAR_IPAD_DASHBOARD_URL",
    "cellar_temp_min_c": "CELLAR_TEMP_MIN_C",
    "cellar_temp_max_c": "CELLAR_TEMP_MAX_C",
    "cellar_level_min_pct": "CELLAR_LEVEL_MIN_PCT",
    "cellar_level_max_pct": "CELLAR_LEVEL_MAX_PCT",
    "cellar_ph_min": "CELLAR_PH_MIN",
    "cellar_ph_max": "CELLAR_PH_MAX",
    "cellar_density_min_sg": "CELLAR_DENSITY_MIN_SG",
    "cellar_density_max_sg": "CELLAR_DENSITY_MAX_SG",
    "planning_calendar_entities": "PLANNING_CALENDAR_ENTITIES",
    "planning_todo_entities": "PLANNING_TODO_ENTITIES",
    "planning_sync_minutes": "PLANNING_SYNC_MINUTES",
    "network_equipment_entities": "NETWORK_EQUIPMENT_ENTITIES",
    "fattureincloud_token": "FATTUREINCLOUD_TOKEN",
    "fattureincloud_company_id": "FATTUREINCLOUD_COMPANY_ID",
    "fattureincloud_sync_years": "FATTUREINCLOUD_SYNC_YEARS",
    "fattureincloud_sync_minutes": "FATTUREINCLOUD_SYNC_MINUTES",
    "paypal_client_id": "PAYPAL_CLIENT_ID",
    "paypal_client_secret": "PAYPAL_CLIENT_SECRET",
    "paypal_it_client_id": "PAYPAL_IT_CLIENT_ID",
    "paypal_it_client_secret": "PAYPAL_IT_CLIENT_SECRET",
    "paypal_environment": "PAYPAL_ENVIRONMENT",
    "paypal_us_environment": "PAYPAL_US_ENVIRONMENT",
    "paypal_it_environment": "PAYPAL_IT_ENVIRONMENT",
    "manage_ha_dashboards": "MANAGE_HA_DASHBOARDS",
    "remote_erp_enabled": "REMOTE_ERP_ENABLED",
    "remote_erp_url": "REMOTE_ERP_URL",
    "remote_erp_key_id": "REMOTE_ERP_KEY_ID",
    "remote_erp_hmac_key": "REMOTE_ERP_HMAC_KEY",
    "remote_erp_snapshot_minutes": "REMOTE_ERP_SNAPSHOT_MINUTES",
    "remote_camera_enabled": "REMOTE_CAMERA_ENABLED",
    "remote_camera_key_id": "REMOTE_CAMERA_KEY_ID",
    "remote_camera_hmac_key": "REMOTE_CAMERA_HMAC_KEY",
    "remote_camera_poll_seconds": "REMOTE_CAMERA_POLL_SECONDS",
    "mobile_site_gateway_enabled": "MOBILE_SITE_GATEWAY_ENABLED",
    "mobile_site_session_schema_enabled": "MOBILE_SITE_SESSION_SCHEMA_ENABLED",
    "mobile_site_identity_policy": "MOBILE_SITE_IDENTITY_POLICY",
    "mobile_site_exchange_hmac_key": "MOBILE_SITE_EXCHANGE_HMAC_KEY",
    "mobile_site_session_audience": "MOBILE_SITE_SESSION_AUDIENCE",
    "mobile_site_session_ttl_seconds": "MOBILE_SITE_SESSION_TTL_SECONDS",
    "display_gateway_enabled": "DISPLAY_GATEWAY_ENABLED",
    "display_gateway_origin_token": "DISPLAY_GATEWAY_ORIGIN_TOKEN",
    "display_gateway_public_host": "DISPLAY_GATEWAY_PUBLIC_HOST",
}
for option, environment in mapping.items():
    if option in options and options[option] is not None:
        os.environ[environment] = str(options[option])
os.environ["TRUST_HOME_ASSISTANT_INGRESS"] = "true"

commands = [
    ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8099", "--proxy-headers"],
    ["uvicorn", "app.display_server:display_app", "--host", "0.0.0.0", "--port", "8101", "--proxy-headers"],
    ["uvicorn", "app.tank_label_server:display_app", "--host", "0.0.0.0", "--port", "8102", "--proxy-headers"],
]
display_gateway_token = str(options.get("display_gateway_origin_token") or "").strip()
if options.get("display_gateway_enabled", False) and re.fullmatch(r"[A-Za-z0-9_-]{43}", display_gateway_token):
    commands.append(["uvicorn", "app.display_gateway:display_gateway_app", "--host", "0.0.0.0", "--port", "8103", "--no-proxy-headers", "--no-access-log"])
if options.get("system_whatsapp_enabled", True):
    bridge_token_path = "/data/system-whatsapp-bridge-token"
    try:
        with open(bridge_token_path, "r", encoding="utf-8") as handle:
            bridge_token = handle.read().strip()
    except OSError:
        bridge_token = ""
    if not bridge_token:
        bridge_token = secrets.token_urlsafe(36)
        with open(bridge_token_path, "w", encoding="utf-8") as handle:
            handle.write(bridge_token)
        os.chmod(bridge_token_path, 0o600)
    os.environ["SYSTEM_WHATSAPP_BRIDGE_TOKEN"] = bridge_token
    commands.append(["node", "/opt/baiamonte/system_whatsapp/server.mjs"])
if os.environ.get("MCP_SERVER_TOKEN"):
    commands.append(["uvicorn", "app.mcp_server:http_app", "--host", "0.0.0.0", "--port", "8100", "--proxy-headers"])

migrate_tv_camera_pages(Path("/data"), options)
processes = [subprocess.Popen(command) for command in commands]


def prepare_fully_kiosk_installer() -> None:
    if ensure_installer():
        print("Verified Fully Kiosk Browser EMM installer is available locally", flush=True)
    else:
        print("Warning: Fully Kiosk Browser EMM installer is unavailable; provisioning QR is disabled", flush=True)


threading.Thread(target=assign_garage_camera, args=(Path("/data"),), name="garage-tv-rotation", daemon=True).start()


threading.Thread(target=prepare_fully_kiosk_installer, name="fully-kiosk-installer", daemon=True).start()


def stop_all(signum: int, _frame: object) -> None:
    for process in processes:
        if process.poll() is None:
            process.send_signal(signum)


signal.signal(signal.SIGTERM, stop_all)
signal.signal(signal.SIGINT, stop_all)

while True:
    for process in processes:
        code = process.poll()
        if code is not None:
            stop_all(signal.SIGTERM, None)
            for peer in processes:
                if peer is not process:
                    try:
                        peer.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        peer.kill()
            sys.exit(code)
    time.sleep(0.5)
