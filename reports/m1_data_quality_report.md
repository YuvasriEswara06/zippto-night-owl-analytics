# M1 — Final Data Quality & Cleaning Report

**Pipeline script:** `src/clean_data.py`  
**Raw dataset:** `data/raw/1797833337810-zippto_night_owl_v1.1/` (immutable, untouched)  
**Cleaned window:** 16 complete weeks (`2026-08-03` to `2026-11-22`, IST); launch date `2026-09-28 00:00 IST` (Week 9).

## 1. End-to-End Cleaning Audit Trail

| step                                           |   rows_in |   rows_removed |   rows_out | notes                                                                                                                                                                                                                        |
|:-----------------------------------------------|----------:|---------------:|-----------:|:-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 0. Raw orders loaded                           |    340249 |              0 |     340249 | Immutable orders.csv; 102,224 rows stamped in UTC (legacy_pos)                                                                                                                                                               |
| 1. Standardise city & IST timestamps           |    340249 |              0 |     340249 | Mapped 13 raw city spellings to 4 canonical cities; converted 102,224 legacy_pos UTC timestamps to IST (+05:30)                                                                                                              |
| 2. Remove duplicate order rows                 |    340249 |           3702 |     336547 | Removed 3,702 duplicate rows (3,685 non-test + 17 test). All 100% matched across normalised business fields; kept 'app' over 'legacy_pos'.                                                                                   |
| 3. Remove QA test orders                       |    336547 |            900 |     335647 | Excluded 900 unique test orders (customer C_TEST_QA, ID prefix 'T'). Together with 17 duplicate test rows, all 917 raw test rows are accounted for. All 171 discount > GMV (non-negative) anomalies belonged to test orders. |
| 4. Separate DELIVERED for operational analysis |    335647 |          18666 |     316981 | Retained 10,005 REFUNDED rows linked by parent_order_id (exact +6.0h lag) and preserved 8,661 CANCELLED rows in orders_all_clean.parquet.                                                                                    |

> **Zero silent drops:** All 4,602 removed rows (3,702 duplicates + 900 unique QA test orders) are quarantined with `removal_reason` in `data/processed/rejected_rows.parquet`. All 10,005 refunds and 8,661 cancellations remain preserved in `data/processed/orders_all_clean.parquet`.

## 2. Anomaly Resolution Summary

| Anomaly | Raw Count | Root Cause | Defensible Treatment |
|---|---:|---|---|
| Exact duplicate rows | 1,133 | Same-source ingestion retry | Deduplicated (kept canonical `app` row) |
| All repeated `order_id` extra rows | 3,702 | 1,133 exact + cross-source UTC/IST sync + city spelling variants | Verified **100% match** on all business fields post-normalisation; removed 3,702 extra rows (3,685 non-test + 17 test) |
| UTC timestamps (`legacy_pos`) | 102,224 | Mixed source clocks (`app` = IST naive, `legacy_pos` = UTC `Z`) | Converted `legacy_pos` from UTC → IST (`+05:30`); validated via cross-source duplicate pairs |
| City spelling/casing variants | 13 raw → 4 canonical | Free-text/alias drift (`BLR`, `Bangalore`, `bengaluru `, `Bombay`, `Gurgaon`, `Hyd`, etc.) | Mapped via explicit dictionary `CITY_MAP` to Bengaluru, Mumbai, Gurugram, Hyderabad; 0 unmapped; 0 mismatches vs `stores.csv` & `customers.csv` |
| Test orders (`is_test = True`) | 917 raw (900 unique + 17 dup) | Internal QA account `C_TEST_QA`, ID prefix `T` | Excluded from analytics; quarantined in `rejected_rows.parquet` |
| Unknown `customer_id` | 917 | All 917 belong to `C_TEST_QA` test orders | Resolved cleanly by test-order exclusion; 0 unknown customers in real orders |
| `discount > gmv` (non-negative GMV) | 171 | All 171 belong to `C_TEST_QA` test orders (`gmv = ₹1.00`) | Resolved cleanly by test-order exclusion; 0 real orders affected |
| Negative GMV (`REFUNDED` rows) | 10,128 raw (10,005 unique) | Separate refund rows with ID `<order_id>-R`, **logged exactly +6.0 hours after parent order** | Linked to parent `DELIVERED` order via `parent_order_id`; attributed to parent order's IST hour/date/city/store for accurate refund rate & net GMV |
| Missing `delivered_minutes` | 18,921 raw | Strictly `REFUNDED` (10,128) and `CANCELLED` (8,793) | Expected missingness (not errors); 0 missing in `DELIVERED` orders |
| Missing `promo_code` | 280,899 raw | Orders placed without a promo code | Expected missingness (not errors); retained as NULL |

## 3. Duplicate Pair Classification (Pre-Deduplication)

### By category & test flag
| dup_category                               | is_test   |   pairs |
|:-------------------------------------------|:----------|--------:|
| cross_source_tz_and_city_variant_duplicate | False     |     769 |
| cross_source_tz_and_city_variant_duplicate | True      |       3 |
| cross_source_tz_duplicate                  | False     |     774 |
| cross_source_tz_duplicate                  | True      |       1 |
| same_source_city_variant_duplicate         | False     |    1015 |
| same_source_city_variant_duplicate         | True      |       7 |
| same_source_exact_duplicate                | False     |    1127 |
| same_source_exact_duplicate                | True      |       6 |

### By order status
| status    |   duplicate_pairs |
|:----------|------------------:|
| DELIVERED |              3477 |
| REFUNDED  |               123 |
| CANCELLED |               102 |

## 4. Critical Timestamp Discovery: Refund Log Delay (+6 Hours)

All **10,005** unique `REFUNDED` rows match a unique `DELIVERED` parent order (`order_id + '-R'`), with **zero orphans** and **zero cancelled-order refunds**. Every single refund row is timestamped **exactly +6.00 hours** after the parent order (`min=6.0h, max=6.0h, std=0.0h`).

- Consequences of **not** linking refunds to their parent order:
  - Evening day orders (18:00–21:59 IST) refunded at 00:00–03:59 IST get **misclassified as night refunds**.
  - Night orders (00:00–03:59 IST) refunded at 06:00–09:59 IST get **misclassified as day refunds**.
  - Late-night `2026-11-22` orders spill refund timestamps into `2026-11-23 00:00–05:03 IST` (creating the illusion of a 57th day!).
- **Our treatment:** Attribute refunds to the parent order's IST timestamp, city, store, and launch period. (M3 Q9 also notes the naive vs linked difference for full transparency.)

## 5. Validation Checks Passed

- Raw file immutability preserved (no raw CSV/JSON edited).
- Zero unparseable timestamps (`legacy_pos` == `Z`-suffix 100%).
- Zero unmapped city values; 100% agreement between order city, store city, and customer city on real orders.
- Zero duplicate `order_id`s remaining after deduplication.
- Zero negative discounts, zero negative delivery fees, zero non-positive GMV on non-refund real orders.
- Zero orphan customer/store/rider references on real orders.
- Zero non-night-enabled store night orders; 896/896 active store-nights since launch (0 zero-order store-nights).
- Exact night store fixed cost conservation: `₹2,060,800.00` allocated across `29,343` night orders.
