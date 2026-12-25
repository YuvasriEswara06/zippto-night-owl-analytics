# Zippto Night Owl — Are Late-Night Orders Making or Losing Money?

**Live Dashboard:** [zippto-night-owl-analytics.streamlit.app](https://zippto-night-owl-analytics-yyscgjdqtwcxmgyrrj8sqx.streamlit.app/)

An end-to-end, CFO-ready analytics project evaluating the unit economics, operational reliability, customer retention, free-delivery experiment, daytime demand impact, and 4-week forecast for a food-delivery platform's late-night channel (**00:00–04:00 IST**, Weeks 9–16).

---

## Executive Summary

**Verdict: Late-night orders are currently losing ₹21.52/order (−₹6.32 L over 8 weeks; −₹41.0 L/yr) — but the channel is structurally fixable and worth keeping.**

| Finding | Key Metric | Business Meaning |
|---|---|---|
| Variable economics | **+₹48.71 / order** pre-fixed (`+₹61.99` in control) | Every order covers its ₹58 rider + ₹7 packaging cost |
| Fixed-cost drag | **−₹70.23 / order** (`₹2,300` per store-night) | Only **1 / 16** stores (`SBEN01`) and **15.7%** of store-nights break even |
| Demand & stickiness | **16.89%** night share · **85.72%** repeat rate | Real, sticky, **incremental** demand (no daytime cannibalisation) |
| Worst cities | **Hyderabad (−₹52.14)** & **Gurugram (−₹50.65)** | Operating at ~23 orders/store-night vs **37.1 breakeven** (`₹25` fee) |
| Free-delivery RCT | **+14.85%** avg lift → **−0.03%** by Week 16 | **Novelty decay** (`−4.26 pp/wk`, `p = 0.002`) + **−30.96%** CM/user |
| Turnaround plan | End ₹0 fee + consolidate GUR/HYD (4→2 stores) | Projected **+₹1.39 L / 8 wks** (**+₹50.1 L / yr swing**) |
| 4-week forecast | **14,158** night orders (W17–W20, `3.12%` MAPE) | Holt-Winters confirms GUR/HYD need 2 stores each to stay profitable |

---

## Repository Structure

```text
zippto-night-owl/
├── .streamlit/
│   └── config.toml                 # Royal Blue executive Streamlit theme
├── dashboard/
│   └── app.py                      # M5 + Bonus: 6-tab interactive Streamlit + Plotly app
├── data/
│   ├── raw/                        # Immutable raw CSV/JSON dataset (gitignored)
│   ├── processed/                  # Cleaned Parquet + SQLite DB (gitignored)
│   └── aggregates/                 # Anonymised summary CSVs only (zero PII, zero raw rows)
├── docs/
│   └── data_inventory.md           # Initial raw dataset reconnaissance
├── reports/
│   ├── m1_initial_audit.md         # Historical M1 audit
│   ├── m1_anomaly_investigation.md # Historical M1 anomaly breakdown
│   ├── m1_duplicate_validation.md  # Historical M1 duplicate validation
│   ├── m1_manual_review.md         # Proof that all 1,794 conflicts were city variants
│   ├── m1_data_quality_report.md   # Final M1 cleaning & audit trail report
│   ├── m2_unit_economics.md        # M2 unit economics + SQL vs Python check
│   ├── m3_business_questions.md    # M3 answers to all 12 business questions
│   ├── m4_experiment_readout.md    # M4 RCT readout (SRM, balance, novelty, HTE)
│   ├── m6_cfo_memo.md              # M6 one-page CFO memorandum
│   ├── m7_ai_judgment.md           # M7 honest AI judgment & validation report
│   └── bonus_analysis.md           # Bonus 1 (DiD daytime demand) & Bonus 2 (forecast)
├── sql/
│   ├── 02_unit_economics.sql       # Independent SQL unit economics queries
│   └── 03_business_questions.sql   # All 12 business questions in SQL
├── src/
│   ├── config.py                   # Shared paths, calendar constants & CITY_MAP
│   ├── clean_data.py               # M1 reproducible cleaning pipeline
│   ├── load_db.py                  # Loads SQLite DB (or PostgreSQL via .env)
│   ├── unit_economics.py           # M2 computation & SQL cross-validation
│   ├── business_questions.py       # M3 runner + pandas verification
│   ├── experiment_analysis.py      # M4 statistical experiment analysis
│   ├── build_aggregates.py         # Generates anonymised rollups for dashboard
│   ├── bonus_analysis.py           # Bonus 1 (DiD) & Bonus 2 (Holt-Winters forecast)
│   ├── ask_data.py                 # Bonus 3 zero-API-key deterministic Ask-the-Data engine
│   └── (audit_data_quality.py, investigate_anomalies.py,
│        validate_duplicate_pairs.py, manual_inspection.py, inspect_data.py)
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## Dashboard Tabs (Royal Blue Executive Edition)

1. **Executive Overview:** 4 KPI cards, Night vs Day table, Hourly Order Demand, Hourly Contribution (`Blue ≥ ₹0 / Red < ₹0` + Pre-Fixed line), and Deep-Dive dropdown (*P&L Waterfall / On-Time SLA Trap / Refund Rate*).
2. **Cities, Stores & Turnaround:** Night-density KPIs, City & 16-Store charts, Diagnostic dropdown (*Breakeven Threshold / Store-Night Histogram*), and interactive **CFO Turnaround Simulator** with Before-vs-After chart.
3. **Experiment Readout:** SRM & balance summary, Weekly Novelty Decay (`W9 +36.6% → W16 −0.03%`, 95% CI), Weekly CM Loss/user, City lift vs profit dropdown.
4. **Data Quality & Q1–Q12:** Topic-filterable Q1–Q12 table, M1 Cleaning Funnel, and `+6.0h` Refund Lag impact chart (`2.72%` vs `3.71%`).
5. **Bonus: Demand & Forecast:** DiD daytime demand analysis (`−0.053`, `p = 0.089`) and 4-week Holt-Winters forecast (`3.12%` MAPE) vs `37.1` breakeven.
6. **Ask the Data:** Zero-API-key, deterministic chat interface grounded strictly in verified rollup tables (zero hallucination, zero key expiry risk).

---

## Reproducing From Scratch

```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Place raw dataset under data/raw/1797833337810-zippto_night_owl_v1.1/

# 3. Run full end-to-end pipeline
python src\clean_data.py
python src\load_db.py                  # SQLite (add --target postgres with .env)
python src\unit_economics.py
python src\business_questions.py
python src\experiment_analysis.py
python src\build_aggregates.py
python src\bonus_analysis.py

# 4. Launch dashboard locally
streamlit run dashboard\app.py
```

---

## Key Analytical Safeguards

- **Mixed timezones:** `102,224` `legacy_pos` rows are UTC (`Z`); `238,025` `app` rows are IST-naive — normalised before night classification (`00:00–04:00 IST`).
- **Zero silent drops:** `3,702` duplicate rows (`3,685` non-test + `17` test) and `900` unique QA test orders are quarantined in `rejected_rows.parquet`.
- **+6.0h refund timestamp lag:** All `10,005` unique `REFUNDED` rows are logged exactly 6 hours after their parent `DELIVERED` order — attributed by `parent_order_id` to prevent inflating night refund rate from `2.72%` → `3.71%`.
- **Independent validation:** Headline M2 and M3 metrics match identically across SQL (`sql/`) and Python (`src/`).
- **Privacy:** `data/raw/` and `data/processed/` are gitignored; `data/aggregates/` contains zero customer IDs or raw order rows.
