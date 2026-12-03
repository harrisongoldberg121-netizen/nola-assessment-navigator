"""NOLA Assessment Navigator.

Layer 1  General guidance   answers from CLAUDE.md sections 2, 4 and 5 (official sources)
Layer 2  My property        course-provided 2026 assessment roll + the City's official tax bills
Layer 3  Market context     neighborhood comparison, nearby sales, ZIP market trend, sales-ratio fairness

Hosted free on Streamlit Community Cloud with Google Gemini's free tier.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
from google import genai
from google.genai import errors, types

import charts
from answers import clean_answer as _clean
from nav_data import (MILLAGE_2026, NON_HOMESTEAD_MILLS, TOTAL_MILLS, comparable_homes, estimate_tax, load_blockgroups,
                      load_equity, load_roll, load_zillow, nearby_sales, summarize_for_model)
from property_lookup import LookupError as PropertyLookupError
from property_lookup import find_candidates, official_bills, zip_code

DEFAULT_MODEL = "gemini-3.5-flash-lite"
MAX_QUESTIONS_PER_SESSION = 40
HISTORY_MESSAGES = 10
ASSESSOR_PHONE = "(504) 754-8811"

st.set_page_config(page_title="NOLA Assessment Navigator", page_icon="🏛️", layout="wide",
                   initial_sidebar_state="collapsed")

# ---------------------------------------------------------------- look & feel
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stTextInput input, button { font-family: 'Public Sans', Helvetica, Arial, sans-serif !important; }
#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }
.block-container { padding-top: 0 !important; max-width: 1180px; }
:root { --navy:#12355B; --teal:#0F7C8C; --gold:#D9A441; --slate:#5B6B7C; --line:#E3E8EE; --ink:#1B2430; --bg2:#F5F7FA; }
.nav-hero { background: linear-gradient(120deg, #0E2A47 0%, #12355B 60%, #164A6E 100%); color:#fff; padding: 28px 32px 24px; margin: 0 -1rem 18px; border-bottom: 4px solid var(--gold); }
.nav-hero .brand { font-size: 13px; letter-spacing: .14em; text-transform: uppercase; opacity:.8; font-weight:600; }
.nav-hero h1 { color:#fff; font-size: 34px; font-weight: 700; margin: 4px 0 6px; padding:0; line-height:1.15; }
.nav-hero p { color:#DCE6F0; font-size: 16px; margin:0; max-width: 760px; }
.nav-hero .proto { display:inline-block; margin-top:12px; font-size:12px; background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.25); padding:3px 10px; border-radius:999px; }
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { font-size: 15px; font-weight: 600; color: var(--slate); padding: 10px 16px; }
.stTabs [aria-selected="true"] { color: var(--navy) !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--teal) !important; height: 3px; }
.card { background:#fff; border:1px solid var(--line); border-radius:10px; padding:18px 20px; }
.prop-head h2 { font-size: 26px; color: var(--navy); margin: 0 0 4px; padding:0; }
.prop-head .meta { color: var(--slate); font-size: 14px; }
.badges { margin-top: 10px; display:flex; gap:8px; flex-wrap:wrap; }
.badge { font-size: 12.5px; font-weight:600; padding: 4px 10px; border-radius: 999px; border:1px solid; }
.badge.ok { color:#1F6F4A; background:#E9F6EF; border-color:#BFE3CF; }
.badge.warn { color:#8A5A00; background:#FFF5DF; border-color:#F2D59A; }
.badge.info { color:var(--navy); background:#EAF1F8; border-color:#C9DAEC; }
.kpis { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 12px; margin: 14px 0 6px; }
@media (max-width: 800px) { .kpis { grid-template-columns: repeat(2, minmax(0,1fr)); } }
.kpi { background:#fff; border:1px solid var(--line); border-radius:10px; padding:14px 16px; }
.kpi .l { font-size:12px; color:var(--slate); text-transform:uppercase; letter-spacing:.06em; font-weight:600; }
.kpi .v { font-size:26px; color:var(--navy); font-weight:700; margin-top:4px; font-variant-numeric: tabular-nums; }
.kpi .s { font-size:13px; color:var(--slate); margin-top:2px; }
.kpi .s.up { color:#B54708; } .kpi .s.down { color:#1F6F4A; }
.steps { display:flex; align-items:stretch; gap:6px; flex-wrap:wrap; margin: 6px 0 4px; }
.step { flex:1 1 140px; background:var(--bg2); border-radius:10px; padding:12px 14px; border-top:3px solid var(--teal); }
.step .l { font-size:12px; color:var(--slate); font-weight:600; text-transform:uppercase; letter-spacing:.05em; }
.step .v { font-size:20px; font-weight:700; color:var(--ink); margin-top:2px; font-variant-numeric: tabular-nums; }
.step .n { font-size:12px; color:var(--slate); margin-top:2px; }
.arrow { align-self:center; color:var(--slate); font-size:20px; }
.section-title { font-size: 19px; font-weight: 700; color: var(--navy); margin: 22px 0 2px; }
.section-sub { font-size: 14px; color: var(--slate); margin-bottom: 8px; }
.src { font-size: 12.5px; color: var(--slate); }
.check { display:flex; gap:10px; padding:10px 0; border-bottom:1px solid var(--line); }
.check:last-child { border-bottom:none; }
.check .ic { font-weight:700; width:22px; text-align:center; }
.check .t { font-weight:600; color:var(--ink); }
.check .d { font-size:14px; color:var(--slate); }
.timeline { display:grid; grid-template-columns: repeat(6, minmax(0,1fr)); gap:8px; }
@media (max-width: 800px) { .timeline { grid-template-columns: repeat(2, minmax(0,1fr)); } }
.tl { border-left:3px solid var(--teal); background:var(--bg2); padding:10px 12px; border-radius:0 8px 8px 0; }
.tl .d { font-size:12px; font-weight:700; color:var(--teal); text-transform:uppercase; }
.tl .t { font-size:14px; font-weight:600; color:var(--ink); margin-top:2px; }
.tl .x { font-size:12.5px; color:var(--slate); }
.sources { font-size: 13px; color: var(--slate); border-top: 1px solid var(--line); margin-top: 8px; padding-top: 6px; }
.sources a { color: var(--teal); }
.footer { color: var(--slate); font-size: 13px; border-top:1px solid var(--line); margin-top: 28px; padding-top: 12px; }
div.stButton > button { border-radius: 999px; border:1px solid #C9DAEC; color: var(--navy); background:#F4F8FC; font-size:14px; }
div.stButton > button:hover { border-color: var(--teal); color: var(--teal); }
div[data-testid="stFormSubmitButton"] > button { background: var(--navy); color:#fff; border-radius:8px; border:none; padding: 0 22px; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="nav-hero">
  <div class="brand">Orleans Parish · Property Tax Guide</div>
  <h1>NOLA Assessment Navigator</h1>
  <p>Look up your property, see how your 2026 value and tax were set, compare with your neighbors, and get plain-language answers about exemptions and appeals.</p>
  <span class="proto">Student prototype · Not an official government website · Confirm with the Orleans Parish Assessor</span>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- data
@st.cache_data(show_spinner="Loading the 2026 assessment roll…")
def roll_data() -> pd.DataFrame:
    return load_roll()


@st.cache_data
def zillow() -> pd.DataFrame:
    return load_zillow()


@st.cache_data
def equity() -> dict:
    return load_equity()


@st.cache_data
def blockgroups() -> pd.DataFrame:
    return load_blockgroups()


@st.cache_data(ttl=3600, show_spinner=False)
def cached_bills(bill: str):
    return official_bills(bill)


@st.cache_data(ttl=86400, show_spinner=False)
def cached_zip(address: str):
    return zip_code(address)


ROLL = roll_data()
EQUITY = equity()


@st.cache_data
def load_knowledge() -> str:
    text = (Path(__file__).parent / "CLAUDE.md").read_text(encoding="utf-8")
    secs = [re.search(rf"^## {n}\..*?(?=^## |\Z)", text, re.S | re.M) for n in (2, 4, 5)]
    return "\n\n".join(s.group(0).strip() for s in secs if s)


@st.cache_data
def source_list() -> dict:
    """Numbered sources from CLAUDE.md 2.10, plus the property and neighborhood records."""
    text = (Path(__file__).parent / "CLAUDE.md").read_text(encoding="utf-8")
    sec = re.search(r"### 2\.10.*?(?=\n\*\*Source priority)", text, re.S)
    out = {}
    for m in re.finditer(r"^(\d+)\.\s+(.+?):\s+(https?://\S+)\s*$", sec.group(0) if sec else "", re.M):
        out[m.group(1)] = (re.sub(r"\*\*", "", m.group(2)).split(" (")[0], m.group(3))
    return out


SOURCES = source_list()


# ---------------------------------------------------------------- helpers
def safe_md(s: str) -> str:
    """Stop Streamlit from reading $ amounts as math formulas."""
    return re.sub(r"(?<!\\)\$", r"\\$", s or "")


def money(v, cents=False):
    if v is None or pd.isna(v):
        return "—"
    return f"${v:,.2f}" if cents else f"${v:,.0f}"


def homestead_savings(row) -> float:
    return min(float(row["total_av"] or 0), 7500) * (TOTAL_MILLS - NON_HOMESTEAD_MILLS) / 1000


def property_context():
    """Everything the page knows about the selected property, computed once per run."""
    row = st.session_state.get("row")
    if row is None:
        return None
    bills = cached_bills(row["bill"]) if row["status"] == "AC" else None
    comps = comparable_homes(ROLL, row)
    sales = nearby_sales(ROLL, row)
    tax = estimate_tax(row)
    return {"row": row, "bills": bills, "comps": comps, "sales": sales, "tax": tax}


def suggested_questions(ctx, intake) -> list[str]:
    """Questions that fit this owner's situation (adaptive)."""
    qs = []
    if ctx:
        row, bills, comps, sales = ctx["row"], ctx["bills"], ctx["comps"], ctx["sales"]
        lives = intake.get("Lives here as primary home")
        if row["status"] == "EX":
            qs.append("Why doesn't this property pay property tax?")
        if not row["homestead"] and lives == "Yes" and row["occupancy"] == "RESIDENTIAL":
            qs.append("I live here but have no homestead exemption. How do I apply, and how much would it save me?")
        if row["freeze"]:
            qs.append("I have a freeze on my assessment. Could it cost me money if my home's value drops?")
        elif intake.get("Age 65 or older") == "Yes" and row["homestead"]:
            qs.append("I'm 65 or older. Can I freeze my assessment, and what do I need to apply?")
        if bills and len(bills["years"]) == 2 and bills["years"][1]["total_assessment"]:
            ch = bills["years"][0]["total_assessment"] / bills["years"][1]["total_assessment"] - 1
            if ch > 0.05:
                qs.append(f"My assessment went up {ch:.0%} from 2025 to 2026. What can I do about it?")
            elif ch < -0.05:
                qs.append(f"My assessment went down {abs(ch):.0%}. Will my tax bill go down too?")
        if pd.notna(row["sale_date"]) and row["sale_date"] >= pd.Timestamp("2023-01-01") and row["sale_price"] > 25_000 \
                and row["total_mv"] > row["sale_price"] * 1.1:
            qs.append("The Assessor's value is higher than what I paid. Can I use my sale price in an appeal?")
        if comps and comps["percentile"] >= 80:
            qs.append("Why is my property valued higher than most of my neighbors?")
        if len(sales) >= 5 and sales["ratio"].median() > 1.0:
            qs.append("Homes near me are valued above what they sold for. What evidence would help an appeal?")
        if row["unit"]:
            qs.append("How is a condo unit like mine assessed and taxed?")
        qs += ["Walk me through how my 2026 tax was calculated.", "When is my next chance to appeal?"]
    else:
        qs = ["How is property tax calculated in New Orleans?", "How do I apply for the homestead exemption?",
              "What's the deadline to appeal my assessment?", "What does the 2027 reassessment mean for me?",
              "I'm 70 with $90,000 income. Can my assessment be frozen?"]
    seen, out = set(), []
    for q in qs:
        if q not in seen:
            seen.add(q)
            out.append(q)
    return out[:6]


def ask(q: str):
    st.session_state.pending_q = q


# ---------------------------------------------------------------- tabs
tab_prop, tab_how, tab_fair, tab_about = st.tabs(["My property", "How your tax works", "Are assessments fair?", "Sources & about"])

# ======================================================== MY PROPERTY
with tab_prop:
    with st.form("lookup", border=False):
        c1, c2 = st.columns([5, 1])
        addr = c1.text_input("Street address in New Orleans", placeholder="e.g. 726 St Peter St   ·   condos: 1201 Canal St #314",
                             label_visibility="collapsed")
        go_btn = c2.form_submit_button("Find property", width="stretch")
    if go_btn and addr.strip():
        for k in ("row", "candidates"):
            st.session_state.pop(k, None)
        with st.spinner("Searching the 2026 assessment roll and City records…"):
            try:
                found = find_candidates(addr.strip()[:200], ROLL)
                if len(found["rows"]) == 1:
                    st.session_state.row = found["rows"].iloc[0]
                else:
                    st.session_state.candidates = found
            except PropertyLookupError as e:
                st.error(str(e))
            except Exception as e:  # network trouble
                st.error("The lookup didn't finish. Please try again in a minute.")
                st.caption(f"Details for the developer: {type(e).__name__}: {str(e)[:200]}")

    cand = st.session_state.get("candidates")
    if cand is not None and st.session_state.get("row") is None:
        rows = cand["rows"]
        st.info(f"**{cand['matched']}** has **{len(rows)} separately assessed units** (each has its own tax bill). Choose yours:")
        labels = [f"{'Unit ' + r.unit if r.unit else r.address} · market value {money(r.total_mv)}" for r in rows.itertuples()]
        pick = st.selectbox("Unit", labels, label_visibility="collapsed")
        if st.button("Show this unit"):
            st.session_state.row = rows.iloc[labels.index(pick)]
            st.rerun()

    ctx = property_context()
    intake = st.session_state.setdefault("intake", {})

    if ctx is None and cand is None:
        st.markdown('<div class="section-sub">Search an address to see its 2026 market value, assessed value, exemptions, '
                    'tax bill, and how it compares with nearby properties. Try <b>726 St Peter St</b>, <b>400 Poydras St</b>, '
                    'or a condo building like <b>1201 Canal St</b>.</div>', unsafe_allow_html=True)

    if ctx:
        row, bills, comps, sales, tax = ctx["row"], ctx["bills"], ctx["comps"], ctx["sales"], ctx["tax"]
        newest = bills["years"][0] if bills else None
        older = bills["years"][1] if bills and len(bills["years"]) > 1 else None

        # ---- header
        badges = []
        if row["status"] == "EX":
            badges.append(('info', "Tax-exempt property"))
        badges.append(("ok", "Homestead exemption on file") if row["homestead"] else
                      ("warn", "No homestead exemption") if row["occupancy"] == "RESIDENTIAL" else ("info", row["occupancy"].title()))
        if row["freeze"]:
            badges.append(("ok", "Assessment freeze on file"))
        if row["veteran_amt"] > 0:
            badges.append(("ok", "Veteran exemption"))
        if row["first_responder_amt"] > 0:
            badges.append(("ok", "First responder exemption"))
        if row["unit"]:
            badges.append(("info", f"Condo unit {row['unit']}"))
        yb = f" · built {int(row['year_built'])}" if pd.notna(row["year_built"]) and row["year_built"] > 1700 else ""
        st.markdown(f"""
<div class="card prop-head">
  <h2>{row['address'].title()}</h2>
  <div class="meta">Tax bill {row['bill']} · {row['occupancy'].title()} · Ward {row['ward']} {(' · ' + str(row['subdivision']).title()) if pd.notna(row['subdivision']) and row['subdivision'] else ''}{yb}</div>
  <div class="badges">{''.join(f'<span class="badge {c}">{t}</span>' for c, t in badges)}</div>
</div>""", unsafe_allow_html=True)

        # ---- KPIs
        change = ""
        if older and older["total_assessment"]:
            ch = newest["total_assessment"] / older["total_assessment"] - 1
            change = f'<div class="s {"up" if ch > 0 else "down"}">{"▲" if ch > 0 else "▼"} {abs(ch):.1%} vs 2025</div>'
        exempt_total = sum(row[c] for c in ["homestead_amt", "veteran_amt", "first_responder_amt", "other_exempt_amt"])
        tax_val = newest["total_due"] if newest and newest.get("total_due") else tax["tax"]
        tax_note = "Official 2026 bill" if newest and newest.get("total_due") else ("Exempt" if row["status"] == "EX" else "Estimate (East Bank rates)")
        st.markdown(f"""
<div class="kpis">
  <div class="kpi"><div class="l">Market value · 2026</div><div class="v">{money(row['total_mv'])}</div><div class="s">Assessor's estimate</div></div>
  <div class="kpi"><div class="l">Assessed value</div><div class="v">{money(row['total_av'])}</div>{change or '<div class="s">10% of market value for homes</div>'}</div>
  <div class="kpi"><div class="l">Exemptions</div><div class="v">{money(exempt_total)}</div><div class="s">{'Homestead $7,500' if row['homestead'] else 'None on file'}</div></div>
  <div class="kpi"><div class="l">2026 property tax</div><div class="v">{money(tax_val)}</div><div class="s">{tax_note}</div></div>
</div>""", unsafe_allow_html=True)

        # ---- value to tax infographic
        if row["status"] != "EX":
            pct = row["total_av"] / row["total_mv"] if row["total_mv"] else 0
            st.markdown('<div class="section-title">From market value to tax bill</div>', unsafe_allow_html=True)
            st.markdown(f"""
<div class="steps">
  <div class="step"><div class="l">Market value</div><div class="v">{money(row['total_mv'])}</div><div class="n">Set by the Assessor</div></div><div class="arrow">→</div>
  <div class="step"><div class="l">Assessed value</div><div class="v">{money(row['total_av'])}</div><div class="n">{pct:.0%} of market value</div></div><div class="arrow">→</div>
  <div class="step"><div class="l">Minus exemptions</div><div class="v">−{money(exempt_total)}</div><div class="n">{'Homestead and others' if exempt_total else 'None on file'}</div></div><div class="arrow">→</div>
  <div class="step"><div class="l">× Millage</div><div class="v">{TOTAL_MILLS} mills</div><div class="n">2026 East Bank rate</div></div><div class="arrow">→</div>
  <div class="step" style="border-top-color:var(--gold)"><div class="l">2026 tax</div><div class="v">{money(tax_val)}</div><div class="n">{tax_note}</div></div>
</div>
<div class="src">Homestead does not reduce {NON_HOMESTEAD_MILLS} mills for police and fire. Some areas add special district taxes, so the official bill can be higher.</div>""",
                        unsafe_allow_html=True)

        # ---- donut + comparison
        c1, c2 = st.columns(2, gap="large")
        with c1:
            st.markdown('<div class="section-title">Where the 2026 tax goes</div>', unsafe_allow_html=True)
            if row["status"] == "EX":
                st.markdown('<div class="section-sub">This property is tax-exempt, so no tax is billed.</div>', unsafe_allow_html=True)
            else:
                bd = newest["breakdown"] if newest and newest["breakdown"] else tax["breakdown"]
                st.plotly_chart(charts.tax_donut(bd, sum(b[2] for b in bd), "2026 tax"),
                                config={"displayModeBar": False})
                st.markdown(f'<div class="src">Source: {"official 2026 tax bill, page 2" if newest and newest["breakdown"] else "2026 millage rates × this property’s assessment"}.</div>',
                            unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="section-title">How this property compares</div>', unsafe_allow_html=True)
            if comps:
                st.markdown(f'<div class="section-sub">Valued higher than <b>{comps["percentile"]:.0f}%</b> of {comps["n"]} similar '
                            f'{row["occupancy"].lower()} properties in the same {comps["level"]}. Neighborhood median: '
                            f'<b>{money(comps["median"])}</b>.</div>', unsafe_allow_html=True)
                st.plotly_chart(charts.comps_histogram(comps["values"], row["total_mv"], comps["median"]),
                                config={"displayModeBar": False})
                st.markdown(f'<div class="src">{comps["pct_homestead"]:.0f}% of these properties have homestead and '
                            f'{comps["pct_freeze"]:.0f}% have a freeze. Source: 2026 assessment roll.</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="section-sub">Not enough similar properties nearby to compare.</div>', unsafe_allow_html=True)

        # ---- nearby sales
        if len(sales) >= 3:
            st.markdown('<div class="section-title">Recent sales nearby</div>', unsafe_allow_html=True)
            med = sales["ratio"].median()
            st.markdown(f'<div class="section-sub">{len(sales)} similar properties within half a mile sold since January 2024. '
                        f'The Assessor values them at a median <b>{med:.0%}</b> of their sale price (parish-wide: '
                        f'{EQUITY["sales_median_ratio"]:.0%}). Dots above the line are valued above their sale price.</div>',
                        unsafe_allow_html=True)
            s1, s2 = st.columns([3, 2], gap="large")
            with s1:
                st.plotly_chart(charts.sales_ratio_scatter(sales), config={"displayModeBar": False})
            with s2:
                pts = pd.concat([
                    pd.DataFrame({"lat": sales["lat"], "lon": sales["lon"], "color": "#0F7C8CCC", "size": 18}),
                    pd.DataFrame({"lat": [row["lat"]], "lon": [row["lon"]], "color": ["#D9A441"], "size": [40]})])
                st.map(pts, latitude="lat", longitude="lon", color="color", size="size", zoom=14, height=300)
                st.markdown('<div class="src">Gold: this property. Teal: nearby sales.</div>', unsafe_allow_html=True)
            with st.expander("See the sales"):
                show = sales[["address", "sale_date", "sale_price", "total_mv", "ratio"]].copy()
                show["address"] = show["address"].str.title()
                show.columns = ["Address", "Sold", "Sale price", "2026 market value", "Value ÷ price"]
                st.dataframe(show, hide_index=True, width="stretch", column_config={
                    "Sold": st.column_config.DateColumn(format="MMM YYYY"),
                    "Sale price": st.column_config.NumberColumn(format="$%d"),
                    "2026 market value": st.column_config.NumberColumn(format="$%d"),
                    "Value ÷ price": st.column_config.NumberColumn(format="percent")})
                st.caption("Recorded transfers over $25,000 from the 2026 roll. Some may not be open-market sales.")

        # ---- ZIP trend
        zc = cached_zip(row["address"]) if pd.notna(row["lat"]) else None
        Z = zillow()
        if zc and zc in set(Z["zip"]):
            zz = Z[Z["zip"] == zc].set_index("date")["zhvi"]
            since = zz.iloc[-1] / zz.loc["2023-01-01"] - 1 if pd.Timestamp("2023-01-01") in zz.index else None
            st.markdown('<div class="section-title">Market trend in this ZIP code</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="section-sub">Typical home value in ZIP {zc}: <b>{money(zz.iloc[-1])}</b> in Sep 2026'
                        + (f', <b>{since:+.0%}</b> since January 2023, when values for the last reappraisal were set.' if since is not None else '.')
                        + ' The next reappraisal (tax year 2028) uses values set in 2027.</div>', unsafe_allow_html=True)
            st.plotly_chart(charts.zip_trend(Z, zc), config={"displayModeBar": False})
            st.markdown('<div class="src">Source: Zillow Home Value Index (middle-tier homes), provided by the course. '
                        'Zillow estimates differ from the Assessor’s values.</div>', unsafe_allow_html=True)

        # ---- links
        links = []
        if bills:
            links += [f'<a href="{y["pdf_url"]}" target="_blank">{y["year"]} tax bill (PDF)</a>' for y in bills["years"]]
            links.append(f'<a href="{bills["pay_page"]}" target="_blank">View or pay on nola.gov</a>')
        links.append('<a href="https://www.nolaassessor.com/" target="_blank">Orleans Parish Assessor</a>')
        st.markdown(f'<div class="src" style="margin-top:10px">Official records: {" · ".join(links)}. '
                    f'Values from the course-provided 2026 Orleans Parish assessment roll. Owner names are never shown.</div>',
                    unsafe_allow_html=True)

        # ---- adaptive intake
        st.markdown('<div class="section-title">Your situation</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">Answer a few questions to see which exemptions you may qualify for. '
                    'Your answers stay in this browser session and also shape the chatbot’s answers.</div>', unsafe_allow_html=True)
        qcol, rcol = st.columns([1, 1], gap="large")
        with qcol:
            opts = ["Not sure", "Yes", "No"]

            def q(label, key, show=True, options=opts):
                if show:
                    intake[label] = st.radio(label, options, horizontal=True, key=key,
                                             index=options.index(intake.get(label, options[0])))
            q("Lives here as primary home", "q_live")
            lives = intake.get("Lives here as primary home") == "Yes"
            q("Age 65 or older", "q_age", show=lives)
            q("Household income $102,700 or less", "q_income", show=lives and intake.get("Age 65 or older") == "Yes")
            q("Disability rated 50% or more", "q_dis", show=lives)
            q("Veteran service-connected disability rating", "q_vet", show=lives,
              options=["None or not sure", "50–69%", "70–99%", "100%"])
            q("Full-time first responder working in Orleans Parish", "q_fr", show=lives)
        with rcol:
            items = []
            if row["status"] == "EX":
                items.append(("ℹ", "Exempt property", "This property is listed as tax-exempt, so these programs don't apply."))
            elif row["occupancy"] != "RESIDENTIAL":
                items.append(("ℹ", "Not a residential property", "Homestead and freezes apply only to an owner's primary home."))
            else:
                if row["homestead"]:
                    items.append(("✓", "Homestead exemption: on file", f"Saves about {money(homestead_savings(row))} a year on this property."))
                elif lives:
                    items.append(("!", "Homestead exemption: you may qualify",
                                  f"Not on file. It would save about {money(homestead_savings(row))} a year. Apply once at the Assessor's office with ID, proof of ownership, and an Entergy or cable bill."))
                else:
                    items.append(("–", "Homestead exemption", "Only for the owner's primary home. Tell us above if you live here."))
                if row["freeze"]:
                    items.append(("✓", "Assessment freeze: on file", "Note: if your home's value drops, a frozen value can cost more. Ask the Assessor about waiving and reapplying."))
                elif lives and intake.get("Age 65 or older") == "Yes":
                    inc = intake.get("Household income $102,700 or less")
                    items.append(("!" if inc != "No" else "–", "Age freeze: " + ("you may qualify" if inc != "No" else "income limit not met"),
                                  "Needs homestead, age 65+ by Dec 31, and household income of $102,700 or less. Bring a signed prior-year 1040."))
                if lives and intake.get("Disability rated 50% or more") == "Yes" and not row["freeze"]:
                    items.append(("!", "Disability freeze: you may qualify", "Needs homestead, a 50–100% disability verified by a federal or state agency, and income of $102,700 or less."))
                vet = intake.get("Veteran service-connected disability rating", "None or not sure")
                if lives and vet != "None or not sure":
                    amt = {"50–69%": "$10,000", "70–99%": "$12,000", "100%": "a full exemption (except police/fire millages)"}[vet]
                    items.append(("✓" if row["veteran_amt"] > 0 else "!", "Disabled veteran exemption: " + ("on file" if row["veteran_amt"] > 0 else "you may qualify"),
                                  f"At {vet}, the total exempt assessed value is {amt}. Bring a VA-certified property tax benefit form."))
                if lives and intake.get("Full-time first responder working in Orleans Parish") == "Yes":
                    items.append(("✓" if row["first_responder_amt"] > 0 else "!", "First responder exemption: " + ("on file" if row["first_responder_amt"] > 0 else "you may qualify"),
                                  "An extra $25,000 off market value ($2,500 assessed). Bring an employment verification letter."))
            colors = {"✓": "#1F6F4A", "!": "#B54708", "–": "#5B6B7C", "ℹ": "#12355B"}
            st.markdown('<div class="card">' + "".join(
                f'<div class="check"><div class="ic" style="color:{colors[i]}">{i}</div><div><div class="t">{t}</div><div class="d">{d}</div></div></div>'
                for i, t, d in items) + f'<div class="src" style="margin-top:8px">Rules from the Orleans Parish Assessor (Homestead & SAL page). '
                                        f'Only the Assessor can confirm eligibility: {ASSESSOR_PHONE}.</div></div>', unsafe_allow_html=True)

# ======================================================== HOW YOUR TAX WORKS
with tab_how:
    st.markdown('<div class="section-title">Four steps from value to bill</div>', unsafe_allow_html=True)
    st.markdown(f"""
<div class="steps">
  <div class="step"><div class="l">1 · Market value</div><div class="v">Assessor</div><div class="n">Mass appraisal of every property, reviewed at least every 4 years</div></div><div class="arrow">→</div>
  <div class="step"><div class="l">2 · Assessed value</div><div class="v">10% / 15%</div><div class="n">10% for homes and land; 15% for commercial buildings</div></div><div class="arrow">→</div>
  <div class="step"><div class="l">3 · Exemptions</div><div class="v">−$7,500</div><div class="n">Homestead on your primary home; more for veterans and first responders</div></div><div class="arrow">→</div>
  <div class="step" style="border-top-color:var(--gold)"><div class="l">4 · Millage</div><div class="v">{TOTAL_MILLS} mills</div><div class="n">2026 East Bank total: $133.48 per $1,000 of taxable value</div></div>
</div>""", unsafe_allow_html=True)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown('<div class="section-title">Worked example: a $300,000 home</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">East Bank, 2026 rates. Assessed value $30,000. Homestead removes $7,500 from '
                    'every millage except 11.51 mills for police and fire.</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.worked_example_waterfall(), config={"displayModeBar": False})
    with c2:
        st.markdown('<div class="section-title">Who your tax pays for</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">2026 millage by purpose. Schools are the largest share.</div>', unsafe_allow_html=True)
        st.plotly_chart(charts.millage_bars(MILLAGE_2026), config={"displayModeBar": False})
    st.markdown('<div class="src">Sources: City of New Orleans Treasury 2026 millage table; levee rate as printed on 2026 tax bills (12.28 mills; '
                'the Treasury table lists 10.79). Special districts like the Downtown Development District add more.</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-title">The appeal calendar (2026 cycle, for tax year 2027)</div>', unsafe_allow_html=True)
    st.markdown("""
<div class="timeline">
  <div class="tl"><div class="d">Jul 15 – Aug 17</div><div class="t">Open rolls</div><div class="x">Review your value; meet appraisal staff</div></div>
  <div class="tl"><div class="d">By Aug 20, 4 p.m.</div><div class="t">Board of Review appeal</div><div class="x">File online or 4 paper copies</div></div>
  <div class="tl"><div class="d">Sep 15 – 25</div><div class="t">Hearings</div><div class="x">City Council's Board of Review</div></div>
  <div class="tl"><div class="d">Week of Oct 19</div><div class="t">Decisions mailed</div><div class="x">By certified mail</div></div>
  <div class="tl"><div class="d">30 days</div><div class="t">Tax Commission</div><div class="x">Form 3103.A; file within 10 business days to be safe</div></div>
  <div class="tl"><div class="d">Summer 2027</div><div class="t">Next chance</div><div class="x">Reappraisal for tax year 2028</div></div>
</div>
<div class="src" style="margin-top:6px">Sources: Orleans Parish Assessor (2027 rolls notice, FAQ); New Orleans City Council; Louisiana Administrative Code 61:V.3103.</div>
""", unsafe_allow_html=True)

# ======================================================== FAIRNESS
with tab_fair:
    e = EQUITY
    st.markdown('<div class="section-title">Are homes valued at what they sell for?</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-sub">We compared {e["sales_n"]:,} recent home sales with the Assessor’s 2026 market values. '
                f'A ratio of 100% means the Assessor’s value equals the sale price.</div>', unsafe_allow_html=True)
    st.markdown(f"""
<div class="kpis">
  <div class="kpi"><div class="l">Median ratio</div><div class="v">{e['sales_median_ratio']:.0%}</div><div class="s">Typical home is valued a bit below its sale price</div></div>
  <div class="kpi"><div class="l">Valued above price</div><div class="v">{e['pct_over_100']:.0%}</div><div class="s">Share of sales assessed above what they sold for</div></div>
  <div class="kpi"><div class="l">Uniformity (COD)</div><div class="v">{e['cod']:.1f}</div><div class="s">Average spread around the median; lower is more uniform</div></div>
  <div class="kpi"><div class="l">Price differential (PRD)</div><div class="v">{e['prd']:.3f}</div><div class="s">Above 1 means cheaper homes carry relatively higher values</div></div>
</div>""", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Lower-priced homes are valued closer to, or above, their price</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">In the lowest-priced tenth of sales, the Assessor’s value averaged '
                f'<b>{e["ratio_by_price_decile"][0]["ratio"]:.0%}</b> of the sale price. In the highest tenth it was '
                f'<b>{e["ratio_by_price_decile"][-1]["ratio"]:.0%}</b>. Owners of lower-priced homes have the most to gain from checking their value.</div>',
                unsafe_allow_html=True)
    st.plotly_chart(charts.ratio_by_decile(e), config={"displayModeBar": False})
    st.markdown('<div class="src">Source: course-provided Census Block Group Analysis of the 2026 Orleans Parish roll and recorded sales. '
                'Some recorded sales may not be open-market sales.</div>', unsafe_allow_html=True)

# ======================================================== ABOUT
with tab_about:
    st.markdown('<div class="section-title">Where the information comes from</div>', unsafe_allow_html=True)
    st.markdown("""
- **General answers:** official pages from the Orleans Parish Assessor, City of New Orleans, New Orleans City Council, Louisiana Tax Commission rules, and the Louisiana Legislative Auditor (listed below).
- **Property records:** the course-provided 2026 Orleans Parish assessment roll (Louisiana Tax Commission expanded real estate roll), and the City's official tax bills at taxbills.nola.gov.
- **Neighborhood comparisons:** the same roll, grouped by census block group; nearby recorded sales since January 2024.
- **Market trend:** Zillow Home Value Index by ZIP code (course-provided).
- **Privacy:** owner names, mailing addresses and taxpayer IDs are removed and never shown.
""")
    st.markdown("**Numbered sources used in chatbot answers**")
    st.markdown("\n".join(f"{k}. [{t}]({u})" for k, (t, u) in SOURCES.items()))
    st.markdown(f"""
**Talk to a person**
- Orleans Parish Assessor's Office (values, exemptions, freezes, appeals): {ASSESSOR_PHONE} · City Hall, 1300 Perdido St · Algiers: 225 Morgan St
- New Orleans City Council, Board of Review: (504) 658-1080
- Bureau of the Treasury (tax bills and payments): (504) 658-1701, Room 1W40, City Hall

*This is a student prototype built for a class project. It is not an official government tool and may contain errors. Always confirm with the Orleans Parish Assessor's Office.*
""")

# ---------------------------------------------------------------- chat
def build_system_prompt(ctx, intake) -> str:
    srcs = "\n".join(f"[{k}] {t}" for k, (t, _) in SOURCES.items())
    prop = ""
    if ctx:
        prop = ("\n\n<property_record>\n" + summarize_for_model(ctx["row"], ctx["comps"], ctx["sales"], ctx["bills"],
                                                                 ctx["tax"], {k: v for k, v in intake.items() if v not in ("Not sure", "None or not sure")},
                                                                 EQUITY) + "\n</property_record>")
    return f"""You are the NOLA Assessment Navigator, a student-built assistant that helps New Orleans (Orleans Parish) \
property owners understand assessments, exemptions, tax bills, and appeals. Today is {date.today():%B %d, %Y}.

Answer using ONLY the reference notes and the property record. Rules:
1. Citations: put [number] right after a sentence only when that numbered source supports it. Use [P] for facts from \
the property record (2026 roll and tax bills) and [N] for neighborhood comparisons and sales ratios. Use only these \
labels: {", ".join(f"[{k}]" for k in SOURCES)}, [P], [N]. Never cite section numbers like [2.8]. Don't cite anything for \
your own rules, refusals, or out-of-scope replies. Do NOT write a sources list; the app adds it.
2. If the notes don't answer it, a fact is marked [VERIFY], or sources conflict, say "I'm not sure" and point to the \
Assessor's Office. Never guess a deadline, dollar amount, or eligibility rule.
3. No legal or tax advice. Don't say whether someone should appeal, will win, or what the property is "really" worth, \
and never offer to file anything. Say "you may qualify", never "you qualify". You may describe what evidence helps.
4. For questions about a specific property, appeal, exemption or bill, end by naming the right office and phone number.
5. Orleans works one year ahead: say both the year the rolls were open and the tax year. Compare any date the user \
mentions with today and say which deadlines have passed.
6. Use the property record when the user says "my", "this property" or similar. If no property record is present and \
they ask about their own property, tell them to search their address in the "My property" tab.
7. Plain language, 8th-grade level, short answers, bullets for steps. Orleans Parish only.
8. The 2026 bills charge 133.48 mills on the East Bank (levee 12.28 as printed on bills; the Treasury table lists 10.79). \
A $300,000 East Bank home with homestead pays about $3,090 (about $4,004 without homestead).
9. In answers about age or disability freezes, mention the freeze "tax trap" (section 2.6).
10. Deadlines: only when the user asks whether a deadline has passed or is still open, work out the date first and make your first sentence the conclusion. Never open with "yes" and then contradict it. Do not bring up appeal deadlines the user did not ask about.
10a. New owners asking when homestead starts: say you are not sure, because the sources do not say when a new owner's homestead takes effect; tell them to apply as soon as they live in the home and to confirm the timing with the Assessor (504) 754-8811. Do not say which tax year it applies to.
11. Owner names: never give them. If asked who owns a property, say this tool doesn't share owner names for privacy and point to the Assessor's property search at nolaassessor.com.
12. Don't guess: don't infer how a property is used (rental, commercial) from a missing homestead, don't list valuation factors the notes don't name, and if the property record lists special districts, name them with their mills.
13. Urgent situations (a tax sale notice, a missed deadline): say so plainly, give the Treasury or Assessor number first, and mention free legal help from Southeast Louisiana Legal Services for low-income homeowners [14].
14. End your reply with one final line exactly like: FOLLOWUPS: <question> | <question> | <question>
    These are 3 short next questions THIS user would likely ask, based on their situation and the property record.

Numbered sources:
{srcs}

<reference_notes>
{load_knowledge()}
</reference_notes>{prop}"""


@st.cache_resource
def get_client() -> genai.Client:
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"].strip(),
                        http_options=types.HttpOptions(timeout=120_000, retry_options=types.HttpRetryOptions(attempts=1)))


def render_sources(srcs):
    if srcs:
        st.markdown('<div class="sources">Sources: ' + " · ".join(
            f'[{k}] <a href="{u}" target="_blank">{t}</a>' if u else f"[{k}] {t}" for k, t, u in srcs) + "</div>",
                    unsafe_allow_html=True)


st.markdown('<div class="section-title" style="margin-top:30px">Ask the Navigator</div>', unsafe_allow_html=True)
ctx_now = property_context()
intake_now = st.session_state.get("intake", {})
sub = (f"Questions are answered with <b>{ctx_now['row']['address'].title()}</b> in mind." if ctx_now
       else "Ask anything about Orleans Parish assessments, exemptions, tax bills, or appeals.")
st.markdown(f'<div class="section-sub">{sub} Answers cite their sources.</div>', unsafe_allow_html=True)

msgs = st.session_state.setdefault("messages", [])
if not msgs:
    cols = st.columns(3)
    for i, sq in enumerate(suggested_questions(ctx_now, intake_now)):
        cols[i % 3].button(sq, key=f"sq{i}", on_click=ask, args=(sq,), width="stretch")

for i, mmsg in enumerate(msgs):
    with st.chat_message(mmsg["role"], avatar="🧑" if mmsg["role"] == "user" else "🏛️"):
        st.markdown(safe_md(mmsg["content"]))
        if mmsg["role"] == "assistant":
            render_sources(mmsg.get("sources"))
            if i == len(msgs) - 1 and mmsg.get("followups"):
                fc = st.columns(len(mmsg["followups"]))
                for j, f in enumerate(mmsg["followups"]):
                    fc[j].button(f, key=f"fu{i}{j}", on_click=ask, args=(f,), width="stretch")

typed = st.chat_input("Ask about your assessment, exemptions, tax bill, or appeals…")
question = typed or st.session_state.pop("pending_q", None)

if question:
    if sum(1 for m in msgs if m["role"] == "user") >= MAX_QUESTIONS_PER_SESSION:
        st.info("You've reached the question limit for this session. Refresh the page to start over.")
        st.stop()
    question = question[:1500]
    msgs.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(safe_md(question))
    history = [m for m in msgs[-HISTORY_MESSAGES:]]
    if history[0]["role"] != "user":
        history = history[1:]
    contents = [types.Content(role="user" if m["role"] == "user" else "model", parts=[types.Part(text=m["content"])])
                for m in history]
    with st.chat_message("assistant", avatar="🏛️"):
        box = st.empty()
        raw = ""
        try:
            stream = get_client().models.generate_content_stream(
                model=st.secrets.get("GEMINI_MODEL", DEFAULT_MODEL), contents=contents,
                config=types.GenerateContentConfig(system_instruction=build_system_prompt(ctx_now, intake_now)))
            for chunk in stream:
                if chunk.text:
                    raw += chunk.text
                    box.markdown(safe_md(re.split(r"FOLLOWUPS", raw, flags=re.I)[0]) + "▌")
            answer, srcs, followups = _clean(raw, SOURCES, ctx_now is not None,
                                             ctx_now['bills']['years'][0]['pdf_url'] if ctx_now and ctx_now['bills'] else '')
            if not answer.strip():
                answer = f"Sorry, I couldn't answer that. Please contact the Assessor's Office at {ASSESSOR_PHONE}."
            box.markdown(safe_md(answer))
            render_sources(srcs)
            msgs.append({"role": "assistant", "content": answer, "sources": srcs, "followups": followups})
        except errors.APIError as e:
            msg = ("The chatbot is busy right now (free-tier limit). Please try again in a minute." if e.code == 429
                   else "The AI service had a problem. Please try again.")
            box.error(msg)
            st.caption(f"Details for the developer: {getattr(e, 'message', '') or str(e)[:300]}")
            msgs.append({"role": "assistant", "content": msg})
        except Exception as e:
            box.error("The AI service didn't respond. Please try again in a minute.")
            st.caption(f"Details for the developer: {type(e).__name__}: {str(e)[:300]}")
            msgs.append({"role": "assistant", "content": "The AI service didn't respond. Please try again in a minute."})
    st.rerun()

with st.expander("Need a person? Who to contact and how fast you'll hear back"):
    st.markdown("""
| Your situation | Who helps | How to reach them | When you'll hear back |
|---|---|---|---|
| Your value, homestead, freezes, exemptions, or an appeal at open rolls | Orleans Parish Assessor's Office (appraisal and customer service staff) | (504) 754-8811 · City Hall, 1300 Perdido St · Algiers: 225 Morgan St · book at nolaassessor.com | Same call during business hours; appointments booked at least 24 hours ahead |
| A Board of Review hearing or decision | New Orleans City Council (Board of Review staff) | (504) 658-1080 · councilcentralstaff@nola.gov | Email or phone during business hours |
| Your tax bill, payments, or a tax sale letter | Bureau of the Treasury | (504) 658-1701 · Room 1W40, City Hall (staffed Monday–Friday) | Same call; **call right away about a tax sale** |
| Low-income homeowner facing a tax sale or foreclosure | Southeast Louisiana Legal Services (free legal aid) | Apply at slls.org/en/get-help | After their eligibility review |
| Anything else from the City | NOLA 311 | Call 311 or (504) 539-3266 | Same call |

*This is a student prototype. The Navigator does not file anything or contact these offices for you.*
""")

if msgs:
    st.button("Clear conversation", on_click=lambda: st.session_state.update(messages=[]))

st.markdown(f'<div class="footer">NOLA Assessment Navigator is a student prototype built for a class project. It is not an official '
            f'government tool and may contain errors. Always confirm with the Orleans Parish Assessor’s Office at {ASSESSOR_PHONE}.</div>',
            unsafe_allow_html=True)
