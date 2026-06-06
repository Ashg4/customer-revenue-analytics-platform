-- =============================================================
-- Customer Revenue Analytics Platform
-- Retention & Churn Analysis
-- =============================================================


-- -------------------------------------------------------------
-- 1. Monthly Active Customers & Retention Rate
-- -------------------------------------------------------------
WITH monthly_actives AS (
    SELECT
        DATE_TRUNC('month', order_date)         AS month,
        COUNT(DISTINCT customer_id)             AS active_customers
    FROM orders
    WHERE order_status = 'Completed'
    GROUP BY DATE_TRUNC('month', order_date)
),
new_customers AS (
    SELECT
        DATE_TRUNC('month', acquisition_date)   AS month,
        COUNT(DISTINCT customer_id)             AS new_customers
    FROM customers
    GROUP BY DATE_TRUNC('month', acquisition_date)
)
SELECT
    TO_CHAR(ma.month, 'YYYY-MM')                AS month,
    ma.active_customers,
    COALESCE(nc.new_customers, 0)               AS new_customers,
    ma.active_customers - COALESCE(nc.new_customers, 0) AS retained_customers,
    LAG(ma.active_customers) OVER (ORDER BY ma.month) AS prev_month_actives,
    ROUND(
        (ma.active_customers - COALESCE(nc.new_customers, 0))::DECIMAL
        / NULLIF(LAG(ma.active_customers) OVER (ORDER BY ma.month), 0) * 100,
        1
    )                                           AS retention_rate_pct,
    ROUND(
        100 - (ma.active_customers - COALESCE(nc.new_customers, 0))::DECIMAL
        / NULLIF(LAG(ma.active_customers) OVER (ORDER BY ma.month), 0) * 100,
        1
    )                                           AS churn_rate_pct
FROM monthly_actives ma
LEFT JOIN new_customers nc ON ma.month = nc.month
ORDER BY ma.month;


-- -------------------------------------------------------------
-- 2. Churned Customer Profile
--    Customers with no order in 90+ days (configurable threshold)
-- -------------------------------------------------------------
WITH last_order AS (
    SELECT
        customer_id,
        MAX(order_date)                         AS last_order_date,
        COUNT(DISTINCT order_id)                AS total_orders,
        SUM(net_revenue)                        AS total_revenue
    FROM orders
    WHERE order_status = 'Completed'
    GROUP BY customer_id
)
SELECT
    c.customer_id,
    c.acquisition_channel,
    c.region,
    c.acquisition_date,
    lo.last_order_date,
    lo.total_orders,
    ROUND(lo.total_revenue, 2)                  AS total_revenue,
    CURRENT_DATE - lo.last_order_date           AS days_since_last_order,
    CASE
        WHEN CURRENT_DATE - lo.last_order_date >= 180 THEN 'Churned (180+ days)'
        WHEN CURRENT_DATE - lo.last_order_date >= 90  THEN 'At Risk (90–179 days)'
        WHEN CURRENT_DATE - lo.last_order_date >= 60  THEN 'Slipping (60–89 days)'
        ELSE 'Active'
    END                                         AS churn_status
FROM customers c
JOIN last_order lo ON c.customer_id = lo.customer_id
WHERE CURRENT_DATE - lo.last_order_date >= 60
ORDER BY days_since_last_order DESC;


-- -------------------------------------------------------------
-- 3. Win-Back Revenue Opportunity
--    Estimate potential recovery from at-risk customers
-- -------------------------------------------------------------
WITH churn_candidates AS (
    SELECT
        c.customer_id,
        c.acquisition_channel,
        c.region,
        lo.last_order_date,
        lo.total_orders,
        lo.total_revenue,
        lo.total_revenue / NULLIF(lo.total_orders, 0) AS avg_order_value,
        CURRENT_DATE - lo.last_order_date      AS days_inactive
    FROM customers c
    JOIN (
        SELECT customer_id,
               MAX(order_date)      AS last_order_date,
               COUNT(order_id)      AS total_orders,
               SUM(net_revenue)     AS total_revenue
        FROM orders WHERE order_status = 'Completed'
        GROUP BY customer_id
    ) lo ON c.customer_id = lo.customer_id
    WHERE CURRENT_DATE - lo.last_order_date BETWEEN 60 AND 179
)
SELECT
    acquisition_channel,
    region,
    COUNT(customer_id)                          AS at_risk_customers,
    ROUND(AVG(avg_order_value), 2)              AS avg_order_value,
    -- Estimated win-back revenue assuming 20% reactivation rate
    ROUND(COUNT(customer_id) * 0.20 * AVG(avg_order_value), 2) AS estimated_winback_revenue
FROM churn_candidates
GROUP BY acquisition_channel, region
ORDER BY estimated_winback_revenue DESC;


-- -------------------------------------------------------------
-- 4. Segment Migration — RFM Change Over Time
--    How customers move between segments (requires 2 snapshots)
-- -------------------------------------------------------------
SELECT
    s1.customer_id,
    s1.segment                                  AS segment_t0,
    s2.segment                                  AS segment_t1,
    s1.rfm_score                                AS rfm_score_t0,
    s2.rfm_score                                AS rfm_score_t1,
    s2.rfm_score - s1.rfm_score                 AS rfm_delta,
    CASE
        WHEN s2.rfm_score > s1.rfm_score THEN 'Upgraded'
        WHEN s2.rfm_score < s1.rfm_score THEN 'Downgraded'
        ELSE 'Stable'
    END                                         AS migration_direction
FROM rfm_snapshots s1
JOIN rfm_snapshots s2
    ON s1.customer_id = s2.customer_id
    AND s2.snapshot_date > s1.snapshot_date
    -- Only compare adjacent snapshots
    AND s2.snapshot_date = (
        SELECT MIN(s3.snapshot_date)
        FROM rfm_snapshots s3
        WHERE s3.customer_id = s1.customer_id
          AND s3.snapshot_date > s1.snapshot_date
    )
ORDER BY rfm_delta ASC;
