"""Build the app's slim copy of the course-provided 2026 assessment roll.

Input (not in the repo, too large / contains owner names):
  Final Project Assessor Data/Orleans_Parish_2026_LTC_Expanded_Real_Estate_Roll.csv
  Final Project Assessor Data/Census Block Group Analysis/output/parcel_blockgroup_crosswalk.csv
  Final Project Assessor Data/Census Block Group Analysis/output/bg_merged.csv

Output (in the repo):
  data/clean/roll_2026.parquet       one row per tax bill, no owner names / mailing / taxpayer IDs
  data/clean/blockgroups.parquet     block-group context (income, % homestead, median value)

Usage: python data/build_roll.py "<path to Final Project Assessor Data folder>"
"""
import sys
from pathlib import Path

import pandas as pd

src = Path(sys.argv[1])
out = Path(__file__).parent / "clean"

KEEP = {
    "Tax Bill #": "bill",
    "Property Address(es)": "address",
    "Municipal District": "district",
    "Ward(s)": "ward",
    "Subdivision(s)": "subdivision",
    "Assessment Status(es)": "status",
    "Occupancy Type(s)": "occupancy",
    "Vacant Lot Indicator(s)": "vacant",
    "Building Use(s)": "building_use",
    "Year(s) Built": "year_built",
    "Transfer Date(s)": "sale_date",
    "Purchase Price(s)": "sale_price",
    "Land Market Value": "land_mv",
    "Improvement Market Value": "impr_mv",
    "Total Market Value": "total_mv",
    "Land Assessed Value": "land_av",
    "Improvement Assessed Value": "impr_av",
    "Total Assessed Value": "total_av",
    "Homestead Exemption": "homestead",
    "Homestead Exemption Amount": "homestead_amt",
    "Other Exemption Amount": "other_exempt_amt",
    "Veteran Exemption Amount": "veteran_amt",
    "First Responder Exemption Amount": "first_responder_amt",
    "Taxable Assessed Value": "taxable_av",
    "Freeze Code(s)": "freeze_code",
    "Restoration Tax Exemption Indicator(s)": "rta",
    "Assessment Record Count": "n_records",
}

roll = pd.read_csv(src / "Orleans_Parish_2026_LTC_Expanded_Real_Estate_Roll.csv", dtype=str,
                   encoding="utf-8-sig", usecols=list(KEEP)).rename(columns=KEEP)

for c in ["land_mv", "impr_mv", "total_mv", "land_av", "impr_av", "total_av", "homestead_amt", "other_exempt_amt",
          "veteran_amt", "first_responder_amt", "taxable_av", "sale_price"]:
    roll[c] = pd.to_numeric(roll[c].str.replace(",", ""), errors="coerce")
roll["year_built"] = pd.to_numeric(roll["year_built"].str.split("|").str[0], errors="coerce")
roll["n_records"] = pd.to_numeric(roll["n_records"], errors="coerce")
roll["sale_date"] = pd.to_datetime(roll["sale_date"].str.split("|").str[0].str.strip(), format="%m/%d/%Y", errors="coerce")
roll["homestead"] = roll["homestead"].eq("Yes")
roll["freeze"] = roll["freeze_code"].str.contains(r"[1-9]", na=False)
roll["occupancy"] = roll["occupancy"].str.split(" | ", regex=False).str[0]
roll["address"] = roll["address"].str.strip()

cw = pd.read_csv(src / "Census Block Group Analysis/output/parcel_blockgroup_crosswalk.csv", dtype=str)
cw = cw.rename(columns={"id": "bill"})[["bill", "bg", "lat", "lon"]]
cw["lat"] = pd.to_numeric(cw["lat"], errors="coerce")
cw["lon"] = pd.to_numeric(cw["lon"], errors="coerce")
roll = roll.merge(cw.drop_duplicates("bill"), on="bill", how="left")

out.mkdir(exist_ok=True)
roll.to_parquet(out / "roll_2026.parquet", index=False)

bg = pd.read_csv(src / "Census Block Group Analysis/output/bg_merged.csv", dtype={"FIPS": str})
bg = bg[["FIPS", "name", "med_income", "pct_owner", "n_res", "med_res_value", "pct_homestead", "pct_vacant_lot",
         "med_yrbuilt_roll", "pct_ba"]].rename(columns={"FIPS": "bg"})
bg.to_parquet(out / "blockgroups.parquet", index=False)

print(f"roll: {len(roll):,} rows, {roll['lat'].notna().mean():.0%} located; blockgroups: {len(bg)}")
print("sizes:", {p.name: f"{p.stat().st_size / 1e6:.1f} MB" for p in out.glob('*.parquet')})
