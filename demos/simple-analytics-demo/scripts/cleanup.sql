-- =====================================================
-- Simple Analytics Demo - Cleanup Script
-- =====================================================
-- This script removes ALL resources created by the demo
-- =====================================================

-- Drop Streamlit app first
DROP STREAMLIT IF EXISTS SIMPLE_ANALYTICS_DB.DATA.ANALYTICS_APP;

-- Drop all views
DROP VIEW IF EXISTS SIMPLE_ANALYTICS_DB.DATA.CUSTOMER_SUMMARY;
DROP VIEW IF EXISTS SIMPLE_ANALYTICS_DB.DATA.COUNTRY_ANALYSIS;
DROP VIEW IF EXISTS SIMPLE_ANALYTICS_DB.DATA.TIER_ANALYSIS;

-- Drop all tables
DROP TABLE IF EXISTS SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS;

-- Drop file format
DROP FILE FORMAT IF EXISTS SIMPLE_ANALYTICS_DB.DATA.CSV_FORMAT;

-- Drop stage
DROP STAGE IF EXISTS SIMPLE_ANALYTICS_DB.DATA.DATA_STAGE;

-- Drop schema
DROP SCHEMA IF EXISTS SIMPLE_ANALYTICS_DB.DATA CASCADE;

-- Drop database
DROP DATABASE IF EXISTS SIMPLE_ANALYTICS_DB CASCADE;

-- Drop warehouse
DROP WAREHOUSE IF EXISTS SIMPLE_ANALYTICS_WH;

SELECT 'Cleanup Complete - Simple Analytics Demo removed' AS STATUS;




