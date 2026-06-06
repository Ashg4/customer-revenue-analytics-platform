-- =============================================================
-- Customer Revenue Analytics Platform
-- Schema Definition
-- =============================================================

-- -------------------------------------------------------------
-- Customers
-- -------------------------------------------------------------
CREATE TABLE customers (
    customer_id         VARCHAR(10)     PRIMARY KEY,
    first_name          VARCHAR(50),
    last_name           VARCHAR(50),
    email               VARCHAR(150)    UNIQUE,
    acquisition_date    DATE,
    acquisition_channel VARCHAR(50),
    region              VARCHAR(50),
    country             VARCHAR(50)     DEFAULT 'Brazil',
    age_group           VARCHAR(10),
    gender              CHAR(1),
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP
);

-- -------------------------------------------------------------
-- Orders
-- -------------------------------------------------------------
CREATE TABLE orders (
    order_id            VARCHAR(12)     PRIMARY KEY,
    customer_id         VARCHAR(10)     REFERENCES customers(customer_id),
    order_date          DATE            NOT NULL,
    channel             VARCHAR(50),
    region              VARCHAR(50),
    order_status        VARCHAR(20)     DEFAULT 'Completed',
    gross_revenue       DECIMAL(10,2),
    discount_amount     DECIMAL(10,2)   DEFAULT 0,
    net_revenue         DECIMAL(10,2),
    items_count         INT,
    payment_method      VARCHAR(30),
    ab_variant          CHAR(1),        -- 'A' = control, 'B' = variant
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP
);

-- -------------------------------------------------------------
-- Transactions (line items)
-- -------------------------------------------------------------
CREATE TABLE transactions (
    transaction_id      SERIAL          PRIMARY KEY,
    order_id            VARCHAR(12)     REFERENCES orders(order_id),
    customer_id         VARCHAR(10)     REFERENCES customers(customer_id),
    transaction_date    DATE            NOT NULL,
    product_category    VARCHAR(50),
    product_name        VARCHAR(150),
    quantity            INT,
    unit_price          DECIMAL(10,2),
    line_revenue        DECIMAL(10,2),
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP
);

-- -------------------------------------------------------------
-- RFM Snapshots (materialized periodically)
-- -------------------------------------------------------------
CREATE TABLE rfm_snapshots (
    id                  SERIAL          PRIMARY KEY,
    snapshot_date       DATE            NOT NULL,
    customer_id         VARCHAR(10)     REFERENCES customers(customer_id),
    recency_days        INT,
    frequency           INT,
    monetary_value      DECIMAL(10,2),
    r_score             INT             CHECK (r_score BETWEEN 1 AND 5),
    f_score             INT             CHECK (f_score BETWEEN 1 AND 5),
    m_score             INT             CHECK (m_score BETWEEN 1 AND 5),
    rfm_score           INT,            -- composite: r+f+m (3–15)
    segment             VARCHAR(20),
    UNIQUE (snapshot_date, customer_id)
);

-- -------------------------------------------------------------
-- Indexes
-- -------------------------------------------------------------
CREATE INDEX idx_orders_customer      ON orders (customer_id);
CREATE INDEX idx_orders_date          ON orders (order_date);
CREATE INDEX idx_orders_channel       ON orders (channel);
CREATE INDEX idx_orders_region        ON orders (region);
CREATE INDEX idx_orders_ab            ON orders (ab_variant);
CREATE INDEX idx_transactions_order   ON transactions (order_id);
CREATE INDEX idx_transactions_customer ON transactions (customer_id);
CREATE INDEX idx_transactions_date    ON transactions (transaction_date);
CREATE INDEX idx_rfm_customer         ON rfm_snapshots (customer_id);
CREATE INDEX idx_rfm_segment          ON rfm_snapshots (segment);
CREATE INDEX idx_customers_channel    ON customers (acquisition_channel);
CREATE INDEX idx_customers_cohort     ON customers (acquisition_date);
