"""Find a property from a typed address and pull its official records.

Steps (all public, no API keys):
  1. Split the address into street address + unit (condos).
  2. Geocode with the City address-point geocoder.
  3. Tax bill number(s) at that point from the City's WhereYa_Taxbill map service
     (the service behind nola.gov/find-tax-bill), plus every roll record with the same street address
     (condo buildings have one tax bill per unit).
  4. Match to the course-provided 2026 assessment roll. If several units fit, return them all so the
     page can ask which one.
  5. Read the official 2026 and 2025 tax bill PDFs (taxbills.nola.gov): totals and the
     "Your Tax Payment at Work" breakdown on page 2.

Owner names are never returned.
"""

from __future__ import annotations

import io
import re

import pandas as pd
import requests
from pypdf import PdfReader

from nav_data import split_address

UA = {"User-Agent": "nola-assessment-navigator (student class project)"}
GEOCODER = "https://maps.nola.gov/server/rest/services/Geolocators/AddressPointLocator/GeocodeServer/findAddressCandidates"
CENSUS = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
TAXBILL_SERVICE = "https://gis.nola.gov/arcgis/rest/services/apps/WhereYa_Taxbill/MapServer/identify"
BILL_PDF = "https://taxbills.nola.gov/pdfs/{year}/{bill}.pdf"
PAY_PAGE = "https://services.nola.gov/service.aspx?load=treasury&type=1&taxbill={bill}"
BILL_YEARS = (2026, 2025)


class LookupError(Exception):
    """Raised with a plain-language message the app can show to the user."""


def geocode(address: str) -> dict | None:
    r = requests.get(GEOCODER, params={"SingleLine": address, "outSR": 4326, "maxLocations": 1, "f": "json"},
                     headers=UA, timeout=15)
    r.raise_for_status()
    c = (r.json().get("candidates") or [None])[0]
    if not c or c.get("score", 0) < 90:
        return None
    return {"matched": c["address"], "x": c["location"]["x"], "y": c["location"]["y"]}


def zip_code(address: str) -> str | None:
    """ZIP from the US Census geocoder (optional; used for the Zillow market trend)."""
    try:
        r = requests.get(CENSUS, params={"address": f"{address}, New Orleans, LA", "benchmark": "Public_AR_Current",
                                         "format": "json"}, headers=UA, timeout=8)
        m = r.json()["result"]["addressMatches"]
        return m[0]["addressComponents"]["zip"] if m else None
    except Exception:
        return None


def bills_at(x: float, y: float) -> list[str]:
    d = 0.0005
    r = requests.get(TAXBILL_SERVICE, params={
        "geometry": f'{{"x":{x},"y":{y}}}', "geometryType": "esriGeometryPoint", "sr": 4326, "layers": "all:1",
        "tolerance": 1, "mapExtent": f"{x - d},{y - d},{x + d},{y + d}", "imageDisplay": "20,20,96",
        "returnGeometry": "false", "f": "json"}, headers=UA, timeout=15)
    r.raise_for_status()
    out = []
    for res in r.json().get("results", []):
        b = res.get("attributes", {}).get("Tax Bill Number")
        if b and b not in out:
            out.append(b)
    return out


def find_candidates(address: str, roll: pd.DataFrame) -> dict:
    """Return {'matched': str, 'rows': DataFrame of matching roll records, 'unit': str}."""
    base, unit = split_address(address)
    if not re.match(r"^\d+\s+\S", base):
        raise LookupError("Please include the house number and street, like \"1237 Filmore Ave\" or \"1201 Canal St #314\".")

    matched, bills = base.title(), []
    try:
        g = geocode(base)
        if g:
            matched = g["matched"]
            bills = bills_at(g["x"], g["y"])
    except requests.RequestException:
        pass  # fall back to the roll's own addresses

    geo_base = split_address(matched)[0] if matched else base
    rows = roll[roll["bill"].isin(bills) | roll["base_key"].isin({base, geo_base})]
    if rows.empty:
        raise LookupError("I couldn't find that address in the 2026 Orleans Parish assessment roll. Check the spelling "
                          "and house number. Addresses outside Orleans Parish (like Metairie) aren't covered.")

    # Prefer records whose street address matches what was typed; the point can also hit neighbors.
    same = rows[rows["base_key"].isin({base, geo_base})]
    if not same.empty:
        rows = same
    if unit:
        u = rows[rows["unit"].str.upper() == unit.upper()]
        if not u.empty:
            rows = u
    return {"matched": matched, "rows": rows.sort_values(["unit", "bill"]), "unit": unit}


def _num(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text)
    return float(m.group(1).replace(",", "")) if m else None


def read_bill(bill: str, year: int) -> dict | None:
    url = BILL_PDF.format(year=year, bill=bill)
    try:
        r = requests.get(url, headers=UA, timeout=20)
    except requests.RequestException:
        return None
    if r.status_code != 200 or "pdf" not in r.headers.get("content-type", ""):
        return None
    pdf = PdfReader(io.BytesIO(r.content))
    text = pdf.pages[0].extract_text()
    land = _num(r"LAND ASSESSMENT\s*\n\s*([\d,]+)", text)
    impr = _num(r"IMPROVEMENT ASSESSMENT\s*\n[^\n]*?\s([\d,]+)\s*\n", text)
    if land is None and impr is None:
        return None
    out = {"year": year, "pdf_url": url, "land_assessment": land or 0, "improvement_assessment": impr or 0,
           "total_assessment": (land or 0) + (impr or 0),
           "homestead_exemption": _num(r"HOMESTEAD EXEMPTION\s*\n\s*([\d,]+)", text) or 0,
           "total_due": _num(r"\$([\d,]+\.\d\d)", text), "breakdown": []}
    if len(pdf.pages) > 1:
        out["breakdown"] = _page2_breakdown(pdf.pages[1].extract_text())
    return out


def _page2_breakdown(text: str) -> list[tuple[str, float, float]]:
    """'Your Tax Payment at Work': names (short + long), then mills, then dollar amounts."""
    lines = [l.strip() for l in text.splitlines()]
    nums, names = [], []
    for l in lines:
        if re.fullmatch(r"[\d,]+\.\d\d", l):
            nums.append(float(l.replace(",", "")))
        elif nums:
            break
        elif l:
            names.append(l)
    k = len(nums) // 2
    if k == 0 or len(names) < k:
        return []
    return list(zip(names[-k:], nums[:k], nums[k:2 * k]))


def official_bills(bill: str) -> dict | None:
    years = [b for b in (read_bill(bill, y) for y in BILL_YEARS) if b]
    if not years:
        return None
    return {"years": years, "pay_page": PAY_PAGE.format(bill=bill)}
