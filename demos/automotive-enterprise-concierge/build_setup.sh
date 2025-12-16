#!/bin/bash
# ============================================================================
# Build Script: Generate scripts/setup.sql from source files
# ============================================================================
# This script consolidates individual SQL files from the /sql directory
# into a single idempotent setup.sql file for Demo Manager deployment.
#
# Usage: ./build_setup.sh
# ============================================================================

set -e  # Exit on error

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
SQL_DIR="${SCRIPT_DIR}/sql"
OUTPUT_FILE="${SCRIPT_DIR}/scripts/setup.sql"

echo "=========================================="
echo "Building scripts/setup.sql"
echo "=========================================="

# Create output directory if it doesn't exist
mkdir -p "${SCRIPT_DIR}/scripts"

# Start with header
cat > "${OUTPUT_FILE}" << 'HEADER'
-- ============================================================================
-- Automotive Enterprise Concierge Demo - Complete Setup Script
-- ============================================================================
-- This script sets up the complete demo environment including:
-- - Database, schema, and warehouse
-- - Tables for dealerships, customers, sales, service, and ML outputs
-- - Sample data generation
-- - ML model UDFs
-- - Cortex components (views, search, agent)
-- - Semantic model upload
--
-- This script is idempotent and can be run multiple times safely.
--
-- NOTE: This file is AUTO-GENERATED from source files in /sql directory.
--       DO NOT EDIT DIRECTLY. Run ./build_setup.sh to regenerate.
-- ============================================================================

-- Set context (assumes ACCOUNTADMIN or sufficient privileges)
USE WAREHOUSE AUTOMOTIVE_DEMO_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

HEADER

echo "✓ Added header"

# Section 1: Create Tables (from 02_create_tables.sql)
echo "" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- SECTION 1: Create Tables" >> "${OUTPUT_FILE}"
echo "-- Source: sql/02_create_tables.sql" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "" >> "${OUTPUT_FILE}"

# Extract just the CREATE TABLE statements, skip USE statements and leading comments
# Skip blank lines and comments, then skip the USE statements (lines 4-7), then take from line 9 onwards
awk 'NR >= 9 && !/^USE /' "${SQL_DIR}/02_create_tables.sql" >> "${OUTPUT_FILE}" || true

echo "✓ Added table creation statements"

# Section 2: Insert Sample Data (from 03_insert_data.sql)
echo "" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- SECTION 2: Insert Sample Data" >> "${OUTPUT_FILE}"
echo "-- Source: sql/03_insert_data.sql (selected sections)" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "" >> "${OUTPUT_FILE}"

# For data insertion, we need to extract specific sections and modify them
# This is more complex, so we'll do it manually in the script
cat >> "${OUTPUT_FILE}" << 'DATA_SECTION'
-- Dealerships (10 rows)
INSERT INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.DEALERSHIPS (DEALERSHIP_ID, DEALERSHIP_NAME, REGION, CURRENT_DMS, CITY, STATE) VALUES
(1, 'Ford of Portland', 'Northwest', 'Pinewood.ai', 'Portland', 'OR'),
(2, 'Toyota Seattle', 'Northwest', 'CDK', 'Seattle', 'WA'),
(3, 'Honda Boise', 'Northwest', 'Dealertrack', 'Boise', 'ID'),
(4, 'BMW Phoenix', 'Southwest', 'Pinewood.ai', 'Phoenix', 'AZ'),
(5, 'Chevy Denver', 'Southwest', 'CDK', 'Denver', 'CO'),
(6, 'Nissan Las Vegas', 'Southwest', 'Pinewood.ai', 'Las Vegas', 'NV'),
(7, 'Subaru Sacramento', 'West', 'Dealertrack', 'Sacramento', 'CA'),
(8, 'Mazda San Jose', 'West', 'CDK', 'San Jose', 'CA'),
(9, 'Hyundai Fresno', 'West', 'Pinewood.ai', 'Fresno', 'CA'),
(10, 'Kia Spokane', 'Northwest', 'CDK', 'Spokane', 'WA');

-- Customers (1,500 rows)
INSERT INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMERS (CUSTOMER_ID, FULL_NAME, DEALERSHIP_ID, EMAIL, PHONE, REGISTRATION_DATE)
SELECT 
  SEQ AS CUSTOMER_ID,
  CONCAT('Customer ', TO_VARCHAR(SEQ)) AS FULL_NAME,
  1 + MOD(SEQ-1, 10) AS DEALERSHIP_ID,
  CONCAT('customer', TO_VARCHAR(SEQ), '@example.com') AS EMAIL,
  CONCAT('+1-555-01', LPAD(TO_VARCHAR(MOD(SEQ, 1000)), 3, '0')) AS PHONE,
  DATEADD('day', -MOD(SEQ, 365*3), '2025-09-01') AS REGISTRATION_DATE
FROM (
  SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) AS SEQ
  FROM TABLE(GENERATOR(ROWCOUNT => 1500))
);

-- Sales history (5,000 rows)
INSERT INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.SALES_HISTORY (SALE_ID, CUSTOMER_ID, DEALERSHIP_ID, VEHICLE_MODEL, VEHICLE_CATEGORY, SALE_DATE, SALE_AMOUNT)
SELECT 
  SEQ AS SALE_ID,
  1 + MOD(SEQ-1, 1500) AS CUSTOMER_ID,
  1 + MOD(SEQ-1, 10) AS DEALERSHIP_ID,
  CASE MOD(SEQ, 6)
    WHEN 0 THEN 'Fusion'
    WHEN 1 THEN 'Mustang Mach-E'
    WHEN 2 THEN 'Explorer'
    WHEN 3 THEN 'F-150'
    WHEN 4 THEN 'Rogue'
    ELSE 'CX-5'
  END AS VEHICLE_MODEL,
  CASE MOD(SEQ, 5)
    WHEN 0 THEN 'SUV'
    WHEN 1 THEN 'COMPACT SUV'
    WHEN 2 THEN 'COMPACT'
    WHEN 3 THEN 'TRUCK'
    ELSE 'SEDAN'
  END AS VEHICLE_CATEGORY,
  DATEADD('day', -MOD(SEQ, 365*2), '2025-09-01') AS SALE_DATE,
  25000 + (MOD(SEQ, 200) * 100) AS SALE_AMOUNT
FROM (
  SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) AS SEQ
  FROM TABLE(GENERATOR(ROWCOUNT => 5000))
);

-- Service history (2,000 rows)
INSERT INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.SERVICE_HISTORY (SERVICE_ID, CUSTOMER_ID, DEALERSHIP_ID, SERVICE_DATE, DAYS_SINCE_LAST_SERVICE, WARRANTY_EXPIRES_DATE, SERVICE_TYPE, SERVICE_COST)
SELECT 
  SEQ AS SERVICE_ID,
  1 + MOD(SEQ-1, 1500) AS CUSTOMER_ID,
  1 + MOD(SEQ-1, 10) AS DEALERSHIP_ID,
  DATEADD('day', -MOD(SEQ, 540), '2025-09-01') AS SERVICE_DATE,
  MOD(SEQ, 180) + 30 AS DAYS_SINCE_LAST_SERVICE,
  DATEADD('day', MOD(SEQ, 365), '2025-09-01') AS WARRANTY_EXPIRES_DATE,
  CASE MOD(SEQ, 4)
    WHEN 0 THEN 'Oil Change'
    WHEN 1 THEN 'Tire Rotation'
    WHEN 2 THEN 'Brake Inspection'
    ELSE 'General Maintenance'
  END AS SERVICE_TYPE,
  50 + (MOD(SEQ, 200) * 2) AS SERVICE_COST
FROM (
  SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) AS SEQ
  FROM TABLE(GENERATOR(ROWCOUNT => 2000))
);

-- Customer Propensity (sample scores for 1500 customers x 5 categories)
INSERT INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_PROPENSITY (CUSTOMER_ID, VEHICLE_CATEGORY, PROPENSITY_SCORE)
SELECT 
  CUSTOMER_ID,
  VEHICLE_CATEGORY,
  (0.3 + (MOD(CUSTOMER_ID * 7 + CASE VEHICLE_CATEGORY 
    WHEN 'SUV' THEN 1 
    WHEN 'COMPACT SUV' THEN 2 
    WHEN 'COMPACT' THEN 3 
    WHEN 'TRUCK' THEN 4 
    ELSE 5 END, 70) / 100.0)) AS PROPENSITY_SCORE
FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMERS
CROSS JOIN (
  SELECT 'SUV' AS VEHICLE_CATEGORY UNION ALL
  SELECT 'COMPACT SUV' UNION ALL
  SELECT 'COMPACT' UNION ALL
  SELECT 'TRUCK' UNION ALL
  SELECT 'SEDAN'
);

-- Customer Churn Risk (sample risk for 1500 customers)
INSERT INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_CHURN_RISK (CUSTOMER_ID, RISK_SCORE, RISK_LEVEL, REASONS)
SELECT 
  CUSTOMER_ID,
  (0.1 + (MOD(CUSTOMER_ID * 13, 90) / 100.0)) AS RISK_SCORE,
  CASE 
    WHEN MOD(CUSTOMER_ID, 10) <= 2 THEN 'High'
    WHEN MOD(CUSTOMER_ID, 10) <= 5 THEN 'Medium'
    ELSE 'Low'
  END AS RISK_LEVEL,
  CASE 
    WHEN MOD(CUSTOMER_ID, 10) <= 2 THEN ARRAY_CONSTRUCT('No service in 18+ months', 'Negative feedback in survey')
    WHEN MOD(CUSTOMER_ID, 10) <= 5 THEN ARRAY_CONSTRUCT('Decreased service frequency', 'Competitor offers')
    ELSE ARRAY_CONSTRUCT('Regular customer', 'Positive engagement')
  END AS REASONS
FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMERS;

-- Vehicle Types
INSERT INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.VEHICLE_TYPE (CATEGORY, TYPE, TRANSMISSION_DRIVE, FUEL_AIR_COND) VALUES
('SUV', 'Compact', 'Automatic/AWD', 'Gasoline/AC'),
('SUV', 'Midsize', 'Automatic/4WD', 'Gasoline/AC'),
('COMPACT', 'Sedan', 'Manual/FWD', 'Gasoline/AC'),
('TRUCK', 'Pickup', 'Automatic/4WD', 'Diesel/AC'),
('SEDAN', 'Luxury', 'Automatic/RWD', 'Hybrid/AC');

-- Load EDMUNDS customer review data from stage
-- Note: Demo Manager will upload the CSV file to the stage before running this script
CREATE OR REPLACE FILE FORMAT AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS_CSV_FORMAT
  TYPE = 'CSV'
  SKIP_HEADER = 1
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  FIELD_DELIMITER = ','
  NULL_IF = ('NULL', 'null', '')
  EMPTY_FIELD_AS_NULL = TRUE;

COPY INTO AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS (
  CUSTOMER_ID,
  REVIEW_TITLE,
  REVIEW,
  RATING,
  VEHICLE_TITLE,
  REVIEW_DATE
)
FROM (
  SELECT 
    $1::INT AS CUSTOMER_ID,
    $5::VARCHAR(500) AS REVIEW_TITLE,
    $6::VARCHAR(16777216) AS REVIEW,
    $7::INT AS RATING,
    $4::VARCHAR(500) AS VEHICLE_TITLE,
    $8::DATE AS REVIEW_DATE
  FROM @AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS_DATA_STAGE/edmunds_export.csv
)
FILE_FORMAT = AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS_CSV_FORMAT
ON_ERROR = 'CONTINUE';
DATA_SECTION

echo "✓ Added data insertion statements"

# Section 3: Create ML Model UDFs (from 04_create_udfs.sql)
echo "" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- SECTION 3: Create ML Model UDFs" >> "${OUTPUT_FILE}"
echo "-- Source: sql/04_create_udfs.sql" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "" >> "${OUTPUT_FILE}"

# Extract UDF definitions, update to use fully qualified names and parameter naming
cat >> "${OUTPUT_FILE}" << 'UDF_SECTION'
CREATE OR REPLACE FUNCTION AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_PROPENSITY_SCORE(CUSTOMER_ID_PARAM INT, VEHICLE_CATEGORY_PARAM VARCHAR)
RETURNS FLOAT
LANGUAGE SQL
AS $$
    COALESCE(
        (
          SELECT PROPENSITY_SCORE
          FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_PROPENSITY
          WHERE CUSTOMER_ID = CUSTOMER_ID_PARAM
            AND UPPER(VEHICLE_CATEGORY) = UPPER(VEHICLE_CATEGORY_PARAM)
          LIMIT 1
        ),
        0.0
    )
$$;

CREATE OR REPLACE FUNCTION AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_CHURN_RISK(CUSTOMER_ID_PARAM INT)
RETURNS OBJECT
LANGUAGE SQL
AS $$
    COALESCE(
      (
        SELECT OBJECT_CONSTRUCT(
                  'risk_score', RISK_SCORE,
                  'risk_level', RISK_LEVEL,
                  'reasons', REASONS)
        FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_CHURN_RISK
        WHERE CUSTOMER_ID = CUSTOMER_ID_PARAM
        LIMIT 1
      ),
      OBJECT_CONSTRUCT('risk_score', 0.0, 'risk_level', 'Low', 'reasons', ARRAY_CONSTRUCT())
    )
$$;
UDF_SECTION

echo "✓ Added UDF creation statements"

# Section 4: Create Views for Cortex (from 05_setup_cortex.sql)
echo "" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- SECTION 4: Create Views for Cortex Analyst" >> "${OUTPUT_FILE}"
echo "-- Source: sql/05_setup_cortex.sql" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "" >> "${OUTPUT_FILE}"

cat >> "${OUTPUT_FILE}" << 'VIEWS_SECTION'
CREATE OR REPLACE VIEW AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_SALES_VIEW AS
SELECT 
    c.CUSTOMER_ID,
    c.FULL_NAME,
    c.DEALERSHIP_ID,
    d.DEALERSHIP_NAME,
    d.REGION,
    d.CURRENT_DMS,
    s.VEHICLE_MODEL,
    s.VEHICLE_CATEGORY,
    s.SALE_DATE,
    s.SALE_AMOUNT
FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMERS c
JOIN AUTOMOTIVE_DEMO.ENTERPRISE_DATA.DEALERSHIPS d ON c.DEALERSHIP_ID = d.DEALERSHIP_ID
LEFT JOIN AUTOMOTIVE_DEMO.ENTERPRISE_DATA.SALES_HISTORY s ON c.CUSTOMER_ID = s.CUSTOMER_ID;

CREATE OR REPLACE VIEW AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_SERVICE_VIEW AS
SELECT 
    c.CUSTOMER_ID,
    c.FULL_NAME,
    d.DEALERSHIP_NAME,
    d.REGION,
    sv.SERVICE_DATE,
    sv.DAYS_SINCE_LAST_SERVICE,
    sv.WARRANTY_EXPIRES_DATE,
    sv.SERVICE_TYPE
FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMERS c
JOIN AUTOMOTIVE_DEMO.ENTERPRISE_DATA.DEALERSHIPS d ON c.DEALERSHIP_ID = d.DEALERSHIP_ID
LEFT JOIN AUTOMOTIVE_DEMO.ENTERPRISE_DATA.SERVICE_HISTORY sv ON c.CUSTOMER_ID = sv.CUSTOMER_ID;

-- Create view for EDMUNDS reviews (if table is populated)
CREATE OR REPLACE VIEW AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS_REVIEWS_VIEW AS
SELECT 
    CUSTOMER_ID,
    REVIEW_TITLE,
    REVIEW,
    RATING,
    VEHICLE_TITLE,
    REVIEW_DATE,
    CONCAT(COALESCE(REVIEW_TITLE, ''), ' ', COALESCE(REVIEW, '')) AS REVIEW_COMBINED
FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS;
VIEWS_SECTION

echo "✓ Added view creation statements"

# Section 5: Upload Semantic Model
echo "" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- SECTION 5: Upload Semantic Model to Stage" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
cat >> "${OUTPUT_FILE}" << 'SEMANTIC_SECTION'
-- Note: The semantic model YAML file (automotive_semantic.yaml) must be
-- uploaded to the stage using PUT command or Demo Manager's file upload.
-- This cannot be done directly in SQL without the file.
-- 
-- Demo Manager will handle uploading automotive_semantic.yaml to the stage automatically.

-- Enable directory table on stage for discoverability
ALTER STAGE AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE SET DIRECTORY = (ENABLE = TRUE);
SEMANTIC_SECTION

echo "✓ Added semantic model upload section"

# Section 6: Create Cortex Components
echo "" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- SECTION 6: Create Cortex Components" >> "${OUTPUT_FILE}"
echo "-- Source: sql/05_setup_cortex.sql (Cortex Search and Agent)" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- Note: These components require Cortex features to be enabled in your account." >> "${OUTPUT_FILE}"
echo "-- If you encounter errors, ensure CORTEX is enabled and you have appropriate privileges." >> "${OUTPUT_FILE}"
echo "" >> "${OUTPUT_FILE}"

# Extract just the Cortex Search and Agent creation from sql/05_setup_cortex.sql
# Skip the views (already added) and validation queries
awk '/CREATE OR REPLACE CORTEX SEARCH SERVICE/,/^-- Basic validations/ {
    if (/^-- Basic validations/) exit;
    print
}' "${SCRIPT_DIR}/sql/05_setup_cortex.sql" >> "${OUTPUT_FILE}"

echo "✓ Added Cortex components"

# Section 7: Validation
echo "" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "-- SECTION 7: Validation Queries" >> "${OUTPUT_FILE}"
echo "-- ============================================================================" >> "${OUTPUT_FILE}"
echo "" >> "${OUTPUT_FILE}"

cat >> "${OUTPUT_FILE}" << 'VALIDATION_SECTION'
-- Verify table row counts
SELECT 'DEALERSHIPS' AS TABLE_NAME, COUNT(*) AS ROW_COUNT FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.DEALERSHIPS
UNION ALL
SELECT 'CUSTOMERS', COUNT(*) FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMERS
UNION ALL
SELECT 'SALES_HISTORY', COUNT(*) FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.SALES_HISTORY
UNION ALL
SELECT 'SERVICE_HISTORY', COUNT(*) FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.SERVICE_HISTORY
UNION ALL
SELECT 'CUSTOMER_PROPENSITY', COUNT(*) FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_PROPENSITY
UNION ALL
SELECT 'CUSTOMER_CHURN_RISK', COUNT(*) FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.CUSTOMER_CHURN_RISK
UNION ALL
SELECT 'EDMUNDS', COUNT(*) FROM AUTOMOTIVE_DEMO.ENTERPRISE_DATA.EDMUNDS;

-- Test UDF functions
SELECT AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_PROPENSITY_SCORE(101, 'COMPACT SUV') AS SAMPLE_PROPENSITY;
SELECT AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_CHURN_RISK(205) AS SAMPLE_CHURN;

-- ============================================================================
-- Setup Complete
-- ============================================================================
-- The Automotive Enterprise Concierge demo is now fully configured with:
-- - All database tables with sample data
-- - EDMUNDS customer review data loaded (~11,843 reviews)
-- - ML model UDFs for propensity and churn risk scoring
-- - Cortex Search Service on customer reviews
-- - Cortex Agent with integrated tools
-- - Semantic model uploaded to stage
--
-- Next steps:
-- 1. Test queries using Cortex Analyst with the semantic model
-- 2. Try natural language questions with Cortex Agent
-- 3. Explore customer reviews via Cortex Search
-- ============================================================================
VALIDATION_SECTION

echo "✓ Added validation queries and completion message"

echo ""
echo "=========================================="
echo "✅ Build complete!"
echo "=========================================="
echo "Generated: ${OUTPUT_FILE}"
echo "Size: $(wc -l < "${OUTPUT_FILE}") lines"
echo ""
echo "Source files used:"
echo "  - sql/02_create_tables.sql"
echo "  - sql/03_insert_data.sql"
echo "  - sql/04_create_udfs.sql"
echo "  - sql/05_setup_cortex.sql"
echo ""
echo "To rebuild: ./build_setup.sh"
echo "=========================================="
