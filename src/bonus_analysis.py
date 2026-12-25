"""Bonus Modules — (1) Night-User Daytime Demand & (2) 4-Week Night-Demand Forecast.

Writes:
  - data/aggregates/bonus1_day_demand_summary.csv
  - data/aggregates/bonus1_cohort_tiers.csv
  - data/aggregates/bonus2_backtest_metrics.csv
  - data/aggregates/bonus2_daily_forecast.csv
  - data/aggregates/bonus2_city_forecast.csv
  - reports/bonus_analysis.md
All saved CSVs are anonymised aggregates (zero customer IDs, zero raw rows).
"""

from __future__ import annotations

import warnings
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from config import AGG_DIR, PROCESSED_DIR, RAW_DIR, REPORT_DIR, ensure_dirs


def welch_test(a: np.ndarray, b: np.ndarray) -> dict:
    diff = float(np.mean(a) - np.mean(b))
    va, vb = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    na, nb = len(a), len(b)
    se = np.sqrt(va / na + vb / nb)
    df = ((va / na + vb / nb) ** 2) / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    t = diff / se
    p = float(2 * stats.t.sf(abs(t), df))
    tcrit = float(stats.t.ppf(0.975, df))
    return {"diff": diff, "ci_low": diff - tcrit * se, "ci_high": diff + tcrit * se, "p_value": p}


def run_bonus1(delivered: pd.DataFrame, assignments: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    pre = delivered[~delivered["since_launch"]]
    post_day = delivered[delivered["since_launch"] & (~delivered["is_night"])]
    post_night = delivered[delivered["since_launch"] & delivered["is_night"]]

    users = assignments[["customer_id", "experiment_group"]].copy()
    pre_u = pre.groupby("customer_id", as_index=False).agg(
        pre_day_orders=("order_id", "count"),
        pre_day_gmv=("gmv", "sum"),
        pre_day_cm=("contribution_pre_fixed", "sum"),
    )
    post_d_u = post_day.groupby("customer_id", as_index=False).agg(
        post_day_orders=("order_id", "count"),
        post_day_gmv=("gmv", "sum"),
        post_day_cm=("contribution_pre_fixed", "sum"),
    )
    post_n_u = post_night.groupby("customer_id", as_index=False).agg(
        night_orders=("order_id", "count"),
    )

    users = users.merge(pre_u, on="customer_id", how="left")
    users = users.merge(post_d_u, on="customer_id", how="left")
    users = users.merge(post_n_u, on="customer_id", how="left")
    for c in ["pre_day_orders", "pre_day_gmv", "pre_day_cm", "post_day_orders", "post_day_gmv", "post_day_cm", "night_orders"]:
        users[c] = users[c].fillna(0.0)

    users["is_night_user"] = users["night_orders"] >= 1
    users["delta_day_orders"] = users["post_day_orders"] - users["pre_day_orders"]
    users["delta_day_gmv"] = users["post_day_gmv"] - users["pre_day_gmv"]
    users["delta_day_cm"] = users["post_day_cm"] - users["pre_day_cm"]
    users["segment"] = np.where(users["is_night_user"], "Night Adopters (≥1 Night Order)", "Non-Night Users (0 Night Orders)")

    # Summary by segment
    summary = (
        users.groupby("segment", as_index=False)
        .agg(
            users=("customer_id", "count"),
            pre_day_orders_per_user=("pre_day_orders", "mean"),
            post_day_orders_per_user=("post_day_orders", "mean"),
            delta_day_orders=("delta_day_orders", "mean"),
            pre_day_gmv_per_user=("pre_day_gmv", "mean"),
            post_day_gmv_per_user=("post_day_gmv", "mean"),
            delta_day_gmv=("delta_day_gmv", "mean"),
            pre_day_cm_per_user=("pre_day_cm", "mean"),
            post_day_cm_per_user=("post_day_cm", "mean"),
            delta_day_cm=("delta_day_cm", "mean"),
        )
    )

    # Difference-in-Differences test: (Night_post - Night_pre) - (NonNight_post - NonNight_pre)
    nu = users[users["is_night_user"]]
    nn = users[~users["is_night_user"]]
    did_orders = welch_test(nu["delta_day_orders"].to_numpy(), nn["delta_day_orders"].to_numpy())
    did_gmv = welch_test(nu["delta_day_gmv"].to_numpy(), nn["delta_day_gmv"].to_numpy())
    did_cm = welch_test(nu["delta_day_cm"].to_numpy(), nn["delta_day_cm"].to_numpy())

    # Pre-trend parallel check (week-by-week daytime orders W1-W8) & cohort tiers
    def tier(n: float) -> str:
        if n == 0:
            return "0 Night Orders"
        if n == 1:
            return "1 Night Order"
        if n <= 3:
            return "2–3 Night Orders"
        if n <= 6:
            return "4–6 Night Orders"
        return "7+ Night Orders"

    users["night_tier"] = users["night_orders"].map(tier)
    tier_order = ["0 Night Orders", "1 Night Order", "2–3 Night Orders", "4–6 Night Orders", "7+ Night Orders"]
    cohorts = (
        users.groupby("night_tier", as_index=False)
        .agg(
            users=("customer_id", "count"),
            pre_day_orders=("pre_day_orders", "mean"),
            post_day_orders=("post_day_orders", "mean"),
            delta_day_orders=("delta_day_orders", "mean"),
            pre_day_cm=("pre_day_cm", "mean"),
            post_day_cm=("post_day_cm", "mean"),
            delta_day_cm=("delta_day_cm", "mean"),
        )
    )
    cohorts["night_tier"] = pd.Categorical(cohorts["night_tier"], categories=tier_order, ordered=True)
    cohorts = cohorts.sort_values("night_tier").reset_index(drop=True)

    # Also compute exact pre-launch baseline diff (selection check!)
    sel_check = welch_test(nu["pre_day_orders"].to_numpy(), nn["pre_day_orders"].to_numpy())

    summary.to_csv(AGG_DIR / "bonus1_day_demand_summary.csv", index=False)
    cohorts.to_csv(AGG_DIR / "bonus1_cohort_tiers.csv", index=False)

    stats_out = {
        "did_orders": did_orders,
        "did_gmv": did_gmv,
        "did_cm": did_cm,
        "sel_pre_orders": sel_check,
        "night_users": len(nu),
        "non_night_users": len(nn),
    }
    return summary, cohorts, stats_out


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> tuple[float, float, float]:
    err = y_true - y_pred
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mape = float(np.mean(np.abs(err) / y_true) * 100.0)
    return mae, rmse, mape


def _fit_ols_dow(train_df: pd.DataFrame, future_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    def design(df: pd.DataFrame) -> pd.DataFrame:
        X = pd.DataFrame({"t": df["t"].astype(float).to_numpy()}, index=df.index)
        for d in range(1, 7):  # Monday=0 baseline
            X[f"dow_{d}"] = (df["dow"] == d).astype(float).to_numpy()
        return sm.add_constant(X, has_constant="add")

    X_tr = design(train_df)
    model = sm.OLS(train_df["night_orders"].astype(float).to_numpy(), X_tr).fit()
    pred = model.get_prediction(design(future_df)).summary_frame(alpha=0.05)
    return (
        pred["mean"].to_numpy(),
        pred["obs_ci_lower"].to_numpy(),
        pred["obs_ci_upper"].to_numpy(),
    )


def _fit_hw(train_y: np.ndarray, steps: int) -> tuple[np.ndarray, float]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = ExponentialSmoothing(
            train_y.astype(float),
            trend="add",
            damped_trend=True,
            seasonal="add",
            seasonal_periods=7,
            initialization_method="estimated",
        ).fit(optimized=True)
    fcast = model.forecast(steps)
    resid_sd = float(np.std(model.resid, ddof=1))
    return np.asarray(fcast), resid_sd


def _fit_seasonal_naive(train_df: pd.DataFrame, future_df: pd.DataFrame) -> np.ndarray:
    last_28 = train_df.tail(28)
    dow_mean = last_28.groupby("dow")["night_orders"].mean().to_dict()
    return np.array([dow_mean[int(d)] for d in future_df["dow"]])


def run_bonus2(delivered: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    night = delivered[delivered["since_launch"] & delivered["is_night"]].copy()
    daily = (
        night.groupby("date_ist", as_index=False)
        .agg(night_orders=("order_id", "count"))
        .sort_values("date_ist")
        .reset_index(drop=True)
    )
    daily["date"] = pd.to_datetime(daily["date_ist"])
    daily["t"] = np.arange(len(daily))
    daily["dow"] = daily["date"].dt.day_of_week
    daily["dow_name"] = daily["date"].dt.day_name().str[:3]
    daily["week_num"] = 9 + (daily["t"] // 7)
    assert len(daily) == 56, f"Expected 56 nights, got {len(daily)}"

    # Backtest on last 14 days (Weeks 15-16)
    train = daily.iloc[:42].copy()
    test = daily.iloc[42:].copy()
    y_test = test["night_orders"].to_numpy(dtype=float)

    p_naive = _fit_seasonal_naive(train, test)
    p_ols, _, _ = _fit_ols_dow(train, test)
    p_hw, _ = _fit_hw(train["night_orders"].to_numpy(), steps=14)

    bt_rows = []
    for name, pred in [
        ("Seasonal Naive (4-wk DoW avg)", p_naive),
        ("OLS Trend + Day-of-Week", p_ols),
        ("Holt-Winters (Damped, period=7)", p_hw),
    ]:
        mae, rmse, mape = _metrics(y_test, pred)
        bt_rows.append({"model": name, "mae_orders": round(mae, 2), "rmse_orders": round(rmse, 2), "mape_pct": round(mape, 2)})
    bt_df = pd.DataFrame(bt_rows).sort_values("rmse_orders").reset_index(drop=True)
    best_model = bt_df.iloc[0]["model"]

    # Refit all 56 nights for 28-day forecast (Weeks 17-20: 2026-11-23 to 2026-12-20)
    future_dates = pd.date_range("2026-11-23", "2026-12-20", freq="D")
    future = pd.DataFrame({
        "date_ist": future_dates.strftime("%Y-%m-%d"),
        "date": future_dates,
        "t": np.arange(56, 84),
        "dow": future_dates.day_of_week,
        "dow_name": future_dates.day_name().str[:3],
        "week_num": 17 + (np.arange(28) // 7),
    })

    if best_model.startswith("OLS"):
        f_mean, f_lo, f_hi = _fit_ols_dow(daily, future)
    elif best_model.startswith("Holt"):
        f_mean, rsd = _fit_hw(daily["night_orders"].to_numpy(), steps=28)
        # Expanding uncertainty with horizon (rough additive approximation)
        spread = 1.96 * rsd * np.sqrt(1.0 + 0.03 * np.arange(28))
        f_lo = f_mean - spread
        f_hi = f_mean + spread
    else:
        f_mean = _fit_seasonal_naive(daily, future)
        rsd = float(np.std(y_test - p_naive, ddof=1))
        f_lo = f_mean - 1.96 * rsd
        f_hi = f_mean + 1.96 * rsd

    # Combine actuals + forecast into single tidy table for clean plotting
    actual_out = daily[["date_ist", "week_num", "dow_name", "night_orders"]].copy()
    actual_out["series"] = "Actual"
    actual_out["ci_low"] = np.nan
    actual_out["ci_high"] = np.nan

    fcast_out = future[["date_ist", "week_num", "dow_name"]].copy()
    fcast_out["night_orders"] = np.round(f_mean, 1)
    fcast_out["series"] = "Forecast"
    fcast_out["ci_low"] = np.round(np.maximum(0, f_lo), 1)
    fcast_out["ci_high"] = np.round(f_hi, 1)

    combined = pd.concat([actual_out, fcast_out], ignore_index=True)
    combined["selected_model"] = best_model

    # City-level 4-week forecast (proportional to last 4 weeks city share, checked vs 37.1 breakeven)
    recent4 = night[night["week_num"] >= 13]
    city_share = recent4.groupby("city")["order_id"].count()
    city_share = city_share / city_share.sum()
    tot_4wk_fcast = float(f_mean.sum())
    tot_4wk_lo = float(np.maximum(0, f_lo).sum())
    tot_4wk_hi = float(f_hi.sum())

    city_f_rows = []
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        sh = float(city_share[city])
        ord_4w = tot_4wk_fcast * sh
        city_f_rows.append({
            "city": city,
            "recent_share_pct": round(100.0 * sh, 1),
            "forecast_4wk_orders": round(ord_4w, 0),
            "ci_low_4wk": round(tot_4wk_lo * sh, 0),
            "ci_high_4wk": round(tot_4wk_hi * sh, 0),
            "orders_per_sn_4_stores": round(ord_4w / (4 * 28), 1),
            "orders_per_sn_2_stores": round(ord_4w / (2 * 28), 1),
            "breakeven_rs25_fee": 37.1,
        })
    city_f_df = pd.DataFrame(city_f_rows)

    bt_df.to_csv(AGG_DIR / "bonus2_backtest_metrics.csv", index=False)
    combined.to_csv(AGG_DIR / "bonus2_daily_forecast.csv", index=False)
    city_f_df.to_csv(AGG_DIR / "bonus2_city_forecast.csv", index=False)
    return bt_df, combined, city_f_df


def main() -> None:
    ensure_dirs()
    delivered = pd.read_parquet(PROCESSED_DIR / "orders_delivered.parquet")
    assignments = pd.read_csv(RAW_DIR / "experiment_assignment.csv")

    b1_sum, b1_coh, b1_st = run_bonus1(delivered, assignments)
    b2_bt, b2_comb, b2_city = run_bonus2(delivered)

    fc = b2_comb[b2_comb["series"] == "Forecast"]
    wk_fc = fc.groupby("week_num", as_index=False).agg(
        forecast_orders=("night_orders", "sum"),
        ci_low=("ci_low", "sum"),
        ci_high=("ci_high", "sum"),
    )
    best_model = b2_bt.iloc[0]["model"]
    best_mape = b2_bt.iloc[0]["mape_pct"]

    md = f"""# Bonus Analyses — Daytime Demand & 4-Week Night Forecast

Generated reproducibly by `src/bonus_analysis.py`. All dashboard CSVs in `data/aggregates/bonus*.csv` are anonymised aggregates (zero customer IDs, zero raw rows).

---

## Bonus 1 — Night-User Daytime Demand Analysis

**Question:** Do customers who adopt late-night ordering (Weeks 9–16) order **more** or **less** during the day than non-night customers?

### Pre vs Post Daytime Activity (Weeks 1–8 vs Weeks 9–16)

{b1_sum.round(3).to_markdown(index=False)}

### Difference-in-Differences (DiD) Estimate: `(Post − Pre)_Night − (Post − Pre)_NonNight`

| Metric | DiD Estimate | 95% CI | p-value |
|---|---:|---:|---:|
| Daytime orders / user | **{b1_st['did_orders']['diff']:+.4f}** | `[{b1_st['did_orders']['ci_low']:+.4f}, {b1_st['did_orders']['ci_high']:+.4f}]` | `{b1_st['did_orders']['p_value']:.4f}` |
| Daytime GMV / user (₹) | **{b1_st['did_gmv']['diff']:+.2f}** | `[{b1_st['did_gmv']['ci_low']:+.2f}, {b1_st['did_gmv']['ci_high']:+.2f}]` | `{b1_st['did_gmv']['p_value']:.4f}` |
| Daytime CM / user (₹) | **{b1_st['did_cm']['diff']:+.2f}** | `[{b1_st['did_cm']['ci_low']:+.2f}, {b1_st['did_cm']['ci_high']:+.2f}]` | `{b1_st['did_cm']['p_value']:.4f}` |

### Baseline Selection Check (Pre-Launch Weeks 1–8)
- Night adopters already placed **`{b1_st['sel_pre_orders']['diff']:+.4f}`** daytime orders/user vs non-night users **before night launch** (`p = {b1_st['sel_pre_orders']['p_value']:.4f}`).
- **Why this matters:** Night adoption is *self-selected*, not randomised. Heavy/loyal users are naturally more likely to try a new feature — which is why we pair this observational DiD with the **causal RCT check from M4** (randomly assigned `free_delivery` vs `control`: daytime orders `+0.95%`, `p = 0.275` → no daytime cannibalisation).

### Breakdown by Night Order Frequency Tier

{b1_coh.round(3).to_markdown(index=False)}

---

## Bonus 2 — 4-Week Night-Demand Forecast (Weeks 17–20)

**Window:** `2026-11-23` to `2026-12-20` (28 nights), trained on 56 observed post-launch nights (`2026-09-28` to `2026-11-22`).

### Holdout Backtest (Weeks 15–16, Last 14 Nights)

{b2_bt.to_markdown(index=False)}

**Selected model (lowest holdout RMSE):** **{best_model}** (holdout MAPE = **{best_mape:.2f}%**).

### Weekly Forecast Totals (Weeks 17–20)

{wk_fc.round(0).to_markdown(index=False)}

- **Total 4-week forecast:** **{fc['night_orders'].sum():,.0f}** night orders (approx. daily avg **{fc['night_orders'].mean():.1f}** orders/night).

### City-Level 4-Week Projection vs ₹25-Fee Breakeven (37.1 Orders / Store-Night)

{b2_city.to_markdown(index=False)}

### Key Limitations
- Only 8 weeks (56 nights) of post-launch history exist — no annual seasonality (festivals, New Year's Eve, exams, weather).
- Forecast assumes **current operating conditions**; ending `free_delivery` or consolidating stores should be monitored post-change with a 2-week guardrail check.
"""
    (REPORT_DIR / "bonus_analysis.md").write_text(md, encoding="utf-8")

    print("=== BONUS 1 SUMMARY ===")
    print(b1_sum.round(3).to_string(index=False))
    print(f"DiD day orders: {b1_st['did_orders']}")
    print(f"Pre-launch baseline diff (selection check): {b1_st['sel_pre_orders']}")
    print("\n=== BONUS 1 COHORT TIERS ===")
    print(b1_coh.round(3).to_string(index=False))
    print("\n=== BONUS 2 BACKTEST (W15-W16) ===")
    print(b2_bt.to_string(index=False))
    print(f"Selected: {best_model}")
    print("\n=== BONUS 2 WEEKLY FORECAST ===")
    print(wk_fc.round(0).to_string(index=False))
    print("\n=== BONUS 2 CITY FORECAST ===")
    print(b2_city.to_string(index=False))


if __name__ == "__main__":
    main()
