-- =============================================================
-- Customer Revenue Analytics Platform
-- Customer Lifetime Value Analysis
-- =============================================================


-- -------------------------------------------------------------
-- 1. Historical LTV by RFM Segment
-- -------------------------------------------------------------
SELECT
    r.segment,
    COUNT(DISTINCT r.customer_id)               AS customer_count,
    ROUND(AVG(r.monetary_value), 2)             AS avg_ltv,
    ROUND(MIN(r.monetary_value), 2)             AS min_ltv,
    ROUND(MAX(r.monetary_value), 2)             AS max_ltv,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY r.monetary_value), 2) AS median_ltv,
    ROUND(AVG(r.frequency), 1)                  AS avg_order_count,
    ROUND(AVG(r.recency_days), 0)               AS avg_recency_days,
    ROUND(AVG(r.rfm_score), 1)                  AS avg_rfm_score
FROM rfm_snapshots r
WHERE r.snapshot_date = (SELECT MAX(snapshot_date) FROM rfm_snapshots)
GROUP BY r.segment
ORDER BY avg_ltv DESC;


-- -------------------------------------------------------------
-- 2. Predicted LTV — Simple Projection
--    Estimated future value based on historical purchase rate
-- -------------------------------------------------------------
WITH customer_metrics AS (
    SELECT
        o.customer_id,
        c.acquisition_channel,
        c.region,
        MIN(o.order_date)                       AS first_order,
        MAX(o.order_date)                       AS last_order,
        COUNT(DISTINCT o.order_id)              AS order_count,
        SUM(o.net_revenue)                      AS historical_ltv,
        AVG(o.net_revenue)                      AS avg_order_value,
        MAX(o.order_date) - MIN(o.order_date)   AS customer_age_days
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'Completed'
    GROUP BY o.customer_id, c.acquisition_channel, c.region
    HAVING COUNT(DISTINCT o.order_id) >= 2      -- needs at least 2 orders for rate
),
with_purchase_rate AS (
    SELECT
        *,
        -- Purchase frequency in orders/day
        order_count::DECIMAL / NULLIF(customer_age_days, 0) AS daily_purchase_rate
    FROM customer_metrics
)
SELECT
    customer_id,
    acquisition_channel,
    region,
    order_count,
    ROUND(historical_ltv, 2)                    AS historical_ltv,
    ROUND(avg_order_value, 2)                   AS avg_order_value,
    customer_age_days,
    -- Project 12-month future LTV
    ROUND(
        daily_purchase_rate * 365 * avg_order_value,
        2
    )                                           AS projected_12m_ltv,
    -- Simple total LTV estimate (historical + 12m projection)
    ROUND(
        historical_ltv + daily_purchase_rate * 365 * avg_order_value,
        2
    )                                           AS estimated_total_ltv
FROM with_purchase_rate
ORDER BY estimated_total_ltv DESC;


-- -------------------------------------------------------------
-- 3. LTV by Acquisition Channel — ROI Signal
-- -------------------------------------------------------------
WITH channel_ltv AS (
    SELECT
        c.acquisition_channel,
        COUNT(DISTINCT c.customer_id)           AS customers_acquired,
        AVG(total_rev.ltv)                      AS avg_ltv,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY total_rev.ltv) AS median_ltv,
        SUM(total_rev.ltv)                      AS total_channel_revenue
    FROM customers c
    JOIN (
        SELECT customer_id, SUM(net_revenue) AS ltv
        FROM orders
        WHERE order_status = 'Completed'
        GROUP BY customer_id
    ) total_rev ON c.customer_id = total_rev.customer_id
    GROUP BY c.acquisition_channel
)
SELECT
    acquisition_channel,
    customers_acquired,
    ROUND(avg_ltv, 2)                           AS avg_ltv,
    ROUND(median_ltv, 2)                        AS median_ltv,
    ROUND(total_channel_revenue, 2)             AS total_revenue,
    ROUND(total_channel_revenue / SUM(total_channel_revenue) OVER () * 100, 1) AS revenue_share_pct
FROM channel_ltv
ORDER BY avg_ltv DESC;


-- -------------------------------------------------------------
-- 4. At-Risk Customer Identification
--    Customers with declining purchase frequency — churn candidates
-- -------------------------------------------------------------
WITH customer_order_gaps AS (
    SELECT
        customer_id,
        order_date,
        LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date) AS prev_order_date,
        order_date - LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date) AS days_between_orders
    FROM orders
    WHERE order_status = 'Completed'
),
customer_gap_stats AS (
    SELECT
        customer_id,
        ROUND(AVG(days_between_orders), 0)      AS avg_days_between_orders,
        MAX(days_between_orders)                AS max_gap,
        COUNT(*)                                AS order_count
    FROM customer_order_gaps
    WHERE days_between_orders IS NOT NULL
    GROUP BY customer_id
    HAVING COUNT(*) >= 2
)
SELECT
    gs.customer_id,
    c.acquisition_channel,
    c.region,
    gs.avg_days_between_orders,
    gs.max_gap,
    gs.order_count,
    r.segment                                   AS current_segment,
    r.recency_days,
    -- Flag if recency > 2× their average purchase cycle
    CASE
        WHEN r.recency_days > gs.avg_days_between_orders * 2
            THEN 'HIGH — Overdue by 2× purchase cycle'
        WHEN r.recency_days > gs.avg_days_between_orders * 1.5
            THEN 'MEDIUM — Overdue by 1.5× purchase cycle'
        ELSE 'NORMAL'
    END                                         AS churn_risk_flag
FROM customer_gap_stats gs
JOIN customers c ON gs.customer_id = c.customer_id
LEFT JOIN rfm_snapshots r
    ON gs.customer_id = r.customer_id
    AND r.snapshot_date = (SELECT MAX(snapshot_date) FROM rfm_snapshots)
WHERE r.recency_days > gs.avg_days_between_orders
ORDER BY r.recency_days DESC;
