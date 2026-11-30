"""Official LAFFORT product catalog and guarded enology suggestions."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
from html import unescape
import json
import math
import re
import unicodedata
from typing import Any, Callable
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from ..db import fetch_all, transaction
from ..enology_measurements import normalize_enology_measurement
from ..estate_time import estate_now
from ..service import estate_id, json_ready, new_id
from .enology_mlf import MLF_PLAN_COLUMNS, MLF_PLAN_JOIN, mlf_purchase_plan


LAFFORT_BASE_URL = "https://laffort.com"
LAFFORT_RANGES = (
    ("zymaflore", "Yeast", "yeast", "/en/ranges/zymaflore-yeast/"),
    ("actiflore", "Yeast", "yeast", "/en/ranges/actiflore-yeast/"),
    ("yeast_derivatives", "Yeast derivatives", "yeast_derivative", "/en/ranges/yeast-derivatives/"),
    ("enzymes", "Enzymes", "enzyme", "/en/ranges/enzyme/"),
    ("bacteria", "Bacteria", "bacteria", "/en/ranges/bacteria/"),
    ("nutrients", "Nutrients", "nutrient", "/en/ranges/nutrients/"),
    ("tannins", "Tannins", "tannin", "/en/ranges/tannins/"),
    ("fining", "Fining", "fining", "/en/ranges/fining/"),
    ("stabilisation", "Stabilisation", "stabilizer", "/en/ranges/stabilisation/"),
    ("specific_treatment", "Specific treatments", "treatment", "/en/ranges/specific-treatment/"),
    ("nobile", "Oak alternatives", "oak", "/en/ranges/nobile/"),
    ("rose", "Rose winemaking", "other", "/en/ranges/rose/"),
    ("sparkling", "Sparkling winemaking", "other", "/en/ranges/sparkling/"),
    ("cleaning", "Cellar cleaning", "cleaning", "/en/ranges/cleaning/"),
    ("filtration", "Filtration", "filtration", "/en/ranges/filtration/"),
    ("preservation", "Wine preservation", "preservation", "/en/ranges/preservatives/"),
    ("laboratory", "Laboratory", "laboratory", "/en/ranges/laboratory/"),
    ("equipment", "Cellar equipment", "equipment", "/en/ranges/equipement/"),
)


def normalize_product_name(value: str) -> str:
    value = value.replace("™", " ").replace("®", " ").replace("©", " ")
    value = "".join(character for character in unicodedata.normalize("NFKD", value) if not unicodedata.combining(character))
    normalized = " ".join(re.sub(r"[^a-zA-Z0-9]+", " ", value).casefold().split())
    # The current site expands ALPHA's species shorthand in the heading while
    # older product sheets and the estate protocol use the stable trade name.
    if normalized.startswith("zymaflore alpha "):
        return "zymaflore alpha"
    return normalized


def _recipe_control_product_key(value: str) -> str:
    """Match recipe controls to catalog and recorded product name variants."""
    key = normalize_product_name(value)
    return "crystalmustgrape" if "crystalmustgrape" in key else key


def _plain(value: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", value)).replace("\xa0", " ").split())


def parse_laffort_range(html: str, *, range_code: str, range_name: str, product_class: str, source_url: str) -> list[dict[str, Any]]:
    """Extract every product card from one official range page."""
    matches = list(re.finditer(r"<h2\b[^>]*>(.*?)</h2>", html, re.I | re.S))
    rows: list[dict[str, Any]] = []
    for index, match in enumerate(matches):
        heading = match.group(1)
        link = re.search(r'href=["\']([^"\']+/products/[^"\']+)["\']', heading, re.I)
        if not link:
            continue
        name = _plain(heading)
        if not name:
            continue
        block = html[match.end() : matches[index + 1].start() if index + 1 < len(matches) else len(html)]
        paragraph = re.search(r"<p\b[^>]*>(.*?)</p>", block, re.I | re.S)
        pdf_links = [urljoin(source_url, unescape(url)) for url in re.findall(r'href=["\']([^"\']+\.pdf(?:\?[^"\']*)?)["\']', block, re.I)]
        pds = next((url for url in pdf_links if "/FP/" in url or "product" in url.casefold()), None)
        sds = next((url for url in pdf_links if "sds" in url.casefold() or "fds" in url.casefold()), None)
        rows.append({
            "manufacturer": "LAFFORT",
            "product_name": name,
            "normalized_name": normalize_product_name(name),
            "range_code": range_code,
            "range_name": range_name,
            "product_class": product_class,
            "description": _plain(paragraph.group(1)) if paragraph else None,
            "product_url": urljoin(source_url, link.group(1)),
            "pds_url": pds,
            "sds_url": sds,
            "source_url": source_url,
        })
    return rows


def _read_url(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "Tenuta-Baiamonte-Enology/1.0 (+official-catalog-sync)"})
    with urlopen(request, timeout=30) as response:
        return response.read()


def sync_laffort_catalog(*, reader: Callable[[str], bytes] = _read_url) -> dict[str, Any]:
    """Refresh all official LAFFORT range pages without inventing dose rules."""
    run_id, checked_at = new_id(), datetime.now()
    rows: list[dict[str, Any]] = []
    failures: dict[str, str] = {}
    with transaction() as (_, cursor):
        cursor.execute("INSERT INTO enology_product_catalog_sync_runs (id,status,source_url) VALUES (%s,'running',%s)", (run_id, f"{LAFFORT_BASE_URL}/en/ranges/"))
    for range_code, range_name, product_class, path in LAFFORT_RANGES:
        source_url = urljoin(LAFFORT_BASE_URL, path)
        try:
            html = reader(source_url).decode("utf-8", errors="replace")
            rows.extend(parse_laffort_range(html, range_code=range_code, range_name=range_name, product_class=product_class, source_url=source_url))
        except Exception as error:
            failures[range_code] = str(error)[:240]
    deduplicated: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row["normalized_name"]:
            # Canonical technical ranges are listed before cross-cutting rosé
            # and sparkling collections, so keep the most specific identity.
            deduplicated.setdefault(row["normalized_name"], row)
    with transaction() as (_, cursor):
        if not failures:
            cursor.execute("UPDATE enology_product_catalog SET present_in_latest=0 WHERE manufacturer='LAFFORT'")
        for row in deduplicated.values():
            cursor.execute(
                "INSERT INTO enology_product_catalog (id,manufacturer,product_name,normalized_name,range_code,range_name,product_class,description,product_url,pds_url,sds_url,source_url,source_checked_at,present_in_latest) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1) ON DUPLICATE KEY UPDATE product_name=VALUES(product_name),range_code=VALUES(range_code),range_name=VALUES(range_name),product_class=VALUES(product_class),description=VALUES(description),product_url=VALUES(product_url),pds_url=COALESCE(VALUES(pds_url),pds_url),sds_url=COALESCE(VALUES(sds_url),sds_url),source_url=VALUES(source_url),source_checked_at=VALUES(source_checked_at),present_in_latest=1",
                (new_id(), row["manufacturer"], row["product_name"], row["normalized_name"], row["range_code"], row["range_name"], row["product_class"], row["description"], row["product_url"], row["pds_url"], row["sds_url"], row["source_url"], checked_at),
            )
        status = "processed" if not failures else "partial" if deduplicated else "failed"
        cursor.execute("UPDATE enology_product_catalog_sync_runs SET status=%s,source_rows=%s,imported_rows=%s,failed_ranges=%s,error_text=%s,completed_at=NOW(6) WHERE id=%s", (status, len(rows), len(deduplicated), len(failures), json.dumps(failures) if failures else None, run_id))
    return json_ready({"status": status, "products": len(deduplicated), "ranges": len(LAFFORT_RANGES), "failed_ranges": failures})


def catalog_rows() -> list[dict[str, Any]]:
    rows = fetch_all(
        "SELECT id,manufacturer,product_name,range_code,range_name,product_class,wine_colors,process_stages,description,product_url,pds_url,sds_url,dose_min,dose_max,dose_unit,dose_basis,dose_verified,source_url,source_checked_at,present_in_latest "
        "FROM enology_product_catalog WHERE active=1 AND present_in_latest=1 ORDER BY manufacturer,range_name,product_name"
    )
    stock = fetch_all(
        "SELECT s.id,s.product_catalog_id,s.stock_key,s.supplier_name,s.product_lot,s.expires_on,s.package_size,s.package_unit,"
        "s.minimum_package_count,s.quantity_status,s.evidence_reference,s.notes "
        "FROM enology_product_stock s WHERE s.estate_id=%s AND s.active=1 ORDER BY s.expires_on,s.stock_key",
        (estate_id(),),
    )
    stock_by_product: dict[str, list[dict[str, Any]]] = {}
    for item in stock:
        stock_by_product.setdefault(str(item["product_catalog_id"]), []).append(item)
    for row in rows:
        row["stock"] = stock_by_product.get(str(row["id"]), [])
        row["in_cellar"] = bool(row["stock"])
    return rows


ADDITIVE_PREDICTION_MODEL = "enology-additive-decisions-v5-mlf-freshness"

# Potential-alcohol laboratory results and cellar targets are operationally
# recorded to finite precision.  Do not turn a difference smaller than one
# tenth of a percent into a cellar addition: it is below the useful decision
# resolution and would produce false precision (for example 13.45 -> 13.50).
ALCOHOL_ADJUSTMENT_TOLERANCE_PCT = 0.10


def working_dose_recommendation(
    lot: dict[str, Any], protocol: dict[str, Any], projection: dict[str, Any],
    readings: list[dict[str, Any]], blockers: list[str], timing_status: str,
    additions: list[dict[str, Any]] | None = None,
    lab_evidence: dict[str, Any] | None = None,
    learned_additions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Choose a transparent working point inside a verified purpose-specific range.

    This never invents a dose outside the product protocol. Bench-trial products and
    products missing a batch basis remain ranges until the required trial/input exists.
    """
    trigger = str(protocol.get("trigger_code") or "")
    if trigger == "alcohol_consistency":
        volume_l = float(lot.get("volume_l") or lot.get("initial_l") or 0)
        current = lot.get("potential_alcohol_pct")
        target = lot.get("target_potential_alcohol_pct")
        conversion = float(protocol.get("dose_min") or 1.68)
        if not volume_l or current is None or target is None:
            return {
                "status": "input_needed", "rate": None, "quantity": None, "unit": "kg",
                "rationale": "Record verified lot volume, current potential alcohol and the estate target alcohol. Compliance is shown separately and does not suppress the technical calculation.",
            }
        lab_metric = ((lab_evidence or {}).get("metrics") or {}).get("potential_alcohol") or {}
        measured_at = _parse_time(lab_metric.get("sampled_at") or lab_metric.get("lab_date"))
        applied_after_measurement = []
        for item in additions or []:
            item_name = normalize_product_name(str(item.get("additive_name") or ""))
            protocol_name = normalize_product_name(str(protocol.get("product_name") or ""))
            same_product = item_name == protocol_name or ("crystalmustgrape" in item_name and "crystalmustgrape" in protocol_name)
            if item.get("event_status") != "applied" or not same_product:
                continue
            applied_at = _parse_time(item.get("applied_at"))
            if measured_at is None or applied_at is None or applied_at >= measured_at:
                applied_after_measurement.append(item)
        already_applied_kg = sum(
            float(item.get("quantity") or 0)
            for item in applied_after_measurement if str(item.get("unit") or "").strip().casefold() == "kg"
        )
        hectolitres = volume_l / 100
        measured = float(current)
        uplift = already_applied_kg / (conversion * hectolitres) if conversion > 0 and hectolitres > 0 else 0
        effective = measured + uplift
        raw_gap = max(0.0, float(target) - effective)
        gap = 0.0 if raw_gap < ALCOHOL_ADJUSTMENT_TOLERANCE_PCT else raw_gap
        quantity = gap * conversion * hectolitres
        pending_retest = already_applied_kg > 0
        rationale = (
            f"Manufacturer conversion: {conversion:g} kg/hL raises potential alcohol by 1% vol. "
            f"Measured {measured:g}% vol"
            + (f" plus {already_applied_kg:g} kg recorded after that sample (calculated +{uplift:.2f}% vol)" if already_applied_kg else "")
            + f" gives a working projection of {effective:.2f}% vol against the {float(target):g}% vol estate target."
        )
        if gap <= 0.005:
            if raw_gap > 0:
                rationale += (
                    f" The {raw_gap:.2f}% vol difference is below the "
                    f"{ALCOHOL_ADJUSTMENT_TOLERANCE_PCT:.2f}% vol operational decision tolerance; "
                    "no addition is indicated from this result."
                )
            else:
                rationale += " No further addition is technically indicated."
        else:
            rationale += f" The remaining technical addition is {quantity:.2f} kg for {volume_l:g} L."
        if pending_retest:
            rationale += " Run a post-addition potential-alcohol test to replace the calculated uplift before any further addition."
        return {
            "status": "not_indicated" if gap <= 0.005 else ("recommended_now" if timing_status == "due" else "forecast"),
            "rate": round(gap * conversion, 3), "rate_unit": "kg/hL",
            "quantity": round(quantity, 2), "unit": "kg", "rationale": rationale,
            "measured_potential_alcohol_pct": round(measured, 3),
            "calculated_current_potential_alcohol_pct": round(effective, 3),
            "target_potential_alcohol_pct": round(float(target), 3),
            "projected_potential_alcohol_pct": round(effective + gap, 3),
            "raw_alcohol_gap_pct": round(raw_gap, 3),
            "decision_tolerance_pct": ALCOHOL_ADJUSTMENT_TOLERANCE_PCT,
            "already_applied_kg_since_measurement": round(already_applied_kg, 3),
            "post_addition_test_recommended": pending_retest,
            "compliance_warning": "Technical quantity only. Check current vintage, denomination and enrichment limits before use; the compliance warning does not alter this calculation.",
        }
    if projection.get("status") != "calculated":
        return {"status": "input_needed", "rate": None, "quantity": None, "unit": None, "rationale": "Record the batch volume or fruit weight and a supported product-sheet rate."}
    if trigger in {"bench_trial", "acidification_bench_trial", "pre_bottling_bench"}:
        return {"status": "bench_trial", "rate": None, "quantity": None, "unit": projection.get("unit"), "rationale": "Use the displayed official range for a progressive bench trial; record the selected trial rate before the cellar addition."}
    if blockers:
        return {"status": "input_needed", "rate": None, "quantity": None, "unit": projection.get("unit"), "rationale": "Complete the essential inputs listed below; the official quantity range remains visible meanwhile."}

    low = float(protocol.get("dose_min") if protocol.get("dose_min") is not None else protocol.get("dose_max"))
    high = float(protocol.get("dose_max") if protocol.get("dose_max") is not None else protocol.get("dose_min"))
    rate = low
    rationale = "Use the low end of the verified purpose-specific range for the recorded normal-condition lot."
    fruit_condition = str(lot.get("fruit_condition") or "unknown").casefold()
    potential_alcohol = float(lot.get("potential_alcohol_pct") or 0)
    latest_temp = next((float(row["temp_c"]) for row in reversed(readings) if row.get("temp_c") is not None), None)
    turbidity = lot.get("must_turbidity_ntu")
    yan = lot.get("yan_mg_l")
    yan_target = float(lot.get("yan_target_mg_l") or 150)

    learned_rates: list[float] = []
    learned_rate_value: float | None = None
    protocol_name = normalize_product_name(str(protocol.get("product_name") or ""))
    dose_unit = str(protocol.get("dose_unit") or "").strip().casefold().replace(" ", "")
    lot_color = str(lot.get("wine_color") or "").casefold()
    if dose_unit in {"g/hl", "kg/hl"}:
        for event in learned_additions or []:
            if str(event.get("event_status") or "").casefold() != "applied":
                continue
            if normalize_product_name(str(event.get("additive_name") or "")) != protocol_name:
                continue
            event_color = str(event.get("wine_color") or "").casefold()
            if lot_color and event_color and lot_color != event_color:
                continue
            volume = float(event.get("batch_volume_l") or 0)
            quantity = event.get("quantity")
            event_unit = str(event.get("unit") or "").strip().casefold()
            if not volume or quantity in (None, "") or event_unit not in {"g", "gram", "grams", "kg", "kilogram", "kilograms"}:
                continue
            quantity_kg = float(quantity) / 1000 if event_unit in {"g", "gram", "grams"} else float(quantity)
            observed = quantity_kg / (volume / 100)
            if dose_unit == "g/hl":
                observed *= 1000
            if low <= observed <= high:
                learned_rates.append(observed)
    if learned_rates and low != high:
        learned_rates.sort()
        middle = len(learned_rates) // 2
        learned_rate_value = learned_rates[middle] if len(learned_rates) % 2 else (learned_rates[middle - 1] + learned_rates[middle]) / 2
        rate = min(high, max(low, learned_rate_value))
        rationale = f"Working rate uses the median of {len(learned_rates)} comparable recorded estate application{'s' if len(learned_rates) != 1 else ''}, constrained to the verified manufacturer range of {low:g}–{high:g} {protocol.get('dose_unit')}."

    if low == high:
        rationale = "The verified purpose-specific protocol has one rate."
    elif trigger == "inoculation" and (fruit_condition in {"botrytis", "infected"} or potential_alcohol >= 14.5):
        rate = high
        rationale = "Use the high end because recorded fruit condition or potential alcohol indicates a difficult inoculation."
    elif trigger in {"pressing", "must_clarification"} and ((turbidity is not None and float(turbidity) >= 150) or (latest_temp is not None and latest_temp <= 12)):
        rate = high
        rationale = "Use the high end because the must is highly turbid or the recorded process temperature is low."
    elif trigger in {"crusher_or_fermentation", "pump_over", "first_pump_over"} and fruit_condition in {"botrytis", "infected"}:
        rate = high
        rationale = "Use the high end because the fruit condition is recorded as affected."
    elif str(protocol.get("product_name") or "").casefold() == "nutriferm special" and yan is not None:
        deficit = max(0.0, yan_target - float(yan))
        rate = min(high, max(low, deficit / 1.6))
        rationale = f"Working rate uses the sheet's approximate contribution of 16 mg/L YAN per 10 g/hL against the recorded {deficit:g} mg/L deficit, constrained to the verified {low:g}–{high:g} g/hL range; total nutrient accounting still applies."
    elif trigger == "density_drop_30" and yan is not None:
        deficit = max(0.0, yan_target - float(yan))
        fraction = min(1.0, deficit / 100.0)
        rate = low + (high - low) * fraction
        rationale = f"Working rate is interpolated within the verified range from the recorded YAN/APA deficit of {deficit:g} mg/L; total nutrient accounting still applies."

    exact_protocol = {**protocol, "dose_min": rate, "dose_max": rate, "dose_verified": True}
    exact = project_product_quantity(lot.get("volume_l") or lot.get("initial_l"), exact_protocol, fruit_kg=lot.get("fruit_kg"))
    status = "recommended_now" if timing_status == "due" else "forecast"
    return {
        "status": status,
        "rate": round(rate, 2), "rate_unit": protocol.get("dose_unit"),
        "quantity": exact.get("minimum"), "unit": exact.get("unit"),
        "rationale": rationale,
        "manufacturer_rate_min": low, "manufacturer_rate_max": high,
        "learning_evidence_count": len(learned_rates),
        "learned_rate": round(learned_rate_value, 2) if learned_rate_value is not None else None,
        "learning_applied": learned_rate_value is not None and abs(rate - learned_rate_value) < 0.001 and rationale.startswith("Working rate uses the median"),
    }


def protocol_rows() -> list[dict[str, Any]]:
    """Return source-verified use cases rather than collapsing a product to one dose."""
    return fetch_all(
        "SELECT r.id,r.product_catalog_id,r.protocol_code,r.protocol_name,r.purpose,r.wine_colors,r.process_stages,r.trigger_code,"
        "r.dose_min,r.dose_max,r.dose_unit,r.dose_basis,r.preparation,r.application_instructions,r.prerequisites,r.required_lab_analytes,r.lab_max_age_days,r.incompatibilities,"
        "r.minimum_contact_hours,r.source_url,r.source_revision,r.verified_on,p.manufacturer,p.product_name,p.product_class,p.pds_url,p.sds_url,p.product_url "
        "FROM enology_product_protocols r JOIN enology_product_catalog p ON p.id=r.product_catalog_id "
        "WHERE r.active=1 AND p.active=1 AND p.present_in_latest=1 ORDER BY p.product_name,r.protocol_name"
    )


def project_product_quantity(volume_l: float | int | None, product: dict[str, Any], *, fruit_kg: float | int | None = None) -> dict[str, Any]:
    """Project a verified dose range using explicit, unit-safe conversions."""
    if not product.get("dose_verified"):
        return {"status": "technical_sheet_required", "minimum": None, "maximum": None, "unit": None}
    low, high = product.get("dose_min"), product.get("dose_max")
    unit = str(product.get("dose_unit") or "").casefold()
    if low is None and high is None:
        return {"status": "technical_sheet_required", "minimum": None, "maximum": None, "unit": None}
    factor, output_unit = None, None
    if unit == "g/hl" and volume_l: factor, output_unit = float(volume_l) / 100, "g"
    elif unit == "ml/hl" and volume_l: factor, output_unit = float(volume_l) / 100, "mL"
    elif unit == "g/l" and volume_l: factor, output_unit = float(volume_l), "g"
    elif unit == "ml/l" and volume_l: factor, output_unit = float(volume_l), "mL"
    elif unit in {"kg/hl", "kg/hl/%vol"} and volume_l: factor, output_unit = float(volume_l) / 100, "kg"
    elif unit in {"g/100kg", "g/100 kg"} and fruit_kg: factor, output_unit = float(fruit_kg) / 100, "g"
    elif unit in {"g/ton", "g/t"} and fruit_kg: factor, output_unit = float(fruit_kg) / 1000, "g"
    if factor is None and not volume_l:
        return {"status": "lot_basis_required", "minimum": None, "maximum": None, "unit": None}
    if factor is None:
        return {"status": "unsupported_unit", "minimum": None, "maximum": None, "unit": None}
    return {"status": "calculated", "minimum": round(float(low if low is not None else high) * factor, 2), "maximum": round(float(high if high is not None else low) * factor, 2), "unit": output_unit, "basis": product.get("dose_basis")}


def _parse_time(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


_LAB_CODE_ALIASES = {
    "ph": "ph",
    "total_acidity": "total_acidity",
    "total_acidity_tartaric": "total_acidity",
    "titratable_acidity": "total_acidity",
    "acidita_totale": "total_acidity",
    "potential_alcohol": "potential_alcohol",
    "potential_alc": "potential_alcohol",
    "alcol_potenziale": "potential_alcohol",
    "total_alcohol": "total_alcohol",
    "alcol_complessivo": "total_alcohol",
    "yan": "yan",
    "apa": "yan",
    "azoto_prontamente_assimilabile_apa_yan": "yan",
    "turbidity": "turbidity",
    "ntu": "turbidity",
    "torbidita": "turbidity",
    "torbidita_ntu": "turbidity",
    "catechins": "catechins",
    "catechine": "catechins",
    "volatile_acidity": "volatile_acidity",
    "acidita_volatile": "volatile_acidity",
    "potassium": "potassium",
    "potassio": "potassium",
    "malic_acid": "malic_acid",
    "acido_malico": "malic_acid",
    "lactic_acid": "lactic_acid",
    "acido_lattico": "lactic_acid",
    "residual_sugar": "residual_sugar",
    "glucose_fructose": "residual_sugar",
    "zuccheri_residui": "residual_sugar",
    "actual_alcohol": "actual_alcohol",
    "alcol_effettivo": "actual_alcohol",
    "alcohol": "actual_alcohol",
    "free_so2": "free_so2",
    "so2_libera": "free_so2",
    "total_so2": "total_so2",
    "so2_totale": "total_so2",
    "dissolved_oxygen": "dissolved_oxygen",
    "ossigeno_disciolto": "dissolved_oxygen",
    "tartaric_acid": "tartaric_acid",
    "acido_tartarico": "tartaric_acid",
    "citric_acid": "citric_acid",
    "acido_citrico": "citric_acid",
    "ammonium_nitrogen": "ammonium_nitrogen",
    "azoto_ammoniacale": "ammonium_nitrogen",
    "alpha_amino_nitrogen": "alpha_amino_nitrogen",
    "azoto_alfa_amminico": "alpha_amino_nitrogen",
    "pan": "alpha_amino_nitrogen",
    "calcium": "calcium", "calcio": "calcium",
    "copper": "copper", "rame": "copper",
    "iron": "iron", "ferro": "iron",
    "acetaldehyde": "acetaldehyde", "acetaldeide": "acetaldehyde",
    "color_intensity": "color_intensity", "intensita_colorante": "color_intensity",
    "color_hue": "color_hue", "tonalita": "color_hue",
    "total_polyphenols": "total_polyphenols", "polifenoli_totali": "total_polyphenols", "tpi": "total_polyphenols", "ipt": "total_polyphenols",
    "anthocyanins": "anthocyanins", "antociani": "anthocyanins",
    "carbon_dioxide": "carbon_dioxide", "co2": "carbon_dioxide",
    "brett": "brettanomyces", "brettanomyces_bruxellensis": "brettanomyces",
    "brettanomyces_count": "brettanomyces", "brettanomyces_qpcr": "brettanomyces",
}


def _normalized_lab_code(code: Any, name: Any = None) -> str:
    raw = str(code or name or "").strip().casefold()
    key = "_".join(re.sub(r"[^a-z0-9]+", " ", "".join(
        character for character in unicodedata.normalize("NFKD", raw) if not unicodedata.combining(character)
    )).split())
    return _LAB_CODE_ALIASES.get(key, key)


def lab_evidence_rows(vintage_year: int) -> list[dict[str, Any]]:
    """Fetch a vintage once so dashboards can group evidence without N+1 queries."""
    return fetch_all(
        "SELECT s.id sample_id,s.sample_name,s.sample_type,s.lab_date,s.sampled_at,s.needs_review,s.wine_lot_id,"
        "(SELECT GROUP_CONCAT(link.wine_lot_id) FROM lab_sample_wine_lots link WHERE link.sample_id=s.id) linked_wine_lot_ids,"
        "v.name variety_name,COALESCE(m.canonical_code,r.analyte_code) analyte_code,COALESCE(m.canonical_name,r.analyte_name) analyte_name,"
        "CASE WHEN r.numeric_value IS NULL THEN NULL ELSE r.numeric_value*COALESCE(m.conversion_multiplier,1) END numeric_value,r.text_value,COALESCE(m.canonical_unit,r.unit) unit,r.flag,"
        "r.analyte_code reported_analyte_code,r.analyte_name reported_analyte_name,r.numeric_value reported_numeric_value,r.unit reported_unit,"
        "(SELECT CONCAT('api/v1/attachments/',ea.id,'/file') FROM entity_attachments ea WHERE ea.estate_id=s.estate_id "
        "AND ea.entity_type='lab_sample' AND ea.entity_id=s.id ORDER BY ea.created_at DESC LIMIT 1) report_url "
        "FROM lab_samples s LEFT JOIN seasons se ON se.id=s.season_id LEFT JOIN grape_varieties v ON v.id=s.variety_id "
        "JOIN lab_results r ON r.sample_id=s.id LEFT JOIN enology_analyte_mappings m ON m.id=r.analyte_mapping_id AND m.estate_id=s.estate_id WHERE s.estate_id=%s AND s.needs_review=0 "
        "AND COALESCE(s.vintage_year,se.vintage_year,YEAR(s.lab_date))=%s AND s.sample_type IN ('must','wine','grape') "
        "ORDER BY COALESCE(s.sampled_at,s.lab_date) DESC,s.created_at DESC",
        (estate_id(), vintage_year),
    )


def lot_lab_evidence(
    lot: dict[str, Any], vintage_year: int, *, now: datetime | None = None,
    rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return exact-lot laboratory evidence and clearly separated link candidates."""
    now = (now or datetime.now()).replace(tzinfo=None)
    rows = rows if rows is not None else lab_evidence_rows(vintage_year)
    lot_key = normalize_product_name(str(lot.get("variety_summary") or ""))
    lot_id = str(lot.get("id") or "")
    exact = [row for row in rows if str(row.get("wine_lot_id") or "") == lot_id or lot_id in str(row.get("linked_wine_lot_ids") or "").split(",")]
    candidate_rows = [
        row for row in rows
        if str(row.get("wine_lot_id") or "") != lot_id and lot_id not in str(row.get("linked_wine_lot_ids") or "").split(",") and lot_key
        and normalize_product_name(str(row.get("variety_name") or row.get("sample_name") or "")) == lot_key
    ]
    # Reports often arrive before the laboratory knows our internal UUID. Use
    # unambiguous cellar identity written by the lab (primary/small/final or
    # the actual tank number) immediately, while leaving variety-only matches
    # as manual candidates so two split lots are never silently conflated.
    lot_identity = normalize_product_name(" ".join(str(lot.get(key) or "") for key in ("code", "name", "container_code")))
    container_digits = re.findall(r"\d+", str(lot.get("container_code") or ""))
    lot_markers = {
        marker for marker in ("primary", "small", "final", "tail", "press", "free run")
        if marker in lot_identity
    }
    if str(lot.get("code") or "").casefold().endswith("-p"):
        lot_markers.add("primary")
    if str(lot.get("code") or "").casefold().endswith("-t"):
        lot_markers.update({"small", "final", "tail"})

    def confident_identity_match(row: dict[str, Any]) -> bool:
        sample_identity = normalize_product_name(str(row.get("sample_name") or ""))
        if any(marker in sample_identity for marker in lot_markers):
            return True
        return any(
            re.search(rf"\b(?:tank|serbatoio)\s*#?\s*0*{re.escape(number)}\b", sample_identity)
            for number in container_digits
        )

    inferred = [row for row in candidate_rows if confident_identity_match(row)]
    if inferred:
        exact.extend(inferred)
        inferred_ids = {str(row.get("sample_id") or "") for row in inferred}
        candidate_rows = [row for row in candidate_rows if str(row.get("sample_id") or "") not in inferred_ids]
    metrics: dict[str, dict[str, Any]] = {}
    metric_history: dict[str, list[dict[str, Any]]] = {}
    for row in exact:
        code = _normalized_lab_code(row.get("analyte_code"), row.get("analyte_name"))
        stamp = _parse_time(row.get("sampled_at") or row.get("lab_date"))
        age_days = max(0, (now.date() - stamp.date()).days) if stamp else None
        normalized = normalize_enology_measurement(code, row.get("numeric_value"), row.get("unit"))
        measurement = {
            "code": code,
            "name": row.get("analyte_name") or code.replace("_", " ").title(),
            "value": normalized["value"] if normalized["usable"] else (row.get("numeric_value") if row.get("numeric_value") is not None else row.get("text_value")),
            "unit": normalized["unit"] if normalized["usable"] else row.get("unit"),
            "reported_value": row.get("reported_numeric_value") if row.get("reported_numeric_value") is not None else row.get("text_value"),
            "reported_unit": row.get("reported_unit"),
            "reported_analyte_code": row.get("reported_analyte_code"), "reported_analyte_name": row.get("reported_analyte_name"),
            "decision_usable": normalized["usable"],
            "validation_error": normalized["reason"],
            "sample_id": row.get("sample_id"),
            "sample_name": row.get("sample_name"),
            "sample_type": row.get("sample_type"),
            "lab_date": row.get("lab_date"),
            "sampled_at": row.get("sampled_at"),
            "age_days": age_days,
            "flag": row.get("flag"),
            "report_url": row.get("report_url"),
        }
        metric_history.setdefault(code, []).append(measurement)
        if code not in metrics:
            metrics[code] = measurement
    for code, history in metric_history.items():
        metrics[code]["history"] = history[1:]
        metrics[code]["supersedes_count"] = max(0, len(history) - 1)
    corrections: list[dict[str, Any]] = []
    current_total = metrics.get("total_alcohol")
    developed = metrics.get("actual_alcohol")
    remaining = metrics.get("potential_alcohol")
    residual = metrics.get("residual_sugar")
    if current_total:
        prior_potential = next((row for row in metric_history.get("potential_alcohol", [])[1:] if row.get("lab_date") != current_total.get("lab_date")), None)
        corrections.append({
            "code": "fermentation_alcohol_basis",
            "label": "Current fermentation alcohol basis corrected",
            "message": (
                f"The {current_total.get('lab_date')} fermenting-wine total alcohol result "
                f"({current_total.get('value'):g} {current_total.get('unit') or '% vol'}) now drives the recipe. "
                + (f"It supersedes the {prior_potential.get('lab_date')} pre-fermentation potential result ({prior_potential.get('value'):g} {prior_potential.get('unit') or '% vol'}) for current calculations; that result remains in history." if prior_potential else "Earlier pre-fermentation potential results remain in history.")
            ),
            "current_sample_id": current_total.get("sample_id"),
            "superseded_sample_id": prior_potential.get("sample_id") if prior_potential else None,
        })
    alcohol_progress = None
    if any((current_total, developed, remaining, residual)):
        alcohol_progress = {
            "lab_date": (current_total or developed or remaining or residual or {}).get("lab_date"),
            "total_projected_pct": current_total.get("value") if current_total else None,
            "developed_pct": developed.get("value") if developed else None,
            "remaining_potential_pct": remaining.get("value") if remaining else None,
            "glucose_fructose_g_l": residual.get("value") if residual else None,
            "basis": "The fermentation report separates alcohol already developed from remaining potential; total projected alcohol is the correct current recipe basis.",
        }
    candidates_by_sample: dict[str, dict[str, Any]] = {}
    for row in candidate_rows:
        sample_id = str(row.get("sample_id") or "")
        if not sample_id:
            continue
        candidate = candidates_by_sample.setdefault(sample_id, {
            "sample_id": sample_id, "sample_name": row.get("sample_name"), "sample_type": row.get("sample_type"),
            "lab_date": row.get("lab_date"), "variety_name": row.get("variety_name"), "report_url": row.get("report_url"),
            "link_required": True, "metrics": {},
        })
        code = _normalized_lab_code(row.get("analyte_code"), row.get("analyte_name"))
        if code not in candidate["metrics"]:
            normalized = normalize_enology_measurement(code, row.get("numeric_value"), row.get("unit"))
            candidate["metrics"][code] = {
                "code": code,
                "name": row.get("analyte_name") or code.replace("_", " ").title(),
                "value": normalized["value"] if normalized["usable"] else (row.get("numeric_value") if row.get("numeric_value") is not None else row.get("text_value")),
                "unit": normalized["unit"] if normalized["usable"] else row.get("unit"),
                "decision_usable": normalized["usable"], "validation_error": normalized["reason"],
            }
    candidates = list(candidates_by_sample.values())
    inferred_ids = sorted({str(row.get("sample_id")) for row in inferred if row.get("sample_id")})
    status = "auto_matched" if inferred_ids else "linked" if metrics else "link_required" if candidates else "missing"
    return {
        "status": status, "checked_at": now, "metrics": metrics,
        "metric_history": metric_history, "corrections": corrections, "alcohol_progress": alcohol_progress,
        "linked_sample_ids": sorted({str(row.get("sample_id")) for row in exact if row.get("sample_id")}),
        "auto_matched_sample_ids": inferred_ids,
        "candidates": candidates,
        "policy": "Reviewed reports with an unambiguous variety plus primary/small/final or tank identity are used automatically. Ambiguous variety-only matches remain link candidates and cannot unlock dosing.",
    }


def lot_with_lab_measurements(lot: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    """Overlay exact-lot results for decisions without overwriting stored process profiles."""
    metrics = evidence.get("metrics") or {}
    output = dict(lot)
    for metric, field in (("yan", "yan_mg_l"), ("potential_alcohol", "potential_alcohol_pct"), ("turbidity", "must_turbidity_ntu")):
        measurement = metrics.get(metric) or {}
        value = measurement.get("value")
        if value is not None and measurement.get("decision_usable", True):
            output[field] = value
    total_alcohol = metrics.get("total_alcohol") or {}
    if str(output.get("stage") or output.get("process_stage") or "").casefold() in {"fermentation", "fermenting", "primary-fermentation"}:
        if total_alcohol.get("value") is not None and total_alcohol.get("decision_usable", True):
            output["potential_alcohol_pct"] = total_alcohol["value"]
            output["current_alcohol_basis"] = "total_alcohol"
    output["alcohol_progress"] = evidence.get("alcohol_progress")
    return output


_RECIPE_STEP_ORDER = {
    "press_clarification": 10,
    "alcohol_consistency": 20,
    "acidification": 25,
    "primary_yeast": 30,
    "fermentation_nutrition": 40,
    "fermentation_support": 42,
    "fermentation_correction": 45,
    "extraction_enzyme": 50,
    "tannin_program": 55,
    "malolactic_fermentation": 60,
    "post_fermentation_clarification": 70,
    "fining": 80,
    "stability": 90,
    "ageing_texture": 100,
    "other_treatment": 110,
}


def _recipe_role(item: dict[str, Any]) -> tuple[str, str]:
    """Collapse competing products into one cellar decision per purpose."""
    trigger = str(item.get("trigger_code") or "").casefold()
    product_class = str(item.get("product_class") or "other").casefold()
    if trigger == "alcohol_consistency":
        return "alcohol_consistency", "Alcohol consistency"
    if trigger == "acidification_bench_trial":
        return "acidification", "Acid balance and tartaric acid"
    if product_class == "yeast":
        return "primary_yeast", "Yeast inoculation"
    if product_class == "bacteria" or trigger in {"mlf_inoculation", "mlf_activation"}:
        return "malolactic_fermentation", "Malolactic fermentation"
    if product_class == "enzyme":
        if trigger in {"pressing", "must_clarification", "free_run_settling"}:
            return "press_clarification", "Pressing and must clarification"
        if trigger == "clarification_enzyme":
            return "post_fermentation_clarification", "Post-fermentation clarification"
        return "extraction_enzyme", "Extraction and maceration enzyme"
    if product_class == "nutrient":
        if trigger == "sluggish_fermentation":
            return "fermentation_correction", "Fermentation correction"
        return "fermentation_nutrition", "Fermentation nutrition"
    if product_class == "tannin":
        return "tannin_program", "Structure and oxidation protection"
    if product_class == "yeast_derivative" and trigger in {"inoculation", "crusher_or_fermentation", "pump_over"}:
        return "fermentation_support", "Fermentation protection, mouthfeel and stability"
    if product_class == "yeast_derivative":
        return "ageing_texture", "Texture and lees management"
    if product_class == "fining":
        return "fining", "Fining"
    if product_class in {"stabilizer", "preservation"}:
        return "stability", "Stability and preservation"
    return "other_treatment", str(item.get("purpose") or item.get("protocol_name") or "Other treatment")


def _yeast_preparation_guidance(item: dict[str, Any]) -> dict[str, Any] | None:
    """Expose yeast hydration separately from the tank fermentation target."""
    if str(item.get("product_class") or "").casefold() != "yeast":
        return None
    preparation = str(item.get("preparation") or "").strip()
    application = str(item.get("application_instructions") or "").strip()
    range_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(\d+(?:\.\d+)?)\s*°?\s*C\b", preparation, re.IGNORECASE)
    single_match = None if range_match else re.search(r"(?:at|to)\s*(\d+(?:\.\d+)?)\s*°?\s*C\b", preparation, re.IGNORECASE)
    water_min = float(range_match.group(1)) if range_match else float(single_match.group(1)) if single_match else None
    water_max = float(range_match.group(2)) if range_match else water_min
    water_temperature = (
        f"{water_min:g}–{water_max:g} °C" if water_min is not None and water_max != water_min else
        f"{water_min:g} °C" if water_min is not None else
        "Use the current product data sheet; no generic water temperature is substituted."
    )
    return {
        "water_temperature_min_c": water_min,
        "water_temperature_max_c": water_max,
        "water_temperature": water_temperature,
        "preparation": preparation or "Follow the current product data sheet for water volume, temperature, mixing and stand time.",
        "acclimatization": application or "Measure the yeast suspension and must temperatures, acclimatize as directed, then inoculate promptly.",
        "operator_checks": [
            "Measure and record the rehydration-water temperature before adding yeast.",
            "Measure both yeast-suspension and must temperatures before inoculation; obey the product-sheet maximum temperature difference.",
            "Do not use the fermentation-tank target as the yeast rehydration-water temperature.",
        ],
        "basis": "Current product protocol when an exact temperature is available; otherwise the current product data sheet remains required.",
    }


def _streamlined_recipe_item(item: dict[str, Any]) -> dict[str, Any]:
    role, step = _recipe_role(item)
    return {
        "id": item.get("id"), "product_catalog_id": item.get("product_catalog_id"),
        "recipe_role": role, "process_step": step, "step_order": _RECIPE_STEP_ORDER.get(role, 999),
        "manufacturer": item.get("manufacturer"), "product_name": item.get("product_name"),
        "description": item.get("description"), "range_name": item.get("range_name"),
        "product_class": item.get("product_class"), "protocol_name": item.get("protocol_name"),
        "purpose": item.get("purpose"), "trigger_code": item.get("trigger_code"),
        "timing_status": item.get("timing_status"), "future_step": bool(item.get("future_step")),
        "decision_status": item.get("decision_status"), "operational_status": item.get("operational_status"),
        "projection": item.get("projection"), "working_recommendation": item.get("working_recommendation") or {},
        "timing_detail": item.get("timing_detail"), "predicted_for": item.get("predicted_for"),
        "preparation": item.get("preparation"), "application_instructions": item.get("application_instructions"),
        "blockers": item.get("blockers") or [], "advisory": item.get("advisory") or [],
        "in_cellar": bool(item.get("in_cellar")), "stock": item.get("stock") or [],
        "pds_url": item.get("pds_url"), "product_url": item.get("product_url"),
        "recommendation_basis": item.get("recommendation_basis") or [],
        "style_fit_score": item.get("style_fit_score", 0), "style_fit_label": item.get("style_fit_label"),
        "provisional_plan": bool(item.get("provisional_plan")), "awaiting_analytes": item.get("awaiting_analytes") or [],
        "yeast_preparation": _yeast_preparation_guidance(item),
    }


def _lot_recipe_basis(lot: dict[str, Any] | None) -> dict[str, Any]:
    """Describe the restrained decision framework without prescribing products.

    Variety and style may rank products only after a real process or laboratory
    gate establishes that the decision is necessary.  These bases make that
    distinction explicit to operators and API consumers.
    """
    lot = lot or {}
    variety = normalize_product_name(str(lot.get("variety_summary") or ""))
    color = str(lot.get("wine_color") or "").casefold()
    if "grecanico" in variety:
        return {
            "name": "Direct-pressed aromatic Etna white",
            "variety_fit": "Grecanico",
            "decision_sequence": [
                "Press and clarify only to the measured turbidity/pectin need",
                "Select one white-wine yeast from temperature, potential alcohol and style",
                "Build one nutrition plan from YAN/APA, turbidity, yeast and sugar load",
                "Choose allow or block malolactic fermentation before post-fermentation treatment",
                "Use fining, stability or texture products only from a current trial or stability result",
            ],
        }
    if "nerello" in variety:
        return {
            "name": "Structured, age-worthy Etna red",
            "variety_fit": "Nerello Mascalese",
            "decision_sequence": [
                "Use extraction/color support only during its early maceration window and only when indicated",
                "Select one red-wine yeast from potential alcohol, temperature, YAN/APA and target style",
                "Build one nutrition plan from YAN/APA, trajectory, yeast and all nutrient already applied",
                "Press from extraction and fermentation progress, then decide malolactic fermentation separately",
                "Use aging tannin, fining, stability or texture products only from current chemistry or a bench trial",
            ],
        }
    if "grenache" in variety:
        return {
            "name": "Fruit-forward Mediterranean red",
            "variety_fit": "Grenache",
            "decision_sequence": [
                "Select one Grenache-compatible yeast for the intended fruit, spice and mouthfeel profile",
                "Use extraction/color support only in the active maceration window and when fruit or phenolic evidence supports it",
                "Build one nutrition plan from YAN/APA, trajectory, yeast and sugar load",
                "Press at the chosen endpoint, then decide malolactic fermentation from malic acid and wine condition",
                "Use finishing products only after a sensory, stability or laboratory need is established",
            ],
        }
    return {
        "name": "Evidence-gated winemaking plan",
        "variety_fit": lot.get("variety_summary") or ("White wine" if color == "white" else "Red wine" if color == "red" else "Wine lot"),
        "decision_sequence": [
            "Confirm variety, vessel, volume, stage and current chemistry",
            "Select one primary product only for each necessary decision",
            "Calculate quantity from the verified product range and current batch basis",
            "Remove unused recommendations when their process window passes",
        ],
    }


def _streamlined_recipe(
    candidates: list[dict[str, Any]], lot: dict[str, Any] | None = None,
    used_products: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return a short process recipe while preserving every comparable catalog option."""
    catalog_eligible = [item for item in candidates if not str(item.get("id") or "").startswith("pending:")]
    passed_gate_count = sum(
        1 for item in catalog_eligible
        if item.get("timing_status") == "past" or item.get("operational_status") == "timing_passed"
    )
    # A working recipe is not an audit dump. Once an unused process window has
    # passed, remove that recommendation (including stale planned candidates
    # and dropdown alternatives). Applied products remain in used_products,
    # while the full prediction decision list retains the evaluation history.
    eligible = [
        item for item in catalog_eligible
        if item.get("timing_status") != "past"
        and item.get("operational_status") not in {"timing_passed", "not_indicated"}
    ]
    by_role: dict[str, list[dict[str, Any]]] = {}
    for item in eligible:
        role, _ = _recipe_role(item)
        by_role.setdefault(role, []).append(item)

    used_roles = {str(item.get("recipe_role") or "") for item in (used_products or [])}
    used_names = {
        normalize_product_name(str(item.get("product_name") or ""))
        for item in (used_products or []) if item.get("product_name")
    }

    status_rank = {
        "recommended_now": 0, "planned_recorded": 1, "upcoming": 2,
        "data_needed": 3, "applied": 4, "timing_passed": 5,
        "not_indicated": 6, "not_current": 7,
    }

    raw_style_intensity = (lot or {}).get("recipe_style_intensity")
    style_intensity = int(50 if raw_style_intensity is None else raw_style_intensity)
    style_target = str((lot or {}).get("recipe_style_target") or (lot or {}).get("target_style") or "balanced")
    fresh_terms = {"aroma", "aromatic", "fresh", "fruit", "fruity", "floral", "thiol", "ester", "varietal", "elegance", "elegant"}
    structured_terms = {"structure", "structured", "body", "ageing", "aging", "tannin", "colour", "color", "extraction", "polysaccharide", "mouthfeel"}
    variety_text = normalize_product_name(str((lot or {}).get("variety_summary") or ""))
    # Ranking vocabulary only: the grape and Etna style choose among products
    # that already passed their process/laboratory gate. They never create a
    # treatment indication or force one item from every catalog category.
    variety_profiles = {
        "nerello": {"elegance", "structure", "colour", "color", "tannin", "ageing", "aging", "freshness"},
        "grecanico": {"fresh", "freshness", "aroma", "aromatic", "floral", "clarification", "white"},
        "grenache": {"fruit", "fruity", "colour", "color", "structure", "mouthfeel", "red"},
    }
    context_terms = {token for token in re.findall(r"[a-zà-ÿ]{4,}", style_target.casefold())}
    context_terms.update({"freshness", "elegance", "mineral", "ageing"})
    for grape, terms in variety_profiles.items():
        if grape in variety_text:
            context_terms.update(terms)
    vineyard_context = (lot or {}).get("vineyard_context") or {}
    elevation_m = vineyard_context.get("average_elevation_m")
    observed_gdd = vineyard_context.get("observed_gdd")
    target_gdd = vineyard_context.get("target_gdd")
    if elevation_m is not None and float(elevation_m) >= 600:
        context_terms.update({"freshness", "elegance", "aroma"})
    if observed_gdd is not None and target_gdd is not None and float(target_gdd) > 0:
        context_terms.add("structure" if float(observed_gdd) >= float(target_gdd) else "freshness")

    def context_fit_terms(item: dict[str, Any]) -> list[str]:
        text = " ".join(str(item.get(key) or "") for key in (
            "product_name", "protocol_name", "purpose", "description", "application_instructions",
        )).casefold()
        return sorted(term for term in context_terms if term in text)

    def style_fit(item: dict[str, Any]) -> int:
        text = " ".join(str(item.get(key) or "") for key in ("product_name", "protocol_name", "purpose", "description", "application_instructions")).casefold()
        fresh = sum(term in text for term in fresh_terms)
        structured = sum(term in text for term in structured_terms)
        direction = (style_intensity - 50) / 50
        return round((structured - fresh) * direction * 10)

    def rank(item: dict[str, Any]) -> tuple[Any, ...]:
        working = item.get("working_recommendation") or {}
        return (
            status_rank.get(str(item.get("operational_status") or ""), 9),
            len(item.get("blockers") or []),
            -style_fit(item),
            -len(context_fit_terms(item)),
            0 if working.get("quantity") is not None else 1,
            0 if item.get("pds_url") else 1,
            0 if item.get("in_cellar") else 1,
            str(item.get("manufacturer") or ""),
            str(item.get("product_name") or ""),
        )

    current_actions: list[dict[str, Any]] = []
    provisional_actions: list[dict[str, Any]] = []
    next_actions: list[dict[str, Any]] = []
    required_inputs: list[dict[str, Any]] = []
    completed_steps: list[dict[str, Any]] = []
    evaluated_actions: list[dict[str, Any]] = []
    for role, choices in by_role.items():
        # Restart/corrective nutrients are exception treatments, not ordinary
        # future recipe steps.  They enter the working recipe only after the
        # measured trajectory has actually triggered the corrective gate (or
        # when the operator already planned/applied one).  Missing trajectory
        # evidence and a healthy active fermentation both keep them hidden.
        if role == "fermentation_correction":
            choices = [
                item for item in choices
                if item.get("operational_status") in {"applied", "planned_recorded"}
                or item.get("timing_status") == "due"
            ]
            if not choices:
                continue
        # The applied-event timeline is authoritative. Never render the same
        # normalized product again as a catalog suggestion; a real repeat dose
        # must first exist as its own planned or applied cellar event.
        choices = [
            item for item in choices
            if (
                normalize_product_name(str(item.get("product_name") or "")) not in used_names
                or item.get("operational_status") == "planned_recorded"
            )
        ]
        if not choices:
            continue
        # Primary alcoholic-fermentation inoculation is a one-time decision.
        # Once any yeast is recorded as applied, the authoritative used event
        # remains in the timeline and no alternative/current/future yeast card
        # may reopen or duplicate that completed gate.
        if role == "primary_yeast" and role in used_roles:
            continue
        # A recorded addition is the authoritative recipe step. Do not follow
        # it with an unsubstantiated bench-trial placeholder for the same
        # product or decision role. A genuinely supported, calculated current
        # correction remains eligible and can still appear after the addition.
        choices = [
            item for item in choices
            if not (
                item.get("operational_status") == "data_needed"
                and (
                    normalize_product_name(str(item.get("product_name") or "")) in used_names
                    or (role in used_roles and str(item.get("trigger_code") or "") in {
                        "bench_trial", "crusher_or_fermentation", "acidification_bench_trial",
                    })
                )
            )
        ]
        if not choices:
            continue
        ordered = sorted(choices, key=rank)
        supported = [item for item in ordered if item.get("recommendation_basis")]
        current = [
            item for item in ordered
            if item.get("operational_status") == "planned_recorded"
            or (item in supported and item.get("operational_status") == "recommended_now")
        ]
        exact = [item for item in current if (item.get("working_recommendation") or {}).get("quantity") is not None]
        provisional = [item for item in supported if item.get("provisional_plan")]
        upcoming = [item for item in supported if item.get("operational_status") == "upcoming" and item.get("predicted_for")]
        future = [
            item for item in supported
            if item.get("operational_status") == "not_current"
            and item.get("timing_status") == "future"
            and (item.get("lab_evidence_used") or "Operator-selected planned product" in (item.get("recommendation_basis") or []))
        ]
        blocked = [item for item in supported if item.get("operational_status") == "data_needed"]
        applied = [item for item in ordered if item.get("operational_status") == "applied"]
        selectable = exact or current or provisional or upcoming or blocked or applied or future
        if not selectable:
            continue
        selected = selectable[0]
        selected["style_fit_score"] = style_fit(selected)
        selected["style_fit_label"] = style_target
        row = _streamlined_recipe_item(selected)
        matched_context = context_fit_terms(selected)
        if matched_context:
            row["recommendation_basis"] = [
                *(row.get("recommendation_basis") or []),
                "Grape, Etna and style fit: " + ", ".join(matched_context),
            ]
        row["decision_context"] = {
            "variety": (lot or {}).get("variety_summary"),
            "wine_region": vineyard_context.get("wine_region") or "Etna, Sicily",
            "source_blocks": vineyard_context.get("source_blocks"),
            "average_elevation_m": elevation_m,
            "observed_gdd": observed_gdd,
            "target_gdd": target_gdd,
            "soil_types": vineyard_context.get("soil_types"),
            "aspects": vineyard_context.get("aspects"),
            "fruit_condition": (lot or {}).get("fruit_condition"),
            "wine_color": (lot or {}).get("wine_color"),
            "process_stage": (lot or {}).get("process_stage") or (lot or {}).get("stage"),
        }
        alternatives: list[dict[str, Any]] = []
        seen_products = {str(selected.get("product_catalog_id") or selected.get("product_name") or "")}
        for alternative in ordered:
            product_key = str(alternative.get("product_catalog_id") or alternative.get("product_name") or "")
            if product_key in seen_products:
                continue
            seen_products.add(product_key)
            alternative["style_fit_score"] = style_fit(alternative)
            alternative["style_fit_label"] = style_target
            alternatives.append(_streamlined_recipe_item(alternative))
        row["alternatives"] = alternatives
        if selected.get("operational_status") == "planned_recorded":
            current_actions.append(row)
        elif exact:
            current_actions.append(row)
        elif provisional:
            provisional_actions.append(row)
        elif current or blocked:
            required_inputs.append(row)
        elif upcoming or future:
            row["future_step"] = True
            row["operational_status"] = "upcoming"
            next_actions.append(row)
        elif applied:
            completed_steps.append(row)

    order = lambda item: (_RECIPE_STEP_ORDER.get(str(item.get("recipe_role")), 999), str(item.get("product_name") or ""))
    current_actions.sort(key=order)
    provisional_actions.sort(key=order)
    next_actions.sort(key=order)
    required_inputs.sort(key=order)
    completed_steps.sort(key=order)
    evaluated_actions.sort(key=order)
    # The recipe is short because there is only one primary product per cellar
    # decision. Do not cap decision groups: doing so can hide a valid fining,
    # tannin or acid-balance step after it has already passed the evidence gate.
    overflow: list[dict[str, Any]] = []
    displayed_rows = current_actions + provisional_actions + overflow + next_actions + required_inputs + completed_steps + evaluated_actions
    visible_selected = {
        str(item.get("id") or item.get("product_catalog_id") or item.get("product_name") or "")
        for row in displayed_rows for item in [row, *(row.get("alternatives") or [])]
    }
    return {
        "status": "ready" if current_actions else "planning" if provisional_actions else "inputs_needed" if required_inputs else "no_action_now",
        "current_actions": current_actions,
        "provisional_actions": provisional_actions,
        "additional_actions": overflow,
        "next_actions": next_actions,
        "required_inputs": required_inputs,
        "completed_steps": completed_steps,
        "evaluated_actions": evaluated_actions,
        "passed_gate_count": passed_gate_count,
        "hidden_candidate_count": max(0, len(catalog_eligible) - len(visible_selected)),
        "style_intensity": style_intensity,
        "style_target": style_target,
        "recipe_basis": _lot_recipe_basis(lot),
        "selection_policy": "Only necessary vintage-, grape-, Etna-style-, process-trajectory- or laboratory-supported decisions enter the working recipe. Generic future catalog categories stay hidden until a gate, test or operator plan makes them relevant. Once a process gate passes, unused recommendations and their alternatives are removed; applied products remain as history. One primary product is shown per decision; other manufacturers remain step-level alternatives.",
    }


def _applied_recipe_steps(
    additions: list[dict[str, Any]], protocols: list[dict[str, Any]], products: list[dict[str, Any]],
    lot: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Keep actual additions in the recipe even after their protocol stage has passed."""
    protocols_by_name: dict[str, list[dict[str, Any]]] = {}
    for protocol in protocols:
        protocols_by_name.setdefault(normalize_product_name(str(protocol.get("product_name") or "")), []).append(protocol)
    products_by_name = {
        normalize_product_name(str(product.get("product_name") or "")): product for product in products
    }
    rows: list[dict[str, Any]] = []
    seen_events: set[str] = set()
    for event in additions:
        if str(event.get("event_status") or "") != "applied":
            continue
        event_key = str(event.get("id") or "|".join((
            str(event.get("additive_name") or ""), str(event.get("applied_at") or ""),
            str(event.get("quantity") or ""), str(event.get("unit") or ""),
        )))
        if event_key in seen_events:
            continue
        seen_events.add(event_key)
        normalized_name = normalize_product_name(str(event.get("additive_name") or ""))
        matches = protocols_by_name.get(normalized_name) or [
            protocol for protocol_name, named_protocols in protocols_by_name.items()
            if len(protocol_name) >= 5 and (protocol_name in normalized_name or normalized_name in protocol_name)
            for protocol in named_protocols
        ]
        reason = str(event.get("reason_text") or "").casefold()
        protocol = next((item for item in matches if item.get("protocol_code") and str(item["protocol_code"]).casefold() in reason), None)
        protocol = protocol or next((item for item in matches if item.get("protocol_name") and str(item["protocol_name"]).casefold() in reason), None)
        protocol = protocol or (matches[0] if matches else None)
        product = products_by_name.get(normalized_name) or next((
            candidate for product_name, candidate in products_by_name.items()
            if len(product_name) >= 5 and (product_name in normalized_name or normalized_name in product_name)
        ), {})
        basis = {
            **product,
            **(protocol or {}),
            "id": event.get("id") or (protocol or {}).get("id"),
            "product_name": event.get("additive_name") or (protocol or {}).get("product_name"),
            "product_class": (protocol or {}).get("product_class") or product.get("product_class") or event.get("additive_type") or "other",
            "manufacturer": (protocol or {}).get("manufacturer") or product.get("manufacturer") or "Recorded cellar product",
            "operational_status": "applied", "decision_status": "applied",
            "in_cellar": bool(product.get("in_cellar")), "stock": product.get("stock") or [],
        }
        row = _streamlined_recipe_item(basis)
        pre_step_one = any(marker in reason for marker in ("pre-step 1", "pre step 1", "before the first process step"))
        pre_step_one = pre_step_one or ("destemmed" in reason and "before the overnight" in reason)
        early_must_fining = str(basis.get("product_class") or "").casefold() == "fining" and any(
            marker in reason for marker in ("before first racking", "before the first racking", "post-soft-press", "post soft press")
        )
        fermentation_pump_over_enzyme = (
            str(basis.get("product_class") or "").casefold() == "enzyme"
            and any(marker in reason for marker in ("pump-over", "pump over"))
            and "fermentation" in reason
        )
        if fermentation_pump_over_enzyme:
            row.update({
                "recipe_role": "fermentation_support",
                "process_position": "fermentation_pump_over",
                "step_label": "During fermentation",
                "step_order": 44,
                "process_step": "Enzyme addition · fermentation pump-over",
            })
        elif early_must_fining:
            row.update({
                "recipe_role": "press_clarification",
                "process_position": "post_press_pre_rack",
                "step_label": "Post-press",
                "step_order": 15,
                "process_step": "Must fining · after soft press, before first racking",
            })
        elif row.get("recipe_role") == "alcohol_consistency" and any(
            marker in reason for marker in ("active fermentation", "after fermentation began", "during fermentation")
        ):
            row.update({
                "process_position": "active_fermentation_adjustment",
                "step_label": "During fermentation",
                "step_order": 46,
                "process_step": "Alcohol consistency adjustment · active fermentation",
            })
        elif pre_step_one:
            row.update({
                "process_position": "pre_step_1",
                "step_label": "Pre-step 1",
                "step_order": 0,
                "process_step": f"Pre-step 1 · {row['process_step']}",
            })
        row.update({
            "addition_event_id": event.get("id"), "actual_quantity": event.get("quantity"),
            "actual_unit": event.get("unit"), "applied_at": event.get("applied_at"),
            "product_lot": event.get("product_lot"), "reason_text": event.get("reason_text"),
            "recorded_by": event.get("recorded_by") or event.get("approved_by") or event.get("created_by"), "alternatives": [],
        })
        volume_l = float((lot or {}).get("volume_l") or 0)
        quantity = event.get("quantity")
        unit = str(event.get("unit") or "").strip().casefold()
        if quantity not in (None, "") and volume_l > 0 and unit in {"g", "gram", "grams", "kg", "kilogram", "kilograms"}:
            quantity_g = float(quantity) * (1000 if unit.startswith("kg") or unit.startswith("kilogram") else 1)
            row["actual_rate_g_hl"] = round(quantity_g / (volume_l / 100), 2)
            row["actual_rate_unit"] = "g/hL"
            row["actual_rate_basis"] = f"Observed addition divided by the recorded {volume_l:g} L lot volume"
        rows.append(row)
    rows.sort(key=lambda item: (
        int(item.get("step_order") if item.get("step_order") is not None else 999),
        str(item.get("applied_at") or ""), str(item.get("product_name") or ""),
    ))
    return rows


def _sequence_pending_nutrition_after_applied_support(recipe: dict[str, Any]) -> None:
    """Keep the displayed lot sequence faithful to already-completed cellar work.

    A still-pending nutrition decision normally precedes generic fermentation
    support. Once support has actually been applied to this lot, however, the
    pending decision must follow that completed work instead of being numbered
    as an earlier process step.
    """
    completed_support = [
        item for item in recipe.get("used_products") or []
        if item.get("recipe_role") == "fermentation_support"
        and item.get("operational_status") == "applied"
    ]
    if not completed_support:
        return
    after_order = max(int(item.get("step_order") or 0) for item in completed_support) + 1
    for collection in ("current_actions", "provisional_actions", "next_actions", "required_inputs"):
        for item in recipe.get(collection) or []:
            if item.get("recipe_role") != "fermentation_nutrition":
                continue
            item["step_order"] = max(int(item.get("step_order") or 0), after_order)
            item["process_position"] = "after_completed_fermentation_support"


def _sequence_lab_driven_alcohol_adjustment(recipe: dict[str, Any]) -> None:
    """Place a newly calculated alcohol correction where it became actionable.

    Alcohol consistency starts as an early planning decision, but a correction
    calculated from a later fermentation laboratory report is not an early
    cellar step.  Keep the completed timeline authoritative and place the
    pending correction immediately after the latest completed operation.
    """
    completed = [
        item for item in recipe.get("used_products") or []
        if item.get("operational_status") == "applied"
    ]
    if not completed:
        return
    after_order = max(int(item.get("step_order") or 0) for item in completed) + 1
    for collection in ("current_actions", "provisional_actions", "next_actions", "required_inputs"):
        for item in recipe.get(collection) or []:
            if item.get("recipe_role") != "alcohol_consistency":
                continue
            recommendation = item.get("working_recommendation") or {}
            if recommendation.get("status") not in {"recommended_now", "input_needed"}:
                continue
            item["step_order"] = max(int(item.get("step_order") or 0), after_order)
            item["process_position"] = "current_lab_driven_adjustment"
            item["step_label"] = "Current fermentation"
            item["process_step"] = "Alcohol consistency adjustment · after current laboratory result"


def nutrient_context_for_recipe(
    lot: dict[str, Any], recipe: dict[str, Any], lab_evidence: dict[str, Any] | None,
) -> dict[str, Any]:
    """Relate alcohol adjustment to nutrition without inventing another dose."""
    used_nutrients = []
    total_g = 0.0
    latest_applied = ""
    for item in recipe.get("used_products") or []:
        name = str(item.get("product_name") or "")
        normalized = normalize_product_name(name)
        if str(item.get("product_class") or "").casefold() != "nutrient" and "nutriferm" not in normalized:
            continue
        quantity = item.get("actual_quantity")
        unit = str(item.get("actual_unit") or "").strip().casefold()
        quantity_g = None
        if quantity not in (None, "") and unit in {"g", "gram", "grams", "kg", "kilogram", "kilograms"}:
            quantity_g = float(quantity) * (1000 if unit.startswith("kg") or unit.startswith("kilogram") else 1)
            total_g += quantity_g
        applied_at = str(item.get("applied_at") or "")
        latest_applied = max(latest_applied, applied_at)
        used_nutrients.append({
            "product_name": name, "quantity": quantity, "unit": item.get("actual_unit"),
            "quantity_g": round(quantity_g, 2) if quantity_g is not None else None,
            "applied_at": item.get("applied_at"),
        })

    metrics = (lab_evidence or {}).get("metrics") or {}
    yan_metric = metrics.get("yan") or metrics.get("apa") or {}
    yan_value = yan_metric.get("value") if yan_metric.get("value") is not None else lot.get("yan_mg_l")
    yan_at = str(yan_metric.get("sampled_at") or yan_metric.get("lab_date") or lot.get("yan_sampled_at") or "")
    result_after_last_addition = bool(yan_at and (not latest_applied or yan_at[:10] > latest_applied[:10]))

    alcohol_action = next((
        item for collection in ("current_actions", "provisional_actions", "required_inputs", "next_actions")
        for item in (recipe.get(collection) or [])
        if item.get("recipe_role") == "alcohol_consistency"
    ), None)
    alcohol_working = (alcohol_action or {}).get("working_recommendation") or {}
    sugar_kg = alcohol_working.get("quantity") if str(alcohol_working.get("unit") or "").casefold() == "kg" else None
    sugar_planned = bool(sugar_kg is not None and float(sugar_kg) > 0 and alcohol_working.get("status") != "not_indicated")
    needs_apa = bool(used_nutrients and not result_after_last_addition)
    status = "apa_required_before_more_nutrient" if needs_apa else "current_apa_available" if yan_value is not None else "apa_required"
    if needs_apa:
        message = (
            f"{total_g:g} g of yeast nutrient is already recorded. The latest APA/YAN result predates the most recent "
            "nutrient addition, so run a current APA/YAN and review Babo/density trajectory before any further nutrient. "
            "The sugar adjustment changes fermentable load but does not by itself authorize another nutrient dose."
        )
    elif yan_value is None:
        message = (
            "Run APA/YAN before setting a nutrient dose. A sugar adjustment changes fermentable load but does not by "
            "itself authorize nutrient; use the current fermentation trajectory and product timing window as well."
        )
    else:
        message = (
            "Use this current APA/YAN together with Babo/density progress and the saved alcohol target. Sugar changes "
            "fermentable load, but nutrient remains a separate evidence-based decision."
        )
    return {
        "status": status, "yan_mg_l": yan_value, "yan_sampled_at": yan_at or None,
        "yan_target_mg_l": float(lot.get("yan_target_mg_l") or 150),
        "latest_nutrient_applied_at": latest_applied or None,
        "applied_nutrients": used_nutrients, "applied_total_g": round(total_g, 2),
        "sugar_adjustment_planned": sugar_planned,
        "sugar_adjustment_kg": round(float(sugar_kg), 2) if sugar_kg is not None else None,
        "alcohol_target_pct": lot.get("target_potential_alcohol_pct"),
        "message": message,
        "timing_guard": "Do not schedule routine nitrogen supplementation after the one-third sugar-depletion window; use a qualified corrective protocol only if the measured fermentation trajectory indicates it.",
        "source_url": "https://www.enartis.com/datasheets/TECHNICAL-DATA-SHEET/DE/TDS-DE-NutrifermAdvance.pdf",
    }


def _gate_nutrients_after_recorded_addition(recipe: dict[str, Any], context: dict[str, Any]) -> None:
    """Require fresh APA evidence before presenting another nutrient as ready."""
    if context.get("status") != "apa_required_before_more_nutrient":
        return
    requirement = "Record a current APA/YAN result and current Babo/density trajectory before another yeast-nutrient dose."
    gated: list[dict[str, Any]] = []
    for collection in ("current_actions", "provisional_actions", "next_actions"):
        retained = []
        for item in recipe.get(collection) or []:
            if item.get("recipe_role") != "fermentation_nutrition":
                retained.append(item)
                continue
            if item.get("operational_status") == "planned_recorded":
                item["blockers"] = list(dict.fromkeys([requirement, *(item.get("blockers") or [])]))
                item["working_recommendation"] = {
                    "status": "input_needed", "rate": None, "quantity": None,
                    "unit": (item.get("working_recommendation") or {}).get("unit") or (item.get("projection") or {}).get("unit"),
                    "rationale": "The selected repeat product is retained, but its quantity must be recalculated from the new APA/YAN and current fermentation trajectory.",
                }
                retained.append(item)
                continue
            item["operational_status"] = "data_needed"
            item["provisional_plan"] = False
            item["blockers"] = list(dict.fromkeys([requirement, *(item.get("blockers") or [])]))
            gated.append(item)
        recipe[collection] = retained
    existing = recipe.get("required_inputs") or []
    keys = {str(item.get("id") or item.get("product_name") or "") for item in existing}
    for item in gated:
        key = str(item.get("id") or item.get("product_name") or "")
        if key not in keys:
            existing.append(item)
            keys.add(key)
    recipe["required_inputs"] = sorted(existing, key=lambda item: (int(item.get("step_order") or 999), str(item.get("product_name") or "")))
    if gated and not recipe.get("current_actions"):
        recipe["status"] = "inputs_needed"


def _recipe_temperature_plan(
    lot: dict[str, Any], readings: list[dict[str, Any]], now: datetime,
) -> dict[str, Any]:
    """Return a visible working target without inventing product-specific limits."""
    color = str(lot.get("wine_color") or "").casefold()
    stage = str(lot.get("process_stage") or lot.get("stage") or "must").casefold()
    intensity = int(lot.get("recipe_style_intensity") if lot.get("recipe_style_intensity") is not None else 50)
    latest = next((row for row in reversed(readings) if row.get("temp_c") is not None), None)
    current = _mlf_number(latest["temp_c"]) if latest else None
    current_at = latest.get("observed_at") if latest else None
    if stage in {"post-fermentation", "aging", "stability", "bottling"}:
        minimum, maximum = ((18.0, 22.0) if stage == "post-fermentation" and color == "red" else (12.0, 16.0))
        context = "Post-fermentation and aging working range"
    elif color == "white":
        minimum, maximum = (14.0, 17.0) if intensity < 34 else (16.0, 20.0) if intensity > 66 else (15.0, 18.0)
        context = "White alcoholic-fermentation working range"
    elif color in {"rose", "rosé"}:
        minimum, maximum = (15.0, 18.0) if intensity < 34 else (17.0, 20.0) if intensity > 66 else (16.0, 19.0)
        context = "Rosé alcoholic-fermentation working range"
    else:
        minimum, maximum = (20.0, 24.0) if intensity < 34 else (24.0, 28.0) if intensity > 66 else (22.0, 26.0)
        context = "Red alcoholic-fermentation working range"
    state = "reading_needed" if current is None else "below_target" if current < minimum else "above_target" if current > maximum else "in_range"
    action = (
        "Record the tank temperature before the next recipe action." if state == "reading_needed" else
        f"Current temperature is below the {minimum:g}–{maximum:g} °C working range; warm gradually and confirm the yeast/product sheet before acting." if state == "below_target" else
        f"Current temperature is above the {minimum:g}–{maximum:g} °C working range; cool gradually and confirm the yeast/product sheet before acting." if state == "above_target" else
        f"Current temperature is within the {minimum:g}–{maximum:g} °C working range."
    )
    return {
        "current_c": current, "current_at": current_at, "target_min_c": minimum, "target_max_c": maximum,
        "state": state, "context": context, "action": action,
        "monitoring": "Check and record temperature at least twice daily during active fermentation and after inoculation, additions, pump-overs or cooling changes.",
        "basis": "Working cellar target from wine color, process stage and selected style. The current product data sheet and enologist direction supersede this target.",
        "generated_at": now,
    }


def _item_temperature_guidance(item: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    role = str(item.get("recipe_role") or "")
    if item.get("process_position") == "pre_step_1":
        return {"state": "recorded_pre_step", "target_min_c": None, "target_max_c": None, "action": "Pre-step addition: record the must temperature at application and retain the defined cold-hold or pre-fermentation target; do not infer a retrospective temperature.", "basis": "Recorded process position; exact product-sheet limits remain authoritative."}
    if role in {"primary_yeast", "fermentation_nutrition", "fermentation_correction"}:
        return dict(plan)
    if role == "malolactic_fermentation":
        return {"state": "stage_target", "target_min_c": 18.0, "target_max_c": 22.0, "action": "Use 18–22 °C as the working MLF range only when MLF is active; confirm the selected bacteria sheet and wine conditions.", "basis": "Stage-level working target; product data sheet and enologist direction supersede it."}
    return {"state": "product_specific", "target_min_c": None, "target_max_c": None, "action": "Record temperature at application and follow the selected product data sheet; no unsupported product-specific temperature is inferred.", "basis": "Product-specific temperature guidance is required for this step."}


def _mlf_evidence_stamp(value: Any, *, calendar_date: bool = False) -> datetime | None:
    """Qualify estate civil timestamps for ordering and calendar-day checks.

    Aware timestamps retain their instant. Existing naive cellar timestamps
    use the estate civil clock convention, never an assumed UTC clock; reject
    ambiguous/nonexistent local times rather than guessing a DST fold. This
    does not create a historical sensor-clock claim. A laboratory DATE is valid
    only for calendar-day freshness, never as a temperature observation time.
    """
    if isinstance(value, datetime):
        stamp = value
    elif calendar_date and isinstance(value, date):
        stamp = datetime.combine(value, datetime.min.time())
    elif isinstance(value, str):
        pattern = r"\d{4}-\d{2}-\d{2}" if calendar_date else r"(?!)"
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?", value) and not re.fullmatch(pattern, value):
            return None
        try:
            stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    try:
        if stamp.tzinfo is None:
            zone = estate_now().tzinfo
            first = stamp.replace(tzinfo=zone, fold=0)
            second = stamp.replace(tzinfo=zone, fold=1)
            if first.utcoffset() != second.utcoffset():
                return None
            stamp = first
        return stamp.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def _mlf_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _mlf_current_temperature(readings: list[dict[str, Any]], now: datetime | None) -> float | None:
    if now is None:
        return None
    rows = [row for row in readings if row.get("temp_c") is not None]
    dated = [(_mlf_evidence_stamp(row.get("observed_at")), _mlf_number(row["temp_c"])) for row in rows]
    if not dated or any(stamp is None for stamp, _ in dated):
        return None
    latest = max(stamp for stamp, _ in dated)
    values = {value for stamp, value in dated if stamp == latest}
    if latest > now or estate_now(latest).date() != estate_now(now).date() or len(values) != 1:
        return None
    return next(iter(values))


def additive_prediction_pipeline(
    lot: dict[str, Any], protocols: list[dict[str, Any]], readings: list[dict[str, Any]],
    additions: list[dict[str, Any]], *, products: list[dict[str, Any]] | None = None,
    lab_evidence: dict[str, Any] | None = None, test_requests: list[dict[str, Any]] | None = None,
    learned_additions: list[dict[str, Any]] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Build a source-backed, enologist-controlled recipe forecast."""
    mlf_now = _mlf_evidence_stamp(now) if now is not None else estate_now().astimezone(timezone.utc)
    now = (now or datetime.now()).replace(tzinfo=None)
    color = str(lot.get("wine_color") or "").casefold()
    stage = str(lot.get("process_stage") or lot.get("stage") or "must").casefold()
    mlf_intent = str(lot.get("mlf_intent") or "undecided").casefold()
    active_test_analytes: dict[str, str] = {}
    for request in test_requests or []:
        status = str(request.get("status") or "").casefold()
        if status not in {"scheduled", "sampled", "result_received"}:
            continue
        raw_analytes = request.get("analytes_json") or []
        if isinstance(raw_analytes, str):
            try:
                raw_analytes = json.loads(raw_analytes)
            except (TypeError, ValueError):
                raw_analytes = [part.strip() for part in raw_analytes.split(",")]
        for analyte in raw_analytes if isinstance(raw_analytes, list) else []:
            code = _normalized_lab_code(str(analyte))
            if code:
                active_test_analytes[code] = status
    valid_density = sorted(
        [(stamp, float(row["density_sg"])) for row in readings if (stamp := _parse_time(row.get("observed_at"))) and row.get("density_sg") is not None],
        key=lambda item: item[0],
    )
    density_start = valid_density[0][1] if valid_density else None
    density_latest = valid_density[-1][1] if valid_density else None
    density_drop_points = round((density_start - density_latest) * 1000, 1) if density_start is not None and density_latest is not None else None
    drop_rate = None
    if len(valid_density) >= 2:
        elapsed_days = (valid_density[-1][0] - valid_density[0][0]).total_seconds() / 86400
        if elapsed_days > 0:
            drop_rate = max(0.0, (valid_density[0][1] - valid_density[-1][1]) * 1000 / elapsed_days)
    valid_babo = sorted(
        [(stamp, float(row["babo"])) for row in readings if (stamp := _parse_time(row.get("observed_at"))) and row.get("babo") is not None],
        key=lambda item: item[0],
    )
    # Progress is anchored to the first accepted must reading. A later high
    # outlier must not move the starting point or product timing window.
    babo_start = valid_babo[0][1] if valid_babo else None
    babo_latest = valid_babo[-1][1] if valid_babo else None
    babo_progress_pct = round(max(0.0, min(100.0, (babo_start - babo_latest) / babo_start * 100)), 1) if babo_start else None
    babo_drop_rate = None
    if len(valid_babo) >= 2:
        elapsed_days = (valid_babo[-1][0] - valid_babo[-2][0]).total_seconds() / 86400
        if elapsed_days > 0:
            babo_drop_rate = max(0.0, (valid_babo[-2][1] - valid_babo[-1][1]) / elapsed_days)
    applied_events = [item for item in additions if item.get("event_status") == "applied"]
    stage_phase = {
        "receiving": 0, "intake": 0, "must": 0, "pre-fermentation": 0, "inoculation": 0,
        "fermentation": 1, "fermenting": 1, "primary-fermentation": 1, "maceration": 1,
        "pressing": 2, "pressed": 2, "transfer": 2, "racking": 2, "settling": 2,
        "post-fermentation": 2, "wine": 2, "malo": 2, "malolactic": 2, "clarification": 2,
        "aging": 3, "stabilization": 3, "pre-bottling": 3, "bottling": 4, "bottled": 4,
    }.get(stage.replace("_", "-"))
    early_gate_final_phase = {
        "inoculation": 0, "pressing": 0, "alcohol_consistency": 1,
        "crusher_or_fermentation": 1, "pump_over": 1, "first_pump_over": 1,
        "density_drop_30": 1, "sanitary_evidence": 1, "sluggish_fermentation": 1,
    }
    protocol_counts: dict[str, int] = {}
    product_by_id = {str(item.get("id") or ""): item for item in (products or [])}
    for item in protocols:
        key = str(item.get("product_catalog_id") or "")
        protocol_counts[key] = protocol_counts.get(key, 0) + 1
    candidates: list[dict[str, Any]] = []
    for protocol in protocols:
        colors = {item.strip().casefold() for item in str(protocol.get("wine_colors") or "any").split(",")}
        if "any" not in colors and color not in colors:
            continue
        protocol_stages = {
            item.strip().casefold().replace("_", "-")
            for item in str(protocol.get("process_stages") or "").split(",") if item.strip()
        }
        stage_groups = {
            "must": {"receiving", "intake", "must", "pre-fermentation", "inoculation"},
            "fermentation": {"fermentation", "fermenting", "primary-fermentation", "maceration"},
            "malo": {"malo", "malolactic", "post-fermentation"},
            "aging": {"pressing", "pressed", "transfer", "racking", "settling", "clarification", "stabilization", "aging"},
            "bottled": {"bottling", "bottled"},
            "closed": {"closed"},
        }
        active_stages = stage_groups.get(stage.replace("_", "-"), {stage.replace("_", "-")})
        # Keep the full relevant batch plan available across stages. The
        # trigger-specific timing logic below decides whether the step is due,
        # upcoming, passed or not indicated; stage filtering here previously
        # made legitimate clarification and acid/tannin decisions disappear.
        projection = project_product_quantity(
            lot.get("volume_l") or lot.get("initial_l"),
            {**protocol, "dose_verified": bool(protocol.get("dose_unit"))},
            fruit_kg=lot.get("fruit_kg"),
        )
        blockers: list[str] = []
        advisory: list[str] = []
        trigger = str(protocol.get("trigger_code") or "")
        if projection["status"] != "calculated":
            if trigger == "mlf_inoculation" and projection["status"] == "technical_sheet_required":
                advisory.append("VP41 uses whole-sachet coverage from the exact MBR label; no mass-rate projection is permitted.")
            elif projection["status"] == "technical_sheet_required" and not protocol.get("dose_unit"):
                blockers.append("Record the enologist-selected bench-trial rate; this product has no default dose in the system.")
            else:
                blockers.append("Record the lot volume or grape weight required by this product-sheet dose.")
        required_labs = [item.strip() for item in str(protocol.get("required_lab_analytes") or "").split(",") if item.strip()]
        product_class = str(protocol.get("product_class") or "").casefold()
        used_labs: list[dict[str, Any]] = []
        if lab_evidence is not None:
            metrics = lab_evidence.get("metrics") or {}
            max_age = int(protocol.get("lab_max_age_days") or 0)
            for code in required_labs:
                evidence = metrics.get(code)
                if not evidence:
                    message = f"Link a current {code.replace('_', ' ')} laboratory result to this exact wine lot."
                    if product_class == "yeast":
                        advisory.append(f"{message} This refines the inoculation rate and nutrition plan but does not block the yeast recommendation.")
                    elif trigger == "density_drop_30" and code == "turbidity":
                        advisory.append(message)
                    else:
                        blockers.append(message)
                    continue
                used_labs.append(evidence)
                if trigger != "mlf_inoculation" and max_age and evidence.get("age_days") is not None and int(evidence["age_days"]) > max_age:
                    advisory.append(f"Consider repeating {code.replace('_', ' ')}: the linked result is {evidence['age_days']} days old (working freshness target {max_age}).")
        timing_status, timing_detail, predicted_for = "future", "Not yet at the product-sheet timing gate.", None
        if trigger == "inoculation":
            is_nutrient = product_class == "nutrient"
            if lot.get("yan_mg_l") is None:
                message = "Measure YAN/APA to refine the nutrition plan; one valid result is sufficient."
                (blockers if is_nutrient else advisory).append(message)
            if lot.get("potential_alcohol_pct") is None:
                message = "Record calculated potential alcohol to refine the yeast working rate."
                (blockers if is_nutrient else advisory).append(message)
            yan_sufficient = lot.get("yan_mg_l") is not None and float(lot.get("yan_mg_l")) >= float(lot.get("yan_target_mg_l") or 150)
            if is_nutrient and yan_sufficient:
                timing_status = "not_indicated"
                timing_detail = "Recorded YAN/APA already meets the working target; this inoculation nutrient is not currently indicated."
            else:
                timing_status = "due" if stage in {"must", "pre-fermentation"} else "future"
                timing_detail = "Inoculation window is active now." if timing_status == "due" else "This inoculation window is not current."
        elif trigger == "alcohol_consistency":
            if lot.get("potential_alcohol_pct") is None:
                blockers.append("Record current potential alcohol from Babo/calculation or an exact-lot laboratory result.")
            if lot.get("target_potential_alcohol_pct") is None:
                blockers.append("Set the estate target potential alcohol for this lot so split lots can be held to one target.")
            timing_status = "due" if stage in {"receiving", "must", "pre-fermentation", "fermentation"} else "future"
            timing_detail = "Calculate the rectified grape-must quantity now from measured potential alcohol, verified volume and the estate target." if timing_status == "due" else "Alcohol-consistency enrichment is only calculated during the active must/fermentation window."
            advisory.append("Compliance warning only: confirm the current vintage and denomination rules before use; the technical quantity remains visible.")
        elif trigger == "pressing":
            timing_status = "due" if stage in {"receiving", "pressing", "must"} else "future"
            timing_detail = "Add uniformly to the juice after pressing for settling or flotation." if timing_status == "due" else "The post-press clarification-enzyme window has passed or is not active."
        elif trigger == "crusher_or_fermentation":
            if str(protocol.get("protocol_code") or "") == "sound_must" and str(lot.get("fruit_condition") or "unknown").casefold() == "unknown":
                blockers.append("Record whether the fruit is sound or mold-affected before choosing the tannin range.")
            timing_status = "due" if stage in {"receiving", "must", "fermentation"} else "future"
            timing_detail = "Crusher/maceration window is active; confirm fruit condition and exact rate." if timing_status == "due" else "Extraction-enzyme window is not current."
        elif trigger in {"pump_over", "first_pump_over"}:
            timing_status = "due" if stage == "fermentation" else "future"
            timing_detail = "Confirm the applicable pump-over and selected purpose with the enologist." if timing_status == "due" else "Waiting for the alcoholic-fermentation pump-over window."
        elif trigger == "density_drop_30":
            if lot.get("yan_mg_l") is None: blockers.append("Measure YAN/APA; nutrient quantity cannot be selected from a deficit assumption.")
            if lot.get("potential_alcohol_pct") is None: blockers.append("Record potential alcohol for the nutrient decision.")
            if lot.get("must_turbidity_ntu") is None: advisory.append("Confirm must turbidity when available; the current recommendation uses YAN/APA, potential alcohol and fermentation progress.")
            if density_drop_points is None and babo_progress_pct is None:
                blockers.append("Record at least two dated density or Babo readings.")
                timing_detail = "Waiting for density or Babo evidence for the first-third fermentation gate."
            elif density_drop_points is not None and density_drop_points >= 30:
                timing_status, timing_detail = "due", f"Density has fallen about {density_drop_points:g} points; the first-third review gate is active."
            elif babo_progress_pct is not None and 25 <= babo_progress_pct <= 45:
                timing_status, timing_detail = "due", f"Babo has fallen from {babo_start:g} to {babo_latest:g} ({babo_progress_pct:g}% apparent progress); the first-third nutrition window is active."
            elif babo_progress_pct is not None and babo_progress_pct > 45:
                timing_status, timing_detail = "past", f"Babo has fallen from {babo_start:g} to {babo_latest:g} ({babo_progress_pct:g}% apparent progress); the routine first-third nutrition window has passed."
            elif drop_rate and drop_rate > 0:
                remaining_days = max(0.0, (30 - density_drop_points) / drop_rate)
                predicted_for = now + timedelta(days=remaining_days)
                timing_status, timing_detail = "predicted", f"About {30-density_drop_points:g} density points remain to the product-sheet timing gate."
            else:
                timing_detail = "Density is not falling enough to forecast the 30-point gate."
        elif trigger == "sanitary_evidence":
            laccase = lot.get("laccase_u_ml")
            affected = str(lot.get("fruit_condition") or "unknown").casefold() in {"botrytis", "infected"}
            if laccase is None and not affected:
                blockers.append("Record Botrytis/fruit condition or measured laccase evidence before this use case.")
            timing_status = "due" if affected or (laccase is not None and float(laccase) > 2) else "future"
            timing_detail = "Sanitary evidence supports immediate enologist review." if timing_status == "due" else "No qualifying sanitary trigger is recorded."
        elif trigger == "ageing_review":
            filtration = _parse_time(lot.get("planned_filtration_at"))
            if not filtration:
                blockers.append("Record the planned filtration date to protect the minimum contact time.")
            else:
                predicted_for = filtration - timedelta(hours=float(protocol.get("minimum_contact_hours") or 0))
                timing_status = "due" if now >= predicted_for and stage == "aging" else "predicted"
                timing_detail = "Review now to preserve the minimum pre-filtration contact time." if timing_status == "due" else "Forecast from the planned filtration date and required contact time."
            advisory.append("Run and record a sensory bench trial before an ageing treatment.")
        elif trigger == "bench_trial":
            early_white_fining = product_class == "fining" and color in {"white", "rose", "rosé"} and stage == "fermentation"
            timing_status = "due" if stage in {"must", "wine", "aging", "clarification", "post-fermentation"} or early_white_fining else "future"
            timing_detail = "The product is eligible for a progressive laboratory/sensory bench trial; no cellar dose is selected yet." if timing_status == "due" else "Waiting for the applicable must/wine fining stage."
            blockers.append("Run and record a progressive bench trial, including the selected exact rate and outcome.")
        elif trigger == "sluggish_fermentation":
            trajectory_rate = drop_rate if drop_rate is not None else babo_drop_rate
            trajectory_unit = "density points/day" if drop_rate is not None else "Babo/day"
            if len(valid_density) < 2 and len(valid_babo) < 2:
                blockers.append("Record at least two dated density or Babo readings before diagnosing sluggish or stuck fermentation.")
                timing_detail = "Waiting for a supported fermentation trajectory."
            elif stage != "fermentation":
                timing_detail = "Corrective nutrient protocol is only relevant during alcoholic fermentation."
            elif trajectory_rate is not None and trajectory_rate <= (2 if drop_rate is not None else 0.5):
                timing_status = "due"
                timing_detail = f"Fermentation is falling only {trajectory_rate:g} {trajectory_unit}; the corrective protocol may be indicated."
            else:
                timing_status = "not_indicated"
                timing_detail = f"The active trajectory ({trajectory_rate:g} {trajectory_unit}) does not support a sluggish/stuck correction." if trajectory_rate is not None else "Fermentation trajectory is not conclusive."
        elif trigger == "acidification_bench_trial":
            timing_status = "due" if stage in {"must", "fermentation", "wine", "aging"} else "future"
            timing_detail = "Current pH and total acidity can support an acidification bench trial; the enologist must define the target and rate." if timing_status == "due" else "Acidification review is not at an active must/wine stage."
            blockers.append("Record the selected acidification bench-trial rate in g/L and confirm the applicable legal limit.")
        elif trigger == "mlf_inoculation":
            # Primary alcoholic fermentation alone is not an instruction to
            # start MLF. Keep the option in the future plan until the lot is
            # explicitly moved to a post-fermentation/MLF stage.
            if mlf_intent == "block":
                timing_status = "not_indicated"
                timing_detail = "Malolactic fermentation is explicitly blocked for this lot; preserve the decision until the enologist changes it."
            elif color == "white" and mlf_intent == "undecided":
                timing_status = "not_indicated"
                timing_detail = "Choose allow or block for this lot's malolactic fermentation before selecting an MLF product."
            else:
                timing_status = "due" if stage in {"post-fermentation", "wine", "aging"} else "future"
                timing_detail = "Review MLF feasibility, exact sachet coverage and inoculation timing now." if timing_status == "due" else "The malolactic-inoculation window is not current."
                mlf_plan = lot.get("mlf_purchase_plan") or {}
                if not mlf_plan.get("exact_label_confirmed"):
                    blockers.append("Confirm the exact sachet coverage on the VP41 MBR label; VP41 1-STEP is a separate protocol.")
                if not mlf_plan.get("suitability_confirmed"):
                    blockers.append("Confirm VP41 suitability and timing with Sebastiano/enologist before dosing.")
                if str(mlf_plan.get("volume_basis") or "") != "current_measured_wine":
                    blockers.append("Record the current measured wine volume; purchase estimates and old must volumes cannot drive inoculation.")
                latest_temp = _mlf_current_temperature(readings, mlf_now)
                if latest_temp is None:
                    blockers.append("Record an unambiguous dated wine temperature from the current estate day for the MLF feasibility gate.")
                elif latest_temp <= 16:
                    blockers.append("Current temperature must be above 16 °C for the VP41 MBR feasibility review.")
                mlf_metrics = (lab_evidence or {}).get("metrics") or {}
                max_mlf_lab_age = int(protocol.get("lab_max_age_days") or 3)
                fresh_metrics = {}
                for code in sorted(set(required_labs) | {"ph", "actual_alcohol", "total_so2"}):
                    evidence = mlf_metrics.get(code) or {}
                    stamp = _mlf_evidence_stamp(evidence.get("sampled_at") or evidence.get("lab_date"), calendar_date=True)
                    value = _mlf_number(evidence.get("value"))
                    if (mlf_now is None or stamp is None or stamp > mlf_now or value is None or evidence.get("decision_usable") is False
                            or not 0 <= (estate_now(mlf_now).date() - estate_now(stamp).date()).days <= max_mlf_lab_age):
                        blockers.append(f"Link valid nonfuture {code.replace('_', ' ')} laboratory evidence within the {max_mlf_lab_age}-day MLF freshness limit.")
                    else:
                        fresh_metrics[code] = value
                ph_value = fresh_metrics.get("ph")
                alcohol_value = fresh_metrics.get("actual_alcohol")
                total_so2_value = fresh_metrics.get("total_so2")
                if ph_value is not None and float(ph_value) <= 3.1:
                    blockers.append("Current pH is at or below 3.1; VP41 MBR suitability needs specific enologist confirmation.")
                if alcohol_value is not None and float(alcohol_value) > 16:
                    blockers.append("Current alcohol exceeds the published 16% vol VP41 tolerance.")
                elif alcohol_value is not None and float(alcohol_value) > 14.5:
                    advisory.append("Alcohol above 14.5% vol is a limiting condition; use the more conservative temperature and feasibility review.")
                if total_so2_value is not None and float(total_so2_value) > 60:
                    blockers.append("Current total SO₂ exceeds the published 60 mg/L VP41 tolerance.")
                elif total_so2_value is not None and float(total_so2_value) > 45:
                    advisory.append("Total SO₂ above 45 mg/L is a limiting condition, especially at low pH.")
                advisory.append("Monitor malic acid every 2-4 days and confirm completion before stabilization.")
        elif trigger == "pre_bottling_bench":
            timing_status = "due" if stage in {"wine", "aging", "clarification", "post-fermentation", "pre-bottling", "bottling"} else "future"
            timing_detail = "A progressive sensory and stability trial can be scheduled for the pre-bottling decision." if timing_status == "due" else "Waiting for the wine-aging or pre-bottling stage."
            blockers.append("Record the progressive bench-trial result, selected exact rate and required stability checks.")
        elif trigger == "tirage":
            timing_status = "due" if stage in {"tirage", "sparkling", "secondary-fermentation"} else "future"
            timing_detail = "The traditional-method tirage window is active." if timing_status == "due" else "This protocol is reserved for a recorded traditional-method tirage plan."
            blockers.append("Record the tirage plan and current base-wine chemistry before selecting this product.")
        elif trigger == "must_clarification":
            timing_status = "due" if stage in {"pressing", "must", "clarification"} else "future"
            timing_detail = "Must clarification is active; select the temperature/settling-time rate and plan the pectin test." if timing_status == "due" else "The must-clarification window is not current."
            blockers.append("Record must temperature, turbidity and the post-treatment pectin-test result.")
        elif trigger == "clarification_enzyme":
            timing_status = "due" if stage in {"post-fermentation", "clarification", "aging"} else "future"
            timing_detail = "The clarification/filterability enzyme window is active; preserve the product-sheet contact time before filtration." if timing_status == "due" else "Waiting for the applicable fermentation or post-fermentation clarification stage."
            filtration = _parse_time(lot.get("planned_filtration_at"))
            contact_hours = float(protocol.get("minimum_contact_hours") or 0)
            if filtration and contact_hours:
                latest_addition = filtration - timedelta(hours=contact_hours)
                predicted_for = latest_addition
                if now > latest_addition:
                    blockers.append("The planned filtration date does not leave the verified minimum enzyme contact time.")
            elif contact_hours:
                advisory.append("Record the planned filtration date to verify the minimum enzyme contact time.")
        elif trigger == "mlf_activation":
            if mlf_intent == "block":
                timing_status = "not_indicated"
                timing_detail = "Malolactic fermentation is explicitly blocked for this lot."
            elif color == "white" and mlf_intent == "undecided":
                timing_status = "not_indicated"
                timing_detail = "Choose allow or block for this lot's malolactic fermentation before selecting an MLF activator."
            else:
                timing_status = "due" if stage in {"post-fermentation", "wine", "aging"} else "future"
                timing_detail = "The MLF activation review is active; confirm feasibility and the selected bacteria timing." if timing_status == "due" else "Waiting for the supported malolactic-fermentation window."
                advisory.append("Monitor malic acid every 2-4 days and confirm completion before stabilization.")
        elif trigger == "microbial_control":
            timing_status = "due" if stage in {"post-fermentation", "wine", "aging", "clarification"} else "future"
            timing_detail = "A linked microbiology result supports review of this post-fermentation control protocol." if timing_status == "due" else "This protocol is reserved for post-fermentation wine with laboratory evidence."
            advisory.append("Repeat the relevant microbiology test after the product-sheet contact period and record the result.")
        elif trigger == "lees_ageing":
            timing_status = "due" if stage in {"wine", "aging"} else "future"
            timing_detail = "Lees-aging review is active; confirm temperature, contact time and stirring controls." if timing_status == "due" else "Waiting for the wine-aging stage."
            blockers.append("Record the lees-aging plan and sensory trial before treatment.")
        if (
            timing_status == "future"
            and stage_phase is not None
            and trigger in early_gate_final_phase
            and stage_phase > early_gate_final_phase[trigger]
        ):
            timing_status = "past"
            predicted_for = None
            timing_detail = "This process gate has passed; the recipe now retains only a product that was actually recorded as used."
        matching_applied = [item for item in applied_events if normalize_product_name(str(item.get("additive_name") or "")) == normalize_product_name(str(protocol.get("product_name") or ""))]
        protocol_applied = trigger != "alcohol_consistency" and bool(matching_applied) and (
            protocol_counts.get(str(protocol.get("product_catalog_id") or ""), 0) <= 1
            or any(str(protocol.get("protocol_code") or "").casefold() in str(item.get("reason_text") or "").casefold() or str(protocol.get("protocol_name") or "").casefold() in str(item.get("reason_text") or "").casefold() for item in matching_applied)
        )
        matching_planned = [item for item in additions if item.get("event_status") == "planned" and normalize_product_name(str(item.get("additive_name") or "")) == normalize_product_name(str(protocol.get("product_name") or ""))]
        repeat_planned = any(
            marker in str(item.get("reason_text") or "").casefold()
            for item in matching_planned
            for marker in ("[recipe-repeat-plan]", "[recipe-product-choice:")
        )
        if protocol_applied and not repeat_planned:
            decision_status = "applied"
        elif blockers:
            decision_status = "blocked"
        elif timing_status == "due":
            decision_status = "review_due"
        else:
            decision_status = "forecast"
        if repeat_planned:
            operational_status = "planned_recorded"
        elif protocol_applied:
            operational_status = "applied"
        elif matching_planned:
            operational_status = "planned_recorded"
        elif timing_status == "due" and blockers:
            operational_status = "data_needed"
        elif timing_status == "due":
            operational_status = "recommended_now"
        elif timing_status == "past":
            operational_status = "timing_passed"
        elif timing_status == "not_indicated":
            operational_status = "not_indicated"
        elif timing_status == "predicted":
            operational_status = "upcoming"
        else:
            operational_status = "not_current"
        dose_recommendation = working_dose_recommendation(lot, protocol, projection, readings, blockers, timing_status, additions, lab_evidence, learned_additions)
        if trigger == "alcohol_consistency" and dose_recommendation.get("status") == "not_indicated":
            decision_status = "forecast"
            operational_status = "not_indicated"
        catalog_product = product_by_id.get(str(protocol.get("product_catalog_id") or "")) or {}
        recommendation_basis: list[str] = []
        if used_labs:
            recommendation_basis.append("Exact-lot laboratory evidence: " + ", ".join(sorted({str(item.get("code") or "result") for item in used_labs})))
        pending_analytes = sorted({
            _normalized_lab_code(code) for code in required_labs
            if _normalized_lab_code(code) in active_test_analytes
        })
        if product_class in {"yeast", "nutrient"} and "yan" in active_test_analytes and lot.get("yan_mg_l") is None:
            pending_analytes = sorted({*pending_analytes, "yan"})
        if pending_analytes:
            recommendation_basis.append("Active laboratory plan: " + ", ".join(f"{code} {active_test_analytes[code]}" for code in pending_analytes))
        variety = str(lot.get("variety_summary") or "").casefold()
        product_text = " ".join(str(value or "") for value in (
            catalog_product.get("description"), protocol.get("purpose"), protocol.get("protocol_name"), protocol.get("application_instructions"),
        )).casefold()
        variety_tokens = {token for token in re.findall(r"[a-zà-ÿ]{5,}", variety) if token not in {"grapes", "grape", "wine"}}
        matched_variety = sorted(token for token in variety_tokens if token in product_text)
        if matched_variety:
            recommendation_basis.append("Grape fit: " + ", ".join(matched_variety))
        if trigger in {"inoculation", "density_drop_30"} and lot.get("potential_alcohol_pct") is not None:
            recommendation_basis.append("Current-vintage potential alcohol")
        if trigger == "density_drop_30" and (density_drop_points is not None or babo_progress_pct is not None):
            recommendation_basis.append("Current fermentation trajectory")
        if trigger in {"pressing", "crusher_or_fermentation"} and lot.get("fruit_kg") is not None:
            recommendation_basis.append("Recorded current-vintage fruit weight")
        if trigger in {"crusher_or_fermentation", "sanitary_evidence"} and str(lot.get("fruit_condition") or "unknown").casefold() != "unknown":
            recommendation_basis.append("Recorded current-vintage fruit condition")
        if trigger in {"pump_over", "first_pump_over", "sluggish_fermentation"} and readings:
            recommendation_basis.append("Current tank readings")
        if trigger == "alcohol_consistency" and lot.get("potential_alcohol_pct") is not None and lot.get("target_potential_alcohol_pct") is not None:
            recommendation_basis.append("Current and target potential alcohol")
        if trigger in {"ageing_review", "clarification_enzyme"} and lot.get("planned_filtration_at"):
            recommendation_basis.append("Recorded filtration plan")
        if matching_planned:
            recommendation_basis.append("Operator-selected planned product")
        if protocol_applied:
            recommendation_basis.append("Recorded applied product")
        awaiting_analytes = list(pending_analytes)
        if trigger == "inoculation" and lot.get("potential_alcohol_pct") is None:
            awaiting_analytes.append("potential_alcohol")
        if trigger == "density_drop_30":
            if lot.get("potential_alcohol_pct") is None:
                awaiting_analytes.append("potential_alcohol")
            if density_drop_points is None and babo_progress_pct is None:
                awaiting_analytes.append("babo_or_density_progress")
        provisional_plan = bool(
            product_class in {"yeast", "nutrient"}
            and (
                (timing_status == "due" and pending_analytes)
                or (
                    trigger == "density_drop_30"
                    and "yan" in active_test_analytes
                    and lot.get("yan_mg_l") is None
                )
            )
        )
        candidates.append({
            **protocol, "projection": projection, "decision_status": decision_status, "operational_status": operational_status,
            "description": catalog_product.get("description"), "range_name": catalog_product.get("range_name"),
            "in_cellar": bool(catalog_product.get("in_cellar")), "stock": catalog_product.get("stock") or [],
            "timing_status": timing_status, "timing_detail": timing_detail,
            "predicted_for": predicted_for, "blockers": blockers, "advisory": advisory,
            "required_lab_analytes": required_labs, "lab_evidence_used": used_labs,
            "lab_evidence_status": (lab_evidence or {}).get("status") if lab_evidence is not None else "not_checked",
            "lab_candidates": (lab_evidence or {}).get("candidates", []) if lab_evidence is not None else [],
            "density_drop_points": density_drop_points,
            "babo_start": babo_start, "babo_latest": babo_latest, "babo_progress_pct": babo_progress_pct,
            "confidence": "medium" if projection["status"] == "calculated" and not blockers else "low",
            "working_recommendation": dose_recommendation,
            "recommendation_basis": list(dict.fromkeys(recommendation_basis)),
            "provisional_plan": provisional_plan, "awaiting_analytes": list(dict.fromkeys(awaiting_analytes)),
            "approval_required": False, "operator_record_is_authoritative": True, "automatic_instruction": False,
        })
    covered_products = {str(item.get("product_catalog_id") or "") for item in protocols}
    for product in suggest_products(lot, products or []):
        if str(product.get("id") or "") in covered_products:
            continue
        candidates.append({
            **product, "id": f"pending:{product.get('id')}", "product_catalog_id": product.get("id"),
            "protocol_name": "Protocol verification pending", "purpose": product.get("description") or "Candidate product",
            "decision_status": "blocked", "timing_status": "future", "timing_detail": "No purpose-specific protocol has been verified for this product yet.",
            "predicted_for": None, "blockers": ["Verify dosage, timing, preparation, prerequisites and constraints from the current product data sheet."],
            "advisory": [], "projection": {"status": "technical_sheet_required", "minimum": None, "maximum": None, "unit": None},
            "confidence": "low", "approval_required": False, "operator_record_is_authoritative": True, "automatic_instruction": False,
        })
    priority = {"review_due": 0, "blocked": 1, "forecast": 2, "applied": 3}
    candidates.sort(key=lambda item: (priority.get(item["decision_status"], 9), str(item.get("predicted_for") or "9999"), str(item.get("product_name"))))
    recipe_controls: dict[str, dict[str, Any]] = {}
    for event in sorted(
        additions,
        key=lambda row: str(row.get("created_at") or row.get("applied_at") or row.get("scheduled_at") or ""),
    ):
        reason = str(event.get("reason_text") or "")
        reason_key = reason.casefold()
        if "[recipe-step-skip]" not in reason_key and "[recipe-step-restore]" not in reason_key:
            continue
        product_key = _recipe_control_product_key(str(event.get("additive_name") or ""))
        if product_key:
            recipe_controls[product_key] = {
                **event,
                "control": "restore" if "[recipe-step-restore]" in reason_key else "skip",
            }

    skipped_keys = {
        key for key, event in recipe_controls.items() if event.get("control") == "skip"
    }
    skipped_actions: list[dict[str, Any]] = []
    seen_skipped: set[str] = set()
    for item in candidates:
        product_key = _recipe_control_product_key(str(item.get("product_name") or ""))
        if product_key not in skipped_keys or product_key in seen_skipped:
            continue
        seen_skipped.add(product_key)
        control = recipe_controls[product_key]
        skipped = _streamlined_recipe_item(item)
        skipped.update({
            "operational_status": "skipped",
            "decision_status": "skipped",
            "future_step": False,
            "skip_event_id": control.get("id"),
            "skip_reason": str(control.get("reason_text") or "").replace("[recipe-step-skip]", "", 1).strip(),
            "skipped_at": control.get("created_at") or control.get("scheduled_at") or control.get("applied_at"),
            "alternatives": [],
        })
        skipped_actions.append(skipped)
    if skipped_keys:
        candidates = [
            item for item in candidates
            if _recipe_control_product_key(str(item.get("product_name") or "")) not in skipped_keys
        ]
    candidate_due = sum(item["decision_status"] == "review_due" for item in candidates)
    candidate_blocked = sum(item["decision_status"] == "blocked" for item in candidates)
    batch_recipe = []
    for item in candidates:
        if not item.get("in_cellar") or str(item.get("id") or "").startswith("pending:"):
            continue
        product_class = str(item.get("product_class") or "other")
        selection_group = "choose_one_yeast" if product_class == "yeast" else "conditional_mlf" if product_class == "bacteria" else "conditional_nutrition" if product_class == "nutrient" else "purpose_specific_fining" if product_class == "fining" else "purpose_specific_additive"
        batch_recipe.append({
            "id": item.get("id"), "product_catalog_id": item.get("product_catalog_id"),
            "manufacturer": item.get("manufacturer"), "product_name": item.get("product_name"),
            "product_class": product_class, "protocol_name": item.get("protocol_name"),
            "selection_group": selection_group, "decision_status": item.get("decision_status"),
            "operational_status": item.get("operational_status"),
            "projection": item.get("projection"), "timing_detail": item.get("timing_detail"),
            "preparation": item.get("preparation"), "application_instructions": item.get("application_instructions"),
            "blockers": item.get("blockers") or [], "stock": item.get("stock") or [],
            "not_a_combined_instruction": True,
        })
    recipe_candidates = [item for item in candidates if not str(item.get("id") or "").startswith("pending:")]
    manufacturer_recipes = []
    for manufacturer in sorted({str(item.get("manufacturer") or "Unknown") for item in recipe_candidates}):
        alternatives = [item for item in recipe_candidates if str(item.get("manufacturer") or "Unknown") == manufacturer]
        chosen_by_product: dict[str, dict[str, Any]] = {}
        for item in alternatives:
            product_key = str(item.get("product_catalog_id") or item.get("product_name") or "")
            current = chosen_by_product.get(product_key)
            rank = (0 if item.get("decision_status") == "review_due" else 1 if item.get("decision_status") == "blocked" else 2, len(item.get("blockers") or []))
            current_rank = (9, 999) if current is None else (0 if current.get("decision_status") == "review_due" else 1 if current.get("decision_status") == "blocked" else 2, len(current.get("blockers") or []))
            if current is None or rank < current_rank:
                chosen_by_product[product_key] = item
        recipe_items = []
        score = 0
        for item in chosen_by_product.values():
            score += 30 if item.get("decision_status") == "review_due" else 10 if item.get("decision_status") == "forecast" else 0
            score += 12 if item.get("in_cellar") else 0
            score += 6 if (item.get("projection") or {}).get("status") == "calculated" else 0
            score -= 3 * len(item.get("blockers") or [])
            recipe_items.append({
                "id": item.get("id"), "manufacturer": manufacturer, "product_name": item.get("product_name"),
                "product_class": item.get("product_class"), "protocol_name": item.get("protocol_name"),
                "decision_status": item.get("decision_status"), "operational_status": item.get("operational_status"), "projection": item.get("projection"),
                "timing_detail": item.get("timing_detail"), "preparation": item.get("preparation"),
                "application_instructions": item.get("application_instructions"), "advisory": item.get("advisory") or [],
                "pds_url": item.get("pds_url"), "blockers": item.get("blockers") or [], "stock": item.get("stock") or [],
                "working_recommendation": item.get("working_recommendation"),
                "in_cellar": bool(item.get("in_cellar")),
            })
        recipe_items.sort(key=lambda item: ({"yeast": 0, "bacteria": 1, "enzyme": 2, "yeast_derivative": 3, "nutrient": 4, "tannin": 5, "fining": 6, "stabilizer": 7, "treatment": 8}.get(str(item.get("product_class")), 9), str(item.get("product_name"))))
        manufacturer_recipes.append({
            "manufacturer": manufacturer, "evidence_fit_score": score, "items": recipe_items,
            "ready_count": sum(item.get("decision_status") == "review_due" for item in recipe_items),
            "blocked_count": sum(bool(item.get("blockers")) for item in recipe_items),
            "in_cellar_count": sum(bool(item.get("in_cellar")) for item in recipe_items),
            "comparison_basis": "Current lot color/stage, exact-lot laboratory gates, verified dose projection, timing and recorded cellar stock.",
        })
    manufacturer_recipes.sort(key=lambda item: (-item["evidence_fit_score"], item["manufacturer"]))
    best_fit_manufacturer = manufacturer_recipes[0]["manufacturer"] if manufacturer_recipes else None
    used_products = _applied_recipe_steps(additions, protocols, products or [], lot)
    streamlined_recipe = _streamlined_recipe(candidates, lot, used_products)
    streamlined_recipe["used_products"] = used_products
    streamlined_recipe["skipped_actions"] = skipped_actions
    _sequence_pending_nutrition_after_applied_support(streamlined_recipe)
    _sequence_lab_driven_alcohol_adjustment(streamlined_recipe)
    nutrition_context = nutrient_context_for_recipe(lot, streamlined_recipe, lab_evidence)
    streamlined_recipe["nutrition_context"] = nutrition_context
    _gate_nutrients_after_recorded_addition(streamlined_recipe, nutrition_context)
    temperature_plan = _recipe_temperature_plan(lot, readings, now)
    streamlined_recipe["temperature_plan"] = temperature_plan
    latest_reading = next((row for row in reversed(readings) if any(
        row.get(field) is not None for field in ("temp_c", "babo", "density_sg", "brix", "ph")
    )), None) or {}
    evidence_metrics = (lab_evidence or {}).get("metrics") or {}
    streamlined_recipe["evidence_snapshot"] = {
        "reading": {
            "observed_at": latest_reading.get("observed_at"),
            "temp_c": latest_reading.get("temp_c"),
            "babo": latest_reading.get("babo"),
            "density_sg": latest_reading.get("density_sg"),
            "brix": latest_reading.get("brix"),
            "ph": latest_reading.get("ph"),
        },
        "labs": {
            code: {
                "value": metric.get("value"), "unit": metric.get("unit"),
                "lab_date": metric.get("lab_date"), "sampled_at": metric.get("sampled_at"),
                "sample_name": metric.get("sample_name"), "report_url": metric.get("report_url"),
            }
            for code, metric in evidence_metrics.items()
            if metric.get("value") is not None
        },
        "lab_status": (lab_evidence or {}).get("status") or "missing",
        "corrections": (lab_evidence or {}).get("corrections") or [],
        "alcohol_progress": (lab_evidence or {}).get("alcohol_progress"),
        "volume_l": lot.get("volume_l") or lot.get("initial_l"),
        "container_code": lot.get("container_code"),
        "generated_at": now,
    }
    for collection in ("used_products", "skipped_actions", "current_actions", "provisional_actions", "additional_actions", "required_inputs", "next_actions", "evaluated_actions"):
        for item in streamlined_recipe.get(collection) or []:
            item["temperature_guidance"] = _item_temperature_guidance(item, temperature_plan)
            for alternative in item.get("alternatives") or []:
                alternative["temperature_guidance"] = _item_temperature_guidance(alternative, temperature_plan)
    no_intervention = str(lot.get("lot_status") or "").casefold() == "aging_no_intervention"
    if no_intervention:
        for collection in ("current_actions", "provisional_actions", "additional_actions", "required_inputs", "next_actions", "evaluated_actions"):
            streamlined_recipe[collection] = []
        streamlined_recipe["disposition"] = {
            "status": "aging_no_intervention",
            "label": "Aging for drinking · no further intervention",
            "detail": "This lot was racked to three vineyard demijohns. Applied products and historical evidence remain visible; future recipe recommendations are closed by the owner disposition.",
        }
    # Operational counters describe the concise recipe, not the hundreds of
    # comparable catalog protocols retained behind its alternative dropdowns.
    due = len(streamlined_recipe["current_actions"])
    blocked = len(streamlined_recipe["required_inputs"])
    provisional = len(streamlined_recipe["provisional_actions"])
    return {
        "model_version": ADDITIVE_PREDICTION_MODEL, "predicted_at": now,
        "status": "aging_no_intervention" if no_intervention else "recommendations_ready" if due else "planning" if provisional else "inputs_needed" if blocked else "monitoring",
        "due_count": due, "blocked_count": blocked, "density_drop_points": density_drop_points,
        "provisional_count": provisional,
        "candidate_due_count": candidate_due, "candidate_blocked_count": candidate_blocked,
        "density_drop_rate_points_per_day": round(drop_rate, 1) if drop_rate is not None else None,
        "babo_start": babo_start, "babo_latest": babo_latest, "babo_progress_pct": babo_progress_pct,
        "decisions": [] if no_intervention else candidates, "batch_recipe": batch_recipe, "manufacturer_recipes": [] if no_intervention else manufacturer_recipes,
        "streamlined_recipe": streamlined_recipe,
        "best_fit_manufacturer": best_fit_manufacturer,
        "policy": "This is an operator-ready enology recipe. Lab arrivals and tank readings recalculate timing and quantities immediately. The authenticated enology operator records the action directly; choose-one alternatives and conditional products are never summed automatically.",
    }


def suggest_products(lot: dict[str, Any], products: list[dict[str, Any]], limit: int = 8) -> list[dict[str, Any]]:
    """Rank official products as lot-specific recommendations."""
    color = str(lot.get("wine_color") or "").casefold()
    context = " ".join(str(lot.get(key) or "") for key in ("target_style", "variety_summary", "stage")).casefold()
    yan = lot.get("yan_mg_l")
    target = float(lot.get("yan_target_mg_l") or 150)
    useful = {"yeast", "yeast_derivative", "enzyme", "bacteria", "nutrient", "tannin", "fining", "stabilizer", "treatment", "oak", "preservation"}
    ranked = []
    for product in products:
        if product.get("product_class") not in useful:
            continue
        colors = {item.strip().casefold() for item in str(product.get("wine_colors") or "any").split(",")}
        if colors and "any" not in colors and color not in colors:
            continue
        description = str(product.get("description") or "").casefold()
        score, reasons = 1, [f"Official {product.get('manufacturer') or 'manufacturer'} {product.get('range_name') or product.get('product_class')} catalog entry"]
        if product.get("in_cellar"):
            score += 4
            reasons.append("photo-confirmed in the 2026 cellar inventory; stock does not itself justify use")
        if color and color in description:
            score += 3; reasons.append(f"described for {color} wine")
        for token in {word for word in re.findall(r"[a-zà-ÿ]{4,}", context) if word not in {"wine", "wines", "stage"}}:
            if token in description:
                score += 2; reasons.append(f"matches {token}")
        if product.get("product_class") == "nutrient":
            if yan is None:
                reasons.append("blocked until YAN/APA is measured")
                score -= 2
            elif float(yan) < target:
                reasons.append(f"YAN/APA is {target - float(yan):g} mg/L below the working target")
                score += 3
            else:
                continue
        projection = project_product_quantity(lot.get("volume_l") or lot.get("initial_l"), product, fruit_kg=lot.get("fruit_kg"))
        ranked.append({**product, "suggestion_score": score, "suggestion_reason": "; ".join(dict.fromkeys(reasons)), "projection": projection, "recommendation_status": "recommended_candidate", "approval_required": False, "is_automatic_instruction": False})
    ranked.sort(key=lambda row: (-row["suggestion_score"], str(row.get("range_name")), str(row.get("product_name"))))
    return ranked[:limit]


def refresh_enology_additive_predictions() -> dict[str, Any]:
    """Persist an auditable current prediction snapshot for every active cellar lot."""
    # New laboratory vocabulary is mapped before any result is allowed to
    # influence the refreshed decision snapshots. Mapping failures remain
    # visible as unmapped evidence and never stop the cellar refresh.
    try:
        from .lab_analyte_mapping import refresh_unmapped_lab_analytes
        refresh_unmapped_lab_analytes()
    except Exception:
        pass
    lots = fetch_all(
        "SELECT w.id,w.code,w.name,w.stage,cp.manual_stage process_stage,w.volume_l,w.fruit_kg,w.initial_l,w.variety_summary,s.vintage_year,p.wine_color,p.target_style,"
        "p.yan_mg_l,p.yan_target_mg_l,p.potential_alcohol_pct,p.target_potential_alcohol_pct,p.must_turbidity_ntu,p.fruit_condition,p.laccase_u_ml,"
        "p.anthocyanin_tannin_ratio,p.inoculated_at,p.planned_filtration_at,rp.mlf_intent,"
        + MLF_PLAN_COLUMNS +
        "w.season_id "
        "FROM wine_lots w JOIN seasons s ON s.id=w.season_id AND s.estate_id=w.estate_id LEFT JOIN cellar_control_profiles cp ON cp.container_id=w.current_container_id AND cp.estate_id=w.estate_id LEFT JOIN enology_process_profiles p ON p.wine_lot_id=w.id AND p.estate_id=w.estate_id "
        + MLF_PLAN_JOIN +
        "LEFT JOIN enology_recipe_preferences rp ON rp.estate_id=w.estate_id AND rp.season_id=w.season_id AND rp.plan_key=CONCAT('lot:',w.id) "
        "WHERE w.estate_id=%s AND w.stage NOT IN ('bottled','closed') ORDER BY w.started_at,w.code",
        (estate_id(),),
    )
    protocols, products = protocol_rows(), catalog_rows()
    all_readings = fetch_all(
        "SELECT wine_lot_id,observed_at,density_sg,brix,babo,temp_c,ph FROM fermentation_observations "
        "WHERE estate_id=%s AND wine_lot_id IN (SELECT id FROM wine_lots WHERE estate_id=%s AND stage NOT IN ('bottled','closed')) ORDER BY wine_lot_id,observed_at",
        (estate_id(), estate_id()),
    )
    all_additions = fetch_all(
        "SELECT id,wine_lot_id,additive_name,event_status,scheduled_at,applied_at,quantity,unit,reason_text,created_at FROM enology_addition_events "
        "WHERE estate_id=%s AND wine_lot_id IN (SELECT id FROM wine_lots WHERE estate_id=%s AND stage NOT IN ('bottled','closed'))",
        (estate_id(), estate_id()),
    )
    all_test_requests = fetch_all(
        "SELECT wine_lot_id,status,analytes_json,requested_at,due_at,result_sample_id FROM enology_test_requests "
        "WHERE estate_id=%s AND wine_lot_id IN (SELECT id FROM wine_lots WHERE estate_id=%s AND stage NOT IN ('bottled','closed')) "
        "AND status IN ('scheduled','sampled','result_received')",
        (estate_id(), estate_id()),
    )
    readings_by_lot: dict[str, list[dict[str, Any]]] = {}
    additions_by_lot: dict[str, list[dict[str, Any]]] = {}
    requests_by_lot: dict[str, list[dict[str, Any]]] = {}
    for row in all_readings:
        readings_by_lot.setdefault(str(row.get("wine_lot_id")), []).append(row)
    for row in all_additions:
        additions_by_lot.setdefault(str(row.get("wine_lot_id")), []).append(row)
    for row in all_test_requests:
        requests_by_lot.setdefault(str(row.get("wine_lot_id")), []).append(row)
    evidence_rows_by_year = {year: lab_evidence_rows(year) for year in {int(lot["vintage_year"]) for lot in lots}}
    saved, due, blocked = 0, 0, 0
    with transaction() as (_, cursor):
        for lot in lots:
            lot = {**lot, "mlf_purchase_plan": mlf_purchase_plan(lot)}
            lot_id = str(lot["id"])
            readings = readings_by_lot.get(lot_id, [])
            additions = additions_by_lot.get(lot_id, [])
            test_requests = requests_by_lot.get(lot_id, [])
            year = int(lot["vintage_year"])
            lab_evidence = lot_lab_evidence(lot, year, rows=evidence_rows_by_year[year])
            decision_lot = lot_with_lab_measurements(lot, lab_evidence)
            pipeline = additive_prediction_pipeline(decision_lot, protocols, readings, additions, products=products, lab_evidence=lab_evidence, test_requests=test_requests)
            signature_payload = {
                "model": ADDITIVE_PREDICTION_MODEL, "lot": decision_lot, "readings": readings,
                "additions": additions, "labs": lab_evidence.get("metrics"), "test_requests": test_requests,
                "protocols": [(row.get("id"), row.get("source_revision"), row.get("verified_on")) for row in protocols],
                # Capture transitions as existing evidence ages out even when
                # source rows/plan fields have not changed since the last run.
                "mlf_gates": [{key: item.get(key) for key in ("id", "timing_status", "operational_status", "blockers")}
                              for item in pipeline["decisions"] if item.get("trigger_code") == "mlf_inoculation"],
            }
            input_signature = hashlib.sha256(json.dumps(json_ready(signature_payload), sort_keys=True, default=str).encode()).hexdigest()
            cursor.execute(
                "INSERT IGNORE INTO enology_additive_prediction_snapshots (id,estate_id,wine_lot_id,model_version,input_signature,prediction_status,due_count,blocked_count,pipeline_json) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (new_id(), estate_id(), lot["id"], ADDITIVE_PREDICTION_MODEL, input_signature, pipeline["status"], pipeline["due_count"], pipeline["blocked_count"], json.dumps(json_ready(pipeline))),
            )
            saved += int(cursor.rowcount > 0)
            due += pipeline["due_count"]
            blocked += pipeline["blocked_count"]
    with transaction() as (_, cursor):
        cursor.execute(
            "DELETE FROM enology_additive_prediction_snapshots WHERE estate_id=%s AND predicted_at<NOW()-INTERVAL 90 DAY "
            "ORDER BY predicted_at,id LIMIT 50",
            (estate_id(),),
        )
        expired_removed = cursor.rowcount
    return {"status": "processed", "lots": len(lots), "snapshots_saved": saved, "review_due": due,
            "blocked": blocked, "expired_snapshots_removed": expired_removed, "model_version": ADDITIVE_PREDICTION_MODEL}
