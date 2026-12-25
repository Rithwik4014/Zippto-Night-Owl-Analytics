PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cost_parameters (
    param_name  TEXT PRIMARY KEY,
    param_value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_cost_rider_by_hour (
    hour                 INTEGER PRIMARY KEY CHECK (hour BETWEEN 0 AND 23),
    rider_cost_per_order REAL NOT NULL CHECK (rider_cost_per_order >= 0)
);

CREATE TABLE IF NOT EXISTS dim_stores (
    store_id      TEXT PRIMARY KEY,
    city          TEXT NOT NULL,
    night_enabled INTEGER NOT NULL CHECK (night_enabled IN (0, 1))
);

CREATE TABLE IF NOT EXISTS dim_riders (
    rider_id TEXT PRIMARY KEY,
    city     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id TEXT PRIMARY KEY,
    city        TEXT NOT NULL,
    signup_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_experiment_assignment (
    customer_id      TEXT PRIMARY KEY,
    experiment_group TEXT NOT NULL CHECK (experiment_group IN ('control', 'free_delivery')),
    assigned_at      TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id)
);

CREATE TABLE IF NOT EXISTS store_nights (
    store_id               TEXT NOT NULL,
    night_date             TEXT NOT NULL,
    city                   TEXT NOT NULL,
    fixed_store_cost       REAL NOT NULL,
    delivered_night_orders INTEGER NOT NULL,
    cost_per_order         REAL,
    PRIMARY KEY (store_id, night_date),
    FOREIGN KEY (store_id) REFERENCES dim_stores(store_id)
);

CREATE TABLE IF NOT EXISTS delivered_orders (
    order_id                  TEXT PRIMARY KEY,
    customer_id               TEXT NOT NULL,
    store_id                  TEXT NOT NULL,
    rider_id                  TEXT NOT NULL,
    city                      TEXT NOT NULL,
    city_raw                  TEXT NOT NULL,
    created_at_raw            TEXT NOT NULL,
    created_at_ist            TEXT NOT NULL,
    source_system             TEXT NOT NULL,
    was_utc                   INTEGER NOT NULL CHECK (was_utc IN (0, 1)),
    ist_date                  TEXT NOT NULL,
    ist_hour                  INTEGER NOT NULL CHECK (ist_hour BETWEEN 0 AND 23),
    is_night                  INTEGER NOT NULL CHECK (is_night IN (0, 1)),
    period                    TEXT NOT NULL CHECK (period IN ('night', 'day')),
    is_post_launch            INTEGER NOT NULL CHECK (is_post_launch IN (0, 1)),
    store_night_enabled       INTEGER NOT NULL CHECK (store_night_enabled IN (0, 1)),
    status                    TEXT NOT NULL CHECK (status = 'DELIVERED'),
    gmv                       REAL NOT NULL CHECK (gmv > 0),
    discount                  REAL NOT NULL CHECK (discount >= 0),
    delivery_fee              REAL NOT NULL CHECK (delivery_fee >= 0),
    promo_code                TEXT,
    promised_minutes          INTEGER NOT NULL CHECK (promised_minutes > 0),
    delivered_minutes         REAL NOT NULL CHECK (delivered_minutes > 0),
    is_on_time                INTEGER NOT NULL CHECK (is_on_time IN (0, 1)),
    has_refund                INTEGER NOT NULL CHECK (has_refund IN (0, 1)),
    refund_gmv                REAL NOT NULL CHECK (refund_gmv <= 0),
    refund_event_at_ist       TEXT,
    net_gmv                   REAL NOT NULL,
    rider_cost                REAL NOT NULL,
    packaging_cost            REAL NOT NULL,
    store_night_cost_allocated REAL NOT NULL,
    gross_margin_pre_refund   REAL NOT NULL,
    net_revenue_pre_refund    REAL NOT NULL,
    cm_pre_refund_excl_store  REAL NOT NULL,
    cm_pre_refund             REAL NOT NULL,
    gross_margin_refund_adj   REAL NOT NULL,
    net_revenue_refund_adj    REAL NOT NULL,
    cm_refund_adj_excl_store  REAL NOT NULL,
    cm_refund_adj             REAL NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    FOREIGN KEY (store_id) REFERENCES dim_stores(store_id),
    FOREIGN KEY (rider_id) REFERENCES dim_riders(rider_id),
    FOREIGN KEY (ist_hour) REFERENCES dim_cost_rider_by_hour(hour)
);

CREATE TABLE IF NOT EXISTS refunds (
    refund_order_id       TEXT PRIMARY KEY,
    base_order_id         TEXT NOT NULL UNIQUE,
    customer_id           TEXT NOT NULL,
    store_id              TEXT NOT NULL,
    rider_id              TEXT NOT NULL,
    city                  TEXT NOT NULL,
    city_raw              TEXT NOT NULL,
    refund_event_at_raw   TEXT NOT NULL,
    refund_event_at_ist   TEXT NOT NULL,
    refund_event_date     TEXT NOT NULL,
    refund_event_hour     INTEGER NOT NULL CHECK (refund_event_hour BETWEEN 0 AND 23),
    refund_source_system  TEXT NOT NULL,
    refund_was_utc        INTEGER NOT NULL CHECK (refund_was_utc IN (0, 1)),
    refund_gmv            REAL NOT NULL CHECK (refund_gmv < 0),
    refund_abs_gmv        REAL NOT NULL CHECK (refund_abs_gmv > 0),
    parent_order_at_ist   TEXT NOT NULL,
    parent_order_date     TEXT NOT NULL,
    parent_order_hour     INTEGER NOT NULL CHECK (parent_order_hour BETWEEN 0 AND 23),
    parent_is_night       INTEGER NOT NULL CHECK (parent_is_night IN (0, 1)),
    parent_is_post_launch INTEGER NOT NULL CHECK (parent_is_post_launch IN (0, 1)),
    parent_gmv            REAL NOT NULL,
    is_full_refund        INTEGER NOT NULL CHECK (is_full_refund IN (0, 1)),
    FOREIGN KEY (base_order_id) REFERENCES delivered_orders(order_id),
    FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    FOREIGN KEY (store_id) REFERENCES dim_stores(store_id),
    FOREIGN KEY (rider_id) REFERENCES dim_riders(rider_id)
);

CREATE TABLE IF NOT EXISTS cancelled_orders (
    order_id          TEXT PRIMARY KEY,
    customer_id       TEXT NOT NULL,
    store_id          TEXT NOT NULL,
    rider_id          TEXT NOT NULL,
    city              TEXT NOT NULL,
    city_raw          TEXT NOT NULL,
    created_at_raw    TEXT NOT NULL,
    created_at_ist    TEXT NOT NULL,
    source_system     TEXT NOT NULL,
    was_utc           INTEGER NOT NULL CHECK (was_utc IN (0, 1)),
    ist_date          TEXT NOT NULL,
    ist_hour          INTEGER NOT NULL CHECK (ist_hour BETWEEN 0 AND 23),
    is_night          INTEGER NOT NULL CHECK (is_night IN (0, 1)),
    is_post_launch    INTEGER NOT NULL CHECK (is_post_launch IN (0, 1)),
    gmv               REAL NOT NULL,
    discount          REAL NOT NULL,
    delivery_fee      REAL NOT NULL,
    promo_code        TEXT,
    promised_minutes  INTEGER NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    FOREIGN KEY (store_id) REFERENCES dim_stores(store_id),
    FOREIGN KEY (rider_id) REFERENCES dim_riders(rider_id)
);

CREATE TABLE IF NOT EXISTS test_orders_removed (
    raw_row_num      INTEGER NOT NULL,
    order_id         TEXT NOT NULL,
    customer_id      TEXT NOT NULL,
    store_id         TEXT NOT NULL,
    rider_id         TEXT NOT NULL,
    city_raw         TEXT NOT NULL,
    city             TEXT NOT NULL,
    created_at_raw   TEXT NOT NULL,
    created_at_ist   TEXT NOT NULL,
    source_system    TEXT NOT NULL,
    was_utc          INTEGER NOT NULL,
    status           TEXT NOT NULL,
    gmv              REAL NOT NULL,
    discount         REAL NOT NULL,
    delivery_fee     REAL NOT NULL,
    promo_code       TEXT,
    promised_minutes INTEGER NOT NULL,
    delivered_minutes REAL,
    is_test          INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS duplicate_audit_log (
    raw_row_num    INTEGER PRIMARY KEY,
    order_id       TEXT NOT NULL,
    is_retained    INTEGER NOT NULL CHECK (is_retained IN (0, 1)),
    dup_type       TEXT NOT NULL,
    diff_columns   TEXT,
    selection_rule TEXT NOT NULL,
    city_raw       TEXT NOT NULL,
    city           TEXT NOT NULL,
    created_at_raw TEXT NOT NULL,
    created_at_ist TEXT NOT NULL,
    source_system  TEXT NOT NULL,
    was_utc        INTEGER NOT NULL,
    status         TEXT NOT NULL,
    is_test        INTEGER NOT NULL,
    gmv            REAL NOT NULL,
    discount       REAL NOT NULL,
    delivery_fee   REAL NOT NULL,
    promo_code     TEXT
);

CREATE TABLE IF NOT EXISTS cleaning_log (
    step_order  INTEGER PRIMARY KEY,
    step_name   TEXT NOT NULL,
    rows_before INTEGER,
    rows_after  INTEGER,
    rows_delta  INTEGER,
    notes       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_delivered_post_night ON delivered_orders(is_post_launch, is_night);
CREATE INDEX IF NOT EXISTS idx_delivered_city ON delivered_orders(city);
CREATE INDEX IF NOT EXISTS idx_delivered_store_date ON delivered_orders(store_id, ist_date);
CREATE INDEX IF NOT EXISTS idx_delivered_customer ON delivered_orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_delivered_cust_post_night ON delivered_orders(customer_id, is_post_launch, is_night);
CREATE INDEX IF NOT EXISTS idx_refunds_parent_flags ON refunds(parent_is_post_launch, parent_is_night);
CREATE INDEX IF NOT EXISTS idx_dup_order_id ON duplicate_audit_log(order_id);

-- Intention-to-treat view covering ALL 42,000 assigned users (including 0-order users).
DROP VIEW IF EXISTS vw_experiment_itt;
CREATE VIEW vw_experiment_itt AS
WITH user_night AS (
    SELECT
        customer_id,
        COUNT(order_id) AS post_launch_night_orders,
        SUM(gmv) AS post_launch_night_gmv,
        SUM(net_gmv) AS post_launch_night_net_gmv,
        SUM(delivery_fee) AS post_launch_night_delivery_fee,
        SUM(cm_pre_refund) AS post_launch_night_cm_pre_refund,
        SUM(cm_refund_adj) AS post_launch_night_cm_refund_adj
    FROM delivered_orders
    WHERE is_post_launch = 1
      AND is_night = 1
    GROUP BY customer_id
)
SELECT
    e.customer_id,
    e.experiment_group,
    e.assigned_at,
    c.city,
    c.signup_date,
    COALESCE(u.post_launch_night_orders, 0) AS post_launch_night_orders,
    COALESCE(u.post_launch_night_gmv, 0.0) AS post_launch_night_gmv,
    COALESCE(u.post_launch_night_net_gmv, 0.0) AS post_launch_night_net_gmv,
    COALESCE(u.post_launch_night_delivery_fee, 0.0) AS post_launch_night_delivery_fee,
    COALESCE(u.post_launch_night_cm_pre_refund, 0.0) AS post_launch_night_cm_pre_refund,
    COALESCE(u.post_launch_night_cm_refund_adj, 0.0) AS post_launch_night_cm_refund_adj
FROM dim_experiment_assignment e
JOIN dim_customers c
    ON e.customer_id = c.customer_id
LEFT JOIN user_night u
    ON e.customer_id = u.customer_id;
