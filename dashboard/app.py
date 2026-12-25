"""Zippto Night Owl — Executive Analytics Dashboard (Royal Blue Edition).

Reads anonymised aggregate tables from data/aggregates/ (zero raw order rows,
zero customer PII) for fast, secure deployment on Streamlit Community Cloud.
"""

from __future__ import annotations

from pathlib import Path
import sys
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from ask_data import SUGGESTED_QUESTIONS, answer_question  # noqa: E402

# ---------------------------------------------------------------------------
# Page configuration & Royal Blue design system
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Zippto Night Owl | Unit Economics & Experiment Readout",
    layout="wide",
    initial_sidebar_state="expanded",
)

AGG_DIR = ROOT / "data" / "aggregates"

# Cohesive institutional palette (Royal Blue primary + restrained loss crimson)
ROYAL_DARK = "#1E3A8A"   # Deep royal — emphasis, headers, totals
ROYAL = "#1D4ED8"        # Primary royal blue
ROYAL_MID = "#3B82F6"    # Secondary blue
ROYAL_SOFT = "#93C5FD"   # Soft sky / comparison bars
ROYAL_ICE = "#EFF6FF"    # Subtle tint surface
SLATE_DARK = "#334155"   # Secondary dark text
SLATE = "#64748B"        # Neutral baseline / muted series
SLATE_LIGHT = "#CBD5E1"  # Hairline gridlines & connectors
BORDER = "#E2E8F0"       # Card hairline border
INK = "#0F172A"          # Primary text
CRIMSON = "#B91C1C"      # Restrained muted red — losses ONLY
CRIMSON_SOFT = "rgba(185, 28, 28, 0.12)"
ROYAL_CI_FILL = "rgba(29, 78, 216, 0.12)"

HOUR_BAND_ORDER = [
    "00–03 Night",
    "04–05 Early",
    "06–11 Morning",
    "12–17 Afternoon",
    "18–21 Evening",
    "22–23 Late Eve",
]

st.markdown(
    """
    <style>
        /* Spacious executive container */
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            padding-left: 2.2rem;
            padding-right: 2.2rem;
            max-width: 1360px;
        }
        /* Clean white sidebar with hairline right divider */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1.4rem;
            padding-left: 1.2rem;
            padding-right: 1.2rem;
        }
        /* Minimal executive header strip */
        .header-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #1E3A8A;
            border-radius: 10px;
            padding: 1.25rem 1.6rem;
            margin-bottom: 1.15rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            flex-wrap: wrap;
        }
        .header-title {
            font-size: 1.42rem;
            font-weight: 700;
            color: #0F172A;
            letter-spacing: -0.02em;
            margin: 0;
        }
        .header-sub {
            font-size: 0.90rem;
            color: #475569;
            margin: 0.25rem 0 0 0;
        }
        .filter-pill {
            background: #EFF6FF;
            color: #1E3A8A;
            border: 1px solid #BFDBFE;
            border-radius: 999px;
            padding: 0.35rem 0.9rem;
            font-size: 0.78rem;
            font-weight: 600;
            white-space: nowrap;
        }
        /* Refined KPI cards */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 1.05rem 1.25rem;
            height: 100%;
        }
        .kpi-label {
            font-size: 0.73rem;
            color: #64748B;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.055em;
            margin-bottom: 0.45rem;
        }
        .kpi-value {
            font-size: 1.68rem;
            color: #0F172A;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.02em;
            line-height: 1.15;
        }
        .kpi-sub {
            font-size: 0.80rem;
            color: #64748B;
            margin-top: 0.35rem;
            line-height: 1.3;
        }
        .tone-royal { color: #1D4ED8; }
        .tone-loss { color: #B91C1C; }
        /* Section headings */
        .section-head {
            font-size: 1.02rem;
            font-weight: 650;
            color: #0F172A;
            letter-spacing: -0.01em;
            margin: 1.35rem 0 0.55rem 0;
        }
        .section-note {
            font-size: 0.84rem;
            color: #64748B;
            margin: -0.35rem 0 0.8rem 0;
        }
        /* Subtle executive takeaway note */
        .takeaway {
            background: #EFF6FF;
            border-left: 3px solid #1E3A8A;
            border-radius: 0 8px 8px 0;
            padding: 0.8rem 1.1rem;
            font-size: 0.87rem;
            color: #1E293B;
            line-height: 1.5;
            margin: 0.9rem 0 0.8rem 0;
        }
        .takeaway-muted {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 3px solid #B91C1C;
            border-radius: 0 8px 8px 0;
            padding: 0.8rem 1.1rem;
            font-size: 0.87rem;
            color: #1E293B;
            line-height: 1.5;
            margin: 0.9rem 0 0.8rem 0;
        }
        /* Clean Royal Blue tab bar */
        button[data-baseweb="tab"] {
            font-size: 0.90rem;
            font-weight: 600;
            color: #475569;
            padding: 0.65rem 1.1rem;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #1E3A8A !important;
        }
        /* Wrap Plotly charts cleanly in white cards */
        div[data-testid="stPlotlyChart"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 0.6rem 0.6rem 0.25rem 0.6rem;
        }
        /* Compact subtle divider */
        .spacer { height: 0.65rem; }
        .hr-subtle { border: none; border-top: 1px solid #E2E8F0; margin: 1.4rem 0; }
        /* Sidebar branding */
        .sb-brand {
            font-size: 1.15rem;
            font-weight: 700;
            color: #1E3A8A;
            letter-spacing: -0.02em;
            margin-bottom: 0.1rem;
        }
        .sb-sub {
            font-size: 0.78rem;
            color: #64748B;
            margin-bottom: 1.1rem;
        }
        /* Ensure multiselect tags look refined Royal Blue */
        span[data-baseweb="tag"] {
            background-color: #EFF6FF !important;
            color: #1E3A8A !important;
            border: 1px solid #BFDBFE !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Formatting & chart helpers
# ---------------------------------------------------------------------------
def fmt_inr(val: float, decimals: int = 0) -> str:
    sign = "−" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return f"{sign}₹{av:,.{decimals}f}"


def fmt_inr_signed(val: float, decimals: int = 2) -> str:
    sign = "+" if val > 0 else ("−" if val < 0 else "")
    return f"{sign}₹{abs(val):,.{decimals}f}"


def kpi_card(label: str, value: str, sub: str = "", tone: str = "") -> str:
    val_cls = f"kpi-value {tone}" if tone else "kpi-value"
    return (
        f'<div class="kpi-card">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="{val_cls}">{value}</div>'
        f'<div class="kpi-sub">{sub}</div>'
        f'</div>'
    )


def style_fig(fig: go.Figure, title: str, height: int = 360, y_title: str = "", x_title: str = "", legend_top: bool = True) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color=INK, family="Inter, Segoe UI, sans-serif"), x=0.01, y=0.96),
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Segoe UI, sans-serif", color=SLATE_DARK, size=12),
        margin=dict(l=46, r=24, t=62, b=46),
        xaxis=dict(
            title=x_title,
            showgrid=False,
            linecolor=BORDER,
            tickfont=dict(color=SLATE, size=11),
            title_font=dict(color=SLATE, size=11),
        ),
        yaxis=dict(
            title=y_title,
            showgrid=True,
            gridcolor="#F1F5F9",
            zeroline=False,
            tickfont=dict(color=SLATE, size=11),
            title_font=dict(color=SLATE, size=11),
        ),
        legend=(
            dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1, font=dict(size=11, color=SLATE_DARK), bgcolor="rgba(0,0,0,0)")
            if legend_top
            else dict(font=dict(size=11))
        ),
        hoverlabel=dict(bgcolor=INK, font_size=12, font_color="#FFFFFF", bordercolor=INK),
    )
    return fig


@st.cache_data
def load_data() -> dict[str, pd.DataFrame]:
    return {
        "cube": pd.read_csv(AGG_DIR / "orders_cube.csv"),
        "store_nights": pd.read_csv(AGG_DIR / "store_nights_agg.csv"),
        "m4_weekly": pd.read_csv(AGG_DIR / "m4_weekly_novelty.csv"),
        "m4_city": pd.read_csv(AGG_DIR / "m4_city_effects.csv"),
        "m4_itt": pd.read_csv(AGG_DIR / "m4_itt_metrics.csv"),
        "m4_order": pd.read_csv(AGG_DIR / "m4_order_level.csv"),
        "m4_balance": pd.read_csv(AGG_DIR / "m4_balance.csv"),
        "m1_audit": pd.read_csv(AGG_DIR / "m1_audit_trail.csv"),
        "meta": pd.read_csv(AGG_DIR / "metadata.csv").set_index("key")["value"].to_dict(),
        "night_city_exp": pd.read_csv(AGG_DIR / "night_city_exp_base.csv"),
        "b1_summary": pd.read_csv(AGG_DIR / "bonus1_day_demand_summary.csv"),
        "b1_cohorts": pd.read_csv(AGG_DIR / "bonus1_cohort_tiers.csv"),
        "b2_bt": pd.read_csv(AGG_DIR / "bonus2_backtest_metrics.csv"),
        "b2_fc": pd.read_csv(AGG_DIR / "bonus2_daily_forecast.csv"),
        "b2_city": pd.read_csv(AGG_DIR / "bonus2_city_forecast.csv"),
    }


data = load_data()
cube = data["cube"]
sn_df = data["store_nights"]

# ---------------------------------------------------------------------------
# Sidebar — Clean filters
# ---------------------------------------------------------------------------
st.sidebar.markdown('<div class="sb-brand">Zippto Night Owl</div>', unsafe_allow_html=True)
st.sidebar.markdown('<div class="sb-sub">Executive Unit Economics · IST</div>', unsafe_allow_html=True)

period_mode = st.sidebar.radio(
    "Reporting Period",
    ["Since Launch (W9–W16)", "All 16 Weeks (W1–W16)"],
    index=0,
    help="Late-night delivery launched Monday 28 Sep 2026 (Week 9).",
)
w_min_def, w_max_def = (9, 16) if "Since Launch" in period_mode else (1, 16)

week_range = st.sidebar.slider(
    "Week Range",
    min_value=1,
    max_value=16,
    value=(w_min_def, w_max_def),
    format="W%d",
)

all_cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
sel_cities = st.sidebar.multiselect("City", all_cities, default=all_cities)

sel_hour_bands = st.sidebar.multiselect(
    "Hour Band (IST)",
    HOUR_BAND_ORDER,
    default=HOUR_BAND_ORDER,
    format_func=lambda b: {
        "00–03 Night": "00:00–04:00 Night",
        "04–05 Early": "04:00–06:00 Early",
        "06–11 Morning": "06:00–12:00 Morning",
        "12–17 Afternoon": "12:00–18:00 Afternoon",
        "18–21 Evening": "18:00–22:00 Evening",
        "22–23 Late Eve": "22:00–24:00 Late Eve",
    }[b],
)

sel_exp = st.sidebar.selectbox(
    "Experiment Group",
    ["All Users", "control", "free_delivery"],
    index=0,
    format_func=lambda x: {
        "All Users": "All Users (Combined)",
        "control": "Control (₹25 night fee)",
        "free_delivery": "Free Delivery (₹0 night fee)",
    }[x],
)

st.sidebar.markdown('<div class="spacer"></div>', unsafe_allow_html=True)
with st.sidebar.expander("Data Governance & Hygiene"):
    st.caption(
        "**Source:** Cleaned v1.1 anonymised rollups (zero customer IDs, zero raw order rows).\n\n"
        "- Raw rows: `340,249` → Delivered: `316,981`\n"
        "- Deduplicated: `3,702` · Test excluded: `900`\n"
        "- UTC→IST converted: `102,224` rows\n"
        "- Refunds linked via parent `order_id` (`+6.0h` lag)"
    )

if not sel_cities or not sel_hour_bands:
    st.info("Please select at least one **City** and one **Hour Band** in the sidebar to display analytics.")
    st.stop()

f = cube[
    cube["week_num"].between(week_range[0], week_range[1])
    & cube["city"].isin(sel_cities)
    & cube["hour_band"].isin(sel_hour_bands)
].copy()
if sel_exp != "All Users":
    f = f[f["experiment_group"] == sel_exp]

if f.empty:
    st.info("No orders match the selected filter combination. Try expanding the week range or hour bands.")
    st.stop()

# ---------------------------------------------------------------------------
# Minimal Executive Header
# ---------------------------------------------------------------------------
exp_label = {"All Users": "All Users", "control": "Control (₹25)", "free_delivery": "Free Delivery (₹0)"}[sel_exp]
city_label = "All 4 Cities" if len(sel_cities) == 4 else f"{len(sel_cities)} Selected"
st.markdown(
    f"""
    <div class="header-card">
        <div>
            <p class="header-title">Late-Night Delivery Economics &amp; Strategy Review</p>
            <p class="header-sub">Are night orders (00:00–04:00 IST) sustainable? Unit economics, store density, and free-delivery RCT readout.</p>
        </div>
        <div class="filter-pill">W{week_range[0]}–W{week_range[1]} &nbsp;·&nbsp; {city_label} &nbsp;·&nbsp; {exp_label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Executive Overview",
    "Cities, Stores & Turnaround",
    "Experiment Readout",
    "Data Quality & Q1–Q12",
    "Bonus: Demand & Forecast",
    "Ask the Data",
])

# ---------------------------------------------------------------------------
# TAB 1 — Executive Overview
# ---------------------------------------------------------------------------
with tab1:
    tot_orders = int(f["orders"].sum())
    night_df = f[f["is_night"] == True]
    day_df = f[f["is_night"] == False]
    night_orders = int(night_df["orders"].sum())
    tot_gmv = float(f["gmv"].sum())
    tot_net_gmv = float(f["net_gmv"].sum())
    tot_refund_gmv = float(f["refund_gmv"].sum())
    tot_cm = float(f["cm_total"].sum())
    cm_per_order = tot_cm / tot_orders if tot_orders else 0.0
    on_time_pct = 100.0 * f["on_time_orders"].sum() / tot_orders if tot_orders else 0.0
    refund_pct = 100.0 * tot_refund_gmv / tot_gmv if tot_gmv else 0.0
    night_share = 100.0 * night_orders / tot_orders if tot_orders else 0.0

    # 4 Spacious KPI Cards
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    k1.markdown(kpi_card("Delivered Orders", f"{tot_orders:,}", f"On-time: {on_time_pct:.1f}%  ·  Refund: {refund_pct:.2f}%"), unsafe_allow_html=True)
    k2.markdown(kpi_card("Net GMV", fmt_inr(tot_net_gmv), f"Gross GMV: {fmt_inr(tot_gmv)}"), unsafe_allow_html=True)
    k3.markdown(
        kpi_card(
            "Contribution / Order",
            fmt_inr_signed(cm_per_order),
            f"Total contribution: {fmt_inr(tot_cm)}",
            tone="tone-royal" if cm_per_order >= 0 else "tone-loss",
        ),
        unsafe_allow_html=True,
    )
    k4.markdown(kpi_card("Night Order Share", f"{night_share:.1f}%", f"{night_orders:,} orders in 00:00–04:00 IST"), unsafe_allow_html=True)

    # Compact Night vs Non-Night comparison table (visible immediately!)
    st.markdown('<div class="section-head">Night vs Day Performance Comparison</div>', unsafe_allow_html=True)
    comp_rows = []
    for label, sub in [("Night (00:00–04:00 IST)", night_df), ("Day (04:00–24:00 IST)", day_df)]:
        n = int(sub["orders"].sum())
        if n == 0:
            continue
        comp_rows.append({
            "Time Band": label,
            "Orders": n,
            "AOV": sub["gmv"].sum() / n,
            "Net Rev / Order": sub["net_revenue"].sum() / n,
            "CM Pre-Fixed": sub["cm_pre_fixed"].sum() / n,
            "Fixed Alloc / Order": sub["night_store_cost_alloc"].sum() / n,
            "CM / Order": sub["cm_total"].sum() / n,
            "Total CM": sub["cm_total"].sum(),
            "On-Time %": 100.0 * sub["on_time_orders"].sum() / n,
            "Refund % (GMV)": 100.0 * sub["refund_gmv"].sum() / sub["gmv"].sum(),
        })
    comp_df = pd.DataFrame(comp_rows)
    st.dataframe(
        comp_df.style.format({
            "Orders": "{:,}",
            "AOV": "₹{:,.2f}",
            "Net Rev / Order": "₹{:,.2f}",
            "CM Pre-Fixed": "₹{:+.2f}",
            "Fixed Alloc / Order": "₹{:,.2f}",
            "CM / Order": "₹{:+.2f}",
            "Total CM": "₹{:+,.0f}",
            "On-Time %": "{:.1f}%",
            "Refund % (GMV)": "{:.2f}%",
        }),
        hide_index=True,
        width="stretch",
    )

    # Hourly Order Demand & Hourly Contribution (both immediately visible!)
    st.markdown('<div class="section-head">Hourly Demand &amp; Unit Economics (IST)</div>', unsafe_allow_html=True)
    by_h = (
        f.groupby(["hour_ist", "is_night"], as_index=False)
        .agg(
            orders=("orders", "sum"),
            gmv=("gmv", "sum"),
            refund_gmv=("refund_gmv", "sum"),
            cm_pre=("cm_pre_fixed", "sum"),
            cm_tot=("cm_total", "sum"),
            on_time=("on_time_orders", "sum"),
            del_min=("delivered_min_sum", "sum"),
            prom_min=("promised_min_sum", "sum"),
        )
        .sort_values("hour_ist")
    )
    by_h["cm_pre_po"] = by_h["cm_pre"] / by_h["orders"]
    by_h["cm_tot_po"] = by_h["cm_tot"] / by_h["orders"]
    by_h["on_time_pct"] = 100.0 * by_h["on_time"] / by_h["orders"]
    by_h["avg_del"] = by_h["del_min"] / by_h["orders"]
    by_h["avg_prom"] = by_h["prom_min"] / by_h["orders"]
    by_h["refund_pct"] = 100.0 * by_h["refund_gmv"] / by_h["gmv"]

    col_d, col_c = st.columns(2, gap="medium")
    with col_d:
        fig_dem = go.Figure()
        fig_dem.add_bar(
            x=by_h["hour_ist"],
            y=by_h["orders"],
            marker_color=np.where(by_h["is_night"], ROYAL_DARK, ROYAL_SOFT),
            hovertemplate="<b>%{x}:00 IST</b><br>Orders: %{y:,}<extra></extra>",
        )
        style_fig(fig_dem, "Hourly Order Demand (Dark Blue = Night Window)", height=350, y_title="Delivered Orders", x_title="Hour of Day (IST)", legend_top=False)
        fig_dem.update_xaxes(dtick=2, range=[-0.6, 23.6])
        st.plotly_chart(fig_dem, width="stretch")

    with col_c:
        fig_cm = go.Figure()
        pos_h = by_h[by_h["cm_tot_po"] >= 0]
        neg_h = by_h[by_h["cm_tot_po"] < 0]
        if not pos_h.empty:
            fig_cm.add_bar(
                x=pos_h["hour_ist"],
                y=pos_h["cm_tot_po"],
                name="CM ≥ ₹0 (Post-Fixed)",
                marker_color=ROYAL,
                hovertemplate="<b>%{x}:00 IST</b><br>Post-fixed CM: ₹%{y:+.2f}<extra></extra>",
            )
        if not neg_h.empty:
            fig_cm.add_bar(
                x=neg_h["hour_ist"],
                y=neg_h["cm_tot_po"],
                name="CM < ₹0 (Post-Fixed)",
                marker_color=CRIMSON,
                hovertemplate="<b>%{x}:00 IST</b><br>Post-fixed CM: ₹%{y:+.2f}<extra></extra>",
            )
        fig_cm.add_scatter(
            x=by_h["hour_ist"],
            y=by_h["cm_pre_po"],
            name="Pre-Fixed CM",
            mode="lines+markers",
            line=dict(color=ROYAL_DARK, width=2, dash="dot"),
            marker=dict(size=5, color=ROYAL_DARK),
            hovertemplate="<b>%{x}:00 IST</b><br>Pre-fixed CM: ₹%{y:+.2f}<extra></extra>",
        )
        fig_cm.update_layout(barmode="overlay")
        fig_cm.add_hline(y=0, line_color=SLATE, line_width=1)
        style_fig(fig_cm, "Hourly Contribution Margin per Order (₹)", height=350, y_title="₹ / Order", x_title="Hour of Day (IST)")
        fig_cm.update_xaxes(dtick=2, range=[-0.6, 23.6])
        st.plotly_chart(fig_cm, width="stretch")

    # Progressive disclosure dropdown: P&L Waterfall / SLA / Refund Rate
    st.markdown('<div class="section-head">Deep-Dive View</div>', unsafe_allow_html=True)
    ov_view = st.selectbox(
        "Select breakdown chart",
        [
            "Night Order P&L Waterfall (₹ per Delivered Order)",
            "On-Time % vs Actual Delivery Time (SLA Trap)",
            "Refund Rate by Hour (% of GMV)",
        ],
        label_visibility="collapsed",
    )

    if ov_view.startswith("Night Order P&L"):
        if night_orders > 0:
            n_gm = night_df["goods_margin"].sum() / night_orders
            n_fee = night_df["delivery_fee"].sum() / night_orders
            n_rider = night_df["rider_cost"].sum() / night_orders
            n_pkg = night_df["packaging_cost"].sum() / night_orders
            n_fixed = night_df["night_store_cost_alloc"].sum() / night_orders
            n_cm = night_df["cm_total"].sum() / night_orders
            wf = go.Figure(go.Waterfall(
                orientation="v",
                measure=["relative", "relative", "total", "relative", "relative", "relative", "total"],
                x=["Goods Margin (22%)", "Delivery Fee", "Net Revenue", "Rider Cost", "Packaging", "Store Fixed Alloc", "Contribution / Order"],
                y=[n_gm, n_fee, 0, -n_rider, -n_pkg, -n_fixed, 0],
                text=[f"+₹{n_gm:.1f}", f"+₹{n_fee:.1f}", f"₹{n_gm + n_fee:.1f}", f"−₹{n_rider:.1f}", f"−₹{n_pkg:.1f}", f"−₹{n_fixed:.1f}", fmt_inr_signed(n_cm, 1)],
                textposition="outside",
                increasing=dict(marker=dict(color=ROYAL)),
                decreasing=dict(marker=dict(color=CRIMSON)),
                totals=dict(marker=dict(color=ROYAL_DARK)),
                connector=dict(line=dict(color=SLATE_LIGHT, width=1)),
            ))
            style_fig(wf, "Night Order Unit Economics Bridge — Variable Margin Is Positive Before Fixed Store Cost", height=370, y_title="₹ per Order", legend_top=False)
            wf.update_yaxes(range=[min(n_cm, 0) - 22, (n_gm + n_fee) * 1.25])
            st.plotly_chart(wf, width="stretch")
        else:
            st.info("No night orders (00:00–04:00 IST) in the current filter selection.")
    elif ov_view.startswith("On-Time"):
        fig_sla = go.Figure()
        fig_sla.add_bar(
            x=by_h["hour_ist"], y=by_h["on_time_pct"], name="On-Time %",
            marker_color=np.where(by_h["is_night"], ROYAL_DARK, ROYAL_SOFT),
            hovertemplate="<b>%{x}:00 IST</b><br>On-Time: %{y:.1f}%<extra></extra>",
        )
        fig_sla.add_scatter(
            x=by_h["hour_ist"], y=by_h["avg_del"], name="Avg Delivered Min",
            yaxis="y2", mode="lines+markers", line=dict(color=CRIMSON, width=2), marker=dict(size=5),
            hovertemplate="Avg Delivered: %{y:.1f} min<extra></extra>",
        )
        fig_sla.add_scatter(
            x=by_h["hour_ist"], y=by_h["avg_prom"], name="Promised SLA Min",
            yaxis="y2", mode="lines", line=dict(color=SLATE_DARK, width=1.8, dash="dash"),
            hovertemplate="Promised SLA: %{y:.0f} min<extra></extra>",
        )
        style_fig(fig_sla, "Night On-Time % Looks Higher Only Because Promised SLA Is 15 min vs 10 min Day", height=370, y_title="On-Time (%)", x_title="Hour of Day (IST)")
        fig_sla.update_layout(
            yaxis2=dict(title="Minutes", overlaying="y", side="right", showgrid=False, tickfont=dict(color=SLATE, size=11), title_font=dict(color=SLATE, size=11), range=[0, 20]),
            margin=dict(l=46, r=52, t=62, b=46),
        )
        fig_sla.update_xaxes(dtick=1, range=[-0.6, 23.6])
        st.plotly_chart(fig_sla, width="stretch")
    else:
        fig_ref = go.Figure()
        fig_ref.add_bar(
            x=by_h["hour_ist"], y=by_h["refund_pct"],
            marker_color=np.where(by_h["is_night"], CRIMSON, ROYAL_SOFT),
            hovertemplate="<b>%{x}:00 IST</b><br>Refund Rate: %{y:.2f}%<extra></extra>",
        )
        style_fig(fig_ref, "Refund Rate by Hour — Linked to Parent Order Timestamp (True Rate)", height=360, y_title="Refunded GMV (%)", x_title="Hour of Day (IST)", legend_top=False)
        fig_ref.update_xaxes(dtick=1, range=[-0.6, 23.6])
        st.plotly_chart(fig_ref, width="stretch")

    st.markdown(
        '<div class="takeaway"><strong>Executive takeaway:</strong> Every night order earns <strong>+₹48.71 before fixed costs</strong> (+₹61.99 in Control with ₹25 fee), but spreading ₹2,300/store-night across low-density cities drives the −₹21.52/order headline loss.</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# TAB 2 — Cities, Stores & Turnaround
# ---------------------------------------------------------------------------
with tab2:
    night_f = f[f["is_night"] == True]
    if night_f.empty:
        st.info("Select the `00:00–04:00 Night` hour band and weeks ≥ 9 in the sidebar to inspect city and store night economics.")
    else:
        n_weeks_active = max(1, night_f["week_num"].nunique())
        n_nights_active = n_weeks_active * 7

        city_g = (
            night_f.groupby("city", as_index=False)
            .agg(
                orders=("orders", "sum"),
                gmv=("gmv", "sum"),
                cm_pre=("cm_pre_fixed", "sum"),
                cm_tot=("cm_total", "sum"),
                fixed=("night_store_cost_alloc", "sum"),
                refund_gmv=("refund_gmv", "sum"),
                stores=("store_id", "nunique"),
            )
        )
        city_g["orders_per_sn"] = city_g["orders"] / (city_g["stores"] * n_nights_active)
        city_g["cm_pre_po"] = city_g["cm_pre"] / city_g["orders"]
        city_g["cm_po"] = city_g["cm_tot"] / city_g["orders"]
        city_g["be_orders"] = 2300.0 / city_g["cm_pre_po"]
        city_g = city_g.sort_values("cm_po")

        store_g = (
            night_f.groupby(["store_id", "city"], as_index=False)
            .agg(
                orders=("orders", "sum"),
                cm_pre=("cm_pre_fixed", "sum"),
                fixed=("night_store_cost_alloc", "sum"),
                cm_tot=("cm_total", "sum"),
            )
        )
        store_g["orders_per_night"] = store_g["orders"] / n_nights_active
        store_g["cm_pre_po"] = store_g["cm_pre"] / store_g["orders"]
        store_g["cm_po"] = store_g["cm_tot"] / store_g["orders"]
        store_g = store_g.sort_values("cm_po")

        # Store-night stats filtered to current cities & weeks
        sn_filt = sn_df[sn_df["city"].isin(sel_cities) & sn_df["week_num"].between(week_range[0], week_range[1])]
        n_prof_sn = int((sn_filt["cm_total"] > 0).sum())
        n_tot_sn = max(1, len(sn_filt))
        avg_ord_sn = float(city_g["orders"].sum() / (city_g["stores"].sum() * n_nights_active))
        avg_be = float(2300.0 / (city_g["cm_pre"].sum() / city_g["orders"].sum()))

        c1, c2, c3, c4 = st.columns(4, gap="medium")
        c1.markdown(kpi_card("Active Night Stores", f"{int(city_g['stores'].sum())}", f"Across {len(city_g)} cities · ₹2,300/night"), unsafe_allow_html=True)
        c2.markdown(kpi_card("Orders / Store-Night", f"{avg_ord_sn:.1f}", f"Breakeven target: {avg_be:.1f} orders"), unsafe_allow_html=True)
        c3.markdown(
            kpi_card(
                "Profitable Store-Nights",
                f"{100 * n_prof_sn / n_tot_sn:.1f}%",
                f"{n_prof_sn} of {n_tot_sn} store-nights > ₹0",
                tone="tone-loss" if n_prof_sn / n_tot_sn < 0.5 else "tone-royal",
            ),
            unsafe_allow_html=True,
        )
        c4.markdown(kpi_card("Worst City (CM / Order)", city_g.iloc[0]["city"], fmt_inr_signed(city_g.iloc[0]["cm_po"]) + " per night order", tone="tone-loss"), unsafe_allow_html=True)

        st.markdown('<div class="section-head">City &amp; Store Profitability</div>', unsafe_allow_html=True)
        cl, cr = st.columns(2, gap="medium")
        with cl:
            fig_city = go.Figure(go.Bar(
                x=city_g["city"],
                y=city_g["cm_po"],
                marker_color=np.where(city_g["cm_po"] >= 0, ROYAL, CRIMSON),
                text=[fmt_inr_signed(v, 1) for v in city_g["cm_po"]],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Night CM/order: ₹%{y:+.2f}<extra></extra>",
            ))
            fig_city.add_hline(y=0, line_color=SLATE, line_width=1)
            style_fig(fig_city, "Night Contribution Margin per Order by City", height=370, y_title="₹ / Night Order", legend_top=False)
            ymin = min(float(city_g["cm_po"].min()), -10) * 1.25
            ymax = max(float(city_g["cm_po"].max()), 5) * 1.25
            fig_city.update_yaxes(range=[ymin, ymax])
            st.plotly_chart(fig_city, width="stretch")

        with cr:
            fig_st = go.Figure(go.Bar(
                y=store_g["store_id"],
                x=store_g["cm_po"],
                orientation="h",
                marker_color=np.where(store_g["cm_po"] >= 0, ROYAL, np.where(store_g["cm_po"] > -15, ROYAL_SOFT, CRIMSON)),
                hovertemplate="<b>%{y}</b><br>Night CM/order: ₹%{x:+.2f}<extra></extra>",
            ))
            fig_st.add_vline(x=0, line_color=INK, line_width=1.1)
            style_fig(fig_st, "Store-Level Night CM / Order (Only SBEN01 > ₹0)", height=370, x_title="₹ / Night Order", legend_top=False)
            fig_st.update_layout(margin=dict(l=72, r=24, t=62, b=46))
            st.plotly_chart(fig_st, width="stretch")

        # Dropdown for additional diagnostic charts
        st.markdown('<div class="section-head">Density &amp; Breakeven Diagnostics</div>', unsafe_allow_html=True)
        diag_view = st.selectbox(
            "Select diagnostic chart",
            ["Volume vs Breakeven Orders per Store-Night", "Store-Night Profitability Distribution (Histogram)"],
            label_visibility="collapsed",
        )
        if diag_view.startswith("Volume"):
            fig_be = go.Figure()
            fig_be.add_bar(
                x=city_g["city"], y=city_g["orders_per_sn"], name="Actual Orders / Store-Night",
                marker_color=ROYAL, text=[f"{v:.1f}" for v in city_g["orders_per_sn"]], textposition="outside",
                hovertemplate="<b>%{x}</b><br>Actual: %{y:.1f} orders/SN<extra></extra>",
            )
            fig_be.add_scatter(
                x=city_g["city"], y=city_g["be_orders"], name="Breakeven Threshold",
                mode="markers+text", marker=dict(color=CRIMSON, size=13, symbol="diamond"),
                text=[f"BE: {v:.1f}" for v in city_g["be_orders"]], textposition="top center",
                hovertemplate="<b>%{x}</b><br>Breakeven: %{y:.1f} orders/SN<extra></extra>",
            )
            style_fig(fig_be, "Low-Density Cities Operate at Half the Store-Night Breakeven Volume", height=360, y_title="Orders / Store-Night")
            fig_be.update_yaxes(range=[0, max(float(city_g["be_orders"].max()), float(city_g["orders_per_sn"].max())) * 1.28])
            st.plotly_chart(fig_be, width="stretch")
        else:
            fig_hist = go.Figure(go.Histogram(
                x=sn_filt["cm_total"], nbinsx=30,
                marker_color=ROYAL, opacity=0.88,
                hovertemplate="CM bin: ₹%{x:,.0f}<br>Store-nights: %{y}<extra></extra>",
            ))
            fig_hist.add_vline(x=0, line_color=CRIMSON, line_width=2, line_dash="dash", annotation_text="Breakeven (₹0)", annotation_position="top right")
            style_fig(fig_hist, "Distribution of Store-Night Contribution (₹) — Only 15.7% Exceed ₹0", height=360, x_title="Store-Night Contribution (₹)", y_title="Number of Store-Nights", legend_top=False)
            st.plotly_chart(fig_hist, width="stretch")

        with st.expander("View 16-Store Economics Table"):
            disp_st = store_g[["store_id", "city", "orders", "orders_per_night", "cm_pre_po", "cm_po", "fixed", "cm_tot"]].copy()
            disp_st.columns = ["Store", "City", "Orders", "Orders / Night", "CM Pre-Fixed", "CM / Order", "Fixed Cost", "Total CM"]
            st.dataframe(
                disp_st.style.format({
                    "Orders": "{:,}", "Orders / Night": "{:.1f}", "CM Pre-Fixed": "₹{:+.2f}",
                    "CM / Order": "₹{:+.2f}", "Fixed Cost": "₹{:,.0f}", "Total CM": "₹{:+,.0f}",
                }),
                hide_index=True, width="stretch",
            )

        # Interactive CFO Turnaround Simulator
        st.markdown('<hr class="hr-subtle">', unsafe_allow_html=True)
        st.markdown('<div class="section-head">CFO Turnaround Simulator (8-Week Steady-State Projection)</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-note">Modelled from actual control-arm (₹25 fee) unit economics assuming post-Week-16 demand parity. Adjust fee policy and active night stores below.</div>', unsafe_allow_html=True)

        base_ce = data["night_city_exp"]
        ctrl_base = base_ce[base_ce["experiment_group"] == "control"].copy()
        ctrl_base["full_orders"] = ctrl_base["orders"] * 2
        ctrl_base["full_cm_pre_25"] = ctrl_base["cm_pre_fixed"] * 2
        sq_base = base_ce.groupby("city", as_index=False)["cm_pre_fixed"].sum()
        sq_base["sq_net_cm"] = sq_base["cm_pre_fixed"] - 4 * 56 * 2300

        sc0, sc1, sc2, sc3, sc4 = st.columns([1.4, 1, 1, 1, 1], gap="medium")
        fee_policy = sc0.selectbox("Night Delivery Fee Policy", ["Restore ₹25 Fee (All Users)", "Keep Status Quo (50% Free)"])
        s_ben = sc1.slider("Bengaluru Stores", 1, 4, 4)
        s_mum = sc2.slider("Mumbai Stores", 1, 4, 3)
        s_gur = sc3.slider("Gurugram Stores", 1, 4, 2)
        s_hyd = sc4.slider("Hyderabad Stores", 1, 4, 2)

        store_sel = {"Bengaluru": s_ben, "Mumbai": s_mum, "Gurugram": s_gur, "Hyderabad": s_hyd}
        sim_rows = []
        for _, r in ctrl_base.iterrows():
            city = r["city"]
            k = store_sel[city]
            fixed_cost = k * 56 * 2300
            if fee_policy.startswith("Restore"):
                cm_pre = float(r["full_cm_pre_25"])
                ords = float(r["full_orders"])
            else:
                cm_pre = float(sq_base.loc[sq_base["city"] == city, "cm_pre_fixed"].iloc[0])
                ords = float(base_ce.loc[base_ce["city"] == city, "orders"].sum())
            net_cm = cm_pre - fixed_cost
            sq_cm = float(sq_base.loc[sq_base["city"] == city, "sq_net_cm"].iloc[0])
            sim_rows.append({
                "City": city,
                "Active Stores": k,
                "Orders / Store-Night": round(ords / (k * 56), 1),
                "Status Quo (8-Wk)": sq_cm,
                "Projected (8-Wk)": net_cm,
                "Annualised": net_cm * 6.5,
            })
        sim_df = pd.DataFrame(sim_rows).sort_values("Projected (8-Wk)", ascending=False)
        tot_sq = float(sim_df["Status Quo (8-Wk)"].sum())
        tot_proj = float(sim_df["Projected (8-Wk)"].sum())
        swing_yr = (tot_proj - tot_sq) * 6.5

        m1, m2, m3 = st.columns(3, gap="medium")
        m1.markdown(kpi_card("Status Quo (8 Weeks)", fmt_inr(tot_sq), f"16 stores · {fmt_inr(tot_sq * 6.5)} / yr", "tone-loss"), unsafe_allow_html=True)
        m2.markdown(kpi_card("Projected (8 Weeks)", fmt_inr(tot_proj), f"{sum(store_sel.values())} stores · {fmt_inr(tot_proj * 6.5)} / yr", "tone-royal" if tot_proj >= 0 else "tone-loss"), unsafe_allow_html=True)
        m3.markdown(kpi_card("Annualised P&L Swing", fmt_inr_signed(swing_yr / 1e5, 1) + " L / yr" if abs(swing_yr) >= 1e5 else fmt_inr_signed(swing_yr, 0), "Projected minus Status Quo", "tone-royal" if swing_yr >= 0 else "tone-loss"), unsafe_allow_html=True)

        fig_sim = go.Figure()
        fig_sim.add_bar(
            x=sim_df["City"], y=sim_df["Status Quo (8-Wk)"], name="Status Quo (8-Wk)",
            marker_color=SLATE_LIGHT, text=[fmt_inr(v) for v in sim_df["Status Quo (8-Wk)"]], textposition="outside",
        )
        fig_sim.add_bar(
            x=sim_df["City"], y=sim_df["Projected (8-Wk)"], name="Projected (8-Wk)",
            marker_color=np.where(sim_df["Projected (8-Wk)"] >= 0, ROYAL, CRIMSON),
            text=[fmt_inr(v) for v in sim_df["Projected (8-Wk)"]], textposition="outside",
        )
        fig_sim.add_hline(y=0, line_color=INK, line_width=1)
        fig_sim.update_layout(barmode="group")
        style_fig(fig_sim, "Before vs After: 8-Week Night Contribution by City (₹)", height=360, y_title="8-Week Contribution (₹)")
        lo = min(float(sim_df["Status Quo (8-Wk)"].min()), float(sim_df["Projected (8-Wk)"].min()), -50000) * 1.25
        hi = max(float(sim_df["Projected (8-Wk)"].max()), 50000) * 1.32
        fig_sim.update_yaxes(range=[lo, hi])
        st.plotly_chart(fig_sim, width="stretch")

        with st.expander("View Simulator Breakdown Table"):
            st.dataframe(
                sim_df.style.format({
                    "Orders / Store-Night": "{:.1f}",
                    "Status Quo (8-Wk)": "₹{:+,.0f}",
                    "Projected (8-Wk)": "₹{:+,.0f}",
                    "Annualised": "₹{:+,.0f}",
                }),
                hide_index=True, width="stretch",
            )

# ---------------------------------------------------------------------------
# TAB 3 — Experiment Readout (M4)
# ---------------------------------------------------------------------------
with tab3:
    wk = data["m4_weekly"]
    ct = data["m4_city"]

    e1, e2, e3, e4 = st.columns(4, gap="medium")
    e1.markdown(kpi_card("8-Week Avg Order Lift", "+14.85%", "0.7467 vs 0.6501 ord/user · p < 0.0001", "tone-royal"), unsafe_allow_html=True)
    e2.markdown(kpi_card("Week 16 Steady-State", "−0.03%", "Decayed from +36.6% in W9 (p = 0.994)", "tone-loss"), unsafe_allow_html=True)
    e3.markdown(kpi_card("Night CM / User Impact", "−30.96%", "−₹12.48/user (−₹2.63 L total lost)", "tone-loss"), unsafe_allow_html=True)
    e4.markdown(kpi_card("Recommendation", "Restore ₹25", "End unconditional free-delivery waiver", "tone-royal"), unsafe_allow_html=True)

    st.markdown('<div class="section-head">Weekly Dynamics: Novelty Decay &amp; Profit Impact</div>', unsafe_allow_html=True)
    el, er = st.columns(2, gap="medium")
    with el:
        ci_low_pct = 100.0 * wk["ci_low"] / wk["ctrl_orders_per_user"]
        ci_high_pct = 100.0 * wk["ci_high"] / wk["ctrl_orders_per_user"]
        fig_nov = go.Figure()
        fig_nov.add_scatter(
            x=list(wk["week"]) + list(wk["week"])[::-1],
            y=list(ci_high_pct) + list(ci_low_pct)[::-1],
            fill="toself", fillcolor=ROYAL_CI_FILL, line=dict(color="rgba(0,0,0,0)"),
            name="95% CI", hoverinfo="skip",
        )
        fig_nov.add_scatter(
            x=wk["week"], y=wk["lift_pct"], mode="lines+markers+text",
            line=dict(color=ROYAL_DARK, width=2.8), marker=dict(size=7, color=ROYAL_DARK),
            text=[f"{v:+.1f}%" for v in wk["lift_pct"]], textposition="top center",
            name="Weekly Lift (%)",
            hovertemplate="<b>%{x}</b><br>Lift vs Control: %{y:+.2f}%<extra></extra>",
        )
        fig_nov.add_hline(y=14.85, line_color=SLATE, line_dash="dash", line_width=1.2, annotation_text="8-wk avg (+14.85%)", annotation_position="bottom left")
        fig_nov.add_hline(y=0, line_color=INK, line_width=1)
        style_fig(fig_nov, "Weekly Night Order Lift Decays to Zero (−4.26 pp/wk)", height=370, y_title="Lift vs Control (%)")
        fig_nov.update_yaxes(range=[-16, 52])
        st.plotly_chart(fig_nov, width="stretch")

    with er:
        fig_cm_u = go.Figure(go.Bar(
            x=wk["week"], y=wk["cm_diff_per_user"],
            marker_color=CRIMSON,
            text=[f"−₹{abs(v):.2f}" for v in wk["cm_diff_per_user"]], textposition="outside",
            hovertemplate="<b>%{x}</b><br>CM Diff/User: ₹%{y:+.2f}<extra></extra>",
        ))
        fig_cm_u.add_hline(y=0, line_color=INK, line_width=1)
        style_fig(fig_cm_u, "Weekly Contribution Loss per Treatment User (₹)", height=370, y_title="Treatment − Control (₹ / User)", legend_top=False)
        fig_cm_u.update_yaxes(range=[float(wk["cm_diff_per_user"].min()) * 1.28, 0.3])
        st.plotly_chart(fig_cm_u, width="stretch")

    st.markdown('<div class="section-head">Additional Experiment Drill-Down</div>', unsafe_allow_html=True)
    exp_view = st.selectbox(
        "Select experiment drill-down",
        ["City-Level Volume Lift vs Profit Impact", "Order-Level Economics (Descriptive)"],
        label_visibility="collapsed",
    )
    if exp_view.startswith("City-Level"):
        cl1, cl2 = st.columns(2, gap="medium")
        with cl1:
            fig_ce1 = go.Figure(go.Bar(
                x=ct["city"], y=ct["orders_lift_pct"], marker_color=ROYAL,
                text=[f"{v:+.1f}%" for v in ct["orders_lift_pct"]], textposition="outside",
            ))
            style_fig(fig_ce1, "Night Order Volume Lift by City (%)", height=320, y_title="Lift vs Control (%)", legend_top=False)
            fig_ce1.update_yaxes(range=[0, float(ct["orders_lift_pct"].max()) * 1.28])
            st.plotly_chart(fig_ce1, width="stretch")
        with cl2:
            fig_ce2 = go.Figure(go.Bar(
                x=ct["city"], y=ct["cm_diff_per_user"], marker_color=CRIMSON,
                text=[f"−₹{abs(v):.2f}" for v in ct["cm_diff_per_user"]], textposition="outside",
            ))
            fig_ce2.add_hline(y=0, line_color=INK, line_width=1)
            style_fig(fig_ce2, "Night CM / User Impact by City (₹)", height=320, y_title="Treatment − Control (₹)", legend_top=False)
            fig_ce2.update_yaxes(range=[float(ct["cm_diff_per_user"].min()) * 1.28, 1])
            st.plotly_chart(fig_ce2, width="stretch")
    else:
        st.dataframe(data["m4_order"], hide_index=True, width="stretch")
        st.caption("Order-level comparisons are descriptive because free delivery alters which users convert (selection effect). ITT per-assigned-user metrics remain causal.")

    st.markdown(
        '<div class="takeaway-muted"><strong>Decision:</strong> Do <strong>not</strong> roll out unconditional free delivery. Even though no daytime cannibalisation occurred (+0.95%, p = 0.275), the novelty lift vanished by Week 16 while eroding ₹10–₹14/user in every city. Test a <strong>minimum-order-value waiver (₹0 fee on orders ≥ ₹600)</strong> next.</div>',
        unsafe_allow_html=True,
    )

    with st.expander("View Full ITT Metrics Table (All 42,000 Assigned Users)"):
        st.dataframe(data["m4_itt"], hide_index=True, width="stretch")
    with st.expander("View SRM & Pre-Launch Randomisation Balance Checks"):
        st.caption("**SRM Check:** 21,098 vs 20,902 users (50.23% vs 49.77%, χ² = 0.915, p = 0.339 — **PASS**). **Signup tenure note:** 2.95-day gap gives p = 0.0088 due to N = 42,000, but |SMD| = 0.0255 ≪ 0.10 (practically balanced).")
        st.dataframe(data["m4_balance"], hide_index=True, width="stretch")

# ---------------------------------------------------------------------------
# TAB 4 — Data Quality & Q1–Q12
# ---------------------------------------------------------------------------
with tab4:
    st.markdown('<div class="section-head">12 Business Questions (SQLite SQL == Python Verified)</div>', unsafe_allow_html=True)
    q_all = pd.DataFrame([
        (1, "Data Quality", "Delivered orders (all 16 weeks, cleaned)", "316,981"),
        (2, "Unit Economics", "Net GMV by city since launch (ranked)", "1. Bengaluru ₹3.21 Cr · 2. Mumbai ₹2.92 Cr · 3. Gurugram ₹1.70 Cr · 4. Hyderabad ₹1.68 Cr"),
        (3, "Operations & Growth", "Night share of orders since launch", "16.89% (29,343 / 173,726)"),
        (4, "Unit Economics", "AOV (GMV) — Night vs Day since launch", "Night ₹475.08 · Day ₹575.30"),
        (5, "Operations & Growth", "On-time % — Night vs Day since launch", "Night 80.31% (12.5/15 min) · Day 66.58% (9.1/10 min)"),
        (6, "Unit Economics", "Contribution margin / order (since launch)", "Night −₹21.52 · Day +₹97.17"),
        (7, "Unit Economics", "City with most negative night CM / order", "Hyderabad (−₹52.14 / order)"),
        (8, "Operations & Growth", "Night repeat rate (≥2 night orders)", "85.72% (7,687 / 8,968 customers)"),
        (9, "Operations & Growth", "Refund rate (% of GMV, linked by parent ID)", "Night 2.72% · Day 1.81% (naive +6h bug: 3.71% / 1.66%)"),
        (10, "Data Quality", "Duplicate order rows removed", "3,702 (3,685 non-test + 17 test)"),
        (11, "Data Quality", "Raw rows stamped in UTC", "102,224 (30.04% of 340,249 raw rows)"),
        (12, "Experiment", "Night orders / user & % lift", "Free delivery 0.7467 vs Control 0.6501 (+14.85%)"),
    ], columns=["#", "Category", "Business Question", "Verified Answer"])

    q_cat = st.selectbox(
        "Filter questions by topic",
        ["All 12 Questions", "Data Quality", "Unit Economics", "Operations & Growth", "Experiment"],
    )
    q_disp = q_all if q_cat == "All 12 Questions" else q_all[q_all["Category"] == q_cat]
    st.dataframe(q_disp, hide_index=True, width="stretch")

    st.markdown('<div class="section-head">Data Hygiene Impact Spotlight</div>', unsafe_allow_html=True)
    ql, qr = st.columns(2, gap="medium")
    with ql:
        funnel_labels = ["Delivered", "Clean (All Statuses)", "Deduplicated", "Raw orders.csv"]
        funnel_vals = [316981, 335647, 336547, 340249]
        fig_fun = go.Figure(go.Bar(
            y=funnel_labels, x=funnel_vals, orientation="h",
            marker_color=[ROYAL_DARK, ROYAL, ROYAL_MID, SLATE_LIGHT],
            text=[f"{v:,}" for v in funnel_vals], textposition="outside",
        ))
        style_fig(fig_fun, "M1 Cleaning Audit Funnel (Zero Silent Drops)", height=310, x_title="Row Count", legend_top=False)
        fig_fun.update_xaxes(range=[0, 415000])
        fig_fun.update_layout(margin=dict(l=130, r=24, t=62, b=46))
        st.plotly_chart(fig_fun, width="stretch")

    with qr:
        fig_lag = go.Figure()
        fig_lag.add_bar(
            x=["Night (00:00–04:00 IST)", "Day (04:00–24:00 IST)"], y=[2.72, 1.81],
            name="True (Parent-Linked)", marker_color=ROYAL_DARK,
            text=["2.72%", "1.81%"], textposition="outside",
        )
        fig_lag.add_bar(
            x=["Night (00:00–04:00 IST)", "Day (04:00–24:00 IST)"], y=[3.71, 1.66],
            name="Naive (+6h Logged Time)", marker_color=CRIMSON,
            text=["3.71%", "1.66%"], textposition="outside",
        )
        fig_lag.update_layout(barmode="group")
        style_fig(fig_lag, "+6.0h Refund Timestamp Lag: +36% Error If Missed", height=310, y_title="Refund Rate (% GMV)")
        fig_lag.update_yaxes(range=[0, 4.7])
        st.plotly_chart(fig_lag, width="stretch")

    with st.expander("View Full M1 Audit Trail Table"):
        st.dataframe(data["m1_audit"], hide_index=True, width="stretch")

# ---------------------------------------------------------------------------
# TAB 5 — Bonus: Night-User Daytime Demand & 4-Week Night Forecast
# ---------------------------------------------------------------------------
with tab5:
    b1_sum = data["b1_summary"]
    b1_coh = data["b1_cohorts"]
    b2_bt = data["b2_bt"]
    b2_fc = data["b2_fc"]
    b2_city = data["b2_city"]

    fc_only = b2_fc[b2_fc["series"] == "Forecast"]
    act_only = b2_fc[b2_fc["series"] == "Actual"]
    tot_4wk = float(fc_only["night_orders"].sum())
    best_model_name = str(b2_bt.iloc[0]["model"])
    best_mape = float(b2_bt.iloc[0]["mape_pct"])

    bk1, bk2, bk3, bk4 = st.columns(4, gap="medium")
    bk1.markdown(kpi_card("DiD Day Orders / User", "−0.053", "Night vs Non-Night · p = 0.089 (NS)"), unsafe_allow_html=True)
    bk2.markdown(kpi_card("Daytime Impact Verdict", "Incremental", "No significant cannibalisation", "tone-royal"), unsafe_allow_html=True)
    bk3.markdown(kpi_card("4-Week Forecast (W17–20)", f"{tot_4wk:,.0f}", f"~{fc_only['night_orders'].mean():.0f} night orders / night"), unsafe_allow_html=True)
    bk4.markdown(kpi_card("Holdout Forecast Error", f"{best_mape:.2f}% MAPE", "Holt-Winters (W15–W16 backtest)", "tone-royal"), unsafe_allow_html=True)

    st.markdown('<div class="section-head">Bonus 2 — 4-Week Night-Demand Forecast (Weeks 17–20)</div>', unsafe_allow_html=True)
    fig_fc = go.Figure()
    fig_fc.add_scatter(
        x=list(fc_only["date_ist"]) + list(fc_only["date_ist"])[::-1],
        y=list(fc_only["ci_high"]) + list(fc_only["ci_low"])[::-1],
        fill="toself", fillcolor=ROYAL_CI_FILL, line=dict(color="rgba(0,0,0,0)"),
        name="95% Prediction Interval", hoverinfo="skip",
    )
    fig_fc.add_scatter(
        x=act_only["date_ist"], y=act_only["night_orders"],
        mode="lines", line=dict(color=ROYAL_DARK, width=2.2), name="Actual (W9–W16)",
        hovertemplate="<b>%{x}</b><br>Actual: %{y:.0f} orders<extra></extra>",
    )
    fig_fc.add_scatter(
        x=fc_only["date_ist"], y=fc_only["night_orders"],
        mode="lines", line=dict(color=ROYAL, width=2.4, dash="dash"), name="Forecast (W17–W20)",
        hovertemplate="<b>%{x}</b><br>Forecast: %{y:.0f} orders<extra></extra>",
    )
    style_fig(fig_fc, f"Daily Night Orders: Actuals & 28-Day Forecast ({best_model_name})", height=360, y_title="Night Orders / Day", x_title="Date (IST)")
    st.plotly_chart(fig_fc, width="stretch")

    bl, br = st.columns(2, gap="medium")
    with bl:
        st.markdown('<div class="section-head">Bonus 1 — Night-User Daytime Demand</div>', unsafe_allow_html=True)
        b_view = st.selectbox(
            "Select bonus view",
            ["Pre vs Post Daytime Orders / User (DiD)", "Daytime Order Change by Night Frequency Tier"],
            label_visibility="collapsed",
        )
        if b_view.startswith("Pre vs Post"):
            fig_b1 = go.Figure()
            fig_b1.add_bar(
                x=b1_sum["segment"], y=b1_sum["pre_day_orders_per_user"], name="Pre-Launch (W1–W8)",
                marker_color=SLATE_LIGHT, text=[f"{v:.2f}" for v in b1_sum["pre_day_orders_per_user"]], textposition="outside",
            )
            fig_b1.add_bar(
                x=b1_sum["segment"], y=b1_sum["post_day_orders_per_user"], name="Post-Launch (W9–W16)",
                marker_color=ROYAL_DARK, text=[f"{v:.2f}" for v in b1_sum["post_day_orders_per_user"]], textposition="outside",
            )
            fig_b1.update_layout(barmode="group")
            style_fig(fig_b1, "Daytime Orders / User: Pre vs Post Night Launch", height=330, y_title="Day Orders / User")
            fig_b1.update_yaxes(range=[0, 4.4])
            st.plotly_chart(fig_b1, width="stretch")
        else:
            fig_ct = go.Figure(go.Bar(
                x=b1_coh["night_tier"], y=b1_coh["delta_day_orders"],
                marker_color=np.where(b1_coh["delta_day_orders"] >= 0, ROYAL, CRIMSON),
                text=[f"{v:+.3f}" for v in b1_coh["delta_day_orders"]], textposition="outside",
            ))
            fig_ct.add_hline(y=0, line_color=INK, line_width=1)
            style_fig(fig_ct, "Change in Day Orders / User by Night Frequency Tier", height=330, y_title="Post − Pre Day Orders", legend_top=False)
            st.plotly_chart(fig_ct, width="stretch")

    with br:
        st.markdown('<div class="section-head">Forecasted Store-Night Density vs Breakeven</div>', unsafe_allow_html=True)
        fig_bc = go.Figure()
        fig_bc.add_bar(
            x=b2_city["city"], y=b2_city["orders_per_sn_4_stores"], name="4 Stores / City",
            marker_color=SLATE_LIGHT, text=[f"{v:.1f}" for v in b2_city["orders_per_sn_4_stores"]], textposition="outside",
        )
        fig_bc.add_bar(
            x=b2_city["city"], y=b2_city["orders_per_sn_2_stores"], name="2 Stores / City",
            marker_color=ROYAL, text=[f"{v:.1f}" for v in b2_city["orders_per_sn_2_stores"]], textposition="outside",
        )
        fig_bc.add_hline(y=37.1, line_color=CRIMSON, line_dash="dash", line_width=1.8, annotation_text="Breakeven (37.1 @ ₹25 fee)", annotation_position="top left")
        fig_bc.update_layout(barmode="group")
        style_fig(fig_bc, "Projected W17–W20 Orders / Store-Night by Store Count", height=330, y_title="Orders / Store-Night")
        fig_bc.update_yaxes(range=[0, 102])
        st.plotly_chart(fig_bc, width="stretch")

    st.markdown(
        '<div class="takeaway"><strong>Bonus insight:</strong> Night ordering is <strong>additive, not cannibalising</strong> (DiD −0.053 day orders/user, p = 0.089; matches M4 RCT +0.95%, p = 0.275). Steady forecasted volume (~3,540/week) confirms Gurugram &amp; Hyderabad stay unprofitable at 4 stores each but comfortably clear breakeven at 2 stores each.</div>',
        unsafe_allow_html=True,
    )

    with st.expander("View Model Backtest & City Forecast Tables"):
        st.dataframe(b2_bt, hide_index=True, width="stretch")
        st.dataframe(b2_city, hide_index=True, width="stretch")
    with st.expander("View Daytime Demand DiD & Cohort Tier Tables"):
        st.dataframe(b1_sum.round(3), hide_index=True, width="stretch")
        st.dataframe(b1_coh.round(3), hide_index=True, width="stretch")

# ---------------------------------------------------------------------------
# TAB 6 — Bonus 3: Zero-API-Key Ask the Data
# ---------------------------------------------------------------------------
with tab6:
    st.markdown('<div class="section-head">Ask the Data — Verified Deterministic Analyst</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-note">Zero external API keys, zero LLM hallucination — every answer is computed live from the verified rollup tables in this app.</div>',
        unsafe_allow_html=True,
    )

    if "ask_history" not in st.session_state:
        st.session_state["ask_history"] = [
            {
                "role": "assistant",
                "content": (
                    "Ask me anything about **Zippto Night Owl** — profitability, any city or store (e.g. `Hyderabad`, `SBEN01`), "
                    "the **free-delivery experiment**, **4-week forecast**, **turnaround plan**, **+6h refund lag**, or **`Q1`–`Q12`**."
                ),
                "table": None,
            }
        ]

    st.caption("Quick prompts:")
    queued_q = None
    row1 = st.columns(4, gap="small")
    for col, q_txt in zip(row1, SUGGESTED_QUESTIONS[:4]):
        if col.button(q_txt, width="stretch"):
            queued_q = q_txt
    row2 = st.columns(4, gap="small")
    for col, q_txt in zip(row2, SUGGESTED_QUESTIONS[4:]):
        if col.button(q_txt, width="stretch"):
            queued_q = q_txt

    typed_q = st.chat_input("Ask a question about Zippto Night Owl…")
    user_q = typed_q or queued_q

    filter_summary = f"W{week_range[0]}–W{week_range[1]} · {city_label} · {exp_label}"
    if user_q:
        st.session_state["ask_history"].append({"role": "user", "content": user_q, "table": None})
        resp = answer_question(user_q, f, cube, data, filter_summary)
        st.session_state["ask_history"].append({
            "role": "assistant",
            "content": resp["answer"],
            "table": resp["table"],
        })

    for msg in st.session_state["ask_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["table"] is not None:
                st.dataframe(msg["table"], hide_index=True, width="stretch")

    if len(st.session_state["ask_history"]) > 1:
        if st.button("Clear conversation"):
            st.session_state["ask_history"] = st.session_state["ask_history"][:1]
            st.rerun()
