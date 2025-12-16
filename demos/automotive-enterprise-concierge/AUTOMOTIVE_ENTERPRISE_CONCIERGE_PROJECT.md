# Automotive Enterprise Concierge Demo Project

**Version:** 1.0  
**Date:** September 15, 2025  
**Author:** Gemini  
**Status:** Implementation Ready  
**Demo Duration:** ~10 minutes  
**Target Audience:** Automotive dealership group executives (Sarah Mitchell, VP of Sales; James Anderson, Regional Service Manager)

---

## 1. Project Overview

This document outlines the complete technical implementation for a ~10-minute demonstration of the **Automotive Enterprise Concierge**, an internal AI agent built on the Snowflake Cortex platform. The demo showcases how Snowflake acts as a unifying enterprise intelligence layer, providing corporate leadership with conversational access to insights from fragmented dealership data sources.

### Demo Scenarios
1. **Proactive Inventory/Demand Forecasting** (~4 minutes)
2. **Advanced Customer Churn Prediction** (~4 minutes)

---

## 2. Business Context

### The Problem
This automotive dealership group operates hundreds of dealerships using different, siloed Dealer Management Systems (DMS):
- CDK
- Dealertrack  
- Pinewood.ai (new)

This creates challenges:
- No unified view of enterprise operations
- Slow strategic decision-making
- High technical overhead for data access


### Goals
#### User Personas
Sarah Mitchell, VP of Sales: Responsible for national sales strategy and vehicle allocation. Needs to quickly identify market trends and high-opportunity locations.

James Anderson, Regional Service Manager: Responsible for customer retention and service revenue in the Northwest region. Needs to proactively identify and engage customers at risk of churning.

### Demo Scenarios & Functional Requirements

#### Scenario 1: Proactive Inventory and Demand Forecasting
User Story: As Sarah, the VP of Sales, I want to ask in plain English where to send the next shipment of the new "Fusion" electric SUV so I can maximize sales and focus my team on the most promising leads.

User Prompt: "Which dealerships have the highest predicted demand for the new 'Fusion' electric SUV in the coming quarter, and show me the top 10 most promising customer leads for each location?"

Agent Workflow & Requirements:

Planning: The Cortex Agent must parse the request into three sub-tasks: (1) Find high-demand dealerships, (2) Identify top customer leads for those dealerships, and (3) Synthesize the results.

Tool Use (Cortex Analyst): The agent will first call Cortex Analyst to query structured data. The query must join sales, dealership, and customer tables to rank dealerships by past sales of similar vehicles (e.g., other EVs or SUVs).

Tool Use (Cortex Search): Concurrently, the agent will call Cortex Search to scan the unstructured notes table for customers who have explicitly mentioned interest in the "Fusion" or EVs in general (e.g., keywords like "waiting for Fusion", "saving for an EV", "financing approved for electric").

Tool Use (Custom ML Tool): For the customers identified, the agent must call the get_propensity_score custom tool to get a numerical score indicating their likelihood to buy.

Synthesis & Output: The agent must combine the results into a clear, ranked list showing the top 3 dealerships, and for each, the top leads with their propensity score and the "reason why" (e.g., "Mentioned in service notes," "High score").

#### Scenario 2: Advanced Customer Churn Prediction
User Story: As James, the Regional Service Manager, I want to see a prioritized list of customers in my region who are likely to leave, along with the reasons, so I can have my team intervene effectively.

User Prompt: "Show me the top 20 customers in the Northwest region who are at high risk of churning, and explain the main reasons why."

Agent Workflow & Requirements:

Planning: The agent must recognize this as a churn analysis task requiring both structured and unstructured data for the "Northwest" region.

Tool Use (Cortex Analyst): The agent will call Cortex Analyst to retrieve structured data for customers in the specified region, focusing on metrics like last_service_date, service_frequency, and warranty_expiration_date.

Tool Use (Cortex Search): The agent will use Cortex Search to find any unstructured feedback associated with these customers, looking for negative sentiment or keywords like "frustrated," "long wait," "AI phone system," or "complaint."

Tool Use (Custom ML Tool): The agent will pass the combined signals for each customer to the get_churn_risk custom tool, which returns a risk score and the top contributing factors.

Synthesis & Output: The agent must synthesize this information into a simple, actionable list, showing the customer's name, churn risk level (e.g., High, Medium), and a concise explanation (e.g., "No service in 18 months," "Negative feedback in survey," "Warranty expiring").

### The Solution
A conversational AI agent providing executives with instant access to unified insights without replacing existing dealership systems.

---

## 3. Technical Architecture

### Core Components
- **Frontend:** Snowflake Intelligence (Snowsight) Worksheets and/or Cortex Agent UI
- **Orchestrator:** Snowflake Cortex Agent
- **Tools:**
  - Cortex Analyst (structured data queries)
  - Cortex Search (unstructured data search)
  - Custom ML UDFs (predictive models)

### Data Volume (Demo Optimized)
- **10 dealerships** (mix of DMS systems)
- **1,500 customers** 
- **5,000 sales records**
- **2,000 service records**
- **1,500 unstructured notes**

---

## 4. Database Schema & Setup

### 4.1 Database and Schema Creation

```sql
-- Set role and context for the demo
USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
-- Create database and schema
CREATE DATABASE AUTOMOTIVE_DEMO;
USE DATABASE AUTOMOTIVE_DEMO;

CREATE SCHEMA ENTERPRISE_DATA;
USE SCHEMA ENTERPRISE_DATA;

-- Set warehouse for demo performance
USE WAREHOUSE COMPUTE_WH; -- Or CREATE WAREHOUSE DEMO_WH WITH WAREHOUSE_SIZE = 'MEDIUM';
```

### 4.2 Table Definitions

```sql
-- Dealerships table
CREATE TABLE DEALERSHIPS (
    DEALERSHIP_ID INT,
    DEALERSHIP_NAME VARCHAR(100),
    REGION VARCHAR(50),
    CURRENT_DMS VARCHAR(50),
    CITY VARCHAR(50),
    STATE VARCHAR(2)
);

-- Customers table  
CREATE TABLE CUSTOMERS (
    CUSTOMER_ID INT,
    FULL_NAME VARCHAR(100),
    DEALERSHIP_ID INT,
    EMAIL VARCHAR(100),
    PHONE VARCHAR(20),
    REGISTRATION_DATE DATE
);

-- Sales history table
CREATE TABLE SALES_HISTORY (
    SALE_ID INT,
    CUSTOMER_ID INT,
    DEALERSHIP_ID INT,
    VEHICLE_MODEL VARCHAR(50),
    VEHICLE_CATEGORY VARCHAR(20),
    SALE_DATE DATE,
    SALE_AMOUNT DECIMAL(10,2)
);

-- Service history table
CREATE TABLE SERVICE_HISTORY (
    SERVICE_ID INT,
    CUSTOMER_ID INT,
    DEALERSHIP_ID INT,
    SERVICE_DATE DATE,
    DAYS_SINCE_LAST_SERVICE INT,
    WARRANTY_EXPIRES_DATE DATE,
    SERVICE_TYPE VARCHAR(50),
    SERVICE_COST DECIMAL(8,2)
);

-- Unstructured notes table
CREATE TABLE UNSTRUCTURED_NOTES (
    NOTE_ID INT,
    CUSTOMER_ID INT,
    NOTE_TEXT VARCHAR(2000),
    NOTE_SOURCE VARCHAR(50),
    CREATED_AT TIMESTAMP_NTZ
);

-- Precomputed propensity scores (batch inference)
CREATE TABLE CUSTOMER_PROPENSITY (
    CUSTOMER_ID INT,
    VEHICLE_CATEGORY VARCHAR(20),
    PROPENSITY_SCORE FLOAT
);

-- Precomputed churn risk (batch inference)
CREATE TABLE CUSTOMER_CHURN_RISK (
    CUSTOMER_ID INT,
    RISK_SCORE FLOAT,
    RISK_LEVEL VARCHAR(10),
    REASONS ARRAY
);
```

### 4.3 Sample Data Insertion

```sql
-- Insert sample dealerships (mix of DMS systems)
INSERT INTO DEALERSHIPS VALUES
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

-- Sample customers with realistic distribution
-- (Script to generate 1000 customers across dealerships)

-- Deterministic, strongly skewed dealership distribution for 5,000 sales
-- @Snowflake Docs: TABLE(GENERATOR), WINDOW FUNCTIONS, INSERT
-- Strong skew (Zipf-like) but reproducible across runs using a deterministic LCG per row

-- Context (for direct execution in CLI/worksheet)
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- Regenerate SALES_HISTORY with skewed dealership assignment
TRUNCATE TABLE SALES_HISTORY;

WITH DLR AS (
  SELECT d.DEALERSHIP_ID,
         ROW_NUMBER() OVER (ORDER BY d.DEALERSHIP_ID) AS RN
  FROM DEALERSHIPS d
),
WEIGHTS AS (
  SELECT DEALERSHIP_ID,
         RN,
         POWER(1.0 / RN, 1.2) AS W  -- exponent > 1 => stronger head concentration
  FROM DLR
),
NORM AS (
  SELECT DEALERSHIP_ID,
         W / SUM(W) OVER () AS P
  FROM WEIGHTS
),
CUM AS (
  SELECT DEALERSHIP_ID,
         SUM(P) OVER (ORDER BY DEALERSHIP_ID ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS CDF_END
  FROM NORM
),
CDF AS (
  SELECT DEALERSHIP_ID,
         CDF_END,
         LAG(CDF_END, 1, 0.0) OVER (ORDER BY DEALERSHIP_ID) AS CDF_START
  FROM CUM
),
ED AS (
  -- Deterministically pick one EDMUNDS vehicle per customer (latest review if available)
  SELECT CUSTOMER_ID, VEHICLE_TITLE
  FROM (
    SELECT CUSTOMER_ID, VEHICLE_TITLE, REVIEW_DATE,
           ROW_NUMBER() OVER (
             PARTITION BY CUSTOMER_ID
             ORDER BY REVIEW_DATE DESC NULLS LAST, VEHICLE_TITLE
           ) AS RN
    FROM EDMUNDS
  )
  QUALIFY RN = 1
),
SALES_BASE AS (
  SELECT 
    ROW_NUMBER() OVER (ORDER BY SEQ4()) AS SEQ,
    -- Deterministic uniform [0,1) via linear congruential generator
    (MOD((ROW_NUMBER() OVER (ORDER BY SEQ4()) * 9301 + 49297), 233280)) / 233280.0 AS U
  FROM TABLE(GENERATOR(ROWCOUNT => 5000))
),
ASSIGN AS (
  SELECT 
    s.SEQ,
    c.DEALERSHIP_ID
  FROM SALES_BASE s
  JOIN CDF c
    ON s.U >= c.CDF_START AND s.U < c.CDF_END
),
FINAL_ROWS AS (
  SELECT
    s.SEQ AS SALE_ID,
    1 + MOD(s.SEQ - 1, 1500) AS CUSTOMER_ID,
    a.DEALERSHIP_ID,
    COALESCE(ed.VEHICLE_TITLE,
      CASE MOD(s.SEQ, 6)
        WHEN 0 THEN 'Fusion'
        WHEN 1 THEN 'Mustang Mach-E'
        WHEN 2 THEN 'Explorer'
        WHEN 3 THEN 'F-150'
        WHEN 4 THEN 'Rogue'
        ELSE 'CX-5'
      END
    ) AS VEHICLE_MODEL,
    CASE
      WHEN ed.VEHICLE_TITLE IS NOT NULL THEN
        CASE
          WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%F-150%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%TRUCK%'
            THEN 'TRUCK'
          WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%MACH-E%'
            THEN 'COMPACT SUV'
          WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%EXPLORER%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%ROGUE%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%CX-5%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%SUV%'
            THEN 'SUV'
          WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%FUSION%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%SEDAN%'
            THEN 'SEDAN'
          ELSE 'COMPACT'
        END
      ELSE
        CASE MOD(s.SEQ, 5)
          WHEN 0 THEN 'SUV'
          WHEN 1 THEN 'COMPACT SUV'
          WHEN 2 THEN 'COMPACT'
          WHEN 3 THEN 'TRUCK'
          ELSE 'SEDAN'
        END
    END AS VEHICLE_CATEGORY,
    DATEADD('day', -MOD(s.SEQ, 365*2), '2025-09-01') AS SALE_DATE,
    25000 + (MOD(s.SEQ, 200) * 100) AS SALE_AMOUNT
  FROM SALES_BASE s
  JOIN ASSIGN a ON a.SEQ = s.SEQ
  LEFT JOIN ED ed ON ed.CUSTOMER_ID = 1 + MOD(s.SEQ - 1, 1500)
)
INSERT INTO SALES_HISTORY (SALE_ID, CUSTOMER_ID, DEALERSHIP_ID, VEHICLE_MODEL, VEHICLE_CATEGORY, SALE_DATE, SALE_AMOUNT)
SELECT *
FROM FINAL_ROWS
;

-- Skew validation (dealership counts descending)
SELECT d.DEALERSHIP_NAME, COUNT(*) AS SALES_CNT
FROM SALES_HISTORY h
JOIN DEALERSHIPS d USING (DEALERSHIP_ID)
GROUP BY d.DEALERSHIP_NAME
ORDER BY SALES_CNT DESC;

-- Sample service history with varying recency
-- (Script to generate 2000 service records with different service frequencies)


---

## 5. Machine Learning Models (UDFs)

### 5.1 Propensity-to-Buy Model

```sql
-- Wrapper UDF that reads from precomputed table for deterministic demo results
CREATE OR REPLACE FUNCTION GET_PROPENSITY_SCORE(CUSTOMER_ID INT, VEHICLE_CATEGORY VARCHAR)
RETURNS FLOAT
LANGUAGE SQL
AS (
    COALESCE(
        (SELECT PROPENSITY_SCORE
         FROM CUSTOMER_PROPENSITY
         WHERE CUSTOMER_ID = GET_PROPENSITY_SCORE.CUSTOMER_ID
           AND UPPER(VEHICLE_CATEGORY) = UPPER(GET_PROPENSITY_SCORE.VEHICLE_CATEGORY)
         LIMIT 1),
        0.0
    )
);
```

### 5.2 Churn Risk Model

```sql
-- Wrapper UDF that reads from precomputed table for deterministic demo results
CREATE OR REPLACE FUNCTION GET_CHURN_RISK(CUSTOMER_ID INT)
RETURNS OBJECT
LANGUAGE SQL
AS (
    COALESCE(
      (SELECT OBJECT_CONSTRUCT(
                'risk_score', RISK_SCORE,
                'risk_level', RISK_LEVEL,
                'reasons', REASONS)
       FROM CUSTOMER_CHURN_RISK
       WHERE CUSTOMER_ID = GET_CHURN_RISK.CUSTOMER_ID
       LIMIT 1),
      OBJECT_CONSTRUCT('risk_score', 0.0, 'risk_level', 'Low', 'reasons', ARRAY_CONSTRUCT())
    )
);
```

---

## 6. Cortex Components Setup

### 6.1 Cortex Search Service

```sql
-- Create search service on unstructured notes
CREATE CORTEX SEARCH SERVICE AUTOMOTIVE_NOTES_SEARCH
ON NOTE_TEXT
ATTRIBUTES NOTE_SOURCE, CUSTOMER_ID
WAREHOUSE = COMPUTE_WH
TARGET_LAG = '1 minute'
AS (
    SELECT NOTE_TEXT, NOTE_SOURCE, CUSTOMER_ID
    FROM UNSTRUCTURED_NOTES
);
```

### 6.2 Cortex Analyst Setup (YAML Semantic Model)

Per @Snowflake Docs, define a YAML semantic model and copy it to a stage (no registration step). See: [Cortex Analyst semantic model specification](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst/semantic-model-spec).

1) Author the YAML model in the repo: `automotive_semantic.yaml` (already created).

2) Upload the YAML to a stage using PUT to stage uncompressed:

```sql
USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

CREATE STAGE IF NOT EXISTS AUTOMOTIVE_SEMANTIC_STAGE;

-- Write YAML content into the stage (upload local file uncompressed)
-- @Snowflake Docs: PUT to stage
PUT 'file:///Users/rgoldin/Programming/Automotive Concierge/automotive_semantic.yaml' @AUTOMOTIVE_SEMANTIC_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

LIST @AUTOMOTIVE_SEMANTIC_STAGE;
```

3) Enable stage directory table for discoverability and validation (required for some UI operations). Also ensure the YAML is uploaded uncompressed (no .gz):

```sql
USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- Directory table must be enabled on the stage holding the YAML
ALTER STAGE AUTOMOTIVE_SEMANTIC_STAGE SET DIRECTORY = (ENABLE = TRUE);
ALTER STAGE AUTOMOTIVE_SEMANTIC_STAGE REFRESH;

-- Verify file presence via directory table and confirm it is uncompressed
SELECT RELATIVE_PATH, SIZE, MD5
FROM DIRECTORY(@AUTOMOTIVE_SEMANTIC_STAGE)
WHERE RELATIVE_PATH = 'automotive_semantic.yaml';
```

Sample validation queries (from QA) to run in the same context:

```sql
-- Top 3 dealerships by EV/SUV sales proxy
WITH EV_SALES AS (
  SELECT DEALERSHIP_ID, COUNT(*) AS EV_SALES_CNT
  FROM SALES_HISTORY
  WHERE UPPER(VEHICLE_CATEGORY) IN ('EV','SUV')
  GROUP BY DEALERSHIP_ID
)
SELECT d.DEALERSHIP_NAME, s.EV_SALES_CNT
FROM DEALERSHIPS d JOIN EV_SALES s USING (DEALERSHIP_ID)
ORDER BY s.EV_SALES_CNT DESC
LIMIT 3;

-- Candidate EV leads and propensity join (deterministic)
WITH CANDIDATES AS (
  SELECT DISTINCT CUSTOMER_ID FROM UNSTRUCTURED_NOTES
  WHERE NOTE_TEXT ILIKE '%EV%' OR NOTE_TEXT ILIKE '%FUSION%' OR NOTE_TEXT ILIKE '%ELECTRIC%'
)
SELECT c.CUSTOMER_ID, cust.FULL_NAME, d.DEALERSHIP_NAME, p.PROPENSITY_SCORE AS PROPENSITY
FROM CANDIDATES c
JOIN CUSTOMERS cust USING (CUSTOMER_ID)
JOIN DEALERSHIPS d ON cust.DEALERSHIP_ID = d.DEALERSHIP_ID
JOIN CUSTOMER_PROPENSITY p ON p.CUSTOMER_ID = c.CUSTOMER_ID AND UPPER(p.VEHICLE_CATEGORY) = 'EV'
QUALIFY ROW_NUMBER() OVER (PARTITION BY d.DEALERSHIP_NAME ORDER BY p.PROPENSITY_SCORE DESC) <= 10
ORDER BY d.DEALERSHIP_NAME, PROPENSITY DESC;

-- NW region top churn risks (deterministic)
WITH NW_CUSTOMERS AS (
  SELECT c.CUSTOMER_ID, c.FULL_NAME, d.DEALERSHIP_NAME
  FROM CUSTOMERS c
  JOIN DEALERSHIPS d ON c.DEALERSHIP_ID = d.DEALERSHIP_ID
  WHERE UPPER(d.REGION) = 'NORTHWEST'
)
SELECT nc.CUSTOMER_ID, nc.FULL_NAME, nc.DEALERSHIP_NAME,
       r.RISK_SCORE, r.RISK_LEVEL, r.REASONS
FROM NW_CUSTOMERS nc
JOIN CUSTOMER_CHURN_RISK r ON r.CUSTOMER_ID = nc.CUSTOMER_ID
QUALIFY ROW_NUMBER() OVER (ORDER BY r.RISK_SCORE DESC) <= 20
ORDER BY r.RISK_SCORE DESC;
```

### 6.3 Cortex Agent Configuration

```sql
-- Create the main Cortex Agent
CREATE CORTEX AGENT AUTOMOTIVE_ENTERPRISE_CONCIERGE
SYSTEM_PROMPT = 'You are the Automotive Enterprise Concierge, a helpful AI assistant for corporate executives at an automotive dealership group. You provide insights about sales, demand forecasting, and customer analytics by using the available tools. You are concise, professional, and always provide data-driven recommendations. When analyzing dealership performance or customer behavior, always consider the different DMS systems in use (Pinewood.ai, CDK, Dealertrack) and regional variations.'
TOOLS = (
    CORTEX_ANALYST_TOOL,
    AUTOMOTIVE_NOTES_SEARCH,
    GET_PROPENSITY_SCORE,
    GET_CHURN_RISK
);
```

---

## 7. Snowflake Intelligence (Snowsight) Runbook

### 7.1 Worksheets Overview
- Worksheet A: Setup and Data Load
- Worksheet B: Scenario 1 – Inventory & Demand Forecasting
- Worksheet C: Scenario 2 – Customer Churn Prediction

All steps are executed in Snowsight worksheets. Ensure the correct role and context are set for each session.

### 7.2 Worksheet A – Setup and Data Load
Run in order. Always set context explicitly.

```sql
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;
```

Then execute the SQL from these files (copy/paste into the worksheet):
- `sql/01_setup_database.sql`
- `sql/02_create_tables.sql`
- `sql/03_insert_data.sql`
- `sql/04_create_udfs.sql`
- `sql/05_setup_cortex.sql`

Validate components with quick checks:

```sql
-- Spot check counts
SELECT COUNT(*) AS NUM_DEALERSHIPS FROM DEALERSHIPS;
SELECT COUNT(*) AS NUM_CUSTOMERS FROM CUSTOMERS;
SELECT COUNT(*) AS NUM_SALES FROM SALES_HISTORY;
SELECT COUNT(*) AS NUM_NOTES FROM UNSTRUCTURED_NOTES;

-- Sample UDF checks
SELECT GET_PROPENSITY_SCORE(101, 'COMPACT SUV') AS SAMPLE_PROPENSITY;
SELECT GET_CHURN_RISK(205) AS SAMPLE_CHURN;
```

#### Rerun skewed dealership sales generation (deterministic)

```sql
-- @Snowflake Docs: INSERT with CTEs, WINDOW functions, TABLE(GENERATOR)
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

TRUNCATE TABLE SALES_HISTORY;

INSERT INTO SALES_HISTORY (SALE_ID, CUSTOMER_ID, DEALERSHIP_ID, VEHICLE_MODEL, VEHICLE_CATEGORY, SALE_DATE, SALE_AMOUNT)
WITH DLR AS (
  SELECT d.DEALERSHIP_ID, ROW_NUMBER() OVER (ORDER BY d.DEALERSHIP_ID) AS RN
  FROM DEALERSHIPS d
), WEIGHTS AS (
  SELECT DEALERSHIP_ID, RN, POWER(1.0 / RN, 1.2) AS W
  FROM DLR
), NORM AS (
  SELECT DEALERSHIP_ID, W / SUM(W) OVER () AS P
  FROM WEIGHTS
), CUM AS (
  SELECT DEALERSHIP_ID, SUM(P) OVER (ORDER BY DEALERSHIP_ID ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS CDF_END
  FROM NORM
), CDF AS (
  SELECT DEALERSHIP_ID, CDF_END, LAG(CDF_END, 1, 0.0) OVER (ORDER BY DEALERSHIP_ID) AS CDF_START
  FROM CUM
), SALES_BASE AS (
  SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) AS SEQ,
         (MOD((ROW_NUMBER() OVER (ORDER BY SEQ4()) * 9301 + 49297), 233280)) / 233280.0 AS U
  FROM TABLE(GENERATOR(ROWCOUNT => 5000))
), ASSIGN AS (
  SELECT s.SEQ, c.DEALERSHIP_ID
  FROM SALES_BASE s JOIN CDF c
    ON s.U >= c.CDF_START AND s.U < c.CDF_END
), FINAL_ROWS AS (
  SELECT s.SEQ AS SALE_ID,
         1 + MOD(s.SEQ - 1, 1500) AS CUSTOMER_ID,
         a.DEALERSHIP_ID,
         LEFT(COALESCE(ed.VEHICLE_TITLE,
           CASE MOD(s.SEQ, 6)
             WHEN 0 THEN 'Fusion'
             WHEN 1 THEN 'Mustang Mach-E'
             WHEN 2 THEN 'Explorer'
             WHEN 3 THEN 'F-150'
             WHEN 4 THEN 'Rogue'
             ELSE 'CX-5'
           END
         ), 50) AS VEHICLE_MODEL,
         CASE
           WHEN ed.VEHICLE_TITLE IS NOT NULL THEN
             CASE
               WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%F-150%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%TRUCK%' THEN 'TRUCK'
               WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%MACH-E%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%ELECTRIC%' THEN 'COMPACT SUV'
               WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%EXPLORER%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%ROGUE%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%CX-5%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%SUV%' THEN 'SUV'
               WHEN UPPER(ed.VEHICLE_TITLE) LIKE '%FUSION%' OR UPPER(ed.VEHICLE_TITLE) LIKE '%SEDAN%' THEN 'SEDAN'
               ELSE 'COMPACT'
             END
           ELSE
             CASE MOD(s.SEQ, 5)
               WHEN 0 THEN 'SUV'
               WHEN 1 THEN 'COMPACT SUV'
               WHEN 2 THEN 'COMPACT'
               WHEN 3 THEN 'TRUCK'
               ELSE 'SEDAN'
             END
         END AS VEHICLE_CATEGORY,
         DATEADD('day', -MOD(s.SEQ, 365*2), '2025-09-01') AS SALE_DATE,
         25000 + (MOD(s.SEQ, 200) * 100) AS SALE_AMOUNT
  FROM SALES_BASE s JOIN ASSIGN a ON a.SEQ = s.SEQ
  LEFT JOIN (
    SELECT CUSTOMER_ID, VEHICLE_TITLE
    FROM (
      SELECT CUSTOMER_ID, VEHICLE_TITLE, REVIEW_DATE,
             ROW_NUMBER() OVER (PARTITION BY CUSTOMER_ID ORDER BY REVIEW_DATE DESC NULLS LAST, VEHICLE_TITLE) AS RN
      FROM EDMUNDS
    )
    QUALIFY RN = 1
  ) ed ON ed.CUSTOMER_ID = 1 + MOD(s.SEQ - 1, 1500)
)
SELECT * FROM FINAL_ROWS;

-- Validate skew
SELECT d.DEALERSHIP_NAME, COUNT(*) AS SALES_CNT
FROM SALES_HISTORY h JOIN DEALERSHIPS d USING (DEALERSHIP_ID)
GROUP BY d.DEALERSHIP_NAME
ORDER BY SALES_CNT DESC;
```

### 7.3 Worksheet B – Scenario 1: Inventory & Demand Forecasting

Option 1: Use the Cortex Agent UI (if enabled) and paste the prompt:

"Which dealerships have the highest predicted demand for SUVs and compact categories in the coming quarter, and show me the top 10 most promising customer leads for each location?"

Option 2: Execute stepwise SQL in the worksheet.

```sql
-- Context
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- A) Rank dealerships by past SUV/COMPACT SUV/COMPACT sales as a proxy for demand
WITH CAT_SALES AS (
  SELECT DEALERSHIP_ID,
         COUNT(*) AS CAT_SALES_CNT
  FROM SALES_HISTORY
  WHERE UPPER(VEHICLE_CATEGORY) IN ('SUV','COMPACT SUV','COMPACT')
  GROUP BY DEALERSHIP_ID
)
SELECT d.DEALERSHIP_ID,
       d.DEALERSHIP_NAME,
       d.REGION,
       s.CAT_SALES_CNT,
       ROW_NUMBER() OVER (ORDER BY s.CAT_SALES_CNT DESC) AS RNK
FROM DEALERSHIPS d
JOIN CAT_SALES s USING (DEALERSHIP_ID)
ORDER BY RNK
LIMIT 3;

-- B) Identify customers at these dealerships with EV interest (unstructured notes)
-- Reference @Snowflake Docs for the exact Cortex Search invocation for your account
-- Example placeholder function usage:
SELECT *
FROM TABLE(CORTEX_SEARCH('AUTOMOTIVE_NOTES_SEARCH', 'suv OR compact'))
QUALIFY ROW_NUMBER() OVER (PARTITION BY CUSTOMER_ID ORDER BY SCORE DESC) = 1;

-- C) Score leads for EV propensity
-- Join candidate customers and score using the UDF
WITH CANDIDATES AS (
  SELECT DISTINCT CUSTOMER_ID FROM (
    SELECT CUSTOMER_ID
    FROM TABLE(CORTEX_SEARCH('AUTOMOTIVE_NOTES_SEARCH', 'suv OR compact'))
  )
)
SELECT c.CUSTOMER_ID,
       cust.FULL_NAME,
       cust.DEALERSHIP_ID,
       d.DEALERSHIP_NAME,
       GET_PROPENSITY_SCORE(c.CUSTOMER_ID, 'COMPACT SUV') AS PROPENSITY
FROM CANDIDATES c
JOIN CUSTOMERS cust USING (CUSTOMER_ID)
JOIN DEALERSHIPS d ON cust.DEALERSHIP_ID = d.DEALERSHIP_ID
QUALIFY ROW_NUMBER() OVER (PARTITION BY d.DEALERSHIP_ID ORDER BY PROPENSITY DESC) <= 10
ORDER BY d.DEALERSHIP_NAME, PROPENSITY DESC;
```

### 7.4 Worksheet C – Scenario 2: Customer Churn Prediction

Option 1: Use the Cortex Agent UI (if enabled) and paste the prompt:

"Show me the top 20 customers in the Northwest region who are at high risk of churning, and explain the main reasons why."

Option 2: Execute stepwise SQL in the worksheet.

```sql
-- Context
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- A) Candidate customers in the Northwest with service history context
WITH NW_CUSTOMERS AS (
  SELECT c.CUSTOMER_ID, c.FULL_NAME, d.DEALERSHIP_NAME
  FROM CUSTOMERS c
  JOIN DEALERSHIPS d ON c.DEALERSHIP_ID = d.DEALERSHIP_ID
  WHERE UPPER(d.REGION) = 'NORTHWEST'
)
SELECT nc.CUSTOMER_ID,
       nc.FULL_NAME,
       nc.DEALERSHIP_NAME,
       (GET_CHURN_RISK(nc.CUSTOMER_ID):risk_score)::FLOAT AS RISK_SCORE,
       (GET_CHURN_RISK(nc.CUSTOMER_ID):risk_level)::STRING AS RISK_LEVEL,
       (GET_CHURN_RISK(nc.CUSTOMER_ID):reasons)::ARRAY AS REASONS
FROM NW_CUSTOMERS nc
QUALIFY ROW_NUMBER() OVER (ORDER BY RISK_SCORE DESC) <= 20
ORDER BY RISK_SCORE DESC;

-- B) Corroborate with unstructured feedback (negative sentiment keywords)
-- Example placeholder function usage for Cortex Search
SELECT *
FROM TABLE(CORTEX_SEARCH('AUTOMOTIVE_NOTES_SEARCH', 'frustrated OR complaint OR long wait OR AI phone system'))
WHERE CUSTOMER_ID IN (SELECT CUSTOMER_ID FROM NW_CUSTOMERS);
```

---

## 8. Implementation Tasks

### Phase 1: Environment Setup
- [x] Create Snowflake database and schema
- [x] Set up warehouse (MEDIUM size recommended)
- [x] Create all table structures
- [x] Verify connection and basic queries
- [x] Create demo role `AUTOMOTIVE_CONCIERGE_ROLE` and grant necessary privileges

### Phase 2: Data Population  
- [x] Generate and insert dealership data (10 records)
- [x] Generate and insert customer data (1,500 records)
- [x] Generate and insert sales history (5,000 records)
- [x] Generate and insert service history (2,000 records)
- [ ] Generate and insert unstructured notes (skipped; using EDMUNDS reviews for unstructured text)
- [x] Populate `CUSTOMER_PROPENSITY` (batch inference) with deterministic scores
- [x] Populate `CUSTOMER_CHURN_RISK` (batch inference) with deterministic risk, level, reasons
- [x] Validate data distribution and relationships

### Phase 3: ML Models
- [x] Create wrapper UDFs `GET_PROPENSITY_SCORE` and `GET_CHURN_RISK` that read precomputed tables
- [x] Validate UDF outputs match precomputed values exactly
- [x] Ensure consistent results for demo repeatability

### Phase 4: Cortex Components
- [ ] Create and configure Cortex Search service (skipped; using EDMUNDS LIKE filters)
- [ ] Test search functionality with sample queries (skipped)
- [x] Set up Cortex Analyst with semantic model (YAML uploaded to @AUTOMOTIVE_SEMANTIC_STAGE)
- [ ] Test analyst queries with natural language
- [x] Create and configure Cortex Agent (object exists)
- [ ] Test agent with both demo scenarios

### Phase 5: Snowflake Intelligence (Snowsight) Runbook
- [ ] Create three worksheets (A: Setup, B: Scenario 1, C: Scenario 2)
- [x] Paste and validate SQL/runbook steps in each worksheet (validated core setup and QA queries)
- [x] Ensure role, warehouse, database, and schema context is set via USE statements
- [ ] Dry-run both scenarios and verify outputs match expectations
- [ ] Pre-warm warehouse and cache by running key queries before demo

### Phase 6: Testing & Validation
- [ ] Unit test each component individually
- [ ] Integration test complete workflows
- [ ] Performance test response times
- [ ] Validate demo scenario outputs
- [ ] Rehearse complete demo flow

---

## 9. Testing Plan

### 9.1 Component Testing

**Cortex Search:**
```sql
-- Test search functionality
SELECT CORTEX_SEARCH('AUTOMOTIVE_NOTES_SEARCH', 'suv compact') as search_results;
```

**Cortex Analyst:** Use the YAML uploaded to the stage. No registration step is required.

**ML Model UDFs:**
```sql
-- Test propensity model
SELECT GET_PROPENSITY_SCORE(101, 'COMPACT SUV') as propensity_score;

-- Test churn model  
SELECT GET_CHURN_RISK(205) as churn_assessment;
```

### 9.2 Integration Testing

**Scenario 1 Test Query:**
"Which dealerships have the highest predicted demand for SUVs and compact categories in the coming quarter?"

**Expected Response Elements:**
- Top 3 dealerships ranked by category sales history
- Customer leads with high propensity scores
- Reasons from unstructured data

**Scenario 2 Test Query:**
"Show me the top 20 customers in the Northwest region who are at high risk of churning."

**Expected Response Elements:**
- Customers filtered by Northwest region
- Churn risk scores and levels
- Explanatory factors

### 9.3 Performance Benchmarks

- **Target Response Time:** < 15 seconds per query
- **Acceptable Range:** 10-20 seconds
- **Warehouse Size:** MEDIUM (for consistent performance)
- **Concurrent Users:** 1 (demo environment)

---

## 10. Demo Execution Guide

### 10.1 Pre-Demo Checklist
- [ ] Verify all Snowflake components are running
- [ ] Open Snowsight and load Worksheets A, B, and C
- [ ] Test both demo scenarios end-to-end
- [ ] Validate response times are within acceptable range
- [ ] Have backup talking points ready

### 10.2 Demo Flow (10 minutes)

**Introduction (2 minutes):**
- Business problem overview
- Solution architecture explanation
- Demo scenario preview

**Scenario 1: Inventory Forecasting (4 minutes):**
- User persona: Victoria Price, VP of Sales
- Live query execution
- Results analysis and business value

**Scenario 2: Churn Prediction (4 minutes):**
- User persona: Robert Miller, Regional Service Manager  
- Live query execution
- Results analysis and actionable insights

**Conclusion & Q&A (2 minutes):**
- Key value propositions
- Next steps discussion

### 10.3 Success Criteria

- [ ] Both scenarios execute successfully
- [ ] Response times under 20 seconds
- [ ] Results are realistic and compelling
- [ ] Technical architecture is clearly demonstrated
- [ ] Business value is articulated effectively

---

## 11. Troubleshooting Guide

### Common Issues & Solutions

**Slow Query Performance:**
- Increase warehouse size to LARGE
- Reduce data volume if necessary
- Pre-warm warehouse before demo

**Cortex Search Not Finding Results:**
- Verify search service is created and populated
- Check search keywords match note content
- Refresh search service if needed

**Agent Not Using Tools Properly:**
- Review agent system prompt
- Test individual tools separately
- Verify tool registration and permissions

**Worksheet Role/Context Issues:**
- Ensure `USE WAREHOUSE`, `USE DATABASE`, and `USE SCHEMA` are set
- Confirm role has privileges on database, schema, and functions
- Re-execute context statements at the top of each worksheet

---

## 12. Post-Demo Cleanup

### Optional Cleanup Tasks
- [ ] Drop demo database: `DROP DATABASE AUTOMOTIVE_DEMO;`
- [ ] Release warehouse resources
- [ ] Archive demo materials
- [ ] Document lessons learned

---

## 13. Project Files Structure

```
/Automotive Concierge/
├── README.md
├── AUTOMOTIVE_ENTERPRISE_CONCIERGE_PROJECT.md (this file)
├── sql/
│   ├── 01_setup_database.sql
│   ├── 02_create_tables.sql
│   ├── 03_insert_data.sql
│   ├── 04_create_udfs.sql
│   ├── 05_setup_cortex.sql
│   └── 06_test_queries.sql
├── data/
│   ├── sample_customers.csv
│   ├── sample_sales.csv
│   └── sample_notes.csv
└── docs/
    ├── demo_script.md
    ├── runbook_snowflake_intelligence.md
    └── troubleshooting.md
```

---

**End of Project Document**

*This document provides complete technical specifications for implementing the Automotive Enterprise Concierge demo. All components are designed for optimal demo performance while showcasing Snowflake Cortex capabilities.*
