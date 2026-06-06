-- =============================================================
-- Customer Revenue Analytics Platform
-- Cohort Analysis
-- =============================================================


-- -------------------------------------------------------------
-- 1. Acquisition Cohort Definition
--    Assigns each customer to their month-of-first-purchase cohort
-- -------------------------------------------------------------
CREATE OR REPLACE VIEW customer_cohorts AS
SELECT
    c.customer_id,
    c.acquisition_channel,
    c.region,
    DATE_TRUNC('month', c.acquisition_date)    AS cohort_month,
    TO_CHAR(DATE_TRUNC('month', c.acquisition_date), 'YYYY-MM') AS cohort_label
FROM customers c;


-- -------------------------------------------------------------
-- 2. Cohort Retention Matrix
--    For each cohort, count how many customers are still active
--    at 1, 2, 3 ... N months after acquisition
-- -------------------------------------------------------------
WITH cohort_orders AS (
    SELECT
        cc.customer_id,
        cc.cohort_month,
        DATE_TRUNC('month', o.order_date)      AS order_month,
        -- Months since acquisition (0 = acquisition month)
        EXTRACT(YEAR FROM AGE(
            DATE_TRUNC('month', o.order_date),
            cc.cohort_month
        )) * 12
        + EXTRACT(MONTH FROM AGE(
            DATE_TRUNC('month', o.order_date),
            cc.cohort_month
        ))                                     AS period_number
    FROM customer_cohorts cc
    JOIN orders o ON cc.customer_id = o.customer_id
    WHERE o.order_status = 'Completed'
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_id)            AS cohort_size
    FROM customer_cohorts
    GROUP BY cohort_month
),
retention_data AS (
    SELECT
        co.cohort_month,
        co.period_number,
        COUNT(DISTINCT co.customer_id)         AS active_customers
    FROM cohort_orders co
    GROUP BY co.cohort_month, co.period_number
)
SELECT
    TO_CHAR(rd.cohort_month, 'YYYY-MM')        AS cohort,
    cs.cohort_size,
    rd.period_number                           AS months_since_acquisition,
    rd.active_customers,
    ROUND(
        rd.active_customers::DECIMAL / cs.cohort_size * 100, 1
    )                                          AS retention_rate_pct
FROM retention_data rd
JOIN cohort_sizes cs ON rd.cohort_month = cs.cohort_month
ORDER BY rd.cohort_month, rd.period_number;


-- -------------------------------------------------------------
-- 3. Cohort Revenue — Average Revenue per Customer Over Time
-- -------------------------------------------------------------
WITH cohort_revenue AS (
    SELECT
        cc.cohort_month,
        EXTRACT(YEAR FROM AGE(
            DATE_TRUNC('month', o.order_date), cc.cohort_month
        )) * 12
        + EXTRACT(MONTH FROM AGE(
            DATE_TRUNC('month', o.order_date), cc.cohort_month
        ))                                     AS period_number,
        SUM(o.net_revenue)                     AS period_revenue,
        COUNT(DISTINCT o.customer_id)          AS active_customers
    FROM customer_cohorts cc
    JOIN orders o ON cc.customer_id = o.customer_id
    WHERE o.order_status = 'Completed'
    GROUP BY cc.cohort_month, period_number
),
cohort_sizes AS (
    SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_size
    FROM customer_cohorts
    GROUP BY cohort_month
)
SELECT
    TO_CHAR(cr.cohort_month, 'YYYY-MM')        AS cohort,
    cs.cohort_size,
    cr.period_number,
    cr.active_customers,
    ROUND(cr.period_revenue, 2)                AS period_revenue,
    ROUND(cr.period_revenue / NULLIF(cr.active_customers, 0), 2) AS avg_revenue_per_active,
    ROUND(cr.period_revenue / cs.cohort_size, 2)  AS avg_revenue_per_cohort_member,
    -- Cumulative revenue per cohort member
    ROUND(SUM(cr.period_revenue / cs.cohort_size) OVER (
        PARTITION BY cr.cohort_month
        ORDER BY cr.period_number
    ), 2)                                      AS cumulative_ltv
FROM cohort_revenue cr
JOIN cohort_sizes cs ON cr.cohort_month = cs.cohort_month
ORDER BY cr.cohort_month, cr.period_number;


-- -------------------------------------------------------------
-- 4. Channel Cohort Comparison
--    Which acquisition channels produce the best long-term retention?
-- -------------------------------------------------------------
WITH cohort_channel_retention AS (
    SELECT
        c.acquisition_channel,
        DATE_TRUNC('month', c.acquisition_date) AS cohort_month,
        COUNT(DISTINCT c.customer_id)           AS cohort_size,
        -- Customers still active at 3 months
        COUNT(DISTINCT CASE
            WHEN EXTRACT(MONTH FROM AGE(
                DATE_TRUNC('month', o.order_date),
                DATE_TRUNC('month', c.acquisition_date)
            )) >= 3 THEN o.customer_id END)     AS active_at_3m,
        -- Customers still active at 6 months
        COUNT(DISTINCT CASE
            WHEN EXTRACT(MONTH FROM AGE(
                DATE_TRUNC('month', o.order_date),
                DATE_TRUNC('month', c.acquisition_date)
            )) >= 6 THEN o.customer_id END)     AS active_at_6m
    FROM customers c
    LEFT JOIN orders o
        ON c.customer_id = o.customer_id
        AND o.order_status = 'Completed'
    GROUP BY c.acquisition_channel, DATE_TRUNC('month', c.acquisition_date)
)
SELECT
    acquisition_channel,
    SUM(cohort_size)                           AS total_customers,
    ROUND(AVG(active_at_3m::DECIMAL / NULLIF(cohort_size, 0) * 100), 1) AS avg_3m_retention_pct,
    ROUND(AVG(active_at_6m::DECIMAL / NULLIF(cohort_size, 0) * 100), 1) AS avg_6m_retention_pct
FROM cohort_channel_retention
GROUP BY acquisition_channel
ORDER BY avg_6m_retention_pct DESC;
