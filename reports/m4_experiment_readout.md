# M4 — Free-Delivery Night Experiment Readout

**Design:** Customer-level randomised controlled trial (50/50 split) launched `2026-09-28` (Weeks 9–16, 56 days/nights).  
**Groups:** `free_delivery` (**21,098** users) vs `control` (**20,902** users) · Total assigned: **42,000**.  
**Analysis:** Intent-to-treat (ITT) on all 42,000 assigned users, Welch two-sample t-tests (robust to unequal variance), two-proportion z-tests, and Mann-Whitney U robustness check.

## 1. Randomisation & Integrity Checks (Trustworthiness)

- **Sample Ratio Mismatch (SRM):** `21,098` vs `20,902` (`50.23%` vs `49.77%`) → $\chi^2 = 0.915$, $p = 0.3389$. **PASS** (no SRM).
- **City Balance:** $\chi^2 = 2.406$, $p = 0.4925$. **PASS**.
| city      |   control |   free_delivery |
|:----------|----------:|----------------:|
| Bengaluru |     34.06 |           34.39 |
| Gurugram  |     18.17 |           17.67 |
| Hyderabad |     17.85 |           17.67 |
| Mumbai    |     29.92 |           30.27 |

- **Pre-Launch Covariate Balance (Weeks 1–8):**
| metric                           |   free_delivery |   control |    diff |     smd |   p_value |
|:---------------------------------|----------------:|----------:|--------:|--------:|----------:|
| Signup tenure (days at launch)   |         253.617 |   256.569 |  -2.952 | -0.0255 |    0.0088 |
| Pre-launch orders / user (W1–W8) |           3.408 |     3.414 |  -0.007 | -0.0021 |    0.8257 |
| Pre-launch GMV / user (₹, W1–W8) |        1961.78  |  1972.91  | -11.131 | -0.0061 |    0.5337 |
| Pre-launch CM / user (₹, W1–W8)  |         331.398 |   333.569 |  -2.171 | -0.0068 |    0.4845 |

> **Validity verdict:** All standardised mean differences (SMD) are close to zero and all p-values are > 0.05 (unless noted). Randomisation looks clean — causal inference on post-launch ITT outcomes is defensible. *(0 pre-launch night orders in both arms.)*

- **Treatment delivery-fee check (compliance):**
  - `free_delivery` night order fee distribution: `{0.0: 15754}`
  - `control` night order fee distribution: `{25.0: 13589}`

## 2. Primary & Secondary ITT Outcomes (Per Assigned User, Weeks 9–16)

| metric                                    |   free_delivery |   control |     diff | ci_95                | lift_pct   | p_value   |
|:------------------------------------------|----------------:|----------:|---------:|:---------------------|:-----------|:----------|
| Night orders / user (PRIMARY — Q12)       |          0.7467 |    0.6501 |   0.0966 | [+0.0670, +0.1262]   | +14.85%    | <0.0001   |
| Night GMV / user (₹)                      |        355.086  |  308.514  |  46.5714 | [+32.0306, +61.1122] | +15.10%    | <0.0001   |
| Night delivery fee / user (₹)             |          0      |   16.2532 | -16.2532 | [-16.7474, -15.7591] | -100.00%   | <0.0001   |
| Night CM pre-fixed / user (₹)             |         27.8211 |   40.2984 | -12.4774 | [-14.1554, -10.7993] | -30.96%    | <0.0001   |
| Night CM post-fixed / user (₹)            |        -24.5768 |   -5.4058 | -19.1711 | [-20.5000, -17.8421] | +354.64%   | <0.0001   |
| Day orders / user (Cannibalisation check) |          3.4539 |    3.4213 |   0.0326 | [-0.0260, +0.0912]   | +0.95%     | 0.2752    |
| Day CM / user (₹)                         |        336.55   |  331.537  |   5.0124 | [-1.0687, +11.0934]  | +1.51%     | 0.1062    |
| Total orders / user (Day + Night)         |          4.2006 |    4.0714 |   0.1292 | [+0.0635, +0.1949]   | +3.17%     | 0.0001    |
| Total CM pre-fixed / user (₹)             |        364.371  |  371.836  |  -7.465  | [-13.7721, -1.1580]  | -2.01%     | 0.0204    |

- **Primary metric (Q12):** `free_delivery` placed **0.7467** night orders/user vs **0.6501** in `control` (**+14.85% lift**, diff = `+0.0966`, 95% CI `[+0.0670, +0.1262]`, Welch $p = <0.0001$, Mann-Whitney $p = 0.0160$).
- **Night Conversion (≥1 night order):** **21.53%** vs **21.18%** (**+0.35 pp**, 95% CI `[-0.43, +1.14] pp`, lift **+1.67%**, $p = 0.3773$).
- **Night Orders per Converter (conditional frequency):** **3.469** vs **3.070** (diff `+0.398`, 95% CI `[+0.329, +0.467]`, $p = <0.0001$).
- **Night Repeat Rate (≥2 orders, overall ITT):** **18.97%** vs **17.63%** (**+1.34 pp**, lift **+7.59%**, $p = 0.0004$).
- **Night Repeat Rate among Converters:** **88.11%** vs **83.26%** (**+4.85 pp**, $p = <0.0001$).
- **Cannibalisation check (Day orders/user):** `3.4539` vs `3.4213` (lift `+0.95%`, $p = 0.2752$).
- **Financial impact scaled to treatment arm (`21,098` users):** Incremental night orders ≈ **`+2,038`**; incremental night pre-fixed CM ≈ **`₹-263,248`**.

## 3. Order-Level Economics & Quality (Delivered Night Orders Only)

| metric                   |   free_delivery |   control |   diff | ci_95            | p_value   |
|:-------------------------|----------------:|----------:|-------:|:-----------------|:----------|
| AOV (GMV, ₹)             |          475.54 |    474.54 |   0.99 | [-4.19, +6.18]   | 0.7072    |
| Discount / order (₹)     |           10.73 |     10.97 |  -0.25 | [-0.80, +0.30]   | 0.3778    |
| Delivery fee / order (₹) |            0    |     25    | -25    | [-25.00, -25.00] | 1.0000    |
| Net revenue / order (₹)  |          102.26 |    126.99 | -24.73 | [-25.86, -23.59] | <0.0001   |
| CM pre-fixed / order (₹) |           37.26 |     61.99 | -24.73 | [-25.86, -23.59] | <0.0001   |
| Refund rate (order %)    |            4.68 |      4.56 |   0.13 | [-0.35, +0.61]   | 0.5984    |
| On-time delivery (%)     |           80.36 |     80.26 |   0.1  | [-0.81, +1.02]   | 0.8225    |

*(Note: conditional order-level comparisons are descriptive because treatment affects who converts.)*

## 4. Novelty Effect Check — Week-by-Week Lift (Weeks 9–16)

| week   |   week_num |   treat_orders_per_user |   ctrl_orders_per_user |    diff |   ci_low |   ci_high |   lift_pct | p_value   |   treat_cm_per_user |   ctrl_cm_per_user |   cm_diff_per_user |
|:-------|-----------:|------------------------:|-----------------------:|--------:|---------:|----------:|-----------:|:----------|--------------------:|-------------------:|-------------------:|
| W9     |          9 |                  0.1084 |                 0.0794 |  0.029  |   0.0222 |    0.0358 |      36.57 | <0.0001   |                3.97 |               4.74 |              -0.77 |
| W10    |         10 |                  0.1003 |                 0.0789 |  0.0214 |   0.0149 |    0.028  |      27.19 | <0.0001   |                3.84 |               5.01 |              -1.18 |
| W11    |         11 |                  0.0954 |                 0.0851 |  0.0103 |   0.0037 |    0.0169 |      12.05 | 0.0023    |                3.51 |               5.26 |              -1.76 |
| W12    |         12 |                  0.0904 |                 0.079  |  0.0114 |   0.0051 |    0.0177 |      14.42 | 0.0004    |                3.37 |               4.87 |              -1.5  |
| W13    |         13 |                  0.0883 |                 0.0801 |  0.0082 |   0.0019 |    0.0145 |      10.19 | 0.0112    |                3.31 |               4.96 |              -1.65 |
| W14    |         14 |                  0.0917 |                 0.0815 |  0.0102 |   0.0038 |    0.0166 |      12.51 | 0.0017    |                3.47 |               5.1  |              -1.63 |
| W15    |         15 |                  0.088  |                 0.0819 |  0.0061 |  -0.0003 |    0.0125 |       7.47 | 0.0620    |                3.22 |               5.05 |              -1.83 |
| W16    |         16 |                  0.0842 |                 0.0843 | -0      |  -0.0063 |    0.0063 |      -0.03 | 0.9940    |                3.14 |               5.31 |              -2.17 |

- **Early (W9–W10) lift:** **+31.90%** (diff `+0.0505` orders/user, $p = <0.0001$)
- **Late (W15–W16) lift:** **+3.67%** (diff `+0.0061` orders/user, $p = 0.2287$)
- **Linear trend in weekly % lift:** slope = **`-4.26 pp/week`** ($r = -0.902$, $p = 0.0022$).

## 5. Heterogeneous Treatment Effects by City

| city      |   users |   treat_orders_per_user |   ctrl_orders_per_user |   orders_lift_pct | orders_p   |   treat_cm_pre_fixed_per_user |   ctrl_cm_pre_fixed_per_user |   cm_diff_per_user | cm_p    |
|:----------|--------:|------------------------:|-----------------------:|------------------:|:-----------|------------------------------:|-----------------------------:|-------------------:|:--------|
| Bengaluru |   14374 |                  0.7359 |                 0.6646 |             10.74 | 0.0057     |                         28.24 |                        41.09 |             -12.85 | <0.0001 |
| Mumbai    |   12641 |                  0.7681 |                 0.6503 |             18.12 | <0.0001    |                         28.01 |                        40.27 |             -12.26 | <0.0001 |
| Gurugram  |    7527 |                  0.7654 |                 0.628  |             21.88 | 0.0001     |                         27.93 |                        38.35 |             -10.43 | <0.0001 |
| Hyderabad |    7458 |                  0.7124 |                 0.6449 |             10.47 | 0.0558     |                         26.58 |                        40.81 |             -14.23 | <0.0001 |

## 6. Business Decision & Caveats

- **Does the experiment support a rollout decision?** **DO NOT ROLL OUT** unconditionally — while free delivery significantly increases night order volume, check its net contribution per user below to see whether the lost delivery-fee revenue outweighs incremental margin.
- **Key caveat — fixed-cost leverage (SUTVA / cluster effect):** In a 50/50 user-level test, `free_delivery` waives delivery fee on all orders from *existing* night buyers (revenue dilution) while only shifting half the market. Even though the fixed night-store cost (`₹2,300/store-night`) is unchanged in the short run, rolling out free delivery to 100% of users doubles the *volume lift* only if incremental order margin beats the waived fee across *every* night order (including infra-marginal orders that would have happened anyway).
- **Night CM pre-fixed / user (`-30.96%`, $p = <0.0001$)** and **Total CM pre-fixed / user (`-2.01%`, $p = 0.0204$)** are the decisive CFO metrics.
