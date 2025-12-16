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


-- ============================================================================
-- SECTION 1: Create Tables
-- Source: sql/02_create_tables.sql
-- ============================================================================

CREATE OR REPLACE TABLE DEALERSHIPS (
  DEALERSHIP_ID INT,
  DEALERSHIP_NAME VARCHAR(100),
  REGION VARCHAR(50),
  CURRENT_DMS VARCHAR(50),
  CITY VARCHAR(50),
  STATE VARCHAR(2)
);

CREATE OR REPLACE TABLE CUSTOMERS (
  CUSTOMER_ID INT,
  FULL_NAME VARCHAR(100),
  DEALERSHIP_ID INT,
  EMAIL VARCHAR(100),
  PHONE VARCHAR(20),
  REGISTRATION_DATE DATE
);

CREATE OR REPLACE TABLE SALES_HISTORY (
  SALE_ID INT,
  CUSTOMER_ID INT,
  DEALERSHIP_ID INT,
  VEHICLE_MODEL VARCHAR(50),
  VEHICLE_CATEGORY VARCHAR(20),
  SALE_DATE DATE,
  SALE_AMOUNT DECIMAL(10,2)
);

CREATE OR REPLACE TABLE SERVICE_HISTORY (
  SERVICE_ID INT,
  CUSTOMER_ID INT,
  DEALERSHIP_ID INT,
  SERVICE_DATE DATE,
  DAYS_SINCE_LAST_SERVICE INT,
  WARRANTY_EXPIRES_DATE DATE,
  SERVICE_TYPE VARCHAR(50),
  SERVICE_COST DECIMAL(8,2)
);

CREATE OR REPLACE TABLE UNSTRUCTURED_NOTES (
  NOTE_ID INT,
  CUSTOMER_ID INT,
  NOTE_TEXT VARCHAR(2000),
  NOTE_SOURCE VARCHAR(50),
  CREATED_AT TIMESTAMP_NTZ
);

-- EDMUNDS customer reviews table to receive staged CSV load
CREATE OR REPLACE TABLE EDMUNDS (
  CUSTOMER_ID INT,
  REVIEW_TITLE VARCHAR(500),
  REVIEW VARCHAR(16777216),
  RATING INT,
  VEHICLE_TITLE VARCHAR(500),
  REVIEW_DATE DATE
);

-- Precomputed batch inference tables for deterministic demo results
CREATE TABLE CUSTOMER_PROPENSITY (
  CUSTOMER_ID INT,
  VEHICLE_CATEGORY VARCHAR(50),

  PROPENSITY_SCORE FLOAT
);

CREATE OR REPLACE TABLE CUSTOMER_CHURN_RISK (
  CUSTOMER_ID INT,
  RISK_SCORE FLOAT,
  RISK_LEVEL VARCHAR(10),
  REASONS ARRAY
);


CREATE OR REPLACE TABLE VEHICLE_TYPE (
  CATEGORY VARCHAR(50),
  TYPE VARCHAR(50),
  TRANSMISSION_DRIVE VARCHAR(100),
  FUEL_AIR_COND VARCHAR(100)
);


-- ============================================================================
-- SECTION 2: Insert Sample Data
-- Source: sql/03_insert_data.sql (selected sections)
-- ============================================================================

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
-- Note: Snowpack will upload the CSV file to the stage before running this script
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

-- ============================================================================
-- SECTION 3: Create ML Model UDFs
-- Source: sql/04_create_udfs.sql
-- ============================================================================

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

-- ============================================================================
-- SECTION 4: Create Views for Cortex Analyst
-- Source: sql/05_setup_cortex.sql
-- ============================================================================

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

-- ============================================================================
-- SECTION 5: Upload Semantic Model to Stage
-- ============================================================================
-- Note: The semantic model YAML file (automotive_semantic.yaml) must be
-- uploaded to the stage using PUT command or Snowpack's file upload.
-- This cannot be done directly in SQL without the file.
-- 
-- Snowpack will handle uploading automotive_semantic.yaml to the stage automatically.

-- Enable directory table on stage for discoverability
ALTER STAGE AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE SET DIRECTORY = (ENABLE = TRUE);

-- ============================================================================
-- SECTION 6: Create Cortex Components
-- Source: sql/05_setup_cortex.sql (Cortex Search and Agent)
-- ============================================================================
-- Note: These components require Cortex features to be enabled in your account.
-- If you encounter errors, ensure CORTEX is enabled and you have appropriate privileges.

CREATE OR REPLACE CORTEX SEARCH SERVICE AUTOMOTIVE_NOTES_SEARCH
ON REVIEW_COMBINED
ATTRIBUTES CUSTOMER_ID, REVIEW_TITLE, VEHICLE_TITLE, RATING
WAREHOUSE = AUTOMOTIVE_DEMO_WH
TARGET_LAG = '1 minute'
AS (
    SELECT REVIEW_COMBINED, CUSTOMER_ID, REVIEW_TITLE, VEHICLE_TITLE, RATING
    FROM EDMUNDS_REVIEWS_VIEW
);

-- Cortex Agent with tools
-- NOTE: This uses the new AGENT syntax (not CORTEX AGENT). Ensure AGENT feature is enabled.
CREATE OR REPLACE AGENT AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_ENTERPRISE_CONCIERGE 
WITH PROFILE = '{"display_name":"Automotive Concierge"}' 
COMMENT = $$Automotive agent for corporate executives at automotive dealership groups.$$
FROM SPECIFICATION $$
{
  "models": {"orchestration": "auto"},
  "instructions": {
    "response": "Anytime you show a dealership name in the response text, note which DMS it uses. If the query doesn't return the DMS directly, use the following information:\n\nCDK Global:\nChevy Denver (CDK)\nKia Spokane (CDK)\nMazda San Jose (CDK)\nToyota Seattle (CDK)\n\nPinewood.ai:\nBMW Phoenix (Pinewood.ai)\nFord of Portland (Pinewood.ai)\nHyundai Fresno (Pinewood.ai)\nNissan Las Vegas (Pinewood.ai)\n\nDealertrack:\nHonda Boise (Dealertrack)\nSubaru Sacramento (Dealertrack)",
    "orchestration": "When the user asks about reviews, look at the Edmunds table. But if they want to find reviews with specific words use the Review Search tool.",
    "sample_questions": [
      {"question": "Which dealerships have the highest predicted demand for the SUV category in the coming quarter, and show me the top 15 most promising customer leads for each location?"},
      {"question": "Which dealerships are using which DMS?"},
      {"question": "Where to send next-quarter SUV/compact inventory? Who are the best leads per store?"},
      {"question": "Which reviews mention the transmission on the rogue?"},
      {"question": "Who is most at risk and why? How do we act this week?"},
      {"question": "Show the top 20 customers in the NORTHWEST region by churn risk score and reasons."},
      {"question": "Which dealerships have customers with warranties expiring in the next 90 days?"},
      {"question": "Which dealerships have customers with >540 days since last service?"},
      {"question": "How many customers have visited multiple dealerships that utilize different DMS systems? And do these customers have different propensity scores or churn risk than other customers?"},
      {"question": "For the most at risk customers, show last service date, service gap, warranty window, and a recommended action."}
    ]
  },
  "tools": [
    {
      "tool_spec": {
        "type": "cortex_analyst_text_to_sql",
        "name": "Structured_Data_Tool",
        "description": "Automotive dealership enterprise data including dealerships, customers, sales, service, propensity scores, and churn risk across multiple DMS systems (Pinewood.ai, CDK, Dealertrack)."
      }
    },
    {
      "tool_spec": {
        "type": "cortex_search",
        "name": "Review_Search",
        "description": "Customer reviews for vehicles and service from Edmunds data"
      }
    },
    {
      "tool_spec": {
        "type": "generic",
        "name": "Churn_Prediction",
        "description": "Retrieves churn risk assessment for a customer including risk score, risk level, and contributing reasons.",
        "input_schema": {
          "type": "object",
          "properties": {
            "customer_id": {
              "description": "The customer id for the churn prediction.",
              "type": "number"
            }
          },
          "required": ["customer_id"]
        }
      }
    },
    {
      "tool_spec": {
        "type": "generic",
        "name": "Propensity_Prediction",
        "description": "Retrieves a customer's propensity score for a specific vehicle category for targeted marketing and sales.",
        "input_schema": {
          "type": "object",
          "properties": {
            "customer_id": {
              "description": "The id of the customer.",
              "type": "number"
            },
            "vehicle_category": {
              "description": "Vehicle category (e.g., SUV, COMPACT SUV, COMPACT, TRUCK, SEDAN)",
              "type": "string"
            }
          },
          "required": ["customer_id", "vehicle_category"]
        }
      }
    }
  ],
  "tool_resources": {
    "Churn_Prediction": {
      "execution_environment": {
        "query_timeout": 60,
        "type": "warehouse",
        "warehouse": "AUTOMOTIVE_DEMO_WH"
      },
      "identifier": "AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_CHURN_RISK",
      "name": "GET_CHURN_RISK(NUMBER)",
      "type": "function"
    },
    "Propensity_Prediction": {
      "execution_environment": {
        "query_timeout": 300,
        "type": "warehouse",
        "warehouse": "AUTOMOTIVE_DEMO_WH"
      },
      "identifier": "AUTOMOTIVE_DEMO.ENTERPRISE_DATA.GET_PROPENSITY_SCORE",
      "name": "GET_PROPENSITY_SCORE(NUMBER, VARCHAR)",
      "type": "function"
    },
    "Review_Search": {
      "max_results": 4,
      "name": "AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_NOTES_SEARCH",
      "title_column": "REVIEW_TITLE"
    },
    "Structured_Data_Tool": {
      "execution_environment": {
        "type": "warehouse",
        "warehouse": "AUTOMOTIVE_DEMO_WH"
      },
      "semantic_model_file": "@AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE/automotive_semantic.yaml"
    }
  }
}
$$;


-- ============================================================================
-- SECTION 7: Validation Queries
-- ============================================================================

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
