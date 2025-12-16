-- =============================================================================
-- Snowpack Undeployment Script
-- =============================================================================
-- This script removes all Snowpack infrastructure
-- Run this with the same role that deployed the Snowpack
-- =============================================================================

-- Drop all objects in reverse order of creation

-- Drop stored procedure
DROP PROCEDURE IF EXISTS SNOWPACK.METADATA.LOG_TELEMETRY_EVENT(VARCHAR, VARCHAR, VARIANT);

-- Drop views
DROP VIEW IF EXISTS SNOWPACK.METADATA.DEMOS_BY_CATEGORY;
DROP VIEW IF EXISTS SNOWPACK.METADATA.DEMO_SUMMARY;

-- Drop stages
DROP STAGE IF EXISTS SNOWPACK.STAGING.DEMOS;

-- Drop tables
DROP TABLE IF EXISTS SNOWPACK.METADATA.TELEMETRY_EVENTS;
DROP TABLE IF EXISTS SNOWPACK.METADATA.DEMO_ACTIONS;
DROP TABLE IF EXISTS SNOWPACK.METADATA.INSTALLED_DEMOS;

-- Drop schemas
DROP SCHEMA IF EXISTS SNOWPACK.STAGING CASCADE;
DROP SCHEMA IF EXISTS SNOWPACK.METADATA CASCADE;

-- Drop warehouse
DROP WAREHOUSE IF EXISTS SNOWPACK_WH;

-- Drop database
DROP DATABASE IF EXISTS SNOWPACK CASCADE;

-- Note: Roles are NOT dropped as they may be granted to users
-- If you want to remove roles, run:
-- DROP ROLE IF EXISTS SNOWPACK_USER;
-- DROP ROLE IF EXISTS SNOWPACK_ADMIN;

SELECT '
╔══════════════════════════════════════════════════════════════════════╗
║              Snowpack Infrastructure Removed!                    ║
╚══════════════════════════════════════════════════════════════════════╝

Infrastructure Removed:
- Database: SNOWPACK (including all schemas, tables, stages)
- Warehouse: SNOWPACK_WH

Roles NOT removed (may be granted to users):
- SNOWPACK_ADMIN
- SNOWPACK_USER

If you want to remove roles, run:
  DROP ROLE IF EXISTS SNOWPACK_USER;
  DROP ROLE IF EXISTS SNOWPACK_ADMIN;

' as status;
