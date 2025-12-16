-- Simple Analytics Demo Setup Script
-- This script creates all necessary database objects for the demo
-- It is idempotent - safe to run multiple times

-- =============================================================================
-- SECTION: Tables and Data
-- =============================================================================

-- Create customers table
CREATE OR REPLACE TABLE SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS (
    customer_id INTEGER,
    customer_name VARCHAR(100),
    email VARCHAR(255),
    country VARCHAR(50),
    signup_date DATE,
    total_purchases DECIMAL(10,2),
    customer_tier VARCHAR(20)
);

-- Create file format for CSV loading
CREATE OR REPLACE FILE FORMAT SIMPLE_ANALYTICS_DB.DATA.CSV_FORMAT
    TYPE = 'CSV'
    SKIP_HEADER = 1
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    NULL_IF = ('NULL', 'null', '');

-- Load sample data from stage
COPY INTO SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS
FROM @SIMPLE_ANALYTICS_DB.DATA.DATA_STAGE/customers.csv
FILE_FORMAT = SIMPLE_ANALYTICS_DB.DATA.CSV_FORMAT
ON_ERROR = 'CONTINUE';

-- =============================================================================
-- SECTION: Analytical Views
-- =============================================================================

-- Create customer summary view
CREATE OR REPLACE VIEW SIMPLE_ANALYTICS_DB.DATA.CUSTOMER_SUMMARY AS
SELECT 
    COUNT(*) as total_customers,
    COUNT(DISTINCT country) as countries,
    SUM(total_purchases) as total_revenue,
    AVG(total_purchases) as avg_customer_value,
    MIN(signup_date) as earliest_signup,
    MAX(signup_date) as latest_signup
FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS;

-- Create country analysis view
CREATE OR REPLACE VIEW SIMPLE_ANALYTICS_DB.DATA.COUNTRY_ANALYSIS AS
SELECT 
    country,
    COUNT(*) as customer_count,
    SUM(total_purchases) as total_revenue,
    AVG(total_purchases) as avg_revenue_per_customer,
    COUNT(CASE WHEN customer_tier = 'Gold' THEN 1 END) as gold_customers,
    COUNT(CASE WHEN customer_tier = 'Silver' THEN 1 END) as silver_customers,
    COUNT(CASE WHEN customer_tier = 'Bronze' THEN 1 END) as bronze_customers
FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS
GROUP BY country
ORDER BY total_revenue DESC;

-- Create tier analysis view
CREATE OR REPLACE VIEW SIMPLE_ANALYTICS_DB.DATA.TIER_ANALYSIS AS
SELECT 
    customer_tier,
    COUNT(*) as customer_count,
    SUM(total_purchases) as total_revenue,
    AVG(total_purchases) as avg_revenue,
    MIN(total_purchases) as min_revenue,
    MAX(total_purchases) as max_revenue
FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS
GROUP BY customer_tier
ORDER BY 
    CASE customer_tier
        WHEN 'Gold' THEN 1
        WHEN 'Silver' THEN 2
        WHEN 'Bronze' THEN 3
        ELSE 4
    END;

-- =============================================================================
-- SECTION: Permissions
-- =============================================================================

-- Grant usage on database and schema
GRANT USAGE ON DATABASE SIMPLE_ANALYTICS_DB TO ROLE PUBLIC;
GRANT USAGE ON SCHEMA SIMPLE_ANALYTICS_DB.DATA TO ROLE PUBLIC;

-- Grant select on all tables and views
GRANT SELECT ON ALL TABLES IN SCHEMA SIMPLE_ANALYTICS_DB.DATA TO ROLE PUBLIC;
GRANT SELECT ON ALL VIEWS IN SCHEMA SIMPLE_ANALYTICS_DB.DATA TO ROLE PUBLIC;

-- Grant usage on warehouse
GRANT USAGE ON WAREHOUSE SIMPLE_ANALYTICS_WH TO ROLE PUBLIC;

-- =============================================================================
-- SECTION: Setup Complete
-- =============================================================================

-- Verify data loaded correctly
SELECT 'Setup Complete - Customer Count: ' || COUNT(*)::VARCHAR as status
FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS;
