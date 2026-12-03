"""Plotly charts with one consistent, civic look."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

NAVY = "#12355B"
TEAL = "#0F7C8C"
GOLD = "#D9A441"
SLATE = "#5B6B7C"
MIST = "#DCE3EA"
INK = "#1B2430"
PALETTE = [NAVY, TEAL, GOLD, "#7A9CC6", "#2E9E6B", "#B5651D", "#8E7CC3", "#9AA5B1", "#C44E52"]

BASE = dict(
    font=dict(family="Public Sans, Helvetica, Arial, sans-serif", size=13, color=INK),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=10, b=10), hoverlabel=dict(bgcolor="white", font_size=13),
)


def _money(v: float) -> str:
    return f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v / 1e3:.0f}K" if v >= 1e4 else f"${v:,.0f}"


def purpose(name: str) -> str:
    """Group a tax bill line (e.g. 'SEWERAGE & WATER BOARD, DRAINAGE - 2') into a plain purpose."""
    n = name.upper()
    rules = [("SCHOOL", "Schools"), ("EARLY CHILDHOOD", "Schools"), ("LAW ENFORCEMENT", "Sheriff"),
             ("SHERIFF", "Sheriff"), ("POLICE", "Police & fire"), ("FIRE", "Police & fire"),
             ("LIQUIDATION", "City debt"), ("SEWERAGE", "Drainage (S&WB)"), ("DRAINAGE", "Drainage (S&WB)"),
             ("GENERAL MUNICIPAL", "City operations"), ("ALIMONY", "City operations"), ("LEVEE", "Levee / flood protection"),
             ("LIBRARY", "Libraries"), ("AUDUBON", "Parks & recreation"), ("PARK", "Parks & recreation"),
             ("RECREATION", "Parks & recreation"), ("DOWNTOWN DEV", "Downtown Development District")]
    for key, label in rules:
        if key in n:
            return label
    return name.title() if not name.isupper() else "Other special districts"


def tax_donut(breakdown: list[tuple[str, float, float]], total: float, title: str) -> go.Figure:
    """Where the tax goes. breakdown = [(name, mills, dollars)], grouped by purpose."""
    df = pd.DataFrame(breakdown, columns=["name", "mills", "amount"])
    df["name"] = df["name"].map(purpose)
    df = df.groupby("name", as_index=False).sum()
    df = df.sort_values("amount", ascending=False)
    fig = go.Figure(go.Pie(labels=df["name"], values=df["amount"], hole=0.62, sort=False, direction="clockwise",
                           marker=dict(colors=PALETTE[: len(df)], line=dict(color="white", width=2)),
                           textinfo="none", hovertemplate="%{label}<br>$%{value:,.0f} (%{percent})<extra></extra>"))
    fig.update_layout(**BASE, height=300, showlegend=True,
                      legend=dict(orientation="v", x=1.0, y=0.5, font=dict(size=12)),
                      annotations=[dict(text=f"<b>${total:,.0f}</b><br><span style='font-size:12px;color:{SLATE}'>{title}</span>",
                                        x=0.5, y=0.5, showarrow=False, font=dict(size=20, color=NAVY))])
    return fig


def comps_histogram(values: np.ndarray, this_value: float, median: float) -> go.Figure:
    cap = np.percentile(values, 98)
    v = values[values <= cap]
    fig = go.Figure(go.Histogram(x=v, nbinsx=30, marker=dict(color=MIST, line=dict(color="white", width=1)),
                                 hovertemplate="%{x}<br>%{y} properties<extra></extra>"))
    for x, label, color, pos in [(median, "Neighborhood median", SLATE, "bottom left" if this_value >= median else "bottom right"),
                                 (min(this_value, cap), "This property", TEAL, "top right" if this_value >= median else "top left")]:
        fig.add_vline(x=x, line=dict(color=color, width=3 if color == TEAL else 2, dash="solid" if color == TEAL else "dot"),
                      annotation=dict(text=f"<b>{label}</b><br>{_money(x)}", font=dict(color=color, size=12)),
                      annotation_position=pos)
    fig.update_layout(**BASE, height=280, bargap=0.05, showlegend=False,
                      xaxis=dict(title="2026 market value", tickprefix="$", tickformat="~s", gridcolor="#EEF1F4"),
                      yaxis=dict(title="Properties", gridcolor="#EEF1F4"))
    return fig


def sales_ratio_scatter(sales: pd.DataFrame, this_row: pd.Series | None = None) -> go.Figure:
    """Assessor market value vs. sale price for nearby recent sales."""
    hi = float(max(sales["sale_price"].max(), sales["total_mv"].max()) * 1.05)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, hi], y=[0, hi], mode="lines", line=dict(color=SLATE, dash="dot", width=1.5),
                             name="Value = sale price", hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=sales["sale_price"], y=sales["total_mv"], mode="markers", name="Nearby sales since 2024",
        marker=dict(size=10, color=TEAL, opacity=0.8, line=dict(color="white", width=1)),
        customdata=np.stack([sales["address"], sales["sale_date"].dt.strftime("%b %Y"), sales["ratio"] * 100], axis=-1),
        hovertemplate="%{customdata[0]}<br>Sold %{customdata[1]} for $%{x:,.0f}<br>2026 value $%{y:,.0f} "
                      "(%{customdata[2]:.0f}% of price)<extra></extra>"))
    fig.update_layout(**BASE, height=320,
                      legend=dict(orientation="h", y=-0.22, x=0),
                      xaxis=dict(title="Sale price", tickprefix="$", tickformat="~s", range=[0, hi], gridcolor="#EEF1F4"),
                      yaxis=dict(title="Assessor's 2026 market value", tickprefix="$", tickformat="~s", range=[0, hi],
                                 gridcolor="#EEF1F4"))
    return fig


def zip_trend(z: pd.DataFrame, zip_code: str) -> go.Figure:
    mine = z[(z["zip"] == zip_code) & (z["date"] >= "2015-01-01")]
    parish = z[z["date"] >= "2015-01-01"].groupby("date", as_index=False)["zhvi"].median()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=parish["date"], y=parish["zhvi"], name="Orleans Parish (median ZIP)",
                             line=dict(color=SLATE, width=2, dash="dot")))
    fig.add_trace(go.Scatter(x=mine["date"], y=mine["zhvi"], name=f"ZIP {zip_code}", line=dict(color=TEAL, width=3),
                             fill="tozeroy", fillcolor="rgba(15,124,140,0.07)"))
    fig.add_vrect(x0="2023-01-01", x1="2023-07-01", fillcolor=GOLD, opacity=0.15, line_width=0,
                  annotation_text="Last reappraisal values set", annotation_position="top left",
                  annotation_font=dict(size=11, color=INK))
    lo = min(mine["zhvi"].min(), parish["zhvi"].min()) * 0.85
    fig.update_layout(**BASE, height=300, legend=dict(orientation="h", y=-0.2, x=0),
                      yaxis=dict(tickprefix="$", tickformat="~s", gridcolor="#EEF1F4", range=[lo, None]),
                      xaxis=dict(gridcolor="#EEF1F4"))
    return fig


def millage_bars(millage: list[tuple[str, float, str]]) -> go.Figure:
    df = pd.DataFrame(millage, columns=["name", "mills", "detail"]).sort_values("mills")
    fig = go.Figure(go.Bar(x=df["mills"], y=df["name"], orientation="h", marker_color=NAVY,
                           text=[f"{m:.2f}" for m in df["mills"]], textposition="outside",
                           customdata=df["detail"], hovertemplate="%{y}: %{x:.2f} mills<br>%{customdata}<extra></extra>"))
    fig.update_layout(**BASE, height=340, xaxis=dict(title="Mills (dollars per $1,000 of assessed value)",
                                                     gridcolor="#EEF1F4", range=[0, df["mills"].max() * 1.15]),
                      yaxis=dict(title=""))
    return fig


def ratio_by_decile(equity: dict) -> go.Figure:
    d = pd.DataFrame(equity["ratio_by_price_decile"])
    labels = [f"{_money(p)}" for p in d["price"]]
    colors = [GOLD if r > 1 else TEAL for r in d["ratio"]]
    fig = go.Figure(go.Bar(x=labels, y=d["ratio"] * 100, marker_color=colors,
                           text=[f"{r * 100:.0f}%" for r in d["ratio"]], textposition="outside",
                           customdata=d["n"], hovertemplate="Typical sale %{x}<br>Assessed at %{y:.1f}% of price"
                                                            "<br>%{customdata} sales<extra></extra>"))
    fig.add_hline(y=100, line=dict(color=SLATE, dash="dot"), annotation_text="100% = valued at sale price",
                  annotation_position="top right", annotation_font=dict(size=11, color=SLATE))
    fig.update_layout(**BASE, height=320, yaxis=dict(title="Market value as % of sale price", range=[0, 130],
                                                     gridcolor="#EEF1F4"),
                      xaxis=dict(title="Homes grouped by sale price (typical price in each tenth)"))
    return fig


def worked_example_waterfall() -> go.Figure:
    """$300,000 East Bank home with homestead, 2026 rates."""
    fig = go.Figure(go.Waterfall(
        orientation="v", measure=["absolute", "relative", "total"],
        x=["Tax with no homestead", "Homestead savings", "Tax with homestead"],
        y=[4004.40, -914.77, 0], text=["$4,004", "−$915", "$3,090"], textposition="outside",
        connector=dict(line=dict(color=MIST)),
        increasing=dict(marker_color=NAVY), decreasing=dict(marker_color=GOLD), totals=dict(marker_color=TEAL)))
    fig.update_layout(**BASE, height=300, yaxis=dict(tickprefix="$", gridcolor="#EEF1F4", range=[0, 4700]),
                      showlegend=False)
    return fig
