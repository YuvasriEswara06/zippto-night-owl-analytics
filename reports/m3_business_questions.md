# M3 — Answers to All 12 Business Questions

All answers are computed directly from the cleaned SQLite analytical database (`data/processed/zippto_analytics.db`) via `sql/03_business_questions.sql` and cross-checked independently in pandas (`src/business_questions.py`).

**Shared definitions:**
- **Night** = `00:00:00–03:59:59 IST` (`hour_ist IN (0,1,2,3)`). Everything else is **day**.
- **Since launch** = `created_at_ist >= '2026-09-28 00:00:00'` (Weeks 9–16, 56 full days/nights ending `2026-11-22`).
- **Cleaned population** = deduplicated, test orders removed, cities standardised, timestamps in IST, `DELIVERED` orders only (refunds linked by parent `order_id`).

---

## Executive Answer Table (Quick Reference)

| # | Question | Headline Answer |
|---:|---|---|
| 1 | Delivered orders (all 16 weeks, cleaned) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | 1. Bengaluru ₹32,123,771.74 · 2. Mumbai ₹29,164,027.49 · 3. Gurugram ₹17,017,372.66 · 4. Hyderabad ₹16,815,852.52 |
| 3 | Night share of orders since launch | **16.89%** (29,343 / 173,726) |
| 4 | AOV (GMV) — Night vs Day since launch | Night **₹475.08** · Day **₹575.30** |
| 5 | On-time % — Night vs Day since launch | Night **80.31%** · Day **66.58%** |
| 6 | Contribution margin / order (since launch) | Night **₹-21.52** · Day **₹+97.17** |
| 7 | City with most negative night CM / order | **Hyderabad** (**₹-52.14**/order) |
| 8 | Night repeat rate (≥2 night orders) | **85.72%** (7,687 / 8,968) |
| 9 | Refund rate (% of GMV, linked by parent ID) | Night **2.72%** · Day **1.81%** |
| 10 | Duplicate order rows removed | **3,702** (3,685 non-test + 17 test) |
| 11 | Raw rows stamped in UTC | **102,224** (30.04% of 340,249 raw rows) |
| 12 | Experiment: night orders / user & % lift | Free delivery **0.7467** vs Control **0.6501** (**+14.85%**) |

---

## Detailed Q&A (Business Interpretation, SQL Result, Implication & Caveats)

### Q1. Delivered Orders After Cleaning (All 16 Weeks)
|   delivered_orders |
|-------------------:|
|             316981 |
- **Interpretation:** Starting from 340,249 raw rows, removing 3,702 duplicate rows and 900 unique QA test orders leaves 335,647 valid records: **316,981 DELIVERED**, 10,005 REFUNDED, and 8,661 CANCELLED.
- **Caveat:** Using `SELECT COUNT(*)` without deduplicating or excluding test orders inflates delivered count by 4,347 orders (`+1.37%`).

### Q2. Net GMV by City Since Launch (Ranked)
|   city_rank | city      |   delivered_orders |   gross_gmv |   refunded_gmv |     net_gmv |
|------------:|:----------|-------------------:|------------:|---------------:|------------:|
|           1 | Bengaluru |              58749 | 3.27689e+07 |         645157 | 3.21238e+07 |
|           2 | Mumbai    |              53326 | 2.97502e+07 |         586163 | 2.9164e+07  |
|           3 | Gurugram  |              31009 | 1.73517e+07 |         334294 | 1.70174e+07 |
|           4 | Hyderabad |              30642 | 1.7133e+07  |         317167 | 1.68159e+07 |
- **Interpretation:** All 4 cities are ranked by `GMV − refunded GMV` attributed to the parent order's city and launch period.
- **Implication:** Revenue scale is concentrated in top cities; compare alongside Q7 contribution per order so scale is not confused with profitability.

### Q3. Night Share of Orders Since Launch (%)
|   night_orders |   total_orders |   night_share_pct |
|---------------:|---------------:|------------------:|
|          29343 |         173726 |             16.89 |
- **Interpretation:** Nearly **1 in 6 orders** post-launch is placed between 00:00 and 04:00 IST, showing real demand density — even though only 16 of 28 stores are night-enabled.
- **Caveat:** High share of order volume does not imply positive unit economics.

### Q4. Average Order Value (GMV): Night vs Day Since Launch
| time_band   |   orders |   aov_gmv |
|:------------|---------:|----------:|
| night       |    29343 |    475.08 |
| day         |   144383 |    575.3  |
- **Interpretation:** Night basket size vs day basket size directly drives the 22% goods margin available to cover the ₹58 night rider cost (vs ₹34 daytime).
- **Implication:** Compare AOV alongside discount depth and delivery fee waivers (see M2 & M4).

### Q5. On-Time Delivery %: Night vs Day Since Launch
| time_band   |   orders |   on_time_orders |   on_time_pct |   avg_delivered_min |   avg_promised_min |
|:------------|---------:|-----------------:|--------------:|--------------------:|-------------------:|
| night       |    29343 |            23566 |         80.31 |               12.51 |                 15 |
| day         |   144383 |            96136 |         66.58 |                9.12 |                 10 |
- **Interpretation:** Measures operational SLA reliability (`delivered_minutes <= promised_minutes`).
- **Implication:** Degraded night SLA directly fuels refunds, support cost, and churn — check whether SLA varies by city/hour in the dashboard.

### Q6. Contribution Margin per Order: Night vs Day Since Launch
| time_band   |   orders |   avg_net_revenue |   avg_rider_cost |   avg_pkg_cost |   avg_night_store_cost |   cm_per_order |          total_cm |
|:------------|---------:|------------------:|-----------------:|---------------:|-----------------------:|---------------:|------------------:|
| night       |    29343 |            113.71 |            58    |              7 |                  70.23 |         -21.52 | -631513           |
| day         |   144383 |            138.99 |            34.81 |              7 |                   0    |          97.17 |       1.40303e+07 |
- **Interpretation:** Exact `cost_sheet.json` formula: `0.22 × (GMV − discount) + delivery_fee − rider_cost − ₹7 packaging − allocated ₹2,300 store-night cost`. All 896 store-nights (16 night-enabled stores × 56 nights) had ≥1 order (0 zero-order store-nights).
- **Caveat:** Does not yet subtract refunded GMV inside `net_revenue` (see M2 for refund-adjusted sensitivity).

### Q7. City with Most Negative Contribution Margin per Night Order
| city      |   night_orders |   cm_per_night_order |   total_night_cm |
|:----------|---------------:|---------------------:|-----------------:|
| Hyderabad |           5061 |               -52.14 |        -263896   |
| Gurugram  |           5239 |               -50.65 |        -265380   |
| Mumbai    |           8973 |                -9.41 |         -84421.6 |
| Bengaluru |          10070 |                -1.77 |         -17815.7 |
- **Interpretation:** Ranks all 4 cities from worst to best night contribution margin per order.
- **Implication:** Target city-level interventions (store consolidation, minimum order value, delivery fee policy, or night-window pause) to the worst performers rather than killing the entire program blindly.

### Q8. Night Repeat Rate Since Launch
|   night_customers |   repeat_customers |   repeat_rate_pct |
|------------------:|-------------------:|------------------:|
|              8968 |               7687 |             85.72 |
- **Interpretation:** Of all unique customers who placed at least one delivered night order during Weeks 9–16, **85.72%** came back for 2+ night orders.
- **Caveat:** Customers who first tried night orders in Week 16 had fewer days to repeat than Week 9 adopters (right-censoring).

### Q9. Refund Rate (% of GMV): Night vs Day Since Launch
**Linked to parent order (recommended, accurate):**
| time_band   |   gross_gmv |     refunded_gmv |   refunded_orders |   total_orders |   refund_rate_gmv_pct |   refund_rate_order_pct |
|:------------|------------:|-----------------:|------------------:|---------------:|----------------------:|------------------------:|
| night       | 1.39402e+07 | 378998           |              1357 |          29343 |                  2.72 |                    4.62 |
| day         | 8.30637e+07 |      1.50378e+06 |              4320 |         144383 |                  1.81 |                    2.99 |

**Sensitivity — naive refund timestamp (WRONG — shown only to quantify the +6h trap):**
| time_band   |   gross_gmv |   naive_refunded_gmv |   naive_refund_rate_pct |
|:------------|------------:|---------------------:|------------------------:|
| night       | 1.39402e+07 |     517113           |                    3.71 |
| day         | 8.30637e+07 |          1.37888e+06 |                    1.66 |
- **Critical insight:** Every `REFUNDED` row is timestamped **exactly +6.0 hours** after its parent `DELIVERED` order! Using the refund row's raw timestamp misclassifies evening-order refunds (18:00–21:59 IST + 6h = 00:00–03:59 IST) as night refunds and night-order refunds (+6h = 06:00–09:59 IST) as day refunds. Linking by `parent_order_id` produces the true operational refund rate.

### Q10. Duplicate Order Rows Removed
|   total_duplicate_rows_removed |   nontest_duplicates |   test_duplicates |
|-------------------------------:|---------------------:|------------------:|
|                           3702 |                 3685 |                17 |
- **Interpretation:** All 3,702 extra rows sharing an `order_id` (1,133 same-source exact + 2,569 cross-source UTC/IST and/or city-spelling duplicates) matched 100% across all normalised business fields. Breakdown: **3,685** non-test + **17** test duplicates.

### Q11. Raw Rows Stamped in UTC
|   raw_rows_total |   raw_utc_rows |   utc_share_pct |
|-----------------:|---------------:|----------------:|
|           340249 |         102224 |           30.04 |
- **Interpretation:** All `102,224` `legacy_pos` rows end in `Z` (UTC); all `238,025` `app` rows are timezone-naive IST. Converting `legacy_pos` to IST (`+05:30`) prevents shifting late-evening/early-morning orders by 5.5 hours.

### Q12. Free-Delivery Experiment Lift (Night Orders / Assigned User)
| experiment_group   |   assigned_users |   total_night_orders |   night_orders_per_user |   lift_pct_vs_control |
|:-------------------|-----------------:|---------------------:|------------------------:|----------------------:|
| free_delivery      |            21098 |                15754 |                  0.7467 |                 14.85 |
| control            |            20902 |                13589 |                  0.6501 |                  0    |
- **Interpretation:** Intent-to-treat (ITT) comparison over all 42,000 assigned users (21,098 `free_delivery` vs 20,902 `control`).
- **Implication:** **Volume lift alone does NOT justify rolling out free delivery** — see M4 for statistical significance, CIs, novelty effect, **and contribution impact per assigned user**!

*(Full SQL scripts live in [`sql/03_business_questions.sql`](../sql/03_business_questions.sql).)*
