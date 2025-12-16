# Simple Analytics Demo

## Overview

A beginner-friendly demo showcasing basic analytics capabilities in Snowflake with an interactive Streamlit dashboard.

## Features

- Customer data analysis
- Revenue breakdown by country and customer tier
- Interactive data visualizations
- Custom SQL query interface
- Real-time data refresh

## What Gets Installed

### Database Objects
- **Database:** `SIMPLE_ANALYTICS_DB`
- **Schema:** `SIMPLE_ANALYTICS_DB.DATA`
- **Warehouse:** `SIMPLE_ANALYTICS_WH` (SMALL, auto-suspend: 5 min)

### Tables
- `CUSTOMERS` - Customer information and purchase data

### Views
- `CUSTOMER_SUMMARY` - High-level customer metrics
- `COUNTRY_ANALYSIS` - Revenue and customer counts by country
- `TIER_ANALYSIS` - Analysis by customer tier (Gold/Silver/Bronze)

### Applications
- **Streamlit App:** `SIMPLE_ANALYTICS_DB.DATA.ANALYTICS_APP`

## Prerequisites

- Snowflake account (any edition)
- Role with CREATE DATABASE, CREATE WAREHOUSE privileges
- Access to Streamlit in Snowsight

## Installation

1. Package the demo:
   ```bash
   cd simple-analytics-demo
   zip -r ../simple-analytics-v1.0.0.zip .
   ```

2. Upload via Snowpack:
   - Open Snowpack Streamlit app
   - Go to "Upload Demo"
   - Select the zip file
   - Review the installation details
   - Click "Install Demo"

3. Access the app:
   - Navigate to Streamlit in Snowsight
   - Open `SIMPLE_ANALYTICS_DB.DATA.ANALYTICS_APP`

## Usage

### Dashboard Features

1. **Overview Metrics**
   - Total customers
   - Number of countries
   - Total revenue
   - Average customer value

2. **Country Analysis**
   - Revenue by country chart
   - Detailed country breakdown table

3. **Tier Analysis**
   - Revenue by customer tier
   - Customer distribution across tiers

4. **Customer List**
   - Sortable table of all customers
   - Sorted by purchase amount (highest first)

5. **Custom Queries**
   - Run your own SQL queries
   - Explore the data interactively

### Sample Queries

```sql
-- Top 5 customers by purchase amount
SELECT customer_name, total_purchases, country
FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS
ORDER BY total_purchases DESC
LIMIT 5;

-- Revenue by country
SELECT * FROM SIMPLE_ANALYTICS_DB.DATA.COUNTRY_ANALYSIS;

-- Customer tier distribution
SELECT * FROM SIMPLE_ANALYTICS_DB.DATA.TIER_ANALYSIS;

-- Customers who signed up in 2024
SELECT customer_name, signup_date, total_purchases
FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS
WHERE YEAR(signup_date) = 2024
ORDER BY signup_date;
```

## Demo Architecture

```
┌─────────────────────────────────────┐
│  Streamlit App (ANALYTICS_APP)      │
│  - Dashboard visualizations         │
│  - Interactive queries              │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  Views Layer                         │
│  - CUSTOMER_SUMMARY                 │
│  - COUNTRY_ANALYSIS                 │
│  - TIER_ANALYSIS                    │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  Base Table                          │
│  - CUSTOMERS (loaded from CSV)      │
└─────────────────────────────────────┘
```

## Estimated Installation Time

⏱️ **3 minutes**

## Uninstallation

Use the Snowpack to uninstall, or manually run:

```sql
-- Drop Streamlit app
DROP STREAMLIT IF EXISTS SIMPLE_ANALYTICS_DB.DATA.ANALYTICS_APP;

-- Drop database (cascades to all contained objects)
DROP DATABASE IF EXISTS SIMPLE_ANALYTICS_DB CASCADE;

-- Drop warehouse
DROP WAREHOUSE IF EXISTS SIMPLE_ANALYTICS_WH;
```

## Customization Ideas

This demo can be extended with:

1. **Additional Data Sources**
   - Add orders table
   - Add product catalog
   - Add time-series sales data

2. **Advanced Analytics**
   - Customer lifetime value calculations
   - Cohort analysis
   - Predictive modeling with Snowflake Cortex

3. **Enhanced Visualizations**
   - Time-series charts
   - Geographical maps
   - Customer segmentation visualizations

4. **Real-time Features**
   - Streaming data ingestion
   - Real-time alerting
   - Live dashboards

## Troubleshooting

### Installation Issues

**Problem:** "Setup script failed"
- **Solution:** Check that you have CREATE DATABASE and CREATE WAREHOUSE privileges

**Problem:** "Data not loading"
- **Solution:** Verify the stage was created and CSV file uploaded correctly

**Problem:** "Streamlit app won't start"
- **Solution:** Verify warehouse exists and you have USAGE privilege on it

### Runtime Issues

**Problem:** "Query timeout"
- **Solution:** The warehouse may be suspended. It will auto-resume on first query.

**Problem:** "Permission denied"
- **Solution:** Ensure your role has SELECT on tables and USAGE on warehouse

## Support

For issues or questions:
- Check the Snowpack documentation
- Review the conversion guide
- Contact the SE team

## Version History

- **1.0.0** (2025-01-15) - Initial release

## License

Internal use for Snowflake Sales Engineers and customers.
