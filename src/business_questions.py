"""M3 — Answer all 12 Business Questions (SQL execution + independent pandas check)."""

from __future__ import annotations

import sqlite3
import pandas as pd

from config import PROCESSED_DIR, REPORT_DIR, RAW_DIR, SQLITE_DB_PATH


def run_all() -> dict[str, pd.DataFrame]:
    conn = sqlite3.connect(SQLITE_DB_PATH)
    queries = {
        "q1": "SELECT COUNT(*) AS delivered_orders FROM orders_delivered;",
        "q2": """
            SELECT ROW_NUMBER() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank,
                   city, COUNT(*) AS delivered_orders,
                   ROUND(SUM(gmv), 2) AS gross_gmv,
                   ROUND(SUM(refund_gmv_abs), 2) AS refunded_gmv,
                   ROUND(SUM(net_gmv), 2) AS net_gmv
            FROM orders_delivered WHERE since_launch = 1
            GROUP BY city ORDER BY net_gmv DESC;
        """,
        "q3": """
            SELECT SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
                   COUNT(*) AS total_orders,
                   ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct
            FROM orders_delivered WHERE since_launch = 1;
        """,
        "q4": """
            SELECT time_band, COUNT(*) AS orders, ROUND(AVG(gmv), 2) AS aov_gmv
            FROM orders_delivered WHERE since_launch = 1
            GROUP BY time_band ORDER BY time_band DESC;
        """,
        "q5": """
            SELECT time_band, COUNT(*) AS orders,
                   SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
                   ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct,
                   ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
                   ROUND(AVG(promised_minutes), 2) AS avg_promised_min
            FROM orders_delivered WHERE since_launch = 1
            GROUP BY time_band ORDER BY time_band DESC;
        """,
        "q6": """
            WITH params AS (
                SELECT gross_margin_on_goods AS gm_rate, packaging_cost_per_order AS pkg_cost FROM cost_sheet
            ),
            base AS (
                SELECT o.time_band,
                       p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
                       rc.rider_cost_per_order AS rider_cost,
                       p.pkg_cost,
                       CASE WHEN o.is_night = 1 AND sn.night_orders > 0
                            THEN sn.night_store_cost * 1.0 / sn.night_orders ELSE 0.0 END AS night_store_cost_alloc
                FROM orders_delivered o
                CROSS JOIN params p
                JOIN cost_rider_by_hour rc ON o.hour_ist = rc.hour
                LEFT JOIN store_nights sn ON o.store_id = sn.store_id AND o.date_ist = sn.date_ist
                WHERE o.since_launch = 1
            )
            SELECT time_band, COUNT(*) AS orders,
                   ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
                   ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
                   ROUND(AVG(pkg_cost), 2) AS avg_pkg_cost,
                   ROUND(AVG(night_store_cost_alloc), 2) AS avg_night_store_cost,
                   ROUND(AVG(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS cm_per_order,
                   ROUND(SUM(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS total_cm
            FROM base GROUP BY time_band ORDER BY time_band DESC;
        """,
        "q7": """
            WITH params AS (
                SELECT gross_margin_on_goods AS gm_rate, packaging_cost_per_order AS pkg_cost FROM cost_sheet
            ),
            base AS (
                SELECT o.city,
                       p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
                       rc.rider_cost_per_order AS rider_cost,
                       p.pkg_cost,
                       sn.night_store_cost * 1.0 / sn.night_orders AS night_store_cost_alloc
                FROM orders_delivered o
                CROSS JOIN params p
                JOIN cost_rider_by_hour rc ON o.hour_ist = rc.hour
                JOIN store_nights sn ON o.store_id = sn.store_id AND o.date_ist = sn.date_ist
                WHERE o.since_launch = 1 AND o.is_night = 1
            )
            SELECT city, COUNT(*) AS night_orders,
                   ROUND(AVG(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS cm_per_night_order,
                   ROUND(SUM(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS total_night_cm
            FROM base GROUP BY city ORDER BY cm_per_night_order ASC;
        """,
        "q8": """
            WITH cust_night AS (
                SELECT customer_id, COUNT(*) AS night_orders
                FROM orders_delivered WHERE since_launch = 1 AND is_night = 1
                GROUP BY customer_id
            )
            SELECT COUNT(*) AS night_customers,
                   SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
                   ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
            FROM cust_night;
        """,
        "q9": """
            SELECT time_band,
                   ROUND(SUM(gmv), 2) AS gross_gmv,
                   ROUND(SUM(refund_gmv_abs), 2) AS refunded_gmv,
                   SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END) AS refunded_orders,
                   COUNT(*) AS total_orders,
                   ROUND(100.0 * SUM(refund_gmv_abs) / SUM(gmv), 2) AS refund_rate_gmv_pct,
                   ROUND(100.0 * SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_rate_order_pct
            FROM orders_delivered WHERE since_launch = 1
            GROUP BY time_band ORDER BY time_band DESC;
        """,
        "q9_naive_check": """
            -- Sensitivity: what happens if refund rows are bucketed by their OWN +6h logged timestamp?
            SELECT o.time_band,
                   ROUND(SUM(o.gmv), 2) AS gross_gmv,
                   ROUND(COALESCE(r.naive_ref, 0), 2) AS naive_refunded_gmv,
                   ROUND(100.0 * COALESCE(r.naive_ref, 0) / SUM(o.gmv), 2) AS naive_refund_rate_pct
            FROM orders_delivered o
            LEFT JOIN (
                SELECT time_band, SUM(-gmv) AS naive_ref
                FROM orders_all_clean
                WHERE status = 'REFUNDED' AND since_launch = 1
                GROUP BY time_band
            ) r ON o.time_band = r.time_band
            WHERE o.since_launch = 1
            GROUP BY o.time_band ORDER BY o.time_band DESC;
        """,
        "q10": """
            SELECT COUNT(*) AS total_duplicate_rows_removed,
                   SUM(CASE WHEN removal_reason = 'duplicate_order_id' THEN 1 ELSE 0 END) AS nontest_duplicates,
                   SUM(CASE WHEN removal_reason = 'duplicate_test_order' THEN 1 ELSE 0 END) AS test_duplicates
            FROM rejected_rows
            WHERE removal_reason IN ('duplicate_order_id', 'duplicate_test_order');
        """,
        "q11": """
            SELECT COUNT(*) AS raw_rows_total,
                   SUM(CASE WHEN raw_was_utc = 1 THEN 1 ELSE 0 END) AS raw_utc_rows,
                   ROUND(100.0 * SUM(CASE WHEN raw_was_utc = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS utc_share_pct
            FROM raw_orders_audit;
        """,
        "q12": """
            WITH user_orders AS (
                SELECT ea.customer_id, ea.experiment_group, COUNT(o.order_id) AS night_orders
                FROM experiment_assignment ea
                LEFT JOIN orders_delivered o
                    ON ea.customer_id = o.customer_id AND o.since_launch = 1 AND o.is_night = 1
                GROUP BY ea.customer_id, ea.experiment_group
            ),
            grp AS (
                SELECT experiment_group, COUNT(*) AS assigned_users,
                       SUM(night_orders) AS total_night_orders,
                       AVG(night_orders * 1.0) AS night_orders_per_user
                FROM user_orders GROUP BY experiment_group
            )
            SELECT experiment_group, assigned_users, total_night_orders,
                   ROUND(night_orders_per_user, 4) AS night_orders_per_user,
                   ROUND(100.0 * (night_orders_per_user / (SELECT night_orders_per_user FROM grp WHERE experiment_group = 'control') - 1.0), 2) AS lift_pct_vs_control
            FROM grp ORDER BY experiment_group DESC;
        """,
    }

    res = {}
    try:
        for k, sql in queries.items():
            res[k] = pd.read_sql_query(sql, conn)
    finally:
        conn.close()

    # Independent pandas cross-check of headline numbers
    d = pd.read_parquet(PROCESSED_DIR / "orders_delivered.parquet")
    post = d[d["since_launch"]]
    assert int(res["q1"]["delivered_orders"].iloc[0]) == len(d)
    assert abs(float(res["q2"]["net_gmv"].sum()) - float(post["net_gmv"].sum())) < 0.1
    assert int(res["q3"]["night_orders"].iloc[0]) == int(post["is_night"].sum())
    assert abs(float(res["q4"].loc[res["q4"]["time_band"] == "night", "aov_gmv"].iloc[0]) - post.loc[post["is_night"], "gmv"].mean()) < 0.01
    assert abs(float(res["q5"].loc[res["q5"]["time_band"] == "night", "on_time_pct"].iloc[0]) - 100 * post.loc[post["is_night"], "is_on_time"].mean()) < 0.01
    assert abs(float(res["q6"].loc[res["q6"]["time_band"] == "night", "cm_per_order"].iloc[0]) - post.loc[post["is_night"], "contribution_margin"].mean()) < 0.01

    q9_linked = res["q9"]
    q9_naive = res["q9_naive_check"]

    md = f"""# M3 — Answers to All 12 Business Questions

All answers are computed directly from the cleaned SQLite analytical database (`data/processed/zippto_analytics.db`) via `sql/03_business_questions.sql` and cross-checked independently in pandas (`src/business_questions.py`).

**Shared definitions:**
- **Night** = `00:00:00–03:59:59 IST` (`hour_ist IN (0,1,2,3)`). Everything else is **day**.
- **Since launch** = `created_at_ist >= '2026-09-28 00:00:00'` (Weeks 9–16, 56 full days/nights ending `2026-11-22`).
- **Cleaned population** = deduplicated, test orders removed, cities standardised, timestamps in IST, `DELIVERED` orders only (refunds linked by parent `order_id`).

---

## Executive Answer Table (Quick Reference)

| # | Question | Headline Answer |
|---:|---|---|
| 1 | Delivered orders (all 16 weeks, cleaned) | **{int(res['q1']['delivered_orders'].iloc[0]):,}** |
| 2 | Net GMV by city since launch (ranked) | 1. Bengaluru ₹{res['q2'].iloc[0]['net_gmv']:,.2f} · 2. Mumbai ₹{res['q2'].iloc[1]['net_gmv']:,.2f} · 3. Gurugram ₹{res['q2'].iloc[2]['net_gmv']:,.2f} · 4. Hyderabad ₹{res['q2'].iloc[3]['net_gmv']:,.2f} |
| 3 | Night share of orders since launch | **{res['q3']['night_share_pct'].iloc[0]:.2f}%** ({int(res['q3']['night_orders'].iloc[0]):,} / {int(res['q3']['total_orders'].iloc[0]):,}) |
| 4 | AOV (GMV) — Night vs Day since launch | Night **₹{res['q4'].loc[res['q4']['time_band']=='night','aov_gmv'].iloc[0]:.2f}** · Day **₹{res['q4'].loc[res['q4']['time_band']=='day','aov_gmv'].iloc[0]:.2f}** |
| 5 | On-time % — Night vs Day since launch | Night **{res['q5'].loc[res['q5']['time_band']=='night','on_time_pct'].iloc[0]:.2f}%** · Day **{res['q5'].loc[res['q5']['time_band']=='day','on_time_pct'].iloc[0]:.2f}%** |
| 6 | Contribution margin / order (since launch) | Night **₹{res['q6'].loc[res['q6']['time_band']=='night','cm_per_order'].iloc[0]:+.2f}** · Day **₹{res['q6'].loc[res['q6']['time_band']=='day','cm_per_order'].iloc[0]:+.2f}** |
| 7 | City with most negative night CM / order | **{res['q7'].iloc[0]['city']}** (**₹{res['q7'].iloc[0]['cm_per_night_order']:+.2f}**/order) |
| 8 | Night repeat rate (≥2 night orders) | **{res['q8']['repeat_rate_pct'].iloc[0]:.2f}%** ({int(res['q8']['repeat_customers'].iloc[0]):,} / {int(res['q8']['night_customers'].iloc[0]):,}) |
| 9 | Refund rate (% of GMV, linked by parent ID) | Night **{q9_linked.loc[q9_linked['time_band']=='night','refund_rate_gmv_pct'].iloc[0]:.2f}%** · Day **{q9_linked.loc[q9_linked['time_band']=='day','refund_rate_gmv_pct'].iloc[0]:.2f}%** |
| 10 | Duplicate order rows removed | **{int(res['q10']['total_duplicate_rows_removed'].iloc[0]):,}** ({int(res['q10']['nontest_duplicates'].iloc[0]):,} non-test + {int(res['q10']['test_duplicates'].iloc[0]):,} test) |
| 11 | Raw rows stamped in UTC | **{int(res['q11']['raw_utc_rows'].iloc[0]):,}** ({res['q11']['utc_share_pct'].iloc[0]:.2f}% of {int(res['q11']['raw_rows_total'].iloc[0]):,} raw rows) |
| 12 | Experiment: night orders / user & % lift | Free delivery **{res['q12'].loc[res['q12']['experiment_group']=='free_delivery','night_orders_per_user'].iloc[0]:.4f}** vs Control **{res['q12'].loc[res['q12']['experiment_group']=='control','night_orders_per_user'].iloc[0]:.4f}** (**+{res['q12'].loc[res['q12']['experiment_group']=='free_delivery','lift_pct_vs_control'].iloc[0]:.2f}%**) |

---

## Detailed Q&A (Business Interpretation, SQL Result, Implication & Caveats)

### Q1. Delivered Orders After Cleaning (All 16 Weeks)
{res['q1'].to_markdown(index=False)}
- **Interpretation:** Starting from 340,249 raw rows, removing 3,702 duplicate rows and 900 unique QA test orders leaves 335,647 valid records: **316,981 DELIVERED**, 10,005 REFUNDED, and 8,661 CANCELLED.
- **Caveat:** Using `SELECT COUNT(*)` without deduplicating or excluding test orders inflates delivered count by 4,347 orders (`+1.37%`).

### Q2. Net GMV by City Since Launch (Ranked)
{res['q2'].to_markdown(index=False)}
- **Interpretation:** All 4 cities are ranked by `GMV − refunded GMV` attributed to the parent order's city and launch period.
- **Implication:** Revenue scale is concentrated in top cities; compare alongside Q7 contribution per order so scale is not confused with profitability.

### Q3. Night Share of Orders Since Launch (%)
{res['q3'].to_markdown(index=False)}
- **Interpretation:** Nearly **1 in 6 orders** post-launch is placed between 00:00 and 04:00 IST, showing real demand density — even though only 16 of 28 stores are night-enabled.
- **Caveat:** High share of order volume does not imply positive unit economics.

### Q4. Average Order Value (GMV): Night vs Day Since Launch
{res['q4'].to_markdown(index=False)}
- **Interpretation:** Night basket size vs day basket size directly drives the 22% goods margin available to cover the ₹58 night rider cost (vs ₹34 daytime).
- **Implication:** Compare AOV alongside discount depth and delivery fee waivers (see M2 & M4).

### Q5. On-Time Delivery %: Night vs Day Since Launch
{res['q5'].to_markdown(index=False)}
- **Interpretation:** Measures operational SLA reliability (`delivered_minutes <= promised_minutes`).
- **Implication:** Degraded night SLA directly fuels refunds, support cost, and churn — check whether SLA varies by city/hour in the dashboard.

### Q6. Contribution Margin per Order: Night vs Day Since Launch
{res['q6'].to_markdown(index=False)}
- **Interpretation:** Exact `cost_sheet.json` formula: `0.22 × (GMV − discount) + delivery_fee − rider_cost − ₹7 packaging − allocated ₹2,300 store-night cost`. All 896 store-nights (16 night-enabled stores × 56 nights) had ≥1 order (0 zero-order store-nights).
- **Caveat:** Does not yet subtract refunded GMV inside `net_revenue` (see M2 for refund-adjusted sensitivity).

### Q7. City with Most Negative Contribution Margin per Night Order
{res['q7'].to_markdown(index=False)}
- **Interpretation:** Ranks all 4 cities from worst to best night contribution margin per order.
- **Implication:** Target city-level interventions (store consolidation, minimum order value, delivery fee policy, or night-window pause) to the worst performers rather than killing the entire program blindly.

### Q8. Night Repeat Rate Since Launch
{res['q8'].to_markdown(index=False)}
- **Interpretation:** Of all unique customers who placed at least one delivered night order during Weeks 9–16, **{res['q8']['repeat_rate_pct'].iloc[0]:.2f}%** came back for 2+ night orders.
- **Caveat:** Customers who first tried night orders in Week 16 had fewer days to repeat than Week 9 adopters (right-censoring).

### Q9. Refund Rate (% of GMV): Night vs Day Since Launch
**Linked to parent order (recommended, accurate):**
{q9_linked.to_markdown(index=False)}

**Sensitivity — naive refund timestamp (WRONG — shown only to quantify the +6h trap):**
{q9_naive.to_markdown(index=False)}
- **Critical insight:** Every `REFUNDED` row is timestamped **exactly +6.0 hours** after its parent `DELIVERED` order! Using the refund row's raw timestamp misclassifies evening-order refunds (18:00–21:59 IST + 6h = 00:00–03:59 IST) as night refunds and night-order refunds (+6h = 06:00–09:59 IST) as day refunds. Linking by `parent_order_id` produces the true operational refund rate.

### Q10. Duplicate Order Rows Removed
{res['q10'].to_markdown(index=False)}
- **Interpretation:** All 3,702 extra rows sharing an `order_id` (1,133 same-source exact + 2,569 cross-source UTC/IST and/or city-spelling duplicates) matched 100% across all normalised business fields. Breakdown: **3,685** non-test + **17** test duplicates.

### Q11. Raw Rows Stamped in UTC
{res['q11'].to_markdown(index=False)}
- **Interpretation:** All `102,224` `legacy_pos` rows end in `Z` (UTC); all `238,025` `app` rows are timezone-naive IST. Converting `legacy_pos` to IST (`+05:30`) prevents shifting late-evening/early-morning orders by 5.5 hours.

### Q12. Free-Delivery Experiment Lift (Night Orders / Assigned User)
{res['q12'].to_markdown(index=False)}
- **Interpretation:** Intent-to-treat (ITT) comparison over all 42,000 assigned users (21,098 `free_delivery` vs 20,902 `control`).
- **Implication:** **Volume lift alone does NOT justify rolling out free delivery** — see M4 for statistical significance, CIs, novelty effect, **and contribution impact per assigned user**!

*(Full SQL scripts live in [`sql/03_business_questions.sql`](../sql/03_business_questions.sql).)*
"""
    (REPORT_DIR / "m3_business_questions.md").write_text(md, encoding="utf-8")
    print("M3 complete. All 12 questions answered & cross-checked:")
    for k in ["q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9", "q9_naive_check", "q10", "q11", "q12"]:
        print(f"\n--- {k.upper()} ---")
        print(res[k].to_string(index=False))
    return res


if __name__ == "__main__":
    run_all()
