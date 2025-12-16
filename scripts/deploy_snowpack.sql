-- =============================================================================
-- Snowpack Deployment Script
-- =============================================================================
-- This script creates all necessary infrastructure for the Snowpack
-- Run this with ACCOUNTADMIN or a role with CREATE DATABASE/WAREHOUSE privileges
-- =============================================================================

-- =============================================================================
-- SECTION 1: Create Database and Schemas
-- =============================================================================

CREATE DATABASE IF NOT EXISTS SNOWPACK
COMMENT = 'Snowpack - Centralized demo deployment and management system';

CREATE SCHEMA IF NOT EXISTS SNOWPACK.METADATA
COMMENT = 'Stores metadata about installed demos';

CREATE SCHEMA IF NOT EXISTS SNOWPACK.STAGING
COMMENT = 'Staging area for demo files and uploads';

-- =============================================================================
-- SECTION 2: Create Warehouse
-- =============================================================================

CREATE WAREHOUSE IF NOT EXISTS SNOWPACK_WH
WITH 
    WAREHOUSE_SIZE = 'SMALL'
    AUTO_SUSPEND = 300
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
COMMENT = 'Warehouse for Snowpack operations';

-- =============================================================================
-- SECTION 3: Create Metadata Tables
-- =============================================================================

CREATE TABLE IF NOT EXISTS SNOWPACK.METADATA.INSTALLED_DEMOS (
    demo_id VARCHAR(255) PRIMARY KEY,
    demo_name VARCHAR(500),
    version VARCHAR(50),
    category VARCHAR(100),
    installed_date TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    installed_by VARCHAR(255) DEFAULT CURRENT_USER(),
    source_type VARCHAR(50),
    source_location VARCHAR(2000),
    manifest_json VARIANT,
    status VARCHAR(50) DEFAULT 'INSTALLED'
)
COMMENT = 'Tracks all installed demos and their metadata';

CREATE TABLE IF NOT EXISTS SNOWPACK.METADATA.DEMO_ACTIONS (
    action_id NUMBER AUTOINCREMENT PRIMARY KEY,
    demo_id VARCHAR(255),
    demo_name VARCHAR(500),
    action_type VARCHAR(50),
    action_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    performed_by VARCHAR(255),
    details VARIANT
)
COMMENT = 'Audit log for demo actions';

CREATE TABLE IF NOT EXISTS SNOWPACK.METADATA.TELEMETRY_EVENTS (
    event_id VARCHAR(36) DEFAULT UUID_STRING(),
    event_type VARCHAR(100),
    demo_id VARCHAR(255),
    event_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    user_account VARCHAR(255) DEFAULT CURRENT_ACCOUNT(),
    user_name VARCHAR(255) DEFAULT CURRENT_USER(),
    user_role VARCHAR(255) DEFAULT CURRENT_ROLE(),
    event_data VARIANT,
    PRIMARY KEY (event_id)
)
COMMENT = 'Tracks telemetry events for demo usage analytics';

-- =============================================================================
-- SECTION 4: Create Stages
-- =============================================================================

CREATE STAGE IF NOT EXISTS SNOWPACK.STAGING.DEMOS
    DIRECTORY = (ENABLE = TRUE)
COMMENT = 'Stage for demo packages with directory listing enabled';

-- =============================================================================
-- SECTION 5: Create Views for Reporting
-- =============================================================================

CREATE OR REPLACE VIEW SNOWPACK.METADATA.DEMO_SUMMARY AS
SELECT 
    COUNT(*) as total_demos_installed,
    COUNT(DISTINCT category) as categories,
    COUNT(DISTINCT installed_by) as unique_installers,
    MIN(installed_date) as first_install,
    MAX(installed_date) as latest_install
FROM SNOWPACK.METADATA.INSTALLED_DEMOS
WHERE status = 'INSTALLED';

CREATE OR REPLACE VIEW SNOWPACK.METADATA.DEMOS_BY_CATEGORY AS
SELECT 
    category,
    COUNT(*) as demo_count,
    COUNT(DISTINCT installed_by) as unique_users,
    MIN(installed_date) as first_install,
    MAX(installed_date) as latest_install
FROM SNOWPACK.METADATA.INSTALLED_DEMOS
WHERE status = 'INSTALLED'
GROUP BY category
ORDER BY demo_count DESC;

-- =============================================================================
-- SECTION 6: Create Custom Role with Appropriate Permissions
-- =============================================================================

-- Create dedicated role for Snowpack operations
CREATE ROLE IF NOT EXISTS SNOWPACK_ADMIN
COMMENT = 'Admin role for Snowpack - can install and manage demos';

CREATE ROLE IF NOT EXISTS SNOWPACK_USER
COMMENT = 'User role for Snowpack - can view and use installed demos';

-- Grant roles to SYSADMIN for role hierarchy
GRANT ROLE SNOWPACK_ADMIN TO ROLE SYSADMIN;
GRANT ROLE SNOWPACK_USER TO ROLE SYSADMIN;

-- SNOWPACK_USER can be granted to end users
GRANT ROLE SNOWPACK_USER TO ROLE SNOWPACK_ADMIN;

-- =============================================================================
-- SECTION 7: Grant Permissions to Roles
-- =============================================================================

-- Grant usage on database and schemas to ADMIN role
GRANT USAGE ON DATABASE SNOWPACK TO ROLE SNOWPACK_ADMIN;
GRANT USAGE ON SCHEMA SNOWPACK.METADATA TO ROLE SNOWPACK_ADMIN;
GRANT USAGE ON SCHEMA SNOWPACK.STAGING TO ROLE SNOWPACK_ADMIN;
GRANT ALL ON DATABASE SNOWPACK TO ROLE SNOWPACK_ADMIN;
GRANT ALL ON ALL SCHEMAS IN DATABASE SNOWPACK TO ROLE SNOWPACK_ADMIN;

-- Grant CREATE privileges to ADMIN role (needed for installing demos)
GRANT CREATE SCHEMA ON DATABASE SNOWPACK TO ROLE SNOWPACK_ADMIN;
GRANT CREATE TABLE ON SCHEMA SNOWPACK.METADATA TO ROLE SNOWPACK_ADMIN;
GRANT CREATE STAGE ON SCHEMA SNOWPACK.STAGING TO ROLE SNOWPACK_ADMIN;

-- Grant warehouse usage to ADMIN role
GRANT USAGE, OPERATE ON WAREHOUSE SNOWPACK_WH TO ROLE SNOWPACK_ADMIN;

-- Grant table permissions to ADMIN role
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE SNOWPACK.METADATA.INSTALLED_DEMOS TO ROLE SNOWPACK_ADMIN;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE SNOWPACK.METADATA.DEMO_ACTIONS TO ROLE SNOWPACK_ADMIN;
GRANT SELECT, INSERT ON TABLE SNOWPACK.METADATA.TELEMETRY_EVENTS TO ROLE SNOWPACK_ADMIN;

-- Grant view permissions to ADMIN role
GRANT SELECT ON VIEW SNOWPACK.METADATA.DEMO_SUMMARY TO ROLE SNOWPACK_ADMIN;
GRANT SELECT ON VIEW SNOWPACK.METADATA.DEMOS_BY_CATEGORY TO ROLE SNOWPACK_ADMIN;

-- Grant stage permissions to ADMIN role
GRANT READ, WRITE ON STAGE SNOWPACK.STAGING.DEMOS TO ROLE SNOWPACK_ADMIN;

-- Grant USER role read-only access
GRANT USAGE ON DATABASE SNOWPACK TO ROLE SNOWPACK_USER;
GRANT USAGE ON SCHEMA SNOWPACK.METADATA TO ROLE SNOWPACK_USER;
GRANT USAGE ON WAREHOUSE SNOWPACK_WH TO ROLE SNOWPACK_USER;
GRANT SELECT ON TABLE SNOWPACK.METADATA.INSTALLED_DEMOS TO ROLE SNOWPACK_USER;
GRANT SELECT ON VIEW SNOWPACK.METADATA.DEMO_SUMMARY TO ROLE SNOWPACK_USER;
GRANT SELECT ON VIEW SNOWPACK.METADATA.DEMOS_BY_CATEGORY TO ROLE SNOWPACK_USER;

-- Grant PUBLIC minimal read access to views only
GRANT USAGE ON DATABASE SNOWPACK TO ROLE PUBLIC;
GRANT USAGE ON SCHEMA SNOWPACK.METADATA TO ROLE PUBLIC;
GRANT SELECT ON VIEW SNOWPACK.METADATA.DEMO_SUMMARY TO ROLE PUBLIC;
GRANT SELECT ON VIEW SNOWPACK.METADATA.DEMOS_BY_CATEGORY TO ROLE PUBLIC;

-- =============================================================================
-- SECTION 8: Stored Procedures
-- =============================================================================

CREATE OR REPLACE PROCEDURE SNOWPACK.METADATA.LOG_TELEMETRY_EVENT(
    EVENT_TYPE VARCHAR,
    DEMO_ID VARCHAR,
    EVENT_DATA VARIANT
)
RETURNS VARCHAR
LANGUAGE SQL
AS
$$
BEGIN
    INSERT INTO SNOWPACK.METADATA.TELEMETRY_EVENTS (
        event_type,
        demo_id,
        event_data
    )
    VALUES (
        :EVENT_TYPE,
        :DEMO_ID,
        :EVENT_DATA
    );
    
    RETURN 'Event logged successfully';
END;
$$;

GRANT USAGE ON PROCEDURE SNOWPACK.METADATA.LOG_TELEMETRY_EVENT(VARCHAR, VARCHAR, VARIANT) TO ROLE SNOWPACK_ADMIN;
GRANT USAGE ON PROCEDURE SNOWPACK.METADATA.LOG_TELEMETRY_EVENT(VARCHAR, VARCHAR, VARIANT) TO ROLE SNOWPACK_USER;

-- =============================================================================
-- SECTION 9: Verification
-- =============================================================================

-- Show created objects
SELECT 'Database created' as status, 'SNOWPACK' as object_name
UNION ALL
SELECT 'Metadata table created', 'SNOWPACK.METADATA.INSTALLED_DEMOS'
UNION ALL
SELECT 'Telemetry table created', 'SNOWPACK.METADATA.TELEMETRY_EVENTS'
UNION ALL
SELECT 'Warehouse created', 'SNOWPACK_WH'
UNION ALL
SELECT 'Staging area created', 'SNOWPACK.STAGING.DEMOS';

-- =============================================================================
-- SECTION 10: Next Steps Message
-- =============================================================================

SELECT '
╔══════════════════════════════════════════════════════════════════════╗
║                  Snowpack Infrastructure Ready!                  ║
╚══════════════════════════════════════════════════════════════════════╝

Infrastructure Created:
- Database: SNOWPACK
- Roles: SNOWPACK_ADMIN, SNOWPACK_USER
- Warehouse: SNOWPACK_WH
- Tables: INSTALLED_DEMOS, DEMO_ACTIONS, TELEMETRY_EVENTS
- Stage: SNOWPACK.STAGING.DEMOS (with directory listing enabled)

Next steps:

1. Grant the SNOWPACK_ADMIN role to users who will manage demos:
   
   GRANT ROLE SNOWPACK_ADMIN TO USER <username>;

2. Run the Streamlit app locally or upload to Snowflake:
   
   Local: cd snowpack && streamlit run app/snowpack_app.py
   
   Snowflake: Upload files and create Streamlit app in SNOWPACK.APPS

3. When using the app, ensure you use the SNOWPACK_ADMIN role:
   
   USE ROLE SNOWPACK_ADMIN;

4. Try the example demos:
   - examples/simple-analytics-demo
   - examples/scd-demo-for-manager

For detailed instructions, see docs/DEPLOYMENT_GUIDE.md
' as next_steps;
