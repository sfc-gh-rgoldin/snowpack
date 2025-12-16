-- ============================================================================
-- Test Script: Duplicate Demo Handling & Force Remove
-- ============================================================================
-- This script helps test the duplicate handling and force remove features
-- Run these commands via Snow CLI to verify functionality
-- ============================================================================

-- Set context
USE DATABASE SNOWPACK;
USE SCHEMA METADATA;
USE WAREHOUSE SNOWPACK_WH;

-- ============================================================================
-- TEST 1: Check for existing duplicates
-- ============================================================================
SELECT 
    demo_id,
    COUNT(*) as entry_count,
    LISTAGG(installed_date::STRING, ', ') as install_dates
FROM INSTALLED_DEMOS
GROUP BY demo_id
HAVING COUNT(*) > 1
ORDER BY entry_count DESC;

-- Expected: Empty result set (no duplicates after auto-cleanup runs)

-- ============================================================================
-- TEST 2: View all installed demos
-- ============================================================================
SELECT 
    demo_id,
    demo_name,
    version,
    status,
    installed_date,
    installed_by,
    source_type
FROM INSTALLED_DEMOS
ORDER BY installed_date DESC;

-- ============================================================================
-- TEST 3: Create a test duplicate (for testing cleanup)
-- ============================================================================
-- WARNING: This creates an intentional duplicate for testing
-- The UI should auto-clean this when you visit Installed Demos page

/*
INSERT INTO INSTALLED_DEMOS 
    (demo_id, demo_name, version, category, installed_date, installed_by, 
     source_type, source_location, manifest_json, status, streamlit_app_url)
SELECT 
    demo_id,
    demo_name,
    version,
    category,
    DATEADD(day, -1, installed_date) as installed_date,  -- One day older
    installed_by,
    'TEST_DUPLICATE' as source_type,
    source_location,
    manifest_json,
    'DUPLICATE_TEST' as status,
    streamlit_app_url
FROM INSTALLED_DEMOS
WHERE demo_id = 'automotive-enterprise-concierge'  -- Change to your demo_id
LIMIT 1;
*/

-- After creating duplicate:
-- 1. Navigate to "Installed Demos" in UI
-- 2. Should see warning about duplicates
-- 3. Should auto-clean and keep most recent entry
-- 4. Run TEST 1 query again to verify cleanup

-- ============================================================================
-- TEST 4: View Force Remove audit trail
-- ============================================================================
SELECT 
    demo_id,
    demo_name,
    action_type,
    action_timestamp,
    performed_by,
    details
FROM DEMO_ACTIONS
WHERE action_type = 'FORCE_REMOVE'
ORDER BY action_timestamp DESC;

-- Expected: Shows all force remove operations
-- Details JSON shows: note and objects_not_dropped

-- ============================================================================
-- TEST 5: Check what Snowflake objects remain after Force Remove
-- ============================================================================
-- Run these AFTER using Force Remove on a demo

-- Check if demo database exists
SHOW DATABASES LIKE 'AUTOMOTIVE_DEMO';  -- Change to your demo database

-- Check if demo warehouse exists
SHOW WAREHOUSES LIKE 'AUTOMOTIVE_DEMO_WH';  -- Change to your demo warehouse

-- Check if demo agents exist
USE DATABASE AUTOMOTIVE_DEMO;  -- Change to your demo database
USE SCHEMA ENTERPRISE_DATA;     -- Change to your demo schema
SHOW AGENTS;

-- Check if demo search services exist
SHOW CORTEX SEARCH SERVICES;

-- Expected: All objects still exist after Force Remove ✅

-- ============================================================================
-- TEST 6: Verify demo entry was removed from Snowpack
-- ============================================================================
USE DATABASE SNOWPACK;
USE SCHEMA METADATA;

SELECT COUNT(*) as remaining_entries
FROM INSTALLED_DEMOS
WHERE demo_id = 'automotive-enterprise-concierge';  -- Change to your demo_id

-- Expected: 0 (entry removed from Snowpack)

-- ============================================================================
-- TEST 7: Check staging area cleanup
-- ============================================================================
LIST @SNOWPACK.STAGING.DEMOS/automotive-enterprise-concierge/;

-- Expected: Empty or "file does not exist" 
-- (staging files removed by Force Remove)

-- ============================================================================
-- TEST 8: Manual cleanup after Force Remove
-- ============================================================================
-- Use these commands to manually clean up Snowflake objects
-- after Force Remove if you don't want to keep them

/*
USE ROLE ACCOUNTADMIN;  -- or appropriate role

-- Drop Agent
DROP AGENT IF EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_ENTERPRISE_CONCIERGE;

-- Drop Cortex Search Service
DROP CORTEX SEARCH SERVICE IF EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_NOTES_SEARCH;

-- Drop Stages
DROP STAGE IF EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE;
DROP STAGE IF EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS_DATA_STAGE;

-- Drop Database (CASCADE removes all tables, views, functions)
DROP DATABASE IF EXISTS AUTOMOTIVE_DEMO CASCADE;

-- Drop Warehouse
DROP WAREHOUSE IF EXISTS AUTOMOTIVE_DEMO_WH;
*/

-- ============================================================================
-- TEST 9: View all demo actions for audit
-- ============================================================================
SELECT 
    action_id,
    demo_id,
    demo_name,
    action_type,
    action_timestamp,
    performed_by,
    details:note::STRING as action_note,
    details:error_count::INT as error_count,
    details:objects_not_dropped::STRING as objects_not_dropped
FROM DEMO_ACTIONS
ORDER BY action_timestamp DESC
LIMIT 20;

-- Shows history of:
-- - INSTALL (successful installations)
-- - INSTALL_FAILED (failed installations)
-- - UNINSTALL (normal uninstalls)
-- - FORCE_REMOVE (force removals)

-- ============================================================================
-- TEST 10: Verify no duplicate keys will be created
-- ============================================================================
-- This query shows if any demo has multiple entries
-- If result is empty, no duplicate key errors will occur in UI

WITH duplicates AS (
    SELECT 
        demo_id,
        COUNT(*) as cnt
    FROM INSTALLED_DEMOS
    GROUP BY demo_id
    HAVING COUNT(*) > 1
)
SELECT 
    d.demo_id,
    d.cnt as duplicate_count,
    'Will cause duplicate key error!' as warning
FROM duplicates d;

-- Expected: Empty result set ✅
-- If not empty: Navigate to Installed Demos UI to trigger auto-cleanup

-- ============================================================================
-- SUMMARY OF EXPECTED RESULTS
-- ============================================================================
/*
FEATURE                          | TEST                  | EXPECTED RESULT
---------------------------------|------------------------|------------------
Auto Duplicate Cleanup           | TEST 1                | No duplicates found
Duplicate Prevention             | Try reinstall in UI   | Shows "Already Installed"
Force Remove - Staging           | TEST 7                | Files removed
Force Remove - Metadata          | TEST 6                | Entry removed (0 rows)
Force Remove - Snowflake Objects | TEST 5                | Objects still exist
Force Remove - Audit             | TEST 4                | Action logged
Manual Cleanup                   | TEST 8 (manual)       | Objects removed
No Duplicate Keys                | TEST 10               | Empty result

All tests passing = ✅ Feature working correctly
*/


