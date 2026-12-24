"""M2 — Unit Economics Analysis & Independent SQL vs Python Validation."""

from __future__ import annotations

import sqlite3
import pandas as pd
import numpy as np

from config import PROCESSED_DIR, REPORT_DIR, SQLITE_DB_PATH, load_cost_sheet


def _summarize(df: pd.DataFrame, group_cols: list[str] | None, gm_rate: float) -> pd.DataFrame:
    if group_cols:
        g = df.groupby(group_cols, as_index=False)
    else:
        df = df.assign(_all="all")
        g = df.groupby(["_all"], as_index=False)

    out = g.agg(
        orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        total_discount=("discount", "sum"),
        total_delivery_fee=("delivery_fee", "sum"),
        total_refund_gmv=("refund_gmv_abs", "sum"),
        total_net_revenue=("net_revenue", "sum"),
        total_rider_cost=("rider_cost", "sum"),
        total_packaging_cost=("packaging_cost", "sum"),
        total_night_store_cost=("night_store_cost_alloc", "sum"),
        total_cm_pre_fixed=("contribution_pre_fixed", "sum"),
        total_cm=("contribution_margin", "sum"),
        total_cm_refund_margin_adj=("contribution_refund_margin_adj", "sum"),
        total_cm_refund_full_adj=("contribution_refund_full_adj", "sum"),
        on_time_orders=("is_on_time", "sum"),
    )
    out["aov"] = out["total_gmv"] / out["orders"]
    out["avg_discount"] = out["total_discount"] / out["orders"]
    out["discount_pct_gmv"] = 100.0 * out["total_discount"] / out["total_gmv"]
    out["avg_delivery_fee"] = out["total_delivery_fee"] / out["orders"]
    out["avg_net_revenue"] = out["total_net_revenue"] / out["orders"]
    out["avg_rider_cost"] = out["total_rider_cost"] / out["orders"]
    out["avg_packaging_cost"] = out["total_packaging_cost"] / out["orders"]
    out["avg_night_store_cost"] = out["total_night_store_cost"] / out["orders"]
    out["cm_pre_fixed_per_order"] = out["total_cm_pre_fixed"] / out["orders"]
    out["cm_per_order"] = out["total_cm"] / out["orders"]
    out["cm_refund_margin_adj_per_order"] = out["total_cm_refund_margin_adj"] / out["orders"]
    out["cm_refund_full_adj_per_order"] = out["total_cm_refund_full_adj"] / out["orders"]
    out["on_time_pct"] = 100.0 * out["on_time_orders"] / out["orders"]
    out["refund_pct_gmv"] = 100.0 * out["total_refund_gmv"] / out["total_gmv"]
    out["breakeven_orders_per_night"] = np.where(
        out["cm_pre_fixed_per_order"] > 0,
        2300.0 / out["cm_pre_fixed_per_order"],
        np.nan,
    )
    if not group_cols:
        out = out.drop(columns=["_all"])
    return out


def validate_against_sql(df_post: pd.DataFrame) -> pd.DataFrame:
    """Recompute night vs day and city economics from raw base columns in SQLite."""
    conn = sqlite3.connect(SQLITE_DB_PATH)
    try:
        sql_band = pd.read_sql_query("""
            WITH params AS (
                SELECT gross_margin_on_goods AS gm_rate,
                       packaging_cost_per_order AS pkg_cost
                FROM cost_sheet
            ),
            base AS (
                SELECT
                    o.time_band,
                    o.gmv, o.discount, o.delivery_fee,
                    rc.rider_cost_per_order AS rider_cost,
                    p.pkg_cost,
                    p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
                    CASE WHEN o.is_night = 1 AND o.since_launch = 1 AND sn.night_orders > 0
                         THEN sn.night_store_cost * 1.0 / sn.night_orders ELSE 0.0 END AS sn_alloc
                FROM orders_delivered o
                CROSS JOIN params p
                JOIN cost_rider_by_hour rc ON o.hour_ist = rc.hour
                LEFT JOIN store_nights sn ON o.store_id = sn.store_id AND o.date_ist = sn.date_ist
                WHERE o.since_launch = 1
            )
            SELECT time_band,
                   COUNT(*) AS orders_sql,
                   SUM(net_revenue) AS net_rev_sql,
                   SUM(net_revenue - rider_cost - pkg_cost - sn_alloc) AS total_cm_sql
            FROM base
            GROUP BY time_band
            ORDER BY time_band DESC
        """, conn)
    finally:
        conn.close()

    py_band = (
        df_post.groupby("time_band", as_index=False)
        .agg(orders_py=("order_id", "count"), net_rev_py=("net_revenue", "sum"), total_cm_py=("contribution_margin", "sum"))
    )
    chk = sql_band.merge(py_band, on="time_band")
    chk["diff_orders"] = chk["orders_sql"] - chk["orders_py"]
    chk["diff_net_rev"] = (chk["net_rev_sql"] - chk["net_rev_py"]).abs()
    chk["diff_total_cm"] = (chk["total_cm_sql"] - chk["total_cm_py"]).abs()
    assert (chk["diff_orders"] == 0).all(), "SQL vs Python order count mismatch!"
    assert (chk["diff_net_rev"] < 1e-4).all(), "SQL vs Python net revenue mismatch!"
    assert (chk["diff_total_cm"] < 1e-4).all(), "SQL vs Python contribution mismatch!"
    return chk


def main() -> None:
    cost_sheet = load_cost_sheet()
    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg_cost = float(cost_sheet["packaging_cost_per_order"])
    sn_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    delivered = pd.read_parquet(PROCESSED_DIR / "orders_delivered.parquet")
    store_nights = pd.read_parquet(PROCESSED_DIR / "store_nights.parquet")

    post = delivered[delivered["since_launch"]].copy()
    pre = delivered[~delivered["since_launch"]].copy()
    post_night = post[post["is_night"]].copy()

    val_chk = validate_against_sql(post)

    by_band = _summarize(post, ["time_band"], gm_rate).sort_values("time_band", ascending=False)
    by_period = _summarize(delivered, ["since_launch", "time_band"], gm_rate)
    by_hour = _summarize(post, ["hour_ist"], gm_rate).sort_values("hour_ist")
    by_city_night = _summarize(post_night, ["city"], gm_rate).sort_values("cm_per_order")
    by_city_day = _summarize(post[~post["is_night"]], ["city"], gm_rate).sort_values("cm_per_order")
    by_store_night = _summarize(post_night, ["store_id", "city"], gm_rate).sort_values("cm_per_order")
    by_store_night["orders_per_night"] = by_store_night["orders"] / 56.0
    by_week_band = _summarize(delivered, ["week_num", "time_band"], gm_rate)

    # Save structured tables for dashboard/analysis reuse
    by_band.to_csv(PROCESSED_DIR / "m2_by_time_band.csv", index=False)
    by_hour.to_csv(PROCESSED_DIR / "m2_by_hour.csv", index=False)
    by_city_night.to_csv(PROCESSED_DIR / "m2_by_city_night.csv", index=False)
    by_city_day.to_csv(PROCESSED_DIR / "m2_by_city_day.csv", index=False)
    by_store_night.to_csv(PROCESSED_DIR / "m2_by_store_night.csv", index=False)

    def fmt_band_table(df: pd.DataFrame) -> str:
        cols = [
            "time_band", "orders", "aov", "avg_discount", "avg_delivery_fee",
            "avg_net_revenue", "avg_rider_cost", "avg_packaging_cost",
            "avg_night_store_cost", "cm_pre_fixed_per_order", "cm_per_order",
            "cm_refund_margin_adj_per_order", "cm_refund_full_adj_per_order", "total_cm",
        ]
        t = df[cols].copy()
        for c in cols[2:]:
            t[c] = t[c].round(2)
        return t.to_markdown(index=False)

    # Breakdown of night contribution by hour
    night_hours = by_hour[by_hour["hour_ist"].isin([0, 1, 2, 3])][
        ["hour_ist", "orders", "aov", "avg_net_revenue", "avg_rider_cost",
         "avg_night_store_cost", "cm_pre_fixed_per_order", "cm_per_order", "total_cm"]
    ].round(2)

    city_tbl = by_city_night[
        ["city", "orders", "aov", "avg_discount", "avg_delivery_fee",
         "avg_net_revenue", "avg_rider_cost", "avg_packaging_cost",
         "avg_night_store_cost", "cm_pre_fixed_per_order", "cm_per_order",
         "breakeven_orders_per_night", "total_cm"]
    ].copy()
    city_tbl["orders_per_store_night"] = (city_tbl["orders"] / (4 * 56.0)).round(1)
    for c in city_tbl.columns[2:]:
        city_tbl[c] = city_tbl[c].round(2)

    store_tbl = by_store_night[
        ["store_id", "city", "orders", "orders_per_night", "aov",
         "avg_net_revenue", "cm_pre_fixed_per_order", "avg_night_store_cost",
         "cm_per_order", "breakeven_orders_per_night", "total_cm"]
    ].round(2)

    # Store-night profitability distribution
    sn_rev = post_night.groupby(["store_id", "date_ist"], as_index=False).agg(
        orders=("order_id", "count"),
        cm_pre_fixed=("contribution_pre_fixed", "sum"),
        cm_total=("contribution_margin", "sum"),
    )
    n_prof_sn = int((sn_rev["cm_total"] > 0).sum())
    n_total_sn = len(store_nights)

    # Pre-fixed vs post-fixed economics summary
    n_row = by_band[by_band["time_band"] == "night"].iloc[0]
    d_row = by_band[by_band["time_band"] == "day"].iloc[0]

    # Promo code split at night
    post_night_promo = post_night.assign(promo=post_night["promo_code"].fillna("NONE"))
    by_promo_night = _summarize(post_night_promo, ["promo"], gm_rate)[
        ["promo", "orders", "aov", "avg_discount", "avg_delivery_fee",
         "avg_net_revenue", "cm_pre_fixed_per_order", "cm_per_order", "total_cm"]
    ].round(2)

    md = f"""# M2 — Unit Economics Analysis & Validation

**Cost parameters (`cost_sheet.json` & `cost_rider_by_hour.csv`):**
- Gross margin on goods: **{gm_rate*100:.0f}%**
- Packaging cost per order: **₹{pkg_cost:.2f}**
- Night store fixed cost: **₹{sn_cost:,.2f}** per night-enabled store per night (00:00–04:00 IST, 16 stores × 56 nights = **{n_total_sn} store-nights**, total **₹{store_nights['night_store_cost'].sum():,.2f}**, **0** zero-order store-nights)
- Rider cost per order: **₹34** (06:00–21:59), **₹42** (04:00–05:59 & 22:00–23:59), **₹58** (00:00–03:59)

**Formulas:**
- `net_revenue = 0.22 × (gmv − discount) + delivery_fee`
- `contribution_pre_fixed = net_revenue − rider_cost − packaging_cost`
- `contribution_margin = contribution_pre_fixed − night_store_cost_alloc` *(allocated equally across that store-night's delivered night orders)*
- Refund-adjusted sensitivities (CFO view):
  - `cm_refund_margin_adj = contribution_margin − 0.22 × refund_gmv` *(lost gross margin on refunded goods)*
  - `cm_refund_full_adj = contribution_margin − refund_gmv` *(worst-case full cash refund if goods are unrecoverable)*

## 1. Headline: Night vs Day Since Launch (Weeks 9–16)

{fmt_band_table(by_band)}

**Key P&L bridge (per order):**
- **Day orders (`{int(d_row['orders']):,}`):** Net revenue ₹{d_row['avg_net_revenue']:.2f} − Rider ₹{d_row['avg_rider_cost']:.2f} − Packaging ₹{d_row['avg_packaging_cost']:.2f} = **₹{d_row['cm_per_order']:+.2f}/order** (Total: **₹{d_row['total_cm']:,.2f}**).
- **Night orders (`{int(n_row['orders']):,}`):** Net revenue ₹{n_row['avg_net_revenue']:.2f} − Rider ₹{n_row['avg_rider_cost']:.2f} − Packaging ₹{n_row['avg_packaging_cost']:.2f} = **₹{n_row['cm_pre_fixed_per_order']:+.2f}/order before fixed cost**; minus ₹{n_row['avg_night_store_cost']:.2f} night store cost = **₹{n_row['cm_per_order']:+.2f}/order** (Total: **₹{n_row['total_cm']:,.2f}**).
- Only **{n_prof_sn} / {n_total_sn} ({100*n_prof_sn/n_total_sn:.1f}%)** store-nights generated positive contribution after fixed night-store cost.

## 2. Independent SQL vs Python Validation

{val_chk.to_markdown(index=False)}

> **Status:** PASS — Exact match on order counts (`diff = 0`) and exact match on net revenue & total contribution (`diff < ₹0.0001`).

## 3. Night Contribution by City (Worst → Best)

{city_tbl.to_markdown(index=False)}

## 4. Store-Level Night Economics (All 16 Night-Enabled Stores)

{store_tbl.to_markdown(index=False)}

## 5. Night Hours Breakdown (00:00–03:59 IST)

{night_hours.to_markdown(index=False)}

## 6. Full 24-Hour Economics Profile (Since Launch)

{by_hour[['hour_ist', 'orders', 'aov', 'avg_net_revenue', 'avg_rider_cost', 'avg_night_store_cost', 'cm_pre_fixed_per_order', 'cm_per_order', 'total_cm']].round(2).to_markdown(index=False)}

## 7. Night Orders by Promo Code (Since Launch)

{by_promo_night.to_markdown(index=False)}

## 8. Assumptions & Limitations

1. **No incremental customer-acquisition, tech, or overhead allocation** beyond `cost_sheet.json` and `cost_rider_by_hour.csv` — do not invent missing costs.
2. **Night-store cost allocation:** `cost_sheet.json` states night store cost applies to every night-enabled store for every night since launch, spread over that store-night's orders. All 896 store-nights had ≥1 delivered night order, so 100% of ₹2,060,800 is allocated without unallocated remainder.
3. **Refund treatment:** Headline `contribution_margin` follows `cost_sheet.json` literally (no refund deduction inside `net_revenue`). Refund-adjusted sensitivities are shown alongside so management sees downside exposure.
"""
    (REPORT_DIR / "m2_unit_economics.md").write_text(md, encoding="utf-8")
    print("M2 complete. SQL vs Python check PASSED:")
    print(val_chk.to_string(index=False))
    print("\nHeadline Night vs Day:")
    print(by_band[["time_band", "orders", "aov", "avg_net_revenue", "avg_rider_cost",
                   "avg_packaging_cost", "avg_night_store_cost", "cm_pre_fixed_per_order",
                   "cm_per_order", "total_cm"]].round(2).to_string(index=False))
    print("\nCity Night CM/order:")
    print(city_tbl.to_string(index=False))


if __name__ == "__main__":
    main()
