-- M2: Unit Economics (Independent SQL Computation from Base Columns)
-- Validates Python calculations without relying on precomputed margin columns.

-- Q_M2_1: Night vs Day Unit Economics Since Launch
WITH params AS (
    SELECT gross_margin_on_goods AS gm_rate,
           packaging_cost_per_order AS pkg_cost,
           night_store_cost_per_store_per_night_inr AS sn_cost
    FROM cost_sheet
),
sn_totals AS (
    SELECT SUM(night_store_cost) AS total_night_store_cost,
           COUNT(*) AS total_store_nights,
           SUM(CASE WHEN night_orders = 0 THEN 1 ELSE 0 END) AS zero_order_store_nights
    FROM store_nights
),
base AS (
    SELECT
        o.time_band,
        o.gmv,
        o.discount,
        o.delivery_fee,
        o.refund_gmv_abs,
        rc.rider_cost_per_order AS rider_cost,
        p.pkg_cost,
        p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
        CASE
            WHEN o.is_night = 1 AND o.since_launch = 1 AND sn.night_orders > 0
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
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS aov,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(pkg_cost), 2) AS avg_packaging_cost,
    ROUND(AVG(night_store_cost_alloc), 2) AS avg_night_store_cost,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost), 2) AS cm_pre_fixed_per_order,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS cm_per_order,
    ROUND(SUM(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS total_cm,
    ROUND(SUM(night_store_cost_alloc), 2) AS total_fixed_cost_alloc
FROM base
GROUP BY time_band
ORDER BY time_band DESC;

-- Q_M2_2: Night Unit Economics by City Since Launch
WITH params AS (
    SELECT gross_margin_on_goods AS gm_rate,
           packaging_cost_per_order AS pkg_cost
    FROM cost_sheet
),
base AS (
    SELECT
        o.city,
        o.gmv,
        o.discount,
        o.delivery_fee,
        o.refund_gmv_abs,
        rc.rider_cost_per_order AS rider_cost,
        p.pkg_cost,
        p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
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
    ROUND(AVG(gmv), 2) AS aov,
    ROUND(AVG(net_revenue), 2) AS avg_net_revenue,
    ROUND(AVG(rider_cost), 2) AS avg_rider_cost,
    ROUND(AVG(pkg_cost), 2) AS avg_packaging_cost,
    ROUND(AVG(night_store_cost_alloc), 2) AS avg_night_store_cost,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost), 2) AS cm_pre_fixed,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS cm_per_order,
    ROUND(SUM(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS total_cm
FROM base
GROUP BY city
ORDER BY cm_per_order ASC;

-- Q_M2_3: Store-Level Night Economics Since Launch
WITH params AS (
    SELECT gross_margin_on_goods AS gm_rate,
           packaging_cost_per_order AS pkg_cost
    FROM cost_sheet
),
base AS (
    SELECT
        o.store_id,
        o.city,
        o.gmv,
        o.discount,
        o.delivery_fee,
        rc.rider_cost_per_order AS rider_cost,
        p.pkg_cost,
        p.gm_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
        sn.night_store_cost * 1.0 / sn.night_orders AS night_store_cost_alloc
    FROM orders_delivered o
    CROSS JOIN params p
    JOIN cost_rider_by_hour rc ON o.hour_ist = rc.hour
    JOIN store_nights sn ON o.store_id = sn.store_id AND o.date_ist = sn.date_ist
    WHERE o.since_launch = 1 AND o.is_night = 1
)
SELECT
    store_id,
    city,
    COUNT(*) AS night_orders,
    ROUND(COUNT(*) / 56.0, 1) AS orders_per_night,
    ROUND(AVG(gmv), 2) AS aov,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost), 2) AS cm_pre_fixed,
    ROUND(AVG(night_store_cost_alloc), 2) AS avg_fixed_alloc,
    ROUND(AVG(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS cm_per_order,
    ROUND(SUM(net_revenue - rider_cost - pkg_cost - night_store_cost_alloc), 2) AS total_cm
FROM base
GROUP BY store_id, city
ORDER BY cm_per_order ASC;
