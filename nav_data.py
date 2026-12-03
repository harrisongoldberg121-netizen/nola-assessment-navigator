"""Data layer: the 2026 assessment roll, neighborhood comparisons, and tax math.

All facts here come from:
  - the course-provided 2026 Orleans Parish LTC real estate roll (data/clean/roll_2026.parquet,
    built by data/build_roll.py; owner names removed),
  - the course-provided Census Block Group Analysis (data/clean/equity_2026.json),
  - the City of New Orleans 2026 millage table and 2026 tax bills.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
CLEAN = ROOT / "data" / "clean"

# 2026 millage actually charged on East Bank bills (City Treasury 2026 levy table;
# levee 12.28 as printed on 2026 tax bills, which differs from the table's 10.79).
MILLAGE_2026 = [
    ("Schools", 49.70, "Orleans Parish School Board 45.31 + Early Childhood Care & Education 4.39"),
    ("Police & fire", 17.13, "Fire & Police 3.75 + 1.87, Police 4.67, Fire 4.62 + 2.22"),
    ("City debt", 14.50, "Board of Liquidation, City Debt"),
    ("Drainage (S&WB)", 14.26, "Sewerage & Water Board drainage 4.14 + 3.92 + 6.20"),
    ("City operations", 13.28, "City alimony 12.23 + Act 443 1.05"),
    ("Levee / flood protection", 12.28, "Orleans Levee District (East Bank)"),
    ("Parks & recreation", 5.55, "Audubon 1.71, NORD 1.71, Parks & Parkways 1.59, City Park 0.54"),
    ("Libraries", 4.32, "Public Library 2.27 + 2.05"),
    ("Sheriff", 2.46, "Orleans Law Enforcement District"),
]
TOTAL_MILLS = round(sum(m for _, m, _ in MILLAGE_2026), 2)  # 133.48
NON_HOMESTEAD_MILLS = 11.51  # police 4.67 + fire 4.62 + fire 2.22: homestead does not reduce these

STREET_TYPES = {
    "STREET": "ST", "ST": "ST", "AVENUE": "AVE", "AVE": "AVE", "AV": "AVE", "BOULEVARD": "BLVD", "BLVD": "BLVD",
    "BL": "BLVD", "DRIVE": "DR", "DR": "DR", "CIRCLE": "CIR", "CIR": "CIR", "CR": "CIR", "HIGHWAY": "HWY",
    "HWY": "HWY", "HW": "HWY", "PLACE": "PL", "PL": "PL", "ROAD": "RD", "RD": "RD", "COURT": "CT", "CT": "CT",
    "PARKWAY": "PKWY", "PKWY": "PKWY", "PW": "PKWY", "LANE": "LN", "LN": "LN", "WAY": "WAY", "TERRACE": "TER",
    "TER": "TER", "TR": "TER", "PLAZA": "PLZ", "PLZ": "PLZ", "ALLEY": "ALY", "ALY": "ALY", "ROW": "ROW",
    "SQUARE": "SQ", "SQ": "SQ", "LOOP": "LOOP", "WALK": "WALK", "MALL": "MALL", "COVE": "CV", "CV": "CV",
    "EXPRESSWAY": "EXPY", "EXPY": "EXPY",
}
UNIT_WORDS = r"(?:\b(?:APT|APARTMENT|UNIT|STE|SUITE)\b|#|\bNO\b(?=\s*\d))"


def split_address(raw: str) -> tuple[str, str]:
    """'3000 St. Charles Avenue, Apt 404' -> ('3000 ST CHARLES AVE', '404')."""
    s = raw.upper()
    s = re.sub(r",?\s*\b(NEW ORLEANS|NOLA)\b.*$", "", s)  # drop city / state / ZIP
    s = re.sub(r"[.,]", " ", s)
    s = re.sub(rf"\s*{UNIT_WORDS}\s*", " # ", s)
    s = re.sub(r"\bSAINT\b", "ST", s)
    toks = s.split()
    if not toks:
        return "", ""
    # last street-type token after the street name marks the end of the base address
    end = None
    for i in range(len(toks) - 1, 0, -1):
        if toks[i] in STREET_TYPES and i >= 2:
            end = i
            break
    if end is None:
        if "#" in toks:
            end = toks.index("#") - 1
        else:
            return " ".join(toks), ""
    base = toks[: end + 1]
    base[-1] = STREET_TYPES.get(base[-1], base[-1])
    unit = "".join(t for t in toks[end + 1:] if t != "#")
    return " ".join(base), unit


def load_roll() -> pd.DataFrame:
    roll = pd.read_parquet(CLEAN / "roll_2026.parquet")
    parts = roll["address"].fillna("").str.split("|").str[0].map(split_address)
    roll["base_key"] = [p[0] for p in parts]
    roll["unit"] = [p[1] for p in parts]
    # a "unit" that just repeats the house number is not a real unit ("5027 MAGAZINE ST 5027")
    num = roll["base_key"].str.extract(r"^(\d+)")[0].fillna("")
    roll.loc[roll["unit"] == num, "unit"] = ""
    return roll


def load_blockgroups() -> pd.DataFrame:
    return pd.read_parquet(CLEAN / "blockgroups.parquet")


def load_equity() -> dict:
    return json.loads((CLEAN / "equity_2026.json").read_text())


def load_zillow() -> pd.DataFrame:
    z = pd.read_csv(CLEAN / "orleans_zhvi_long.csv", dtype={"zip": str})
    z["date"] = pd.to_datetime(z["month"] + "-01")
    return z


# ---------- tax math ----------

def estimate_tax(row: pd.Series) -> dict:
    """2026 tax estimate from the roll, using East Bank millage (no special districts)."""
    av = float(row["total_av"] or 0)
    exempt = sum(float(row[c] or 0) for c in ["homestead_amt", "other_exempt_amt", "veteran_amt", "first_responder_amt"])
    if row.get("status") == "EX":
        return {"tax": 0.0, "exempt_property": True}
    taxable_hs = max(av - exempt, 0)
    breakdown = []
    for name, mills, _ in MILLAGE_2026:
        if name == "Police & fire":  # 11.51 of these mills apply to the full assessed value
            amt = taxable_hs * (mills - NON_HOMESTEAD_MILLS) / 1000 + av * NON_HOMESTEAD_MILLS / 1000
        else:
            amt = taxable_hs * mills / 1000
        breakdown.append((name, mills, round(amt, 2)))
    tax = sum(a for _, _, a in breakdown)
    return {"tax": tax, "savings": av * TOTAL_MILLS / 1000 - tax, "exempt_property": False, "breakdown": breakdown}


# ---------- neighborhood comparisons ----------

def _haversine_km(lat, lon, lats, lons):
    lat, lon, lats, lons = map(np.radians, (lat, lon, lats, lons))
    a = np.sin((lats - lat) / 2) ** 2 + np.cos(lat) * np.cos(lats) * np.sin((lons - lon) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def comparable_homes(roll: pd.DataFrame, row: pd.Series) -> dict:
    """Residential properties in the same block group (fallback: subdivision, then ward)."""
    res = roll[(roll["occupancy"] == row["occupancy"]) & (roll["total_mv"] > 0) & (roll["status"] == "AC")]
    for level, col in [("census block group", "bg"), ("subdivision", "subdivision"), ("ward", "ward")]:
        if pd.notna(row.get(col)) and row.get(col):
            g = res[res[col] == row[col]]
            if len(g) >= 15:
                vals = g["total_mv"].to_numpy()
                pct = float((vals < row["total_mv"]).mean() * 100)
                return {"level": level, "name": str(row[col]), "n": int(len(g)), "values": vals,
                        "median": float(np.median(vals)), "percentile": pct,
                        "pct_homestead": float(g["homestead"].mean() * 100),
                        "pct_freeze": float(g["freeze"].mean() * 100)}
    return {}


def nearby_sales(roll: pd.DataFrame, row: pd.Series, radius_km: float = 0.8, since: str = "2024-01-01",
                 limit: int = 40) -> pd.DataFrame:
    """Recent arm's-length-looking sales of similar property near this one (price > $25,000)."""
    if pd.isna(row.get("lat")):
        return pd.DataFrame()
    s = roll[(roll["occupancy"] == row["occupancy"]) & (roll["sale_date"] >= since) & (roll["sale_price"] >= 25_000)
             & (roll["total_mv"] > 0) & roll["lat"].notna() & (roll["bill"] != row["bill"])].copy()
    s["km"] = _haversine_km(row["lat"], row["lon"], s["lat"].to_numpy(), s["lon"].to_numpy())
    s = s[s["km"] <= radius_km].sort_values("km").head(limit)
    s["ratio"] = s["total_mv"] / s["sale_price"]
    # drop obvious non-market transfers (assessor value more than 3x or under 1/3 of the price)
    return s[(s["ratio"] > 0.33) & (s["ratio"] < 3)]


def summarize_for_model(row: pd.Series, comps: dict, sales: pd.DataFrame, bill: dict | None,
                        tax: dict, intake: dict, equity: dict) -> str:
    """Plain-text property record added to the chatbot's instructions ([P] and [N])."""
    lines = [
        f"Property: {row['address']} (tax bill {row['bill']}); type {row['occupancy'].title()}; "
        f"ward {row['ward']}, subdivision {row['subdivision']}; year built {int(row['year_built']) if pd.notna(row['year_built']) else 'unknown'}.",
        f"2026 assessment roll [P]: market value ${row['total_mv']:,.0f} (land ${row['land_mv']:,.0f}, buildings ${row['impr_mv']:,.0f}); "
        f"assessed value ${row['total_av']:,.0f} = land ${row['land_av']:,.0f} (land is assessed at 10%) + buildings "
        f"${row['impr_av']:,.0f} ({'15% for commercial buildings' if row['occupancy'] == 'COMMERCIAL' else '10% for residential'}); "
        f"homestead exemption {'YES' if row['homestead'] else 'NO'} (${row['homestead_amt']:,.0f} assessed); "
        f"other exemptions: veteran ${row['veteran_amt']:,.0f}, first responder ${row['first_responder_amt']:,.0f}, other ${row['other_exempt_amt']:,.0f}; "
        f"taxable assessed value ${row['taxable_av']:,.0f}; special assessment level (freeze) on file: {'YES' if row['freeze'] else 'NO'}; "
        f"status {'EXEMPT property' if row['status'] == 'EX' else 'taxable'}.",
    ]
    if pd.notna(row["sale_date"]) and row["sale_price"] and row["sale_price"] > 0:
        lines.append(f"Last recorded transfer [P]: {row['sale_date']:%b %Y} for ${row['sale_price']:,.0f} "
                     f"(market value is {row['total_mv'] / row['sale_price']:.0%} of that price; transfers can include non-market sales).")
    if bill:
        y = bill["years"]
        lines.append("Official tax bills [P]: " + "; ".join(
            f"{b['year']}: assessed ${b['total_assessment']:,.0f}, total due ${b['total_due']:,.2f}" if b.get("total_due") else
            f"{b['year']}: assessed ${b['total_assessment']:,.0f}" for b in y))
        bd = y[0].get("breakdown") or []
        if bd:
            total_mills = sum(m for _, m, _ in bd)
            standard = ("SCHOOL", "EARLY CHILDHOOD", "LAW ENFORCEMENT", "POLICE", "FIRE", "LIQUIDATION", "SEWERAGE",
                        "DRAINAGE", "GENERAL MUNICIPAL", "ALIMONY", "LEVEE", "LIBRARY", "AUDUBON", "PARK", "RECREATION")
            special = [(n, m, a) for n, m, a in bd if not any(k in n.upper() for k in standard)]
            lines.append(f"The {y[0]['year']} bill charges {total_mills:.2f} mills in total [P]."
                         + (" Special districts on this bill: " + "; ".join(f"{n.title()} {m:.2f} mills = ${a:,.2f}" for n, m, a in special) + " [P]."
                            if special else " No special-district millage on this bill [P]."))
        if len(y) == 2 and y[1]["total_assessment"]:
            lines.append(f"Assessed value change {y[1]['year']}→{y[0]['year']}: {100 * (y[0]['total_assessment'] / y[1]['total_assessment'] - 1):+.1f}% [P].")
    else:
        lines.append(f"Estimated 2026 tax from the roll at {TOTAL_MILLS} mills (East Bank, before special districts): ${tax['tax']:,.0f} [P].")
    if comps:
        lines.append(f"Neighborhood comparison [N]: among {comps['n']} similar properties in the same {comps['level']} "
                     f"({comps['name']}), the median market value is ${comps['median']:,.0f}; this property is higher than "
                     f"{comps['percentile']:.0f}% of them. {comps['pct_homestead']:.0f}% of them have homestead; "
                     f"{comps['pct_freeze']:.0f}% have a freeze.")
    if len(sales):
        lines.append(f"Nearby sales since Jan 2024 [N]: {len(sales)} similar properties within 0.8 km sold for a median "
                     f"${sales['sale_price'].median():,.0f}; their 2026 market values were a median {sales['ratio'].median():.0%} of the sale price "
                     f"(parish-wide median {equity['sales_median_ratio']:.0%}, from the course sales-ratio analysis [N]).")
    if intake:
        lines.append("What the owner told us: " + "; ".join(f"{k}: {v}" for k, v in intake.items() if v) + ".")
    return "\n".join(lines)
