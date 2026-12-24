# M2 — Unit Economics Analysis & Validation

**Cost parameters (`cost_sheet.json` & `cost_rider_by_hour.csv`):**
- Gross margin on goods: **22%**
- Packaging cost per order: **₹7.00**
- Night store fixed cost: **₹2,300.00** per night-enabled store per night (00:00–04:00 IST, 16 stores × 56 nights = **896 store-nights**, total **₹2,060,800.00**, **0** zero-order store-nights)
- Rider cost per order: **₹34** (06:00–21:59), **₹42** (04:00–05:59 & 22:00–23:59), **₹58** (00:00–03:59)

**Formulas:**
- `net_revenue = 0.22 × (gmv − discount) + delivery_fee`
- `contribution_pre_fixed = net_revenue − rider_cost − packaging_cost`
- `contribution_margin = contribution_pre_fixed − night_store_cost_alloc` *(allocated equally across that store-night's delivered night orders)*
- Refund-adjusted sensitivities (CFO view):
  - `cm_refund_margin_adj = contribution_margin − 0.22 × refund_gmv` *(lost gross margin on refunded goods)*
  - `cm_refund_full_adj = contribution_margin − refund_gmv` *(worst-case full cash refund if goods are unrecoverable)*

## 1. Headline: Night vs Day Since Launch (Weeks 9–16)

| time_band   |   orders |    aov |   avg_discount |   avg_delivery_fee |   avg_net_revenue |   avg_rider_cost |   avg_packaging_cost |   avg_night_store_cost |   cm_pre_fixed_per_order |   cm_per_order |   cm_refund_margin_adj_per_order |   cm_refund_full_adj_per_order |          total_cm |
|:------------|---------:|-------:|---------------:|-------------------:|------------------:|-----------------:|---------------------:|-----------------------:|-------------------------:|---------------:|---------------------------------:|-------------------------------:|------------------:|
| night       |    29343 | 475.08 |          10.84 |              11.58 |            113.71 |            58    |                    7 |                  70.23 |                    48.71 |         -21.52 |                           -24.36 |                         -34.44 | -631513           |
| day         |   144383 | 575.3  |          11.73 |              15    |            138.99 |            34.81 |                    7 |                   0    |                    97.17 |          97.17 |                            94.88 |                          86.76 |       1.40303e+07 |

**Key P&L bridge (per order):**
- **Day orders (`144,383`):** Net revenue ₹138.99 − Rider ₹34.81 − Packaging ₹7.00 = **₹+97.17/order** (Total: **₹14,030,313.76**).
- **Night orders (`29,343`):** Net revenue ₹113.71 − Rider ₹58.00 − Packaging ₹7.00 = **₹+48.71/order before fixed cost**; minus ₹70.23 night store cost = **₹-21.52/order** (Total: **₹-631,513.43**).
- Only **141 / 896 (15.7%)** store-nights generated positive contribution after fixed night-store cost.

## 2. Independent SQL vs Python Validation

| time_band   |   orders_sql |   net_rev_sql |      total_cm_sql |   orders_py |   net_rev_py |       total_cm_py |   diff_orders |   diff_net_rev |   diff_total_cm |
|:------------|-------------:|--------------:|------------------:|------------:|-------------:|------------------:|--------------:|---------------:|----------------:|
| night       |        29343 |   3.33658e+06 | -631513           |       29343 |  3.33658e+06 | -631513           |             0 |              0 |               0 |
| day         |       144383 |   2.00673e+07 |       1.40303e+07 |      144383 |  2.00673e+07 |       1.40303e+07 |             0 |              0 |               0 |

> **Status:** PASS — Exact match on order counts (`diff = 0`) and exact match on net revenue & total contribution (`diff < ₹0.0001`).

## 3. Night Contribution by City (Worst → Best)

| city      |   orders |    aov |   avg_discount |   avg_delivery_fee |   avg_net_revenue |   avg_rider_cost |   avg_packaging_cost |   avg_night_store_cost |   cm_pre_fixed_per_order |   cm_per_order |   breakeven_orders_per_night |   total_cm |   orders_per_store_night |
|:----------|---------:|-------:|---------------:|-------------------:|------------------:|-----------------:|---------------------:|-----------------------:|-------------------------:|---------------:|-----------------------------:|-----------:|-------------------------:|
| Hyderabad |     5061 | 478.21 |          11.08 |              11.89 |            114.65 |               58 |                    7 |                 101.8  |                    49.65 |         -52.14 |                        46.32 |  -263896   |                     22.6 |
| Gurugram  |     5239 | 471.39 |          10.92 |              11.38 |            112.68 |               58 |                    7 |                  98.34 |                    47.68 |         -50.65 |                        48.23 |  -265380   |                     23.4 |
| Mumbai    |     8973 | 472.94 |          10.77 |              11.33 |            113.01 |               58 |                    7 |                  57.42 |                    48.01 |          -9.41 |                        47.91 |   -84421.6 |                     40.1 |
| Bengaluru |    10070 | 477.32 |          10.74 |              11.75 |            114.39 |               58 |                    7 |                  51.16 |                    49.39 |          -1.77 |                        46.57 |   -17815.7 |                     45   |

## 4. Store-Level Night Economics (All 16 Night-Enabled Stores)

| store_id   | city      |   orders |   orders_per_night |    aov |   avg_net_revenue |   cm_pre_fixed_per_order |   avg_night_store_cost |   cm_per_order |   breakeven_orders_per_night |   total_cm |
|:-----------|:----------|---------:|-------------------:|-------:|------------------:|-------------------------:|-----------------------:|---------------:|-----------------------------:|-----------:|
| SHYD02     | Hyderabad |     1240 |              22.14 | 479.11 |            114.82 |                    49.82 |                 103.87 |         -54.05 |                        46.16 |  -67020.6  |
| SHYD00     | Hyderabad |     1260 |              22.5  | 469.46 |            113.4  |                    48.4  |                 102.22 |         -53.82 |                        47.52 |  -67813.5  |
| SGUR00     | Gurugram  |     1269 |              22.66 | 473.84 |            113.37 |                    48.37 |                 101.5  |         -53.13 |                        47.55 |  -67416.6  |
| SHYD01     | Hyderabad |     1263 |              22.55 | 477.93 |            114.67 |                    49.67 |                 101.98 |         -52.31 |                        46.31 |  -66070.1  |
| SGUR01     | Gurugram  |     1340 |              23.93 | 464.15 |            110.79 |                    45.79 |                  96.12 |         -50.33 |                        50.23 |  -67436.8  |
| SGUR03     | Gurugram  |     1322 |              23.61 | 469.89 |            112.28 |                    47.28 |                  97.43 |         -50.14 |                        48.64 |  -66291.7  |
| SGUR02     | Gurugram  |     1308 |              23.36 | 477.96 |            114.36 |                    49.36 |                  98.47 |         -49.11 |                        46.59 |  -64234.8  |
| SHYD03     | Hyderabad |     1298 |              23.18 | 486.12 |            115.7  |                    50.7  |                  99.23 |         -48.53 |                        45.37 |  -62991.9  |
| SMUM03     | Mumbai    |     2245 |              40.09 | 462.4  |            110.76 |                    45.76 |                  57.37 |         -11.61 |                        50.26 |  -26060.9  |
| SMUM00     | Mumbai    |     2169 |              38.73 | 479.48 |            114.32 |                    49.32 |                  59.38 |         -10.07 |                        46.64 |  -21832.7  |
| SMUM01     | Mumbai    |     2248 |              40.14 | 469.55 |            112.51 |                    47.51 |                  57.3  |          -9.78 |                        48.41 |  -21989.7  |
| SMUM02     | Mumbai    |     2311 |              41.27 | 480.34 |            114.44 |                    49.44 |                  55.73 |          -6.29 |                        46.52 |  -14538.2  |
| SBEN02     | Bengaluru |     2494 |              44.54 | 475.77 |            113.9  |                    48.9  |                  51.64 |          -2.75 |                        47.04 |   -6855.6  |
| SBEN00     | Bengaluru |     2517 |              44.95 | 472.9  |            113.81 |                    48.81 |                  51.17 |          -2.36 |                        47.12 |   -5952.62 |
| SBEN03     | Bengaluru |     2471 |              44.12 | 478.32 |            114.84 |                    49.84 |                  52.12 |          -2.28 |                        46.15 |   -5644.12 |
| SBEN01     | Bengaluru |     2588 |              46.21 | 482.17 |            115.01 |                    50.01 |                  49.77 |           0.25 |                        45.99 |     636.62 |

## 5. Night Hours Breakdown (00:00–03:59 IST)

|   hour_ist |   orders |    aov |   avg_net_revenue |   avg_rider_cost |   avg_night_store_cost |   cm_pre_fixed_per_order |   cm_per_order |   total_cm |
|-----------:|---------:|-------:|------------------:|-----------------:|-----------------------:|-------------------------:|---------------:|-----------:|
|          0 |    12281 | 475.64 |            113.85 |               58 |                  70.09 |                    48.85 |         -21.24 |  -260846   |
|          1 |     8796 | 473.46 |            113.2  |               58 |                  70.04 |                    48.2  |         -21.84 |  -192128   |
|          2 |     5303 | 475.11 |            113.93 |               58 |                  70.49 |                    48.93 |         -21.55 |  -114295   |
|          3 |     2963 | 477.45 |            114.24 |               58 |                  70.92 |                    49.24 |         -21.68 |   -64243.3 |

## 6. Full 24-Hour Economics Profile (Since Launch)

|   hour_ist |   orders |    aov |   avg_net_revenue |   avg_rider_cost |   avg_night_store_cost |   cm_pre_fixed_per_order |   cm_per_order |          total_cm |
|-----------:|---------:|-------:|------------------:|-----------------:|-----------------------:|-------------------------:|---------------:|------------------:|
|          0 |    12281 | 475.64 |            113.85 |               58 |                  70.09 |                    48.85 |         -21.24 | -260846           |
|          1 |     8796 | 473.46 |            113.2  |               58 |                  70.04 |                    48.2  |         -21.84 | -192128           |
|          2 |     5303 | 475.11 |            113.93 |               58 |                  70.49 |                    48.93 |         -21.55 | -114295           |
|          3 |     2963 | 477.45 |            114.24 |               58 |                  70.92 |                    49.24 |         -21.68 |  -64243.3         |
|          6 |     1407 | 579.61 |            139.63 |               34 |                   0    |                    98.63 |          98.63 |  138767           |
|          7 |     2922 | 576.16 |            139.36 |               34 |                   0    |                    98.36 |          98.36 |  287399           |
|          8 |     4297 | 571.28 |            138.03 |               34 |                   0    |                    97.03 |          97.03 |  416931           |
|          9 |     5903 | 572.88 |            138.52 |               34 |                   0    |                    97.52 |          97.52 |  575664           |
|         10 |     7253 | 573.93 |            138.69 |               34 |                   0    |                    97.69 |          97.69 |  708562           |
|         11 |     8763 | 572.83 |            138.49 |               34 |                   0    |                    97.49 |          97.49 |  854289           |
|         12 |     8742 | 581.49 |            140.32 |               34 |                   0    |                    99.32 |          99.32 |  868299           |
|         13 |     7191 | 579.69 |            139.96 |               34 |                   0    |                    98.96 |          98.96 |  711591           |
|         14 |     7345 | 579.19 |            139.88 |               34 |                   0    |                    98.88 |          98.88 |  726310           |
|         15 |     7226 | 577.15 |            139.26 |               34 |                   0    |                    98.26 |          98.26 |  709995           |
|         16 |     8931 | 578.99 |            139.89 |               34 |                   0    |                    98.89 |          98.89 |  883190           |
|         17 |    10199 | 569.06 |            137.62 |               34 |                   0    |                    96.62 |          96.62 |  985412           |
|         18 |    11572 | 570.13 |            137.79 |               34 |                   0    |                    96.79 |          96.79 |       1.12001e+06 |
|         19 |    13255 | 574.23 |            138.79 |               34 |                   0    |                    97.79 |          97.79 |       1.2962e+06  |
|         20 |    13008 | 575.69 |            139.04 |               34 |                   0    |                    98.04 |          98.04 |       1.27532e+06 |
|         21 |    11713 | 577.37 |            139.44 |               34 |                   0    |                    98.44 |          98.44 |       1.153e+06   |
|         22 |     8833 | 573.43 |            138.63 |               42 |                   0    |                    89.63 |          89.63 |  791705           |
|         23 |     5823 | 578.59 |            139.62 |               42 |                   0    |                    90.62 |          90.62 |  527668           |

## 7. Night Orders by Promo Code (Since Launch)

| promo   |   orders |    aov |   avg_discount |   avg_delivery_fee |   avg_net_revenue |   cm_pre_fixed_per_order |   cm_per_order |   total_cm |
|:--------|---------:|-------:|---------------:|-------------------:|------------------:|-------------------------:|---------------:|-----------:|
| NIGHT15 |     5317 | 472.33 |          59.82 |              11.66 |            102.41 |                    37.41 |         -32.91 |    -174973 |
| NONE    |    24026 | 475.68 |           0    |              11.56 |            116.21 |                    51.21 |         -19    |    -456541 |

## 8. Assumptions & Limitations

1. **No incremental customer-acquisition, tech, or overhead allocation** beyond `cost_sheet.json` and `cost_rider_by_hour.csv` — do not invent missing costs.
2. **Night-store cost allocation:** `cost_sheet.json` states night store cost applies to every night-enabled store for every night since launch, spread over that store-night's orders. All 896 store-nights had ≥1 delivered night order, so 100% of ₹2,060,800 is allocated without unallocated remainder.
3. **Refund treatment:** Headline `contribution_margin` follows `cost_sheet.json` literally (no refund deduction inside `net_revenue`). Refund-adjusted sensitivities are shown alongside so management sees downside exposure.
