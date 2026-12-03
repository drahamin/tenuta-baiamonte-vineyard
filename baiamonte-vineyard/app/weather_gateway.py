"""Read supplemental TV metrics from the commissioned local Ecowitt gateway."""

import json
import re
from datetime import datetime, timezone
from http.client import HTTPConnection, HTTPException
from ipaddress import IPv4Address, IPv4Network

_LAN_RANGES = tuple(IPv4Network(value) for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def _reading(value, suffix: str, limit: float, scale: float = 1) -> float | None:
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*" + re.escape(suffix), str(value).strip(), re.IGNORECASE)
    if match is None:
        return None
    result = float(match[1]) * scale
    return result if 0 <= result <= limit else None


def parse_weather_gateway(payload: dict) -> dict[str, float]:
    common = {row["id"]: row.get("val") for row in payload.get("common_list") or [] if "id" in row}
    rain = {row["id"]: row.get("val") for row in payload.get("piezoRain") or [] if "id" in row}
    soil = next((row for row in payload.get("ch_soil") or [] if str(row.get("channel")) == "1"), {})
    readings = {
        "gust_max_today_kph": _reading(common.get("0x19"), "m/s", 500, 3.6),
        "solar_wm2": _reading(common.get("0x15"), "W/m2", 2000),
        "uv_index": _reading(common.get("0x17"), "", 30),
        "rain_rate_mm_h": _reading(rain.get("0x0E"), "mm/Hr", 2000),
        "soil_moisture_pct": _reading(soil.get("humidity"), "%", 100),
    }
    return {key: value for key, value in readings.items() if value is not None}


def weather_gateway_readings(host: str) -> dict:
    if not host.strip():
        return {}
    try:
        address = IPv4Address(host.strip())
    except ValueError:
        return {}
    if not any(address in network for network in _LAN_RANGES):
        return {}
    connection = HTTPConnection(str(address), timeout=1.5)
    try:
        connection.request("GET", "/get_livedata_info")
        reply = connection.getresponse()
        if reply.status != 200:
            return {}
        values = parse_weather_gateway(json.loads(reply.read(65536)))
    except (OSError, HTTPException, ValueError, TypeError, AttributeError):
        return {}
    finally:
        connection.close()
    return {"observed_at": datetime.now(timezone.utc), **values} if values else {}
