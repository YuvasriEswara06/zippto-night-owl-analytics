-- Zippto Night Owl — All 12 Business Questions (SQL)
-- Database: data/processed/zippto_analytics.db (SQLite; standard CTE syntax works in PostgreSQL with minor bool casts)
-- Definitions:
--   Night = 00:00–03:59:59 IST (hour_ist IN (0,1,2,3))
--   Since launch = created_at_ist >= '2026-09-28 00:00:00' (Weeks 9–16)
--   Cleaned = deduplicated, test orders excluded, cities standardised, timestamps in IST, DELIVERED orders

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders
FROM orders_delivered;

-- Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
SELECT
    ROW_NUMBER() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank,
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv_abs), 2) AS refunded_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM orders_delivered
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: What share of orders since launch are night orders (%)?
SELECT
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct
FROM orders_delivered
WHERE since_launch = 1;

-- Q4: What is the average order value (GMV) of night orders and of day orders since launch?
SELECT
    time_band,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM orders_delivered
WHERE since_launch = 1
GROUP BY time_band
ORDER BY time_band DESC;

-- Q5: What is the on-time % (delivered within promised minutes) for night and day orders since launch?
SELECT
    time_band,
    COUNT(*) AS orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_pct,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_min
FROM orders_delivered
WHERE since_launch = 1
GROUP BY time_band
ORDER BY time_band DESC;

-- Q6: Contribution margin per order for night and day orders since launch
-- (net revenue after discounts, minus rider cost, packaging, and night store cost incl. zero-order store-nights)
WITH params AS (
    SELECT gross_margin_on_goods AS gm_rate,
           packaging_cost_per_order AS pkg_cost
    FROM cost_sheet
),
base AS (
    SELECT
        o.time_band,
        p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
        rc.rider_cost_per_order AS rider_cost,
        p.pkg_cost,
        CASE
            WHEN o.is_night = 1 AND sn.night_orders > 0
            THEN sn.night_store_cost * 1.0 / sn.night_orders
            ELSE 0.0
        END AS night_store_cost_alloc
    FROM orders_delivered o
    CROSS JOIN params p
    JOIN cost_rider_by_hour rc ON o.hour_ist = rc.hour
    LEFT JOIN store_nights sn ON o.store_id = sn.store_id AND o.date_ist = sn.date_ist
    WHERE o.since_launch = 1
)
SELECT
    time_band,
    COUNT(*) AS orders,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(pkg_cost), 2) AS avg_pkg_cost,
    ROUND(AVG(night_store_cost_alloc), 2) AS avg_night_store_cost,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS cm_per_order,
    ROUND(SUM(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS total_cm
FROM base
GROUP BY time_band
ORDER BY time_band DESC;

-- Q7: Which city has the most negative contribution margin per night order?
WITH params AS (
    SELECT gross_margin_on_goods AS gm_rate,
           packaging_cost_per_order AS pkg_cost
    FROM cost_sheet
),
base AS (
    SELECT
        o.city,
        p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
        rc.rider_cost_per_order AS rider_cost,
        p.pkg_cost,
        sn.night_store_cost * 1.0 / sn.night_orders AS night_store_cost_alloc
    FROM orders_delivered o
    CROSS JOIN params p
    JOIN cost_rider_by_hour rc ON o.hour_ist = rc.hour
    JOIN store_nights sn ON o.store_id = sn.store_id AND o.date_ist = sn.date_ist
    WHERE o.since_launch = 1 AND o.is_night = 1
)
SELECT
    city,
    COUNT(*) AS night_orders,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS cm_per_night_order,
    ROUND(SUM(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS total_night_cm
FROM base
GROUP BY city
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate: of customers with >=1 night order since launch, what % placed >=2?
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders_delivered
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch
-- (Refunds attributed to parent DELIVERED order's time band & launch period via order_id)
SELECT
    time_band,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv_abs), 2) AS refunded_gmv,
    SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END) AS refunded_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(refund_gmv_abs) / SUM(gmv), 2) AS refund_rate_gmv_pct,
    ROUND(100.0 * SUM(CASE WHEN is_refunded = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_rate_order_pct
FROM orders_delivered
WHERE since_launch = 1
GROUP BY time_band
ORDER BY time_band DESC;

-- Q10: How many duplicate order rows did you remove?
SELECT
    COUNT(*) AS total_duplicate_rows_removed,
    SUM(CASE WHEN removal_reason = 'duplicate_order_id' THEN 1 ELSE 0 END) AS nontest_duplicates,
    SUM(CASE WHEN removal_reason = 'duplicate_test_order' THEN 1 ELSE 0 END) AS test_duplicates
FROM rejected_rows
WHERE removal_reason IN ('duplicate_order_id', 'duplicate_test_order');

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT
    COUNT(*) AS raw_rows_total,
    SUM(CASE WHEN raw_was_utc = 1 THEN 1 ELSE 0 END) AS raw_utc_rows,
    ROUND(100.0 * SUM(CASE WHEN raw_was_utc = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS utc_share_pct
FROM raw_orders_audit;

-- Q12: Experiment — night orders per assigned user for free_delivery vs control since launch & % lift
WITH user_orders AS (
    SELECT
        ea.customer_id,
        ea.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment ea
    LEFT JOIN orders_delivered o
        ON ea.customer_id = o.customer_id
       AND o.since_launch = 1
       AND o.is_night = 1
    GROUP BY ea.customer_id, ea.experiment_group
),
grp AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders * 1.0) AS night_orders_per_user
    FROM user_orders
    GROUP BY experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(night_orders_per_user, 4) AS night_orders_per_user,
    ROUND(
        100.0 * (
            night_orders_per_user
            / (SELECT night_orders_per_user FROM grp WHERE experiment_group = 'control')
            - 1.0
        ), 2
    ) AS lift_pct_vs_control
FROM grp
ORDER BY experiment_group DESC;
