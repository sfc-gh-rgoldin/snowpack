# Snowsight Runbook: Automotive Enterprise Concierge Demo

This runbook outlines the exact steps to execute the demo in Snowflake Intelligence (Snowsight) using three worksheets.

## Worksheet A: Setup & Data Load

Paste and run in order:

```sql
USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;
```

Privileges (run once with ACCOUNTADMIN)
```sql
-- @Snowflake Docs: Cortex Search required privileges
-- @Snowflake Docs: Cortex Analyst access control requirements
-- @Snowflake Docs: Cortex LLM privileges (SNOWFLAKE.CORTEX_USER)
-- @Snowflake Docs: Cortex Agents access control (optional, if enabled)

USE ROLE ACCOUNTADMIN;

-- LLM and Cortex functions
GRANT DATABASE ROLE SNOWFLAKE.CORTEX_USER TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;

-- Core object access
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;
GRANT USAGE ON DATABASE AUTOMOTIVE_DEMO TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;
GRANT USAGE ON SCHEMA AUTOMOTIVE_DEMO.ENTERPRISE_DATA TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;
GRANT SELECT ON ALL TABLES IN SCHEMA AUTOMOTIVE_DEMO.ENTERPRISE_DATA TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;
GRANT SELECT ON FUTURE TABLES IN SCHEMA AUTOMOTIVE_DEMO.ENTERPRISE_DATA TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;

-- Semantic model stage (for Analyst)
GRANT USAGE ON STAGE AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;

-- Cortex Search service (if used by other roles)
GRANT USAGE ON SEARCH SERVICE AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_NOTES_SEARCH TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;

-- Optional: Cortex Agents (feature and role availability vary)
-- GRANT DATABASE ROLE SNOWFLAKE.CORTEX_AGENT_USER TO ROLE AUTOMOTIVE_CONCIERGE_ROLE;
```

1) Role/DB/Schema/Grants
```sql
-- File: sql/01_setup_database.sql
```

2) Tables
```sql
-- File: sql/02_create_tables.sql
```

3) Data
```sql
-- File: sql/03_insert_data.sql
```

Note: `SERVICE_DATE` is randomized across the last 2 years
- Uses @Snowflake Docs functions: `UNIFORM`, `RANDOM`, `DATEADD`.
- Reseed via Snowflake CLI:
```bash
snow sql -q $'USE ROLE AUTOMOTIVE_CONCIERGE_ROLE; USE WAREHOUSE COMPUTE_WH; USE DATABASE AUTOMOTIVE_DEMO; USE SCHEMA ENTERPRISE_DATA;' && \
snow sql -f "/Users/rgoldin/Programming/Automotive Concierge/sql/03_insert_data.sql"
```

Cross-DMS overlaps
- The seed adds exact cross-DMS service overlaps (customers may span multiple DMS):
  - Pinewood + CDK only: 255 customers
  - Pinewood + Dealertrack only: 53 customers
  - CDK + Dealertrack only: 30 customers
  - All three (Pinewood, CDK, Dealertrack): 60 customers
- Total `SERVICE_HISTORY` rows after load: 2,856 (2,000 baseline + 856 appended)

QA validation
```bash
snow sql -q $'USE ROLE AUTOMOTIVE_CONCIERGE_ROLE; USE WAREHOUSE COMPUTE_WH; USE DATABASE AUTOMOTIVE_DEMO; USE SCHEMA ENTERPRISE_DATA;' && \
snow sql -f "/Users/rgoldin/Programming/Automotive Concierge/sql/07_qa_validation.sql"
```
Expected metrics (subset):
- PINEWOOD+CDK_ONLY = 255
- PINEWOOD+DEALERTRACK_ONLY = 53
- CDK+DEALERTRACK_ONLY = 30
- ALL_THREE_DMS = 60
- SERVICE_HISTORY_TOTAL_ROWS = 2856

3a) EDMUNDS view
```sql
-- File: sql/10_create_edmunds_view.sql
```

4) UDFs
```sql
-- File: sql/04_create_udfs.sql
```

5) Cortex Setup
```sql
-- File: sql/05_setup_cortex.sql
```

Sanity checks
```sql
SELECT COUNT(*) FROM DEALERSHIPS;
SELECT COUNT(*) FROM CUSTOMERS;
SELECT GET_PROPENSITY_SCORE(101, 'COMPACT SUV');
SELECT GET_CHURN_RISK(205);
```

## Worksheet B: Scenario 1 – Inventory & Demand Forecasting

Prompt (Agent UI if enabled):
- "Which dealerships have the highest predicted demand for SUVs and compact categories in the coming quarter, and show me the top 10 most promising customer leads for each location?"

Stepwise SQL (alternative to Agent):
```sql
USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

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

WITH CANDIDATES AS (
  SELECT DISTINCT CUSTOMER_ID FROM EDMUNDS_REVIEWS_VIEW
  WHERE UPPER(REVIEW_COMBINED) LIKE '%SUV%'
     OR UPPER(REVIEW_COMBINED) LIKE '%COMPACT%'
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

## Worksheet C: Scenario 2 – Customer Churn Prediction

Prompt (Agent UI if enabled):
- "Show me the top 20 customers in the Northwest region who are at high risk of churning, and explain the main reasons why."

Stepwise SQL (alternative to Agent):
```sql
USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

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

-- @Snowflake Docs: Cortex Search Preview
-- Use SEARCH_PREVIEW to inspect results from the search service
SELECT SNOWFLAKE.CORTEX.SEARCH_PREVIEW(
  'AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_NOTES_SEARCH',
  OBJECT_CONSTRUCT(
    'query', 'frustrated OR complaint OR "long wait"',
    'columns', ARRAY_CONSTRUCT(
      'REVIEW_COMBINED', 'CUSTOMER_ID', 'REVIEW_TITLE', 'VEHICLE_TITLE', 'RATING'
    ),
    'limit', 10
  )
) AS results;
```

