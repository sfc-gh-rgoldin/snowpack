-- Deterministic mock data inserts for Automotive Enterprise Concierge Demo
-- @Snowflake Docs: INSERT, SEQUENCES, GENERATORS

USE ROLE AUTOMOTIVE_CONCIERGE_ROLE;
USE WAREHOUSE COMPUTE_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- Reset tables to avoid duplicate data on re-runs
TRUNCATE TABLE DEALERSHIPS;
TRUNCATE TABLE CUSTOMERS;
TRUNCATE TABLE SALES_HISTORY;
TRUNCATE TABLE SERVICE_HISTORY;
TRUNCATE TABLE UNSTRUCTURED_NOTES;
TRUNCATE TABLE CUSTOMER_PROPENSITY;
TRUNCATE TABLE CUSTOMER_CHURN_RISK;
TRUNCATE TABLE VEHICLE_TYPE;

-- Dealerships (10 rows)
INSERT INTO DEALERSHIPS (DEALERSHIP_ID, DEALERSHIP_NAME, REGION, CURRENT_DMS, CITY, STATE) VALUES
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

-- Customers (1,500 rows) deterministic using TABLE(GENERATOR)
-- Distribute evenly across dealerships
INSERT INTO CUSTOMERS (CUSTOMER_ID, FULL_NAME, DEALERSHIP_ID, EMAIL, PHONE, REGISTRATION_DATE)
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

-- Sales history (5,000 rows) deterministic patterns
INSERT INTO SALES_HISTORY (SALE_ID, CUSTOMER_ID, DEALERSHIP_ID, VEHICLE_MODEL, VEHICLE_CATEGORY, SALE_DATE, SALE_AMOUNT)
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

-- Adjustments to influence last-12-month category sales counts for demo storytelling
-- Target categories: SUV / COMPACT SUV / COMPACT
-- Increase Seattle (DEALERSHIP_ID = 2) by ~10% via deterministic duplication
-- Decrease Denver (DEALERSHIP_ID = 5) by ~5% via deterministic deletion

-- Decrease Denver by ~5% of last-12-month category sales (stable selection using SALE_ID modulus)
DELETE FROM SALES_HISTORY
WHERE DEALERSHIP_ID = 5
  AND UPPER(VEHICLE_CATEGORY) IN ('SUV','COMPACT SUV','COMPACT')
  AND SALE_DATE >= DATEADD(MONTH, -12, CURRENT_DATE())
  AND MOD(SALE_ID, 20) = 5;

-- Increase Seattle by ~10% by duplicating a deterministic subset of last-12-month category sales
INSERT INTO SALES_HISTORY (SALE_ID, CUSTOMER_ID, DEALERSHIP_ID, VEHICLE_MODEL, VEHICLE_CATEGORY, SALE_DATE, SALE_AMOUNT)
SELECT 
  (SELECT COALESCE(MAX(SALE_ID), 0) FROM SALES_HISTORY) + ROW_NUMBER() OVER (ORDER BY SALE_ID) AS SALE_ID,
  CUSTOMER_ID,
  DEALERSHIP_ID,
  VEHICLE_MODEL,
  VEHICLE_CATEGORY,
  DATEADD('day', -UNIFORM(0, 365, RANDOM()), CURRENT_DATE()) AS SALE_DATE,
  SALE_AMOUNT
FROM SALES_HISTORY
WHERE DEALERSHIP_ID = 2
  AND UPPER(VEHICLE_CATEGORY) IN ('SUV','COMPACT SUV','COMPACT')
  AND SALE_DATE >= DATEADD(MONTH, -12, CURRENT_DATE())
  AND MOD(SALE_ID, 10) = 2;

-- Ensure minimum last-12-month category sales for specific dealerships (realism tweak)
-- Dealers: 3 (Boise), 4 (Phoenix), 8 (San Jose), 9 (Fresno)
INSERT INTO SALES_HISTORY (SALE_ID, CUSTOMER_ID, DEALERSHIP_ID, VEHICLE_MODEL, VEHICLE_CATEGORY, SALE_DATE, SALE_AMOUNT)
WITH TARGET AS (
  SELECT COLUMN1 AS DEALERSHIP_ID, COLUMN2 AS MIN_ROWS
  FROM VALUES (3, 25), (4, 25), (8, 25), (9, 25)
),
EXISTING AS (
  SELECT s.DEALERSHIP_ID,
         COUNT_IF(UPPER(s.VEHICLE_CATEGORY) IN ('SUV','COMPACT SUV','COMPACT')
                  AND s.SALE_DATE >= DATEADD(MONTH, -12, CURRENT_DATE())) AS CNT
  FROM SALES_HISTORY s
  JOIN TARGET t USING (DEALERSHIP_ID)
  GROUP BY s.DEALERSHIP_ID
),
NEED AS (
  SELECT t.DEALERSHIP_ID,
         t.MIN_ROWS,
         COALESCE(e.CNT, 0) AS CNT,
         GREATEST(t.MIN_ROWS - COALESCE(e.CNT, 0), 0) AS SHORTFALL
  FROM TARGET t
  LEFT JOIN EXISTING e USING (DEALERSHIP_ID)
),
TO_ADD AS (
  SELECT n.DEALERSHIP_ID,
         ROW_NUMBER() OVER (PARTITION BY n.DEALERSHIP_ID ORDER BY SEQ4()) AS RN
  FROM NEED n
  JOIN TABLE(GENERATOR(ROWCOUNT => 100)) g ON 1=1
  QUALIFY RN <= SHORTFALL
)
SELECT 
  (SELECT COALESCE(MAX(SALE_ID), 0) FROM SALES_HISTORY) + ROW_NUMBER() OVER (ORDER BY DEALERSHIP_ID, RN) AS SALE_ID,
  1 + MOD((DEALERSHIP_ID * 1000 + RN), 1500) AS CUSTOMER_ID,
  DEALERSHIP_ID,
  CASE MOD(RN, 6)
    WHEN 0 THEN 'Fusion'
    WHEN 1 THEN 'Mustang Mach-E'
    WHEN 2 THEN 'Explorer'
    WHEN 3 THEN 'F-150'
    WHEN 4 THEN 'Rogue'
    ELSE 'CX-5'
  END AS VEHICLE_MODEL,
  CASE MOD(RN, 3)
    WHEN 0 THEN 'SUV'
    WHEN 1 THEN 'COMPACT SUV'
    ELSE 'COMPACT'
  END AS VEHICLE_CATEGORY,
  DATEADD('day', -UNIFORM(0, 300, RANDOM()), CURRENT_DATE()) AS SALE_DATE,
  25000 + (MOD(ABS(DEALERSHIP_ID * RN), 200) * 100) AS SALE_AMOUNT
FROM TO_ADD;

-- Service history (2,000 rows)
INSERT INTO SERVICE_HISTORY (SERVICE_ID, CUSTOMER_ID, DEALERSHIP_ID, SERVICE_DATE, DAYS_SINCE_LAST_SERVICE, WARRANTY_EXPIRES_DATE, SERVICE_TYPE, SERVICE_COST)
SELECT 
  SEQ AS SERVICE_ID,
  1 + MOD(SEQ-1, 1000) AS CUSTOMER_ID,
  1 + MOD(SEQ-1, 10) AS DEALERSHIP_ID,
  DATEADD('day', -UNIFORM(0, 365*2, RANDOM()), CURRENT_DATE()) AS SERVICE_DATE,
  MOD(SEQ, 800) AS DAYS_SINCE_LAST_SERVICE,
  DATEADD('day', MOD(SEQ, 365), '2025-09-01') AS WARRANTY_EXPIRES_DATE,
  CASE MOD(SEQ, 4)
    WHEN 0 THEN 'Oil Change'
    WHEN 1 THEN 'Brake Service'
    WHEN 2 THEN 'Battery'
    ELSE 'Inspection'
  END AS SERVICE_TYPE,
  50 + MOD(SEQ, 400) AS SERVICE_COST
FROM (
  SELECT ROW_NUMBER() OVER (ORDER BY SEQ4()) AS SEQ
  FROM TABLE(GENERATOR(ROWCOUNT => 2000))
);

-- Additional cross-DMS service history to create specific overlaps
-- Targets (exact counts over 1,500 customers; disjoint cohorts):
--  - Pinewood + CDK (exactly these two): 255 customers (17%)
--  - Pinewood + Dealertrack (exactly these two): 53 customers (3.5%)
--  - CDK + Dealertrack (exactly these two): 30 customers (2%)
--  - Pinewood + CDK + Dealertrack (all three): 60 customers (4%)
-- Service IDs appended starting at 2001+
-- @Snowflake Docs: INSERT, GENERATOR, DATEADD, UNIFORM, RANDOM

-- Cohort selection ensuring disjoint sets and exact sizes.
-- For pair cohorts, exclude customers who ALREADY have service at a third DMS
-- (i.e., existing service at a home DMS not in the pair). Customers without
-- existing service are eligible regardless of home DMS.
INSERT INTO SERVICE_HISTORY (SERVICE_ID, CUSTOMER_ID, DEALERSHIP_ID, SERVICE_DATE, DAYS_SINCE_LAST_SERVICE, WARRANTY_EXPIRES_DATE, SERVICE_TYPE, SERVICE_COST)
WITH NO_SVC AS (
  SELECT c.CUSTOMER_ID
  FROM CUSTOMERS c
  WHERE NOT EXISTS (
    SELECT 1 FROM SERVICE_HISTORY sh WHERE sh.CUSTOMER_ID = c.CUSTOMER_ID
  )
),
TRI_COHORT AS (
  SELECT CUSTOMER_ID
  FROM (
    SELECT CUSTOMER_ID, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID) AS RN
    FROM NO_SVC
  )
  WHERE RN <= 60
),
y AS (
  SELECT t.CUSTOMER_ID,
         d.DMS_ORD,
         CASE d.DMS
           WHEN 'P' THEN CASE MOD(t.CUSTOMER_ID, 4)
                            WHEN 0 THEN 1
                            WHEN 1 THEN 4
                            WHEN 2 THEN 6
                            ELSE 9
                          END
           WHEN 'C' THEN CASE MOD(t.CUSTOMER_ID, 4)
                            WHEN 0 THEN 2
                            WHEN 1 THEN 5
                            WHEN 2 THEN 8
                            ELSE 10
                          END
           ELSE CASE MOD(t.CUSTOMER_ID, 2)
                    WHEN 0 THEN 3
                    ELSE 7
                 END
         END AS DEALERSHIP_ID
  FROM TRI_COHORT t
  JOIN (
    SELECT 'P' AS DMS, 1 AS DMS_ORD UNION ALL
    SELECT 'C', 2 UNION ALL
    SELECT 'D', 3
  ) d ON 1=1
),
z AS (
  SELECT y.*, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID, DMS_ORD) AS RN
  FROM y
)
SELECT 
  (SELECT COALESCE(MAX(SERVICE_ID), 0) FROM SERVICE_HISTORY) + RN AS SERVICE_ID,
  CUSTOMER_ID,
  DEALERSHIP_ID,
  DATEADD('day', -UNIFORM(0, 365*2, RANDOM()), CURRENT_DATE()) AS SERVICE_DATE,
  MOD(ABS(CUSTOMER_ID * 37 + DMS_ORD * 11), 800) AS DAYS_SINCE_LAST_SERVICE,
  DATEADD('day', MOD(ABS(CUSTOMER_ID * 17 + DMS_ORD * 13), 365), '2025-09-01') AS WARRANTY_EXPIRES_DATE,
  CASE MOD(ABS(CUSTOMER_ID + DMS_ORD), 4)
    WHEN 0 THEN 'Oil Change'
    WHEN 1 THEN 'Brake Service'
    WHEN 2 THEN 'Battery'
    ELSE 'Inspection'
  END AS SERVICE_TYPE,
  50 + MOD(ABS(CUSTOMER_ID * 13 + DMS_ORD * 17), 400) AS SERVICE_COST
FROM z;

-- Pinewood + CDK exactly-two-DMS cohort: add one row at Pinewood and one at CDK
INSERT INTO SERVICE_HISTORY (SERVICE_ID, CUSTOMER_ID, DEALERSHIP_ID, SERVICE_DATE, DAYS_SINCE_LAST_SERVICE, WARRANTY_EXPIRES_DATE, SERVICE_TYPE, SERVICE_COST)
WITH NO_SVC AS (
  SELECT c.CUSTOMER_ID
  FROM CUSTOMERS c
  WHERE NOT EXISTS (
    SELECT 1 FROM SERVICE_HISTORY sh WHERE sh.CUSTOMER_ID = c.CUSTOMER_ID
  )
),
PC_COHORT AS (
  SELECT CUSTOMER_ID FROM (
    SELECT CUSTOMER_ID, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID) AS RN
    FROM NO_SVC
  ) WHERE RN <= 255
),
PAIRS AS (
  SELECT t.CUSTOMER_ID, d.DMS, d.DMS_ORD,
         CASE d.DMS
           WHEN 'P' THEN CASE MOD(t.CUSTOMER_ID, 4)
                            WHEN 0 THEN 1
                            WHEN 1 THEN 4
                            WHEN 2 THEN 6
                            ELSE 9
                          END
           ELSE CASE MOD(t.CUSTOMER_ID, 4)
                    WHEN 0 THEN 2
                    WHEN 1 THEN 5
                    WHEN 2 THEN 8
                    ELSE 10
                 END
         END AS DEALERSHIP_ID
  FROM PC_COHORT t
  JOIN (
    SELECT 'P' AS DMS, 1 AS DMS_ORD UNION ALL
    SELECT 'C', 2
  ) d ON 1=1
),
RN_PAIRS AS (
  SELECT PAIRS.*, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID, DMS_ORD) AS RN
  FROM PAIRS
)
SELECT 
  (SELECT COALESCE(MAX(SERVICE_ID), 0) FROM SERVICE_HISTORY) + RN AS SERVICE_ID,
  CUSTOMER_ID,
  DEALERSHIP_ID,
  DATEADD('day', -UNIFORM(0, 365*2, RANDOM()), CURRENT_DATE()) AS SERVICE_DATE,
  MOD(ABS(CUSTOMER_ID * 41 + DMS_ORD * 19), 800) AS DAYS_SINCE_LAST_SERVICE,
  DATEADD('day', MOD(ABS(CUSTOMER_ID * 23 + DMS_ORD * 29), 365), '2025-09-01') AS WARRANTY_EXPIRES_DATE,
  CASE MOD(ABS(CUSTOMER_ID + DMS_ORD * 2), 4)
    WHEN 0 THEN 'Oil Change'
    WHEN 1 THEN 'Brake Service'
    WHEN 2 THEN 'Battery'
    ELSE 'Inspection'
  END AS SERVICE_TYPE,
  50 + MOD(ABS(CUSTOMER_ID * 19 + DMS_ORD * 7), 400) AS SERVICE_COST
FROM RN_PAIRS;

-- Pinewood + Dealertrack exactly-two-DMS cohort: add one row at Pinewood and one at Dealertrack
INSERT INTO SERVICE_HISTORY (SERVICE_ID, CUSTOMER_ID, DEALERSHIP_ID, SERVICE_DATE, DAYS_SINCE_LAST_SERVICE, WARRANTY_EXPIRES_DATE, SERVICE_TYPE, SERVICE_COST)
WITH NO_SVC AS (
  SELECT c.CUSTOMER_ID
  FROM CUSTOMERS c
  WHERE NOT EXISTS (
    SELECT 1 FROM SERVICE_HISTORY sh WHERE sh.CUSTOMER_ID = c.CUSTOMER_ID
  )
),
PD_COHORT AS (
  SELECT CUSTOMER_ID FROM (
    SELECT CUSTOMER_ID, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID) AS RN FROM NO_SVC
  ) WHERE RN <= 53
),
PAIRS AS (
  SELECT t.CUSTOMER_ID, d.DMS, d.DMS_ORD,
         CASE d.DMS
           WHEN 'P' THEN CASE MOD(t.CUSTOMER_ID, 4)
                            WHEN 0 THEN 1
                            WHEN 1 THEN 4
                            WHEN 2 THEN 6
                            ELSE 9
                          END
           ELSE CASE MOD(t.CUSTOMER_ID, 2)
                    WHEN 0 THEN 3
                    ELSE 7
                 END
         END AS DEALERSHIP_ID
  FROM PD_COHORT t
  JOIN (
    SELECT 'P' AS DMS, 1 AS DMS_ORD UNION ALL
    SELECT 'D', 2
  ) d ON 1=1
),
RN_PAIRS AS (
  SELECT PAIRS.*, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID, DMS_ORD) AS RN
  FROM PAIRS
)
SELECT 
  (SELECT COALESCE(MAX(SERVICE_ID), 0) FROM SERVICE_HISTORY) + RN AS SERVICE_ID,
  CUSTOMER_ID,
  DEALERSHIP_ID,
  DATEADD('day', -UNIFORM(0, 365*2, RANDOM()), CURRENT_DATE()) AS SERVICE_DATE,
  MOD(ABS(CUSTOMER_ID * 43 + DMS_ORD * 23), 800) AS DAYS_SINCE_LAST_SERVICE,
  DATEADD('day', MOD(ABS(CUSTOMER_ID * 31 + DMS_ORD * 11), 365), '2025-09-01') AS WARRANTY_EXPIRES_DATE,
  CASE MOD(ABS(CUSTOMER_ID + DMS_ORD * 3), 4)
    WHEN 0 THEN 'Oil Change'
    WHEN 1 THEN 'Brake Service'
    WHEN 2 THEN 'Battery'
    ELSE 'Inspection'
  END AS SERVICE_TYPE,
  50 + MOD(ABS(CUSTOMER_ID * 17 + DMS_ORD * 13), 400) AS SERVICE_COST
FROM RN_PAIRS;

-- CDK + Dealertrack exactly-two-DMS cohort: add one row at CDK and one at Dealertrack
INSERT INTO SERVICE_HISTORY (SERVICE_ID, CUSTOMER_ID, DEALERSHIP_ID, SERVICE_DATE, DAYS_SINCE_LAST_SERVICE, WARRANTY_EXPIRES_DATE, SERVICE_TYPE, SERVICE_COST)
WITH NO_SVC AS (
  SELECT c.CUSTOMER_ID
  FROM CUSTOMERS c
  WHERE NOT EXISTS (
    SELECT 1 FROM SERVICE_HISTORY sh WHERE sh.CUSTOMER_ID = c.CUSTOMER_ID
  )
),
CD_COHORT AS (
  SELECT CUSTOMER_ID FROM (
    SELECT CUSTOMER_ID, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID) AS RN FROM NO_SVC
  ) WHERE RN <= 30
),
PAIRS AS (
  SELECT t.CUSTOMER_ID, d.DMS, d.DMS_ORD,
         CASE d.DMS
           WHEN 'C' THEN CASE MOD(t.CUSTOMER_ID, 4)
                            WHEN 0 THEN 2
                            WHEN 1 THEN 5
                            WHEN 2 THEN 8
                            ELSE 10
                          END
           ELSE CASE MOD(t.CUSTOMER_ID, 2)
                    WHEN 0 THEN 3
                    ELSE 7
                 END
         END AS DEALERSHIP_ID
  FROM CD_COHORT t
  JOIN (
    SELECT 'C' AS DMS, 1 AS DMS_ORD UNION ALL
    SELECT 'D', 2
  ) d ON 1=1
),
RN_PAIRS AS (
  SELECT PAIRS.*, ROW_NUMBER() OVER (ORDER BY CUSTOMER_ID, DMS_ORD) AS RN
  FROM PAIRS
)
SELECT 
  (SELECT COALESCE(MAX(SERVICE_ID), 0) FROM SERVICE_HISTORY) + RN AS SERVICE_ID,
  CUSTOMER_ID,
  DEALERSHIP_ID,
  DATEADD('day', -UNIFORM(0, 365*2, RANDOM()), CURRENT_DATE()) AS SERVICE_DATE,
  MOD(ABS(CUSTOMER_ID * 47 + DMS_ORD * 31), 800) AS DAYS_SINCE_LAST_SERVICE,
  DATEADD('day', MOD(ABS(CUSTOMER_ID * 37 + DMS_ORD * 5), 365), '2025-09-01') AS WARRANTY_EXPIRES_DATE,
  CASE MOD(ABS(CUSTOMER_ID + DMS_ORD * 5), 4)
    WHEN 0 THEN 'Oil Change'
    WHEN 1 THEN 'Brake Service'
    WHEN 2 THEN 'Battery'
    ELSE 'Inspection'
  END AS SERVICE_TYPE,
  50 + MOD(ABS(CUSTOMER_ID * 23 + DMS_ORD * 3), 400) AS SERVICE_COST
FROM RN_PAIRS;

-- Unstructured notes (1,500 rows) generated via AI_COMPLETE for realistic variation
-- @Snowflake Docs: AI_COMPLETE requires SNOWFLAKE.CORTEX_USER on executing role
-- INSERT INTO UNSTRUCTURED_NOTES (NOTE_ID, CUSTOMER_ID, NOTE_TEXT, NOTE_SOURCE, CREATED_AT)
-- SELECT 
--   s.SEQ AS NOTE_ID,
--   s.CUSTOMER_ID,
--   CASE MOD(s.SEQ, 8)
--     WHEN 0 THEN CONCAT(d.DEALERSHIP_NAME, ' in ', d.CITY, ' logged a ', s.NOTE_SOURCE, ': customer requested ', s.TRADE_PHRASE, ' for ', s.MODEL_NAME, '; prefers ', s.CONTACT_PREF, ', follow-up in ', s.URGENCY_DAYS, ' days.')
--     WHEN 1 THEN CONCAT('At ', d.DEALERSHIP_NAME, ' (', d.CITY, '), customer compared options for ', s.MODEL_NAME, ' and asked for ', s.TRADE_PHRASE, '; contact via ', s.CONTACT_PREF, ' in ', s.URGENCY_DAYS, ' days.')
--     WHEN 2 THEN CONCAT('Customer discussed financing and charging for ', s.MODEL_NAME, ' at ', d.DEALERSHIP_NAME, ' and requested ', s.TRADE_PHRASE, '; follow-up by ', s.CONTACT_PREF, ' in ', s.URGENCY_DAYS, ' days.')
--     WHEN 3 THEN CONCAT('Service visit at ', d.DEALERSHIP_NAME, ' noted upgrade interest (', s.MODEL_NAME, ') and a ', s.TRADE_PHRASE, '; preferred ', s.CONTACT_PREF, ', follow-up ', s.URGENCY_DAYS, ' days.')
--     WHEN 4 THEN CONCAT('Sales conversation at ', d.DEALERSHIP_NAME, ' in ', d.CITY, ' about ', s.MODEL_NAME, ' included a request for ', s.TRADE_PHRASE, '; ', s.CONTACT_PREF, ' follow-up in ', s.URGENCY_DAYS, ' days.')
--     WHEN 5 THEN CONCAT(d.DEALERSHIP_NAME, ' captured inquiry on ', s.MODEL_NAME, '; customer asked about ', s.TRADE_PHRASE, ' and warranty timing; contact by ', s.CONTACT_PREF, ' in ', s.URGENCY_DAYS, ' days.')
--     WHEN 6 THEN CONCAT('Customer at ', d.DEALERSHIP_NAME, ' (', d.CITY, ') requested ', s.TRADE_PHRASE, ' while exploring accessories for ', s.MODEL_NAME, '; follow-up via ', s.CONTACT_PREF, ' in ', s.URGENCY_DAYS, ' days.')
--     ELSE CONCAT('Routine discussion (', s.MODEL_NAME, ') at ', d.DEALERSHIP_NAME, '; asked for ', s.TRADE_PHRASE, ' and inventory ETA; ', s.CONTACT_PREF, ' follow-up in ', s.URGENCY_DAYS, ' days.')
--   END AS NOTE_TEXT,
--   s.NOTE_SOURCE,
--   s.CREATED_AT
-- FROM (
--   SELECT 
--     ROW_NUMBER() OVER (ORDER BY SEQ4()) AS SEQ,
--     1 + MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()) - 1, 1000) AS CUSTOMER_ID,
--     CASE MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 3)
--       WHEN 0 THEN 'Service Note'
--       WHEN 1 THEN 'Sales Note'
--       ELSE 'Survey'
--     END AS NOTE_SOURCE,
--     DATEADD('minute', -MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 60*24*30), '2025-09-15 12:00:00')::TIMESTAMP_NTZ AS CREATED_AT,
--     CASE MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 6)
--       WHEN 0 THEN 'trade-in appraisal'
--       WHEN 1 THEN 'trade in valuation'
--       WHEN 2 THEN 'trade-in estimate'
--       WHEN 3 THEN 'trade in offer'
--       WHEN 4 THEN 'trade-in quote'
--       ELSE 'trade in assessment'
--     END AS TRADE_PHRASE,
--     CASE MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 2)
--       WHEN 0 THEN 'email'
--       ELSE 'phone'
--     END AS CONTACT_PREF,
--     1 + MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 7) AS URGENCY_DAYS,
--     CASE MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 6)
--       WHEN 0 THEN 'Fusion'
--       WHEN 1 THEN 'Mustang Mach-E'
--       WHEN 2 THEN 'Explorer'
--       WHEN 3 THEN 'F-150'
--       WHEN 4 THEN 'Rogue'
--       ELSE 'CX-5'
--     END AS MODEL_NAME,
--     -- Original seed kept for context if needed elsewhere
--     CASE 
--       WHEN MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 10) IN (0,1) THEN CONCAT('Customer expressed interest in ',
--            CASE MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 6)
--              WHEN 0 THEN 'Fusion'
--              WHEN 1 THEN 'Mustang Mach-E'
--              WHEN 2 THEN 'Explorer'
--              WHEN 3 THEN 'F-150'
--              WHEN 4 THEN 'Rogue'
--              ELSE 'CX-5'
--            END,
--            ' SUV; planning a purchase and asking about trade-in appraisal.')
--       WHEN MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 11) = 0 THEN 'Financing pre-approved for vehicle; waiting for inventory update and delivery timeline.'
--       WHEN MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 7) = 0 THEN 'Customer frustrated about long service wait times and warranty coverage questions.'
--       WHEN MOD(ROW_NUMBER() OVER (ORDER BY SEQ4()), 5) = 0 THEN 'Asked about trade-in value and upgrade options after warranty expires soon.'
--       ELSE 'Routine interaction; satisfied with recent service; requested follow-up on accessory availability.'
--     END AS SEED_TEXT
--   FROM TABLE(GENERATOR(ROWCOUNT => 1500))
-- ) s
-- JOIN CUSTOMERS c ON c.CUSTOMER_ID = s.CUSTOMER_ID
-- JOIN DEALERSHIPS d ON d.DEALERSHIP_ID = c.DEALERSHIP_ID;


-- Fill out propensity for all customers deterministically (approximate)
INSERT INTO CUSTOMER_PROPENSITY (CUSTOMER_ID, VEHICLE_CATEGORY, PROPENSITY_SCORE)
SELECT c.CUSTOMER_ID, 
            upper(parse_json(ai_complete('claude-3-7-sonnet', CONCAT(
          'look at the following vehicle types and categorize them into industry standard vehicle classifications. ',
          'Output in the following JSON only format that should be immediately parsable as json. ',

          'Do not include the word json or any additional quote characters besides around the key and values and do not include newline characters. ',
          '{"category": "economy", "type": "Convertible", "Transmission": "Auto 4wd", "Fuel/Air Cond.": "Hybrid"} ' ,
          'vehicle title: ', r.vehicle_title
      )))['category']::string) as Vehicle_Category,
       ROUND(0.2 + (MOD(c.CUSTOMER_ID * 37, 80) / 100.0), 3) AS PROPENSITY_SCORE
FROM edmunds r inner join customers c on r.customer_id = c.customer_id;

-- Precomputed churn risk deterministic
INSERT INTO CUSTOMER_CHURN_RISK (CUSTOMER_ID, RISK_SCORE, RISK_LEVEL, REASONS)
SELECT t.CUSTOMER_ID,
       t.RISK_SCORE,
       CASE WHEN t.RISK_SCORE >= 0.8000 THEN 'High'
            WHEN t.RISK_SCORE >= 0.5000 THEN 'Medium'
            ELSE 'Low' END AS RISK_LEVEL,
       t.REASONS
FROM (
  SELECT c.CUSTOMER_ID,
         ai_complete('claude-3-7-sonnet', 
          concat(
          'You are an expert ML algorithm.  Look at the following review title and text and return a churn risk score between 0.0000-1.0000 with accuracy down to the ten thousands place. ', 
          'If there is no specific data about a customer returning a vehicle, assign a random score between .3500 and .7000. ',
          'If no review is present, return 0.0000. ',
          'If the review is very negative, return a number between 0.8000 and 1.0000. ',
          'Only return the number, no other output. Review: ',
          e.review_title, ' - ', e.review))::float AS RISK_SCORE,
         AI_CLASSIFY(
          CONCAT(e.review_title, ' - ', e.review),
          ARRAY_CONSTRUCT(
              'Customer Service',
              'Vehicle Quality',
              'Pricing and Financial',
              'Dealership Experience',
              'Maintenance and Repair',
              'Competitor Advantages',
              'Life Changes',
              'Communication Issues',
              'Trust and Transparency',
              'Convenience and Accessibility'
          )
      )['labels'] AS REASONS
  FROM CUSTOMERS c inner join edmunds e on c.CUSTOMER_ID = e.customer_id
) t;

-- Apply deterministic jitter for demo variance, then re-apply seeded overrides below
-- Propensity jitter (category-agnostic)
UPDATE CUSTOMER_PROPENSITY p
SET PROPENSITY_SCORE = ROUND(
    LEAST(0.99,
      GREATEST(0.05,
        (
          (MOD(ABS(p.CUSTOMER_ID * 97 + 7), 100)::FLOAT / 100.0) * 0.60
          + (MOD(ABS(c.CUSTOMER_ID * 131 + c.DEALERSHIP_ID * 17), 100)::FLOAT / 200.0) * 0.40
          + 0.05
        )
      )
    ), 4)
FROM CUSTOMERS c
WHERE p.CUSTOMER_ID = c.CUSTOMER_ID;

-- Churn risk jitter and level thresholds
UPDATE CUSTOMER_CHURN_RISK r
SET RISK_SCORE = ROUND(
      LEAST(0.99,
        GREATEST(0.05,
          (
            (MOD(ABS(r.CUSTOMER_ID * 41 + 7), 100)::FLOAT / 100.0) * 0.60
            + (MOD(ABS(c.CUSTOMER_ID * 73 + c.DEALERSHIP_ID * 19), 100)::FLOAT / 150.0) * 0.40
            + 0.10
          )
        )
      ), 4),
    RISK_LEVEL = CASE
      WHEN ROUND(
             LEAST(0.99,
               GREATEST(0.05,
                 (
                   (MOD(ABS(r.CUSTOMER_ID * 41 + 7), 100)::FLOAT / 100.0) * 0.60
                   + (MOD(ABS(c.CUSTOMER_ID * 73 + c.DEALERSHIP_ID * 19), 100)::FLOAT / 150.0) * 0.40
                   + 0.10
                 )
               )
             ), 4) >= 0.80 THEN 'High'
      WHEN ROUND(
             LEAST(0.99,
               GREATEST(0.05,
                 (
                   (MOD(ABS(r.CUSTOMER_ID * 41 + 7), 100)::FLOAT / 100.0) * 0.60
                   + (MOD(ABS(c.CUSTOMER_ID * 73 + c.DEALERSHIP_ID * 19), 100)::FLOAT / 150.0) * 0.40
                   + 0.10
                 )
               )
             ), 4) >= 0.50 THEN 'Medium'
      ELSE 'Low'
    END
FROM CUSTOMERS c
WHERE r.CUSTOMER_ID = c.CUSTOMER_ID;

-- Bias multi-DMS customers: lower propensity, increase churn risk (@Snowflake Docs)
UPDATE CUSTOMER_PROPENSITY p
SET PROPENSITY_SCORE = ROUND(
  LEAST(0.99,
    GREATEST(0.05,
      p.PROPENSITY_SCORE *
      CASE WHEN d.DMS_CNT >= 3 THEN 0.85
           WHEN d.DMS_CNT = 2 THEN 0.92
           ELSE 1.00 END
    )
  ), 4)
FROM (
  SELECT s.CUSTOMER_ID, COUNT(DISTINCT d.CURRENT_DMS) AS DMS_CNT
  FROM SERVICE_HISTORY s
  JOIN DEALERSHIPS d ON d.DEALERSHIP_ID = s.DEALERSHIP_ID
  GROUP BY s.CUSTOMER_ID
) d
WHERE p.CUSTOMER_ID = d.CUSTOMER_ID;

UPDATE CUSTOMER_CHURN_RISK r
SET RISK_SCORE = u.NEW_SCORE,
    RISK_LEVEL = CASE
                   WHEN u.NEW_SCORE >= 0.80 THEN 'High'
                   WHEN u.NEW_SCORE >= 0.50 THEN 'Medium'
                   ELSE 'Low'
                 END
FROM (
  SELECT r.CUSTOMER_ID,
         ROUND(
           LEAST(0.99,
             GREATEST(0.05,
               r.RISK_SCORE *
               CASE WHEN d.DMS_CNT >= 3 THEN 1.08
                    WHEN d.DMS_CNT = 2 THEN 1.05
                    ELSE 1.00 END
             )
           ), 4
         ) AS NEW_SCORE
  FROM CUSTOMER_CHURN_RISK r
  JOIN (
    SELECT s.CUSTOMER_ID, COUNT(DISTINCT d.CURRENT_DMS) AS DMS_CNT
    FROM SERVICE_HISTORY s
    JOIN DEALERSHIPS d ON d.DEALERSHIP_ID = s.DEALERSHIP_ID
    GROUP BY s.CUSTOMER_ID
  ) d ON d.CUSTOMER_ID = r.CUSTOMER_ID
) u
WHERE r.CUSTOMER_ID = u.CUSTOMER_ID;

-- Re-apply seeded examples to ensure exact values for demo customers
UPDATE CUSTOMER_CHURN_RISK SET RISK_SCORE=0.83, RISK_LEVEL='High', REASONS=ARRAY_CONSTRUCT('No service in 18+ months', 'Negative feedback in survey') WHERE CUSTOMER_ID=205;
UPDATE CUSTOMER_CHURN_RISK SET RISK_SCORE=0.57, RISK_LEVEL='Medium', REASONS=ARRAY_CONSTRUCT('Warranty expiring soon', 'Decreased service frequency') WHERE CUSTOMER_ID=156;
UPDATE CUSTOMER_CHURN_RISK SET RISK_SCORE=0.22, RISK_LEVEL='Low', REASONS=ARRAY_CONSTRUCT('Recent positive interaction', 'Regular service schedule') WHERE CUSTOMER_ID=101;

-- Sanity checks
SELECT COUNT(*) AS NUM_DEALERSHIPS FROM DEALERSHIPS;
SELECT COUNT(*) AS NUM_CUSTOMERS FROM CUSTOMERS;
SELECT COUNT(*) AS NUM_SALES FROM SALES_HISTORY;
SELECT COUNT(*) AS NUM_SERVICE FROM SERVICE_HISTORY;
SELECT COUNT(*) AS NUM_NOTES FROM UNSTRUCTURED_NOTES;
SELECT COUNT(*) AS NUM_PROPENSITY FROM CUSTOMER_PROPENSITY;
SELECT COUNT(*) AS NUM_CHURN FROM CUSTOMER_CHURN_RISK;



-- VEHICLE_TYPE reference data from provided CSV mapping
INSERT INTO VEHICLE_TYPE (CATEGORY, TYPE, TRANSMISSION_DRIVE, FUEL_AIR_COND) VALUES
('M Mini', 'B 2-3 Door', 'M Manual Unspecified Drive', 'R Unspecified Fuel/Power With Air'),
('N Mini Elite', 'C 2/4 Door', 'N Manual 4WD', 'N Unspecified Fuel/Power Without Air'),
('E Economy', 'D 4-5 Door', 'C Manual AWD', 'D Diesel Air'),
('H Economy Elite', 'W Wagon/Estate', 'A Auto Unspecified Drive', 'Q Diesel No Air'),
('C Compact', 'V Passenger Van', 'B Auto 4WD', 'H Hybrid'),
('D Compact Elite', 'L Limousine/Sedan', 'D Auto AWD', 'I Hybrid Plug in'),
('I Intermediate', 'S Sport', NULL, 'E Electric'),
('J Intermediate Elite', 'T Convertible', NULL, 'C Electric'),
('S Standard', 'F SUV', NULL, 'L LPG/Compressed Gas Air'),
('R Standard Elite', 'J Open Air All Terrain', NULL, 'S LPG/Compressed Gas No Air'),
('F Fullsize', 'X Special', NULL, 'A Hydrogen Air'),
('G Fullsize Elite', 'P Pick up (single/extended cab) 2 door', NULL, 'B Hydrogen No Air'),
('P Premium', 'Q Pick up (double cab) 4 door', NULL, 'M Multi Fuel/Power Air'),
('U Premium Elite', 'Z Special Offer Car', NULL, 'F Multi fuel/power No Air'),
('L Luxury', 'E Coupe', NULL, 'V Petrol Air'),
('W Luxury Elite', 'M Monospace', NULL, 'Z Petrol No Air'),
('O Oversize', 'R Recreational Vehicle', NULL, 'U Ethanol Air'),
('X Special', 'H Motor Home', NULL, 'X Ethanol No Air'),
('', 'Y 2 Wheel Vehicle', NULL, NULL),
('', 'N Roadster', NULL, NULL),
('', 'G Crossover', NULL, NULL),
('', 'K Commercial Van/Truck', NULL, NULL);

