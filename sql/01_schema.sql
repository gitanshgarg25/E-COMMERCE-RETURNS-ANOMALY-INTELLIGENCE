-- ============================================================================
-- 01_schema.sql
-- E-Commerce Returns & Anomaly Intelligence — SQLite Star Schema DDL
-- Enforces primary keys, foreign keys, CHECK constraints, and indexes.
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS Fact_Returns;
DROP TABLE IF EXISTS Fact_Orders;
DROP TABLE IF EXISTS Dim_Date;
DROP TABLE IF EXISTS Dim_Customer;
DROP TABLE IF EXISTS Dim_Location;
DROP TABLE IF EXISTS Dim_Product;
DROP TABLE IF EXISTS Dim_Brand;
DROP TABLE IF EXISTS DQ_Audit_Log;

-- 1. Brand Dimension (REAL catalog brands + DERIVED tier metrics)
CREATE TABLE Dim_Brand (
    brand_id              INTEGER PRIMARY KEY,
    brand_name            TEXT    NOT NULL UNIQUE,
    brand_slug            TEXT    NOT NULL UNIQUE,
    brand_tier            TEXT    NOT NULL CHECK (brand_tier IN ('Premium', 'Mid-Market', 'Value')),
    catalog_sku_count     INTEGER NOT NULL CHECK (catalog_sku_count > 0),
    avg_catalog_price_inr REAL    NOT NULL CHECK (avg_catalog_price_inr > 0),
    primary_category      TEXT    NOT NULL,
    is_focus_brand        INTEGER NOT NULL CHECK (is_focus_brand IN (0, 1))
);

-- 2. Product Dimension (REAL Myntra catalog items + DERIVED standardized categories)
CREATE TABLE Dim_Product (
    product_key        INTEGER PRIMARY KEY,
    product_id         TEXT    NOT NULL,
    sku_code           TEXT    NOT NULL UNIQUE,
    brand_id           INTEGER NOT NULL,
    product_name       TEXT    NOT NULL,
    category_name      TEXT    NOT NULL CHECK (category_name IN (
        'Topwear', 'Bottomwear', 'Ethnic Wear', 'Dresses & Jumpsuits',
        'Footwear', 'Accessories & Beauty', 'Home & Lifestyle'
    )),
    sub_category       TEXT    NOT NULL,
    raw_category       TEXT,
    gender             TEXT    NOT NULL CHECK (gender IN ('Women', 'Men', 'Girls', 'Boys', 'Unisex')),
    material           TEXT    NOT NULL,
    color              TEXT    NOT NULL,
    size_label         TEXT    NOT NULL,
    selling_price_inr  REAL    NOT NULL CHECK (selling_price_inr > 0),
    mrp_inr            REAL    NOT NULL CHECK (mrp_inr >= selling_price_inr),
    discount_pct       REAL    NOT NULL CHECK (discount_pct >= 0 AND discount_pct < 1),
    product_url        TEXT,
    source_dataset     TEXT    NOT NULL CHECK (source_dataset IN ('gatech_myntra', 'promptcloud_myntra', 'hf_json_myntra')),
    is_real_catalog    INTEGER NOT NULL CHECK (is_real_catalog = 1),
    FOREIGN KEY (brand_id) REFERENCES Dim_Brand(brand_id)
);

-- 3. Location Dimension (Indian Tier 1/2/3 cities & 6-digit pincodes)
CREATE TABLE Dim_Location (
    pincode          TEXT PRIMARY KEY CHECK (length(pincode) = 6),
    city             TEXT NOT NULL,
    state            TEXT NOT NULL,
    region           TEXT NOT NULL CHECK (region IN ('North', 'South', 'West', 'East', 'Central')),
    city_tier        TEXT NOT NULL CHECK (city_tier IN ('Tier 1', 'Tier 2', 'Tier 3')),
    fulfillment_zone TEXT NOT NULL
);

-- 4. Customer Dimension (SYNTHETIC customer profiles; neutral terminology)
CREATE TABLE Dim_Customer (
    customer_id            TEXT PRIMARY KEY,
    signup_date            TEXT NOT NULL,
    customer_age_band      TEXT NOT NULL CHECK (customer_age_band IN ('18-24', '25-34', '35-44', '45+')),
    primary_gender_pref    TEXT NOT NULL CHECK (primary_gender_pref IN ('Women', 'Men', 'Mixed')),
    pincode                TEXT NOT NULL,
    acquisition_channel    TEXT NOT NULL,
    customer_segment_prior TEXT NOT NULL CHECK (customer_segment_prior IN ('Standard', 'Frequent Shopper', 'High-Trial')),
    FOREIGN KEY (pincode) REFERENCES Dim_Location(pincode)
);

-- 5. Date Dimension (Calendar 2025)
CREATE TABLE Dim_Date (
    date_key          TEXT    PRIMARY KEY,
    year              INTEGER NOT NULL,
    quarter           TEXT    NOT NULL,
    month_num         INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name        TEXT    NOT NULL,
    year_month        TEXT    NOT NULL,
    iso_week          INTEGER NOT NULL CHECK (iso_week BETWEEN 1 AND 53),
    week_start_date   TEXT    NOT NULL,
    day_of_week       TEXT    NOT NULL,
    is_weekend        INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    retail_event_flag TEXT    NOT NULL
);

-- 6. Fact Orders (Grain: 1 row per order line item; SYNTHETIC events on REAL catalog)
CREATE TABLE Fact_Orders (
    order_line_id            TEXT    PRIMARY KEY,
    order_id                 TEXT    NOT NULL,
    customer_id              TEXT    NOT NULL,
    product_key              INTEGER NOT NULL,
    brand_id                 INTEGER NOT NULL,
    pincode                  TEXT    NOT NULL,
    order_date               TEXT    NOT NULL,
    delivery_date            TEXT,
    order_status             TEXT    NOT NULL CHECK (order_status IN ('Delivered', 'Cancelled', 'RTO')),
    payment_method           TEXT    NOT NULL CHECK (payment_method IN ('COD', 'UPI', 'Credit Card', 'Debit Card', 'Wallet/NetBanking')),
    payment_group            TEXT    NOT NULL CHECK (payment_group IN ('COD', 'Prepaid')),
    size_ordered             TEXT    NOT NULL,
    quantity                 INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_inr           REAL    NOT NULL CHECK (unit_price_inr > 0),
    order_line_value_inr     REAL    NOT NULL CHECK (order_line_value_inr > 0),
    is_repeat_customer_order INTEGER NOT NULL CHECK (is_repeat_customer_order IN (0, 1)),
    data_origin              TEXT    NOT NULL DEFAULT 'SYNTHETIC_ORDER_ON_REAL_CATALOG',
    CHECK (delivery_date IS NULL OR delivery_date >= order_date),
    FOREIGN KEY (customer_id) REFERENCES Dim_Customer(customer_id),
    FOREIGN KEY (product_key) REFERENCES Dim_Product(product_key),
    FOREIGN KEY (brand_id)    REFERENCES Dim_Brand(brand_id),
    FOREIGN KEY (pincode)     REFERENCES Dim_Location(pincode),
    FOREIGN KEY (order_date)  REFERENCES Dim_Date(date_key)
);

-- 7. Fact Returns (Grain: 1 row per return request; SYNTHETIC events)
CREATE TABLE Fact_Returns (
    return_id                  TEXT    PRIMARY KEY,
    order_line_id              TEXT    NOT NULL,
    order_id                   TEXT    NOT NULL,
    product_key                INTEGER NOT NULL,
    brand_id                   INTEGER NOT NULL,
    customer_id                TEXT    NOT NULL,
    pincode                    TEXT    NOT NULL,
    return_request_date        TEXT    NOT NULL,
    return_completed_date      TEXT,
    days_to_return             INTEGER NOT NULL CHECK (days_to_return >= 0 AND days_to_return <= 45),
    returned_quantity          INTEGER NOT NULL CHECK (returned_quantity > 0),
    return_status              TEXT    NOT NULL CHECK (return_status IN ('Completed', 'Pending', 'Rejected')),
    return_reason              TEXT    NOT NULL,
    reason_group               TEXT    NOT NULL CHECK (reason_group IN (
        'Size/Fit', 'Quality/Defect', 'Image Mismatch', 'Wrong Product',
        'Damaged in Transit', 'Changed Mind', 'Late Delivery'
    )),
    refund_amount_inr          REAL    NOT NULL CHECK (refund_amount_inr >= 0),
    reverse_logistics_cost_inr REAL    NOT NULL CHECK (reverse_logistics_cost_inr >= 0),
    data_origin                TEXT    NOT NULL DEFAULT 'SYNTHETIC_RETURN_EVENT',
    CHECK (return_completed_date IS NULL OR return_completed_date >= return_request_date),
    FOREIGN KEY (order_line_id)       REFERENCES Fact_Orders(order_line_id),
    FOREIGN KEY (product_key)         REFERENCES Dim_Product(product_key),
    FOREIGN KEY (brand_id)            REFERENCES Dim_Brand(brand_id),
    FOREIGN KEY (customer_id)         REFERENCES Dim_Customer(customer_id),
    FOREIGN KEY (pincode)             REFERENCES Dim_Location(pincode),
    FOREIGN KEY (return_request_date) REFERENCES Dim_Date(date_key)
);

-- 8. ETL & Data Quality Audit Log
CREATE TABLE DQ_Audit_Log (
    audit_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    run_timestamp TEXT    NOT NULL,
    stage         TEXT    NOT NULL,
    table_name    TEXT    NOT NULL,
    check_name    TEXT    NOT NULL,
    severity      TEXT    NOT NULL CHECK (severity IN ('PASS', 'INFO', 'WARNING', 'FAIL')),
    issue_count   INTEGER NOT NULL,
    details       TEXT
);

-- Analytical Performance Indexes
CREATE INDEX idx_orders_date     ON Fact_Orders(order_date);
CREATE INDEX idx_orders_brand    ON Fact_Orders(brand_id);
CREATE INDEX idx_orders_product  ON Fact_Orders(product_key);
CREATE INDEX idx_orders_customer ON Fact_Orders(customer_id);
CREATE INDEX idx_orders_pincode  ON Fact_Orders(pincode);
CREATE INDEX idx_orders_order_id ON Fact_Orders(order_id);
CREATE INDEX idx_returns_line    ON Fact_Returns(order_line_id);
CREATE INDEX idx_returns_date    ON Fact_Returns(return_request_date);
CREATE INDEX idx_returns_brand   ON Fact_Returns(brand_id);
CREATE INDEX idx_returns_reason  ON Fact_Returns(reason_group);
