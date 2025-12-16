# Automotive Enterprise Concierge

**Version:** 1.0.0  
**Category:** AI/ML Analytics  
**Estimated Install Time:** 5 minutes

## Overview

The Automotive Enterprise Concierge is an AI-powered analytics platform built on Snowflake Cortex that provides corporate executives at automotive dealership groups with conversational access to unified insights from fragmented data sources. This demo showcases how Snowflake acts as a unifying enterprise intelligence layer, enabling data-driven decision making across dealerships using different Dealer Management Systems (DMS).

## Key Features

- **🤖 AI-Powered Analytics**: Leverage Cortex Analyst and Cortex Agent for natural language queries
- **📊 Inventory Forecasting**: Identify high-demand dealerships and top customer leads for targeted vehicle allocation
- **⚠️ Churn Prevention**: Proactively identify at-risk customers with actionable insights
- **🔗 Cross-DMS Integration**: Unified view across Pinewood.ai, CDK, and Dealertrack systems
- **📈 Predictive Models**: ML-based propensity scoring and churn risk assessment
- **💬 Semantic Understanding**: Natural language querying via Cortex Analyst semantic model

## Demo Scenarios

### Scenario 1: Inventory & Demand Forecasting (4 min)
**Business Question:** "Where should we allocate our next shipment of SUVs and compact vehicles? Who are the best customer leads at each location?"

**Key Insights:**
- Top 3 dealerships by SUV/Compact sales (last 12 months)
- Top 10 customer leads per dealership ranked by propensity score
- Reasons for high propensity (customer reviews, purchase history)

### Scenario 2: Customer Churn Prevention (4 min)
**Business Question:** "Which customers in the Northwest region are at highest risk of churning, and what actions should we take?"

**Key Insights:**
- Top 20 at-risk customers with churn risk scores and reasons
- Last service dates and gaps
- Warranty expiration windows
- Recommended actions (service reminders, warranty renewal offers)

## What Gets Installed

### Database Objects
- **Database:** `AUTOMOTIVE_DEMO`
- **Schema:** `ENTERPRISE_DATA`
- **Warehouse:** `AUTOMOTIVE_DEMO_WH` (SMALL, auto-suspend 300s)

### Tables (with sample data)
- `DEALERSHIPS` - 10 dealerships across 3 regions
- `CUSTOMERS` - 1,500 customers
- `SALES_HISTORY` - 5,000 sales records
- `SERVICE_HISTORY` - 2,000 service records
- `CUSTOMER_PROPENSITY` - Precomputed propensity scores
- `CUSTOMER_CHURN_RISK` - Precomputed churn risk assessments
- `EDMUNDS` - 11,843 customer reviews from Edmunds.com
- `VEHICLE_TYPE` - Vehicle category reference data

### Functions
- `GET_PROPENSITY_SCORE(customer_id, vehicle_category)` - Returns propensity score (0-1)
- `GET_CHURN_RISK(customer_id)` - Returns churn risk object with score, level, and reasons

### Views
- `CUSTOMER_SALES_VIEW` - Unified customer and sales data
- `CUSTOMER_SERVICE_VIEW` - Customer service history with dealership context
- `EDMUNDS_REVIEWS_VIEW` - Combined review text for search

### Cortex Components
- **Semantic Model:** Uploaded to `@AUTOMOTIVE_SEMANTIC_STAGE`
- **Cortex Search:** Search service on 11,843 customer reviews
- **Cortex Agent:** Conversational AI agent with integrated tools

## Prerequisites

- **Snowflake Edition:** Enterprise or higher
- **Required Features:**
  - Cortex (Cortex Analyst, Cortex Agent)
  - Sufficient compute credits for warehouse
- **Privileges:**
  - `CREATE DATABASE`
  - `CREATE WAREHOUSE`
  - `USAGE` on warehouse
  - Cortex privileges (granted via `SNOWFLAKE.CORTEX_USER` database role)

## Installation

This demo is designed for installation via the **Snowpack** app store. Simply:

1. Upload `automotive-concierge-v1.0.0.zip` to Snowpack
2. Review the manifest and click **Install**
3. Wait ~5 minutes for setup to complete
4. Verify installation success

### Manual Installation (Alternative)

If not using Snowpack:

```sql
-- 1. Create warehouse and database
CREATE WAREHOUSE IF NOT EXISTS AUTOMOTIVE_DEMO_WH 
  WITH WAREHOUSE_SIZE = 'SMALL' 
  AUTO_SUSPEND = 300 
  AUTO_RESUME = TRUE;

CREATE DATABASE IF NOT EXISTS AUTOMOTIVE_DEMO;
CREATE SCHEMA IF NOT EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA;

-- 2. Create stage for semantic model
CREATE STAGE IF NOT EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE;

-- 3. Run setup script
USE WAREHOUSE AUTOMOTIVE_DEMO_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;

-- Execute: scripts/setup.sql

-- 4. Upload semantic model
PUT file:///path/to/automotive_semantic.yaml 
  @AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE 
  AUTO_COMPRESS=FALSE 
  OVERWRITE=TRUE;

ALTER STAGE AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE 
  SET DIRECTORY = (ENABLE = TRUE);
ALTER STAGE AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_SEMANTIC_STAGE REFRESH;
```

## Usage

### Quick Start: Sample Queries

After installation, set your context:

```sql
USE WAREHOUSE AUTOMOTIVE_DEMO_WH;
USE DATABASE AUTOMOTIVE_DEMO;
USE SCHEMA ENTERPRISE_DATA;
```

#### Query 1: Top Dealerships for SUV/Compact Allocation

```sql
-- Top 3 dealerships by SUV/COMPACT SUV/COMPACT sales in last 12 months
WITH LAST12 AS (
  SELECT * FROM SALES_HISTORY
  WHERE SALE_DATE >= DATEADD(MONTH, -12, CURRENT_DATE)
),
CAT_SALES AS (
  SELECT DEALERSHIP_ID, COUNT(*) AS CAT_SALES_CNT
  FROM LAST12
  WHERE UPPER(VEHICLE_CATEGORY) IN ('SUV','COMPACT SUV','COMPACT')
  GROUP BY DEALERSHIP_ID
)
SELECT d.DEALERSHIP_NAME, d.REGION, s.CAT_SALES_CNT
FROM DEALERSHIPS d
JOIN CAT_SALES s USING (DEALERSHIP_ID)
ORDER BY s.CAT_SALES_CNT DESC
LIMIT 3;
```

#### Query 2: Top Customer Leads by Propensity

```sql
-- Top 10 leads per top dealership
SELECT 
  d.DEALERSHIP_NAME,
  c.CUSTOMER_ID,
  c.FULL_NAME,
  p.PROPENSITY_SCORE
FROM CUSTOMER_PROPENSITY p
JOIN CUSTOMERS c ON c.CUSTOMER_ID = p.CUSTOMER_ID
JOIN DEALERSHIPS d ON d.DEALERSHIP_ID = c.DEALERSHIP_ID
WHERE UPPER(p.VEHICLE_CATEGORY) IN ('SUV','COMPACT SUV','COMPACT')
QUALIFY ROW_NUMBER() OVER (PARTITION BY d.DEALERSHIP_NAME ORDER BY p.PROPENSITY_SCORE DESC) <= 10
ORDER BY d.DEALERSHIP_NAME, p.PROPENSITY_SCORE DESC;
```

#### Query 3: At-Risk Customers in Northwest

```sql
-- Top 20 churn risk customers in Northwest region
SELECT 
  c.CUSTOMER_ID,
  c.FULL_NAME,
  d.DEALERSHIP_NAME,
  r.RISK_SCORE,
  r.RISK_LEVEL,
  r.REASONS
FROM CUSTOMERS c
JOIN DEALERSHIPS d ON c.DEALERSHIP_ID = d.DEALERSHIP_ID
JOIN CUSTOMER_CHURN_RISK r ON r.CUSTOMER_ID = c.CUSTOMER_ID
WHERE UPPER(d.REGION) = 'NORTHWEST'
QUALIFY ROW_NUMBER() OVER (ORDER BY r.RISK_SCORE DESC) <= 20
ORDER BY r.RISK_SCORE DESC;
```

### Using Cortex Analyst

Once the semantic model is uploaded, you can use Cortex Analyst for natural language queries:

**Example Questions:**
- "Which 3 dealerships show strongest SUV/COMPACT SUV/COMPACT sales in the last 12 months?"
- "Show the top 20 customers in the northwest region by churn risk score and reasons"
- "Which dealerships have customers with warranties expiring in the next 90 days?"
- "What conclusions can you derive by analyzing the different DMS systems?"

### Testing ML Functions

```sql
-- Test propensity score function
SELECT GET_PROPENSITY_SCORE(101, 'COMPACT SUV') AS propensity_score;

-- Test churn risk function
SELECT GET_CHURN_RISK(205) AS churn_assessment;
```

## Data Model

### Entity Relationships
```
DEALERSHIPS (1) ──< (N) CUSTOMERS (1) ──< (N) SALES_HISTORY
                    └──< (N) SERVICE_HISTORY
                    └──< (N) CUSTOMER_PROPENSITY
                    └──< (N) CUSTOMER_CHURN_RISK
                    └──< (N) EDMUNDS
```

### Key Dimensions
- **Regions:** Northwest, Southwest, West
- **DMS Systems:** Pinewood.ai, CDK, Dealertrack
- **Vehicle Categories:** SUV, COMPACT SUV, COMPACT, TRUCK, SEDAN
- **Risk Levels:** High, Medium, Low

## Uninstall

### Via Snowpack
1. Open Snowpack
2. Navigate to installed demos
3. Click **Uninstall** on Automotive Enterprise Concierge
4. Confirm deletion

### Manual Cleanup
```sql
-- Drop Cortex components first
DROP AGENT IF EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_ENTERPRISE_CONCIERGE;
DROP CORTEX SEARCH SERVICE IF EXISTS AUTOMOTIVE_DEMO.ENTERPRISE_DATA.AUTOMOTIVE_NOTES_SEARCH;

-- Drop database (cascade removes all tables, views, functions)
DROP DATABASE IF EXISTS AUTOMOTIVE_DEMO CASCADE;

-- Drop warehouse
DROP WAREHOUSE IF EXISTS AUTOMOTIVE_DEMO_WH;
```

## Troubleshooting

### Issue: "Insufficient privileges to create database"
**Solution:** Ensure you have `ACCOUNTADMIN` or `SYSADMIN` role, or appropriate grants for database creation.

### Issue: "Cortex features not available"
**Solution:** Verify your Snowflake edition supports Cortex (Enterprise+) and contact Snowflake support to enable Cortex features.

### Issue: "Semantic model not found"
**Solution:** Ensure `automotive_semantic.yaml` was uploaded to `@AUTOMOTIVE_SEMANTIC_STAGE` with `AUTO_COMPRESS=FALSE`. Snowpack should handle this automatically.

### Issue: "EDMUNDS data not loaded"
**Solution:** Verify the EDMUNDS CSV was uploaded to `@EDMUNDS_DATA_STAGE` and the COPY INTO command completed successfully. Check for errors in the setup script execution log.

### Issue: "Slow query performance"
**Solution:** Increase warehouse size from SMALL to MEDIUM or LARGE:
```sql
ALTER WAREHOUSE AUTOMOTIVE_DEMO_WH SET WAREHOUSE_SIZE = 'MEDIUM';
```

## Next Steps

1. **Explore Customer Reviews:** Use Cortex Search to find reviews mentioning specific vehicles, features, or sentiments
2. **Test Natural Language Queries:** Try asking Cortex Agent business questions
3. **Customize Semantic Model:** Edit `automotive_semantic.yaml` to match your schema and business logic
4. **Load Real Data:** Replace sample data with actual dealership data from your DMS systems
5. **Enhance ML Models:** Replace sample UDFs with real ML models trained on your data
6. **Build Streamlit App:** Create interactive dashboards for executives

## Resources

- [Snowflake Cortex Documentation](https://docs.snowflake.com/en/user-guide/snowflake-cortex)
- [Cortex Analyst Semantic Model Guide](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst)
- [Cortex Agent Documentation](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-agent)

## Support

For issues or questions about this demo:
- Review the troubleshooting section above
- Check the [PROJECT_SUMMARY.md](AUTOMOTIVE_ENTERPRISE_CONCIERGE_PROJECT.md) for detailed technical documentation
- Contact your Snowflake SE team

---

**Demo Duration:** ~10 minutes  
**Target Audience:** Automotive dealership group executives, data leaders  
**Author:** Snowflake SE Team  
**Last Updated:** October 10, 2025
