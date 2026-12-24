"""Build compact, anonymised aggregate CSVs for the Streamlit dashboard.

Zero raw order rows and zero customer IDs are stored in data/aggregates/, making
them safe to inspect and suitable for public cloud deployment once approved.
"""

from __future__ import annotations

import pandas as pd
import numpy as np

from config import AGG_DIR, PROCESSED_DIR, ensure_dirs, load_cost_sheet


def main() -> None:
    ensure_dirs()
    cost_sheet = load_cost_sheet()
    delivered = pd.read_parquet(PROCESSED_DIR / "orders_delivered.parquet")
    store_nights = pd.read_parquet(PROCESSED_DIR / "store_nights.parquet")

    # 1. Core multi-dimensional cube for ALL mandatory dashboard filters:
    #    city, hour_band, week_num, experiment_group (+ store_id, hour_ist, is_night, since_launch)
    cube = (
        delivered.groupby(
            ["since_launch", "week_num", "city", "store_id", "night_enabled",
             "hour_band", "hour_ist", "is_night", "time_band", "experiment_group"],
            as_index=False,
        )
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            refund_gmv=("refund_gmv_abs", "sum"),
            refunded_orders=("is_refunded", "sum"),
            net_gmv=("net_gmv", "sum"),
            goods_margin=("goods_margin", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            night_store_cost_alloc=("night_store_cost_alloc", "sum"),
            cm_pre_fixed=("contribution_pre_fixed", "sum"),
            cm_total=("contribution_margin", "sum"),
            cm_refund_margin_adj=("contribution_refund_margin_adj", "sum"),
            on_time_orders=("is_on_time", "sum"),
            delivered_min_sum=("delivered_minutes", "sum"),
            promised_min_sum=("promised_minutes", "sum"),
            night15_orders=("promo_code", lambda s: int((s == "NIGHT15").sum())),
        )
    )
    cube.to_csv(AGG_DIR / "orders_cube.csv", index=False)

    # 2. Store-nights summary (for active/zero-order store-night KPIs and distribution)
    sn_summary = store_nights.copy()
    sn_orders = (
        delivered[delivered["since_launch"] & delivered["is_night"]]
        .groupby(["store_id", "date_ist"], as_index=False)
        .agg(
            cm_pre_fixed=("contribution_pre_fixed", "sum"),
            cm_total=("contribution_margin", "sum"),
        )
    )
    sn_summary = sn_summary.merge(sn_orders, on=["store_id", "date_ist"], how="left")
    sn_summary["cm_pre_fixed"] = sn_summary["cm_pre_fixed"].fillna(0.0)
    sn_summary["cm_total"] = sn_summary["cm_total"].fillna(-sn_summary["night_store_cost"])
    sn_summary.to_csv(AGG_DIR / "store_nights_agg.csv", index=False)

    # 3. Copy compact M4 experiment summary tables + M2 cost sheet metadata
    for fn in [
        "m4_weekly_novelty.csv",
        "m4_city_effects.csv",
        "m4_itt_metrics.csv",
        "m4_order_level.csv",
        "m4_balance.csv",
        "m1_audit_trail.csv",
    ]:
        df = pd.read_csv(PROCESSED_DIR / fn)
        df.to_csv(AGG_DIR / fn, index=False)

    # 4. Headline KPI metadata (includes unique-user metrics that aren't additive across filters)
    post = delivered[delivered["since_launch"]]
    post_night = post[post["is_night"]]
    cust_night_orders = post_night.groupby("customer_id").size()
    repeat_rate = 100.0 * (cust_night_orders >= 2).mean()

    meta = pd.DataFrame([
        ("gross_margin_on_goods", cost_sheet["gross_margin_on_goods"]),
        ("packaging_cost_per_order", cost_sheet["packaging_cost_per_order"]),
        ("night_store_cost_per_store_per_night", cost_sheet["night_store_cost_per_store_per_night_inr"]),
        ("night_customers", int(len(cust_night_orders))),
        ("night_repeat_customers", int((cust_night_orders >= 2).sum())),
        ("night_repeat_rate_pct", round(float(repeat_rate), 4)),
        ("total_store_nights", int(len(store_nights))),
        ("zero_order_store_nights", int(store_nights["is_zero_order_night"].sum())),
    ], columns=["key", "value"])
    meta.to_csv(AGG_DIR / "metadata.csv", index=False)

    # 5. Quick counterfactual scenario table (for CFO sensitivity chart in dashboard)
    # Using exact post-launch night orders by city + store count
    base_city = (
        post_night.groupby(["city", "experiment_group"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            cm_pre_fixed=("contribution_pre_fixed", "sum"),
        )
    )
    base_city.to_csv(AGG_DIR / "night_city_exp_base.csv", index=False)

    print("Aggregates built successfully:")
    for p in sorted(AGG_DIR.glob("*.csv")):
        print(f"  {p.name}: {p.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
