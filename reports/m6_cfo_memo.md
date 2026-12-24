# MEMORANDUM — Zippto Night Owl: Fix Economics, Don't Kill the Channel

**To:** Chief Financial Officer, Zippto  
**From:** Analytics Team  
**Date:** 23 December 2026  
**Subject:** Late-Night Delivery (00:00–04:00 IST) Profitability Assessment & Action Plan  
**Evidence Base:** 16 weeks cleaned data (`316,981` delivered orders; Weeks 9–16 post-launch = `173,726` total / `29,343` night orders; `42,000`-user RCT).

---

## Executive Verdict

**Late-night orders are currently losing ₹21.52 per order (−₹6.32 lakh over 8 weeks; −₹41.0 lakh annualised) — but the business is structurally fixable and worth keeping.**

Variable unit economics are healthy (**+₹48.71/order pre-fixed**), and demand is sticky (**16.89% of post-launch orders; 85.72% customer repeat rate**). Losses are caused by **two controllable decisions**, not weak unit economics:
1. **Unabsorbed fixed store-night costs (`₹2,300/store-night`):** Low-density stores in Hyderabad (`22.6` orders/store-night) and Gurugram (`23.4`) operate at roughly half the **46–48 orders/store-night breakeven** threshold (at blended fees) or **37 orders/store-night** (at `₹25` fee).
2. **Free-delivery subsidy (`₹25` waived fee):** The treatment arm raised 8-week average volume by **+14.85%** ($p < 0.0001$), **but the lift was a novelty effect that decayed from +36.6% (W9) to −0.03% (W16)** while cutting night contribution per user by **−30.96%** (**−₹2.63L** lost over 8 weeks on half the user base).

---

## Where We Make vs Lose Money (Weeks 9–16, IST)

| City | Active Night Stores | Night Orders | Orders / Store-Night | Blended CM / Order | 8-Wk Total CM | Control CM / Order (`₹25` Fee) | Breakeven Orders / SN (`₹25` Fee) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 4 | 10,070 | 45.0 | **₹−1.77** | ₹−17,816 | +₹61.83 pre-fixed | 37.2 |
| **Mumbai** | 4 | 8,973 | 40.1 | **₹−9.41** | ₹−84,422 | +₹61.93 pre-fixed | 37.1 |
| **Gurugram** | 4 | 5,239 | 23.4 | **₹−50.65** | ₹−265,380 | +₹61.08 pre-fixed | 37.7 |
| **Hyderabad** | 4 | 5,061 | 22.6 | **₹−52.14** | ₹−263,896 | +₹63.28 pre-fixed | 36.4 |
| **Total Night** | **16** | **29,343** | **32.7** | **₹−21.52** | **₹−631,513** | **+₹61.99 pre-fixed** | **37.1** |
| *Benchmark: Day* | *28* | *144,383* | *—* | ***₹+97.17*** | *+₹1.40 Cr* | *—* | *—* |

- Only **1 of 16 night-enabled stores (`SBEN01`, ₹+0.25/order)** and **141 of 896 store-nights (15.7%)** broke even under the blended experiment fee.
- **Refund drag:** Night refund rate is **2.72% of GMV** (1.5× day's **1.81%**). Including lost 22% goods margin on refunds worsens night CM by ₹2.84/order (to **₹−24.36/order**); full unrecoverable refund hit would be **₹−34.44/order**.
- **SLA caveat:** Night on-time rate (**80.31%**) exceeds day (**66.58%**) only because the promised SLA is **15 min vs 10 min** (actual avg delivery: **12.5 min** night vs **9.1 min** day).

---

## Recommended Action Plan

1. **End the free-delivery waiver immediately; restore the ₹25 night delivery fee for 100% of users.**
   - *Evidence:* Weekly lift decayed steadily (`−4.26 pp/week`, $p = 0.0022$) from `+36.6%` (W9) to **`−0.03%` (W16, $p = 0.994$)**. Waiving ₹25 diluted `₹24.73/order` in contribution and destroyed `₹263,248` across treatment users over 8 weeks.
2. **Consolidate night-enabled stores in low-density cities (Hyderabad & Gurugram: 4 → 2 stores each).**
   - *Evidence:* Halving store-nights doubles volume per active store from ~21–23 to **~43 orders/store-night**, clearing the **37-order breakeven** at ₹25 fee.
   - *Optional Phase 2:* Trim Mumbai from **4 → 3 stores** (48.4 orders/store-night, clearing breakeven cleanly with **+₹1.17L** 8-week CM instead of −₹11K).
3. **Audit `NIGHT15` promotions (`5,317` night orders; avg discount ₹59.82; ₹70K direct goods-margin cost).**
   - Move to a **minimum order value (MOV) threshold** (e.g., ₹550+ vs current night AOV ₹475) or cap night promos to raise goods margin per delivery.
4. **Target night refund drivers (2.72% vs 1.81% day).**
   - Investigate item availability, packaging, and late-tail (>15 min) orders — reducing night refunds to day parity saves ~₹28K in gross-margin leakage per 8 weeks (more if full cash refunds are borne).

### Projected Financial Impact (8-Week & Annualised, Modelled from Control-Arm Economics)

| Scenario | Active Night Stores | Fee Policy | Projected 8-Wk CM | Annualised Run-Rate | Swing vs Status Quo |
|---|---:|---|---:|---:|---:|
| Status Quo (actual W9–W16) | 16 | 50% ₹0 / 50% ₹25 | **₹−6.32 L** | **₹−41.0 L / yr** | — |
| A: End free delivery only | 16 | 100% ₹25 | ₹−3.76 L | ₹−24.5 L / yr | +₹16.6 L / yr |
| **B: ₹25 fee + GUR/HYD 4→2 stores** | **12** | **100% ₹25** | **+₹1.39 L** | **+₹9.0 L / yr** | **+₹50.1 L / yr** |
| **C: B + Mumbai 4→3 stores** | **11** | **100% ₹25** | **+₹2.68 L** | **+₹17.4 L / yr** | **+₹58.4 L / yr** |

---

## Key Risks, Limitations & Next Experiment

- **Consolidation SLA risk:** Doubling orders per store in Hyderabad/Gurugram could increase delivery time past the 15-min SLA and lift refunds. **Mitigation:** Pilot 4→2 consolidation for 2 weeks in **one** city (Hyderabad) with live SLA/refund guardrails before rolling out to Gurugram/Mumbai.
- **No cannibalisation observed:** Free delivery did **not** cannibalise daytime orders (`+0.95%`, $p = 0.275$). However, ending free delivery should still be monitored for unexpected retention dip beyond W16.
- **Unmodelled costs:** Corporate overhead, marketing/CAC, and store-consolidation rider repositioning costs are outside `cost_sheet.json`. Refund-adjusted net margins reduce Scenario B by ~₹0.75L per 8 weeks if goods are lost margin only.
- **Recommended next test:** A/B test a **free-delivery threshold (`₹0 fee on orders ≥ ₹600`)** at the 12 consolidated stores to lift AOV above the current ₹475 without subsidising small baskets.
