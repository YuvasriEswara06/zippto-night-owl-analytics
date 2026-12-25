"""Bonus 3 — Zero-API-Key, Deterministic Ask-the-Data Engine.

Answers natural-language business questions directly from verified aggregate
tables (zero LLM hallucination, zero API keys, guaranteed uptime on cloud).
"""

from __future__ import annotations

import re
import pandas as pd


CITY_ALIASES = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

SUGGESTED_QUESTIONS = [
    "Are night orders making or losing money?",
    "Which city loses the most money at night?",
    "Should we roll out free delivery at night?",
    "What is the 4-week night demand forecast?",
    "What happens if we consolidate Gurugram & Hyderabad?",
    "Why is night on-time % higher than day?",
    "Explain the +6h refund lag bug",
    "Tell me about SBEN01",
]


def _fmt_inr(val: float, decimals: int = 0) -> str:
    sign = "−" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return f"{sign}₹{av:,.{decimals}f}"


def _detect_city(q: str) -> str | None:
    for alias, canon in CITY_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", q):
            return canon
    return None


def _detect_store(q_raw: str, valid_stores: set[str]) -> str | None:
    for m in re.findall(r"\bS[A-Z]{3}\d{2}\b", q_raw.upper()):
        if m in valid_stores:
            return m
    return None


def answer_question(
    question: str,
    filtered_cube: pd.DataFrame,
    full_cube: pd.DataFrame,
    data: dict[str, pd.DataFrame],
    filter_label: str,
) -> dict:
    """Return {'answer': str, 'table': pd.DataFrame | None} grounded in real data."""
    q_raw = question.strip()
    q = q_raw.lower()

    if not q:
        return {"answer": "Type a business question or pick one of the quick prompts above.", "table": None}

    valid_stores = set(full_cube["store_id"].unique())
    store_hit = _detect_store(q_raw, valid_stores)
    city_hit = _detect_city(q)

    # Use filtered slice for dynamic operational queries, fall back to full post-launch for fixed studies
    post_cube = full_cube[full_cube["since_launch"] == True]
    post_night = post_cube[post_cube["is_night"] == True]

    # 1. Specific store lookup (e.g., "SBEN01", "SHYD02")
    if store_hit:
        st_n = post_night[post_night["store_id"] == store_hit]
        if st_n.empty:
            return {
                "answer": f"**{store_hit}** is a **day-only** store (`night_enabled = False`), so it has **0** night orders (00:00–04:00 IST).",
                "table": None,
            }
        n = int(st_n["orders"].sum())
        cm_pre = float(st_n["cm_pre_fixed"].sum()) / n
        cm_tot = float(st_n["cm_total"].sum())
        cm_po = cm_tot / n
        city = st_n["city"].iloc[0]
        ops = n / 56.0
        be = 2300.0 / cm_pre if cm_pre > 0 else float("nan")
        verdict = "profitable" if cm_po >= 0 else "loss-making"
        return {
            "answer": (
                f"**{store_hit} ({city})** — Since launch (W9–W16), **{store_hit}** is **{verdict}** at night:\n"
                f"- **Night orders:** `{n:,}` (**{ops:.1f} orders/night** vs **{be:.1f}** breakeven)\n"
                f"- **CM pre-fixed / order:** `₹{cm_pre:+.2f}`\n"
                f"- **CM post-fixed / order:** `₹{cm_po:+.2f}` (**Total:** `{_fmt_inr(cm_tot)}`)"
            ),
            "table": None,
        }

    # 2. Specific city lookup (e.g., "How is Hyderabad doing?")
    if city_hit and not any(k in q for k in ["experiment", "free delivery", "forecast", "predict", "consolidat", "turnaround"]):
        c_n = post_night[post_night["city"] == city_hit]
        c_d = post_cube[(post_cube["city"] == city_hit) & (post_cube["is_night"] == False)]
        n_ord = int(c_n["orders"].sum())
        d_ord = int(c_d["orders"].sum())
        cm_pre = float(c_n["cm_pre_fixed"].sum()) / n_ord
        cm_tot = float(c_n["cm_total"].sum())
        cm_po = cm_tot / n_ord
        ops = n_ord / (4 * 56.0)
        be = 2300.0 / cm_pre
        net_gmv_city = float(c_n["net_gmv"].sum() + c_d["net_gmv"].sum())
        return {
            "answer": (
                f"**{city_hit} (Weeks 9–16, all users):**\n"
                f"- **Total Net GMV (day + night):** `{_fmt_inr(net_gmv_city)}` (`{n_ord + d_ord:,}` delivered orders)\n"
                f"- **Night orders:** `{n_ord:,}` (**{ops:.1f} orders/store-night** across 4 stores vs **{be:.1f}** breakeven)\n"
                f"- **Night CM pre-fixed / order:** `₹{cm_pre:+.2f}` · **Post-fixed:** `₹{cm_po:+.2f}` (**Total:** `{_fmt_inr(cm_tot)}`)\n"
                f"- **Day CM / order:** `₹{float(c_d['cm_total'].sum()) / d_ord:+.2f}`"
            ),
            "table": None,
        }

    # 3. Direct numbered question lookup (Q1..Q12)
    q_match = re.search(r"\bq\s*(\d{1,2})\b|\bquestion\s*(\d{1,2})\b", q)
    if q_match:
        q_num = int(q_match.group(1) or q_match.group(2))
        q_answers = {
            1: "**Q1:** **316,981** delivered orders across all 16 weeks after cleaning (340,249 raw − 3,702 dupes − 900 test − 10,005 refunds − 8,661 cancellations).",
            2: "**Q2 (Net GMV since launch):** 1. Bengaluru `₹3.21 Cr` · 2. Mumbai `₹2.92 Cr` · 3. Gurugram `₹1.70 Cr` · 4. Hyderabad `₹1.68 Cr`.",
            3: "**Q3:** **16.89%** of post-launch delivered orders are night orders (`29,343 / 173,726`).",
            4: "**Q4 (AOV since launch):** Night **₹475.08** · Day **₹575.30**.",
            5: "**Q5 (On-time % since launch):** Night **80.31%** (12.5/15 min SLA) · Day **66.58%** (9.1/10 min SLA).",
            6: "**Q6 (CM/order since launch):** Night **₹−21.52** (`−₹6.32 L` total) · Day **₹+97.17** (`+₹1.40 Cr` total).",
            7: "**Q7:** **Hyderabad** has the most negative night CM/order (**₹−52.14/order**; Gurugram is 2nd at ₹−50.65/order).",
            8: "**Q8:** Night repeat rate = **85.72%** (`7,687 / 8,968` customers placed ≥2 night orders since launch).",
            9: "**Q9 (Refund % of GMV, linked):** Night **2.72%** · Day **1.81%** *(naive unlinked +6h bug gives 3.71% / 1.66%)*.",
            10: "**Q10:** **3,702** duplicate order rows removed (`3,685` non-test + `17` test).",
            11: "**Q11:** **102,224** raw rows stamped in UTC (`30.04%` of `340,249`, all `legacy_pos`).",
            12: "**Q12:** Free delivery **0.7467** vs Control **0.6501** night orders/user (**+14.85% lift**, `p < 0.0001`).",
        }
        if q_num in q_answers:
            return {"answer": q_answers[q_num], "table": None}

    # 4. Refund / +6h lag
    if any(k in q for k in ["refund", "+6", "6h", "6 hour", "lag"]):
        return {
            "answer": (
                "**True Refund Rates (linked by parent `order_id`, W9–W16):**\n"
                "- **Night (00:00–04:00 IST):** **2.72%** of GMV (`4.62%` of orders)\n"
                "- **Day (04:00–24:00 IST):** **1.81%** of GMV (`2.99%` of orders)\n\n"
                "**Critical +6.0h Lag Bug:** Every `REFUNDED` row is logged **exactly +6.00 hours** after its parent `DELIVERED` order (`std = 0.0h`). "
                "Filtering refunds by their raw timestamp misclassifies evening orders refunded after midnight as night refunds — inflating night's refund rate from **2.72% → 3.71% (+36% error)**!"
            ),
            "table": None,
        }

    # 5. Forecast / future / Week 17-20
    if any(k in q for k in ["forecast", "predict", "next 4", "future", "week 17", "w17", "holt"]):
        b2_fc = data["b2_fc"]
        fc = b2_fc[b2_fc["series"] == "Forecast"]
        bt = data["b2_bt"]
        return {
            "answer": (
                f"**4-Week Night-Demand Forecast (Weeks 17–20: `2026-11-23` → `2026-12-20`):**\n"
                f"- **Selected model:** **{bt.iloc[0]['model']}** (W15–W16 holdout MAPE = **{bt.iloc[0]['mape_pct']:.2f}%**)\n"
                f"- **Total forecast:** **`{fc['night_orders'].sum():,.0f}`** night orders (**~`{fc['night_orders'].mean():.0f}` / night**, `~3,540 / week`)\n"
                f"- At forecasted volume & ₹25 fee (`37.1` breakeven), **Bengaluru (42.9/SN)** & **Mumbai (39.1/SN)** clear breakeven with 4 stores; **Gurugram (22.7 → 45.4/SN)** & **Hyderabad (21.7 → 43.4/SN)** need consolidation to 2 stores each."
            ),
            "table": data["b2_city"][["city", "forecast_4wk_orders", "orders_per_sn_4_stores", "orders_per_sn_2_stores", "breakeven_rs25_fee"]],
        }

    # 6. Turnaround / consolidation / recommendation / CFO action
    if any(k in q for k in ["consolidat", "turnaround", "recommend", "cfo", "what should", "action", "fix", "shut down", "close"]):
        return {
            "answer": (
                "**CFO Recommendation — Fix Economics, Don't Shut Down Night Delivery:**\n"
                "1. **Restore the ₹25 night fee** immediately (novelty lift vanished to `−0.03%` by W16; saved `₹2.63 L` loss on treatment arm).\n"
                "2. **Consolidate Gurugram & Hyderabad `4 → 2` night-enabled stores** *(pilot Hyderabad 2 weeks first to guard SLA!)*. Optional Phase 2: Mumbai `4 → 3` stores.\n"
                "3. **Projected 8-week turnaround (from control-arm economics):**\n"
                "   - Status quo (16 stores, 50% free): **`−₹6.32 L`** (`−₹41.0 L/yr`)\n"
                "   - Restore ₹25 + GUR/HYD 4→2 (12 stores): **`+₹1.39 L`** (**`+₹50.1 L/yr` swing!**)\n"
                "   - Plus Mumbai 4→3 (11 stores): **`+₹2.68 L`** (**`+₹58.4 L/yr` swing!**)"
            ),
            "table": None,
        }

    # 7. Experiment / free delivery / A/B test / novelty / lift
    if any(k in q for k in ["experiment", "free delivery", "a/b", "ab test", "rct", "lift", "novelty", "srm", "p-value", "control"]):
        return {
            "answer": (
                "**Free-Delivery Experiment Verdict: Do NOT Roll Out Unconditionally.**\n"
                "- **Integrity:** SRM PASS (`21,098` vs `20,902`, `p = 0.339`), pre-launch orders/GMV/CM balanced (`p = 0.48–0.83`).\n"
                "- **8-week avg lift (Q12):** `0.7467` vs `0.6501` night orders/user (**+14.85%**, `p < 0.0001`).\n"
                "- **Deal-breaker #1 (Novelty decay):** Lift collapsed from **+36.6% (W9)** → **−0.03% (W16, `p = 0.994`)** (`−4.26 pp/week`).\n"
                "- **Deal-breaker #2 (Profit hit):** Night CM pre-fixed/user dropped **−30.96%** (`₹27.82` vs `₹40.30`, **`−₹2.63 L`** lost on treatment users).\n"
                "- **Next test:** Free delivery **only above a ₹600 minimum order value**."
            ),
            "table": data["m4_city"][["city", "orders_lift_pct", "orders_p", "cm_diff_per_user", "cm_p"]],
        }

    # 8. Daytime demand / cannibalisation / halo / DiD
    if any(k in q for k in ["cannibal", "daytime", "day demand", "halo", "did", "difference"]):
        return {
            "answer": (
                "**No Daytime Cannibalisation (Confirmed Two Ways):**\n"
                "- **Causal RCT check (M4):** `free_delivery` vs `control` daytime orders/user = `+0.95%` (`p = 0.275`, **not significant**).\n"
                "- **Observational DiD (Bonus 1):** Night adopters (`8,968`) vs non-night users (`33,032`) changed by **`−0.053` day orders/user** (`95% CI: [−0.114, +0.008]`, **`p = 0.089`**, not significant).\n"
                "- **Verdict:** Late-night demand is **additive/incremental**, not stolen from daytime meals."
            ),
            "table": data["b1_summary"][["segment", "users", "pre_day_orders_per_user", "post_day_orders_per_user", "delta_day_orders"]],
        }

    # 9. On-time / SLA / delivery speed
    if any(k in q for k in ["on-time", "on time", "sla", "fast", "slow", "minute", "delivery time"]):
        return {
            "answer": (
                "**Night On-Time % Looks Higher — Only Because the Promised SLA Is Looser!**\n"
                "- **Night (00:00–04:00 IST):** **80.31%** on-time — avg delivered **`12.51 min`** vs **`15.0 min`** promised.\n"
                "- **Day (04:00–24:00 IST):** **66.58%** on-time — avg delivered **`9.12 min`** vs **`10.0 min`** promised.\n"
                "- Actual night deliveries are **+3.39 minutes slower** than daytime!"
            ),
            "table": None,
        }

    # 10. Worst / best city or store
    if any(k in q for k in ["worst", "most negative", "losing most", "best", "top", "profitable store", "which city", "which store", "rank"]):
        by_c = (
            post_night.groupby("city", as_index=False)
            .agg(orders=("orders", "sum"), cm_tot=("cm_total", "sum"), cm_pre=("cm_pre_fixed", "sum"))
        )
        by_c["cm_per_order"] = (by_c["cm_tot"] / by_c["orders"]).round(2)
        by_c["orders_per_sn"] = (by_c["orders"] / (4 * 56.0)).round(1)
        by_c = by_c.sort_values("cm_per_order")
        if "store" in q:
            by_s = (
                post_night.groupby(["store_id", "city"], as_index=False)
                .agg(orders=("orders", "sum"), cm_tot=("cm_total", "sum"))
            )
            by_s["cm_per_order"] = (by_s["cm_tot"] / by_s["orders"]).round(2)
            by_s = by_s.sort_values("cm_per_order")
            return {
                "answer": (
                    "**Store-Level Night Extremes (W9–W16):**\n"
                    f"- **Only profitable store:** **`{by_s.iloc[-1]['store_id']}` ({by_s.iloc[-1]['city']})** at **`₹{by_s.iloc[-1]['cm_per_order']:+.2f}/order`** (`{_fmt_inr(by_s.iloc[-1]['cm_tot'])}`).\n"
                    f"- **Worst store:** **`{by_s.iloc[0]['store_id']}` ({by_s.iloc[0]['city']})** at **`₹{by_s.iloc[0]['cm_per_order']:+.2f}/order`** (`{_fmt_inr(by_s.iloc[0]['cm_tot'])}`)."
                ),
                "table": pd.concat([by_s.head(3), by_s.tail(3)]),
            }
        return {
            "answer": (
                "**City Night Profitability (Worst → Best, W9–W16):**\n"
                "- **Worst CM / order:** **Hyderabad (`₹−52.14/order`)**, closely followed by **Gurugram (`₹−50.65/order`, largest total loss `−₹2.65 L`)**.\n"
                "- **Closest to breakeven:** **Bengaluru (`₹−1.77/order`, `45.0` orders/SN)**."
            ),
            "table": by_c[["city", "orders", "orders_per_sn", "cm_per_order", "cm_tot"]],
        }

    # 11. Repeat rate / retention / sticky
    if any(k in q for k in ["repeat", "retention", "sticky", "loyal", "come back"]):
        return {
            "answer": (
                "**Night Repeat Rate (Q8, W9–W16):** **85.72%** (`7,687 / 8,968` unique night customers placed **2 or more** delivered night orders!).\n"
                "That confirms late-night demand is sticky and real — not a one-time curiosity."
            ),
            "table": None,
        }

    # 12. Data quality / cleaning / duplicates / UTC / test orders
    if any(k in q for k in ["duplicate", "utc", "ist", "timezone", "test order", "clean", "data quality", "raw", "m1"]):
        return {
            "answer": (
                "**M1 Data Quality Summary (Zero Silent Drops):**\n"
                "- Raw `orders.csv`: **`340,249`** rows (`102,224` UTC `legacy_pos` rows = `30.04%`, converted to IST)\n"
                "- Removed: **`3,702`** duplicate rows (`3,685` non-test + `17` test — 100% matched post-normalisation!) + **`900`** unique QA test orders (`C_TEST_QA`)\n"
                "- Clean dataset: **`335,647`** rows (`316,981` delivered + `10,005` refunded + `8,661` cancelled)"
            ),
            "table": data["m1_audit"],
        }

    # 13. Promo / NIGHT15 / discount / AOV / basket / rider cost / fixed cost / breakeven
    if any(k in q for k in ["promo", "night15", "discount", "aov", "basket", "rider", "fixed cost", "breakeven", "break even"]):
        return {
            "answer": (
                "**Key Cost & Basket Levers (W9–W16):**\n"
                "- **AOV:** Night `₹475.08` vs Day `₹575.30` (₹100 smaller night baskets).\n"
                "- **Rider cost:** `₹58`/order (00:00–04:00), `₹42` (04–06 & 22–24), `₹34` (06–22).\n"
                "- **Fixed night-store cost:** `₹2,300/store-night` × `896` store-nights = **`₹20.61 L`** (`0` zero-order nights).\n"
                "- **Breakeven orders / store-night:** **`47.2`** (blended fees) → **`37.1`** (at `₹25` fee).\n"
                "- **`NIGHT15` promo:** `5,317` night orders, avg discount `₹59.82` (`₹70K` direct 22% goods-margin cost)."
            ),
            "table": None,
        }

    # 14. Default profitability / money / summary query (uses ACTIVE sidebar filter!)
    if any(k in q for k in ["profit", "money", "losing", "making", "margin", "contribution", "summary", "night", "orders", "gmv", "revenue", "share"]):
        n_df = filtered_cube[filtered_cube["is_night"] == True]
        d_df = filtered_cube[filtered_cube["is_night"] == False]
        tot_n = int(n_df["orders"].sum())
        tot_d = int(d_df["orders"].sum())
        tot_all = tot_n + tot_d
        lines = [f"**Current Filtered Slice (`{filter_label}`):**"]
        if tot_n > 0:
            lines.append(
                f"- **Night (00:00–04:00 IST):** `{tot_n:,}` orders · CM pre-fixed **`₹{n_df['cm_pre_fixed'].sum()/tot_n:+.2f}`** · "
                f"Post-fixed **`₹{n_df['cm_total'].sum()/tot_n:+.2f}/order`** (**Total:** `{_fmt_inr(n_df['cm_total'].sum())}`)"
            )
        if tot_d > 0:
            lines.append(
                f"- **Day (04:00–24:00 IST):** `{tot_d:,}` orders · CM **`₹{d_df['cm_total'].sum()/tot_d:+.2f}/order`** "
                f"(**Total:** `{_fmt_inr(d_df['cm_total'].sum())}`)"
            )
        if tot_all > 0:
            lines.append(f"- **Night share:** `{100*tot_n/tot_all:.1f}%` · **Combined Net GMV:** `{_fmt_inr(filtered_cube['net_gmv'].sum())}`")
        return {"answer": "\n".join(lines), "table": None}

    # 15. Honest out-of-scope fallback (zero hallucination!)
    return {
        "answer": (
            "I answer strictly from Zippto's verified analytics tables — I don't guess or invent external facts.\n\n"
            "**Try asking about:** profitability (`night` vs `day`), any city (`Hyderabad`, `Gurugram`, `Mumbai`, `Bengaluru`), "
            "any store (e.g. `SBEN01`), the **free-delivery experiment**, **4-week forecast**, **turnaround plan**, **+6h refund lag**, "
            "**SLA / on-time %**, **repeat rate**, **data cleaning**, or any question **`Q1`–`Q12`**."
        ),
        "table": None,
    }
