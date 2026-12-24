# M7 — AI Judgment, Validation & Human Ownership Report

This report honestly documents how AI tools assisted in building **Zippto Night Owl**, which outputs were independently cross-checked, real errors/pitfalls caught during execution, and where human analytical judgment determined the final recommendation.

---

## 1. Where AI Assisted

| Phase | How AI Assisted | Validation / Guardrail Applied |
|---|---|---|
| Repository takeover & M1 audit | Audited all scripts, raw files, git history, and data quality reports | Verified raw counts directly against `orders.csv` (`340,249` rows) and `cost_sheet.json` |
| M1 cleaning pipeline (`src/clean_data.py`) | Built vectorised timestamp normalisation, city mapping, deduplication, and refund linkage | Automated `assert` checks (zero unmapped cities, zero duplicate IDs, exact store-night cost conservation = `₹2,060,800.00`) |
| M2 unit economics (`src/unit_economics.py`, `sql/02_unit_economics.sql`) | Generated parallel SQL and Python implementations from base columns | Cross-checked SQL vs Python totals: **exact match** (`diff_orders = 0`, `diff_net_rev = 0.0`, `diff_total_cm = 0.0`) |
| M3 12 business questions | Authored 12 CTE-based SQL queries + independent pandas checks | Every headline metric verified in both SQLite SQL and pandas; edge cases (`Q9`, `Q10`, `Q11`) explicitly documented |
| M4 experiment readout | Built Welch t-tests, SRM chi-square, balance table, weekly novelty regression, city HTE | Confirmed SRM pass ($p = 0.339$), Mann-Whitney robustness check ($p < 0.0001$), and delivery fee compliance (`₹0` vs `₹25`) |
| M5 dashboard (`dashboard/app.py`) | Built Streamlit + Plotly dashboard with anonymised aggregates | Tested headless via Streamlit `AppTest` + manual filter verification |
| M6 CFO memo | Structured executive narrative, turnaround table, and risk register | Every single number traced to verified Python/SQL output; zero fabricated estimates |

---

## 2. Real Errors & Misleading Outputs Caught (No Fabrications)

### Case A — Misleading column name & premature "manual review" classification (`src/validate_duplicate_pairs.py`)
- **What went wrong:** In the existing M1 script (authored before takeover), the normalised timestamp column was named **`created_at_ist`**, yet the code stored **UTC** values inside it (`app_times.dt.tz_convert("UTC")`). Additionally, duplicate pairs were compared *before* standardising city names (`BLR`, `Bangalore`, `bengaluru `), causing **1,794 duplicate pairs** to be flagged as `requires_manual_review`.
- **How we caught it:** During the takeover audit, reading the script line-by-line exposed the UTC/IST naming mismatch, and running `src/manual_inspection.py` revealed:
  - `city` differed in **1,794 / 1,794** pairs (100% spelling/casing drift).
  - `source_system` and raw `created_at` differed in **772** pairs (cross-source format before IST conversion).
  - **Zero** pairs differed in GMV, discount, delivery fee, status, customer, store, or rider.
- **How we fixed it:** Renamed the column to `created_at_utc` in `src/validate_duplicate_pairs.py` and built `src/clean_data.py` to standardise **both** city spellings and IST timestamps *before* deduplicating — confirming 100% of all 3,702 duplicate extra rows matched across all business fields.

### Case B — PowerShell syntax artifact inside `.gitignore`
- **What went wrong:** The existing `.gitignore` literally contained PowerShell here-string wrapper lines (`@"` on line 1 and `"@ | Set-Content .gitignore` on the last line), risking ignored-file rule failures.
- **How we caught it:** Direct file inspection during Step 1 repo audit.
- **How we fixed it:** Rewrote `.gitignore` cleanly without wrapper text, keeping `data/raw/`, `data/processed/`, `.venv/`, and `.env` properly ignored.

### Case C — Shell command chaining bug (`&&` in Windows PowerShell 5.1)
- **What went wrong:** One shell verification command used bash-style `&&` chaining in PowerShell 5.1, producing a parser error.
- **How we caught it:** Immediate command failure (`InvalidEndOfLine`).
- **How we fixed it:** Re-ran using PowerShell `;` and `$LASTEXITCODE` checking.

### Case D — Subtle Analytical Trap Caught & Prevented: The +6.0h Refund Timestamp Lag
- **What would go wrong with a naive AI/SQL query:** Writing `SELECT time_band, SUM(-gmv) FROM orders_all_clean WHERE status='REFUNDED' GROUP BY time_band` buckets refund rows by their **logged timestamp**, which is **exactly +6.00 hours after** the parent order (`min = 6.0h, max = 6.0h, std = 0.0h`).
- **Quantified impact if missed:**
  - Night refund rate gets **inflated from `2.72%` → `3.71%`** (+0.99 pp, a **+36% relative error**!).
  - Day refund rate gets **understated from `1.81%` → `1.66%`**.
  - Late-night `2026-11-22` orders spill refund timestamps into `2026-11-23 00:00–05:03 IST`, creating a phantom 57th day!
- **How we fixed it:** Joined all 10,005 unique `REFUNDED` rows (`<order_id>-R`) back to their parent `DELIVERED` order and attributed refunds to the parent order's IST timestamp, city, store, and launch period.

### Case E — M5 Grouped-Bar Label Mismatch (`dashboard/app.py`)
- **What went wrong:** When replacing `"00–03 IST"` with the clearer clock label `"00:00–04:00 IST"` in the refund-lag comparison chart, the first edit call updated only the first bar series (`True (Parent-Linked)`) and missed the second bar series (`Naive (+6h Logged Time)`), which would have un-paired the grouped bars into four separate categories.
- **How we caught it:** Reading lines 900–976 of `dashboard/app.py` immediately after the edit spotted the mismatched x-axis labels.
- **How we fixed it:** Updated the second bar series (and both info hints) to exact matching `"00:00–04:00 IST"` / `"04:00–24:00 IST"` labels, then re-verified with `AppTest` (13 charts, 0 exceptions).

---

## 3. Decisions Requiring Human / Analyst Judgment

1. **Rejecting a statistically significant "winner" (`+14.85%` lift, $p < 0.0001$):** A purely metric-driven read approves `free_delivery`. Human product judgment required checking **two** deeper dimensions: (a) week-by-week **novelty decay** (`+36.6%` W9 → `−0.03%` W16) and (b) **contribution margin per user** (`−30.96%`, `₹−2.63L` destroyed).
2. **Interpreting a statistically significant imbalance check (`signup_tenure`, $p = 0.0088$):** With `N = 42,000`, a tiny **2.95-day difference** (`253.6` vs `256.6` days) clears `p < 0.05`. Judgment: `|SMD| = 0.0255 << 0.10`, and all behavioral pre-launch metrics are balanced (`p = 0.48–0.83`), so this does not invalidate randomisation.
3. **Separating variable margin from fixed-cost absorption:** Instead of shutting down night delivery because total CM is `₹−21.52/order`, recognising `+₹48.71/order` pre-fixed margin (and `+₹61.99` in control) turns a "shut it down" recommendation into a **consolidation + pricing turnaround** worth `+₹50.1L/year`.
4. **Operational caveats before acting on Scenario B/C:** Mathematical consolidation ignores real-world delivery-radius and rider-capacity risks — therefore the CFO memo recommends a **2-week pilot in Hyderabad first**, not an immediate network-wide shutdown.
5. **Data privacy & Git hygiene:** Kept raw CSVs and processed row-level files out of Git; generated anonymised aggregate CSVs (`data/aggregates/`) containing zero customer IDs or individual orders for dashboard hosting.
