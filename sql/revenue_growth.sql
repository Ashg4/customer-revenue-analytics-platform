-- =============================================================
-- Customer Revenue Analytics Platform
-- Revenue Growth Analysis
-- =============================================================


-- -------------------------------------------------------------
-- 1. Monthly Revenue Summary with MoM Growth
-- -------------------------------------------------------------
WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC('month', order_date)     AS month,
        COUNT(DISTINCT order_id)            AS total_orders,
        COUNT(DISTINCT customer_id)         AS active_customers,
        SUM(net_revenue)                    AS total_revenue,
        AVG(net_revenue)                    AS avg_order_value,
        SUM(discount_amount)                AS total_discounts
    FROM orders
    WHERE order_status = 'Completed'
    GROUP BY DATE_TRUNC('month', order_date)
)
SELECT
    TO_CHAR(month, 'YYYY-MM')              AS month,
    total_orders,
    active_customers,
    ROUND(total_revenue, 2)                AS total_revenue,
    ROUND(avg_order_value, 2)              AS avg_order_value,
    ROUND(total_discounts, 2)              AS total_discounts,
    -- MoM revenue change
    LAG(total_revenue) OVER (ORDER BY month) AS prev_month_revenue,
    ROUND(
        (total_revenue - LAG(total_revenue) OVER (ORDER BY month))
        / NULLIF(LAG(total_revenue) OVER (ORDER BY month), 0) * 100,
        1
    )                                       AS mom_revenue_growth_pct,
    -- Rolling 3-month average
    ROUND(AVG(total_revenue) OVER (
        ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2)                                   AS rolling_3m_revenue
FROM monthly_revenue
ORDER BY month;


-- -------------------------------------------------------------
-- 2. Revenue by Channel with Growth Trends
-- -------------------------------------------------------------
WITH channel_monthly AS (
    SELECT
        DATE_TRUNC('month', order_date)     AS month,
        channel,
        COUNT(DISTINCT order_id)            AS orders,
        COUNT(DISTINCT customer_id)         AS customers,
        SUM(net_revenue)                    AS revenue
    FROM orders
    WHERE order_status = 'Completed'
    GROUP BY DATE_TRUNC('month', order_date), channel
)
SELECT
    TO_CHAR(month, 'YYYY-MM')              AS month,
    channel,
    orders,
    customers,
    ROUND(revenue, 2)                      AS revenue,
    ROUND(revenue / SUM(revenue) OVER (PARTITION BY month) * 100, 1) AS channel_share_pct,
    ROUND(
        (revenue - LAG(revenue) OVER (PARTITION BY channel ORDER BY month))
        / NULLIF(LAG(revenue) OVER (PARTITION BY channel ORDER BY month), 0) * 100,
        1
    )                                       AS mom_channel_growth_pct
FROM channel_monthly
ORDER BY month, revenue DESC;


-- -------------------------------------------------------------
-- 3. Regional Revenue Performance
-- -------------------------------------------------------------
SELECT
    region,
    COUNT(DISTINCT customer_id)             AS unique_customers,
    COUNT(DISTINCT order_id)                AS total_orders,
    ROUND(SUM(net_revenue), 2)              AS total_revenue,
    ROUND(AVG(net_revenue), 2)              AS avg_order_value,
    ROUND(SUM(net_revenue) / COUNT(DISTINCT customer_id), 2) AS revenue_per_customer,
    ROUND(SUM(net_revenue) / SUM(SUM(net_revenue)) OVER () * 100, 1) AS region_share_pct
FROM orders
WHERE order_status = 'Completed'
GROUP BY region
ORDER BY total_revenue DESC;


-- -------------------------------------------------------------
-- 4. A/B Test Analysis — Checkout Flow
-- -------------------------------------------------------------
WITH ab_metrics AS (
    SELECT
        ab_variant,
        COUNT(DISTINCT order_id)            AS completed_orders,
        COUNT(DISTINCT customer_id)         AS customers_exposed,
        SUM(net_revenue)                    AS total_revenue,
        AVG(net_revenue)                    AS avg_order_value,
        SUM(discount_amount)                AS total_discounts
    FROM orders
    WHERE order_status = 'Completed'
      AND ab_variant IS NOT NULL
    GROUP BY ab_variant
)
SELECT
    ab_variant,
    customers_exposed,
    completed_orders,
    ROUND(completed_orders::DECIMAL / NULLIF(customers_exposed, 0) * 100, 2) AS conversion_rate_pct,
    ROUND(avg_order_value, 2)               AS avg_order_value,
    ROUND(total_revenue, 2)                 AS total_revenue,
    ROUND(total_discounts, 2)               AS total_discounts
FROM ab_metrics
ORDER BY ab_variant;


-- -------------------------------------------------------------
-- 5. Customer Lifetime Value Distribution
-- -------------------------------------------------------------
WITH customer_ltv AS (
    SELECT
        o.customer_id,
        c.acquisition_channel,
        c.region,
        c.acquisition_date,
        MIN(o.order_date)                   AS first_order_date,
        MAX(o.order_date)                   AS last_order_date,
        COUNT(DISTINCT o.order_id)          AS total_orders,
        SUM(o.net_revenue)                  AS lifetime_value,
        AVG(o.net_revenue)                  AS avg_order_value,
        MAX(o.order_date) - MIN(o.order_date) AS customer_lifespan_days
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'Completed'
    GROUP BY o.customer_id, c.acquisition_channel, c.region, c.acquisition_date
)
SELECT
    *,
    NTILE(4) OVER (ORDER BY lifetime_value)  AS ltv_quartile,
    ROUND(lifetime_value / NULLIF(customer_lifespan_days, 0), 4) AS daily_revenue_rate
FROM customer_ltv
ORDER BY lifetime_value DESC;
