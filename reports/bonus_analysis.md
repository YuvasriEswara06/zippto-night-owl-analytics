# Bonus Analyses — Daytime Demand & 4-Week Night Forecast

Generated reproducibly by `src/bonus_analysis.py`. All dashboard CSVs in `data/aggregates/bonus*.csv` are anonymised aggregates (zero customer IDs, zero raw rows).

---

## Bonus 1 — Night-User Daytime Demand Analysis

**Question:** Do customers who adopt late-night ordering (Weeks 9–16) order **more** or **less** during the day than non-night customers?

### Pre vs Post Daytime Activity (Weeks 1–8 vs Weeks 9–16)

| segment                          |   users |   pre_day_orders_per_user |   post_day_orders_per_user |   delta_day_orders |   pre_day_gmv_per_user |   post_day_gmv_per_user |   delta_day_gmv |   pre_day_cm_per_user |   post_day_cm_per_user |   delta_day_cm |
|:---------------------------------|--------:|--------------------------:|---------------------------:|-------------------:|-----------------------:|------------------------:|----------------:|----------------------:|-----------------------:|---------------:|
| Night Adopters (≥1 Night Order)  |    8968 |                     3.454 |                      3.439 |             -0.015 |                1991.08 |                 1976.55 |         -14.534 |               336.187 |                333.882 |         -2.305 |
| Non-Night Users (0 Night Orders) |   33032 |                     3.399 |                      3.437 |              0.038 |                1960.87 |                 1978.02 |          17.153 |               331.472 |                334.102 |          2.63  |

### Difference-in-Differences (DiD) Estimate: `(Post − Pre)_Night − (Post − Pre)_NonNight`

| Metric | DiD Estimate | 95% CI | p-value |
|---|---:|---:|---:|
| Daytime orders / user | **-0.0530** | `[-0.1141, +0.0081]` | `0.0889` |
| Daytime GMV / user (₹) | **-31.69** | `[-70.57, +7.20]` | `0.1102` |
| Daytime CM / user (₹) | **-4.93** | `[-11.90, +2.03]` | `0.1652` |

### Baseline Selection Check (Pre-Launch Weeks 1–8)
- Night adopters already placed **`+0.0548`** daytime orders/user vs non-night users **before night launch** (`p = 0.1302`).
- **Why this matters:** Night adoption is *self-selected*, not randomised. Heavy/loyal users are naturally more likely to try a new feature — which is why we pair this observational DiD with the **causal RCT check from M4** (randomly assigned `free_delivery` vs `control`: daytime orders `+0.95%`, `p = 0.275` → no daytime cannibalisation).

### Breakdown by Night Order Frequency Tier

| night_tier       |   users |   pre_day_orders |   post_day_orders |   delta_day_orders |   pre_day_cm |   post_day_cm |   delta_day_cm |
|:-----------------|--------:|-----------------:|------------------:|-------------------:|-------------:|--------------:|---------------:|
| 0 Night Orders   |   33032 |            3.399 |             3.437 |              0.038 |      331.472 |       334.102 |          2.63  |
| 1 Night Order    |    1281 |            3.34  |             3.425 |              0.086 |      326.289 |       332.281 |          5.992 |
| 2–3 Night Orders |    4116 |            3.479 |             3.448 |             -0.031 |      338.115 |       334.184 |         -3.93  |
| 4–6 Night Orders |    3195 |            3.458 |             3.428 |             -0.03  |      337.269 |       333.975 |         -3.294 |
| 7+ Night Orders  |     376 |            3.535 |             3.484 |             -0.051 |      339.607 |       335.237 |         -4.37  |

---

## Bonus 2 — 4-Week Night-Demand Forecast (Weeks 17–20)

**Window:** `2026-11-23` to `2026-12-20` (28 nights), trained on 56 observed post-launch nights (`2026-09-28` to `2026-11-22`).

### Holdout Backtest (Weeks 15–16, Last 14 Nights)

| model                           |   mae_orders |   rmse_orders |   mape_pct |
|:--------------------------------|-------------:|--------------:|-----------:|
| Holt-Winters (Damped, period=7) |        15.49 |         20.27 |       3.12 |
| Seasonal Naive (4-wk DoW avg)   |        18.29 |         23.96 |       3.7  |
| OLS Trend + Day-of-Week         |        23.6  |         26.7  |       4.61 |

**Selected model (lowest holdout RMSE):** **Holt-Winters (Damped, period=7)** (holdout MAPE = **3.12%**).

### Weekly Forecast Totals (Weeks 17–20)

|   week_num |   forecast_orders |   ci_low |   ci_high |
|-----------:|------------------:|---------:|----------:|
|         17 |              3544 |     3221 |      3866 |
|         18 |              3540 |     3187 |      3892 |
|         19 |              3538 |     3158 |      3917 |
|         20 |              3536 |     3131 |      3941 |

- **Total 4-week forecast:** **14,157** night orders (approx. daily avg **505.6** orders/night).

### City-Level 4-Week Projection vs ₹25-Fee Breakeven (37.1 Orders / Store-Night)

| city      |   recent_share_pct |   forecast_4wk_orders |   ci_low_4wk |   ci_high_4wk |   orders_per_sn_4_stores |   orders_per_sn_2_stores |   breakeven_rs25_fee |
|:----------|-------------------:|----------------------:|-------------:|--------------:|-------------------------:|-------------------------:|---------------------:|
| Bengaluru |               33.9 |                  4802 |         4307 |          5298 |                     42.9 |                     85.8 |                 37.1 |
| Mumbai    |               30.9 |                  4380 |         3928 |          4832 |                     39.1 |                     78.2 |                 37.1 |
| Gurugram  |               18   |                  2545 |         2282 |          2807 |                     22.7 |                     45.4 |                 37.1 |
| Hyderabad |               17.2 |                  2430 |         2179 |          2680 |                     21.7 |                     43.4 |                 37.1 |

### Key Limitations
- Only 8 weeks (56 nights) of post-launch history exist — no annual seasonality (festivals, New Year's Eve, exams, weather).
- Forecast assumes **current operating conditions**; ending `free_delivery` or consolidating stores should be monitored post-change with a 2-week guardrail check.
