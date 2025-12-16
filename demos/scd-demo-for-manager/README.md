# SCD Type 2 Demo

Complete demonstration of SCD Type 2 (Slowly Changing Dimensions) in Snowflake featuring three approaches:

1. **Streams & Tasks** - Traditional CDC approach using Snowflake Streams and Tasks
2. **Dynamic Tables** - Modern declarative approach with automatic refresh
3. **Pivoted Change Log** - Column-level tracking for Tableau reporting

## What This Demo Shows

### Streams & Tasks Approach
- Uses Snowflake Streams to capture change data
- Scheduled task processes changes every minute
- MERGE statement handles Type 2 SCD logic
- Full control over processing logic

### Dynamic Tables Approach  
- Declarative SQL with automatic incremental refresh
- LEAD window function calculates validity periods
- Less code, easier maintenance
- Built-in scheduling

### Pivoted Change Log
Solves the customer problem: **"Wide tables (40+ columns) are hard to report on in Tableau"**

Instead of scrolling through wide SCD tables, get a pivoted view showing:
- Which column changed
- Old value → New value
- When it changed
- What type of change (INSERT/UPDATE)

Perfect for Tableau dashboards and audit trails!

## Installation

This demo is packaged for the Snowflake Snowpack. Upload the zip file via the Snowpack UI to install.

### Requirements
- Snowflake Enterprise Edition or higher
- COMPUTE_WH warehouse (or modify manifest to use different warehouse)
- Account privileges: CREATE DATABASE, EXECUTE TASK
- Features: Streams, Tasks, Dynamic Tables

### What Gets Created
- **Database**: `SCD_DEMO_DB`
- **Schemas**: 
  - `SOURCE_DATA` - Source table and change generator
  - `STREAMS_TASKS_SCD` - Streams/Tasks implementation
  - `DYNAMIC_TABLES_SCD` - Dynamic Tables implementation  
  - `CHANGE_LOG` - Pivoted change log view
- **Streamlit App**: `SCD_DEMO_APP` - Interactive demo UI

## Usage

After installation, open the Streamlit app in Snowsight:

1. **Overview Tab** - View source data and generate changes
2. **Streams/Tasks Tab** - See traditional CDC approach
3. **Dynamic Tables Tab** - See modern declarative approach
4. **Pivoted View Tab** - See column-level change tracking
5. **Comparison Tab** - Compare both SCD approaches
6. **Documentation Tab** - Learn about implementation details

### Generate Sample Changes

Click the "🎲 Generate Change" button in the Overview tab to simulate data updates. The demo will:
- Insert a new record into the source table
- Stream captures the change
- Task processes it (within 1 minute)
- Dynamic Table auto-refreshes
- Change log shows what changed

Or run SQL directly:
```sql
CALL SCD_DEMO_DB.SOURCE_DATA.GENERATE_PRODUCT_CHANGES();
```

### Query Examples

**View all changes:**
```sql
SELECT * FROM SCD_DEMO_DB.CHANGE_LOG.PRODUCT_CHANGE_LOG
ORDER BY CHANGE_TIMESTAMP DESC;
```

**See which columns changed most:**
```sql
SELECT 
    COLUMN_NAME,
    COUNT(*) as CHANGE_COUNT
FROM SCD_DEMO_DB.CHANGE_LOG.PRODUCT_CHANGE_LOG
WHERE CHANGE_TYPE = 'UPDATE'
GROUP BY COLUMN_NAME
ORDER BY CHANGE_COUNT DESC;
```

**Compare approaches:**
```sql
-- Streams/Tasks approach
SELECT * FROM SCD_DEMO_DB.STREAMS_TASKS_SCD.PRODUCT_SCD
WHERE IS_CURRENT = TRUE;

-- Dynamic Tables approach  
SELECT * FROM SCD_DEMO_DB.DYNAMIC_TABLES_SCD.PRODUCT_HISTORY
WHERE IS_CURRENT = TRUE;
```

## Architecture

```
SOURCE_DATA.PRODUCT_SOURCE (source table)
    │
    ├──> PRODUCT_STREAM (captures changes)
    │    └──> PROCESS_PRODUCT_SCD (task processes every 1 min)
    │         └──> STREAMS_TASKS_SCD.PRODUCT_SCD
    │
    └──> DYNAMIC_TABLES_SCD.PRODUCT_HISTORY (auto-refreshes)
         └──> CHANGE_LOG.PRODUCT_CHANGE_LOG (pivoted view)
```

## Key Features

### Idempotent Installation
- All SQL uses `CREATE OR REPLACE` or `IF NOT EXISTS`
- Safe to re-run setup script
- No manual cleanup needed

### Public Access
- All objects granted to PUBLIC role
- No custom role creation required
- Works with any user's current role

### Clean Uninstall
- One-click uninstall via Snowpack
- Removes all database objects
- Stops and removes task
- No orphaned resources

## Customer Use Case

**Original Problem**: 
> "Tables can be wide (40+ columns) and take scrolling/review to see what actually changed. We would like to pivot the changes into a reporting change log table showing which specific columns changed with old/new values for Tableau."

**Solution**: `PRODUCT_CHANGE_LOG` view

This view transforms SCD history into a pivoted format where each row represents one column change:

| System | Table | Record Key | Change Type | Column | Old Value | New Value | Timestamp |
|--------|-------|-----------|-------------|--------|-----------|-----------|-----------|
| ORACLE | PRODUCT | 2914456 | UPDATE | COLOR_NAME | Red | Blue | 2025-01-15 |
| ORACLE | PRODUCT | 2914456 | UPDATE | FRAME_SIZE | M | L | 2025-01-15 |

Perfect for:
- Tableau dashboards
- Audit trails
- Data quality monitoring
- Change analysis

## Scaling to Production

This pattern scales to multiple tables:

1. Create SCD table per source (Streams/Tasks or Dynamic Tables)
2. Create change log view per table using same pattern
3. Union all change logs into master view
4. Query across all tables for enterprise-wide change tracking

## Resources

- [Building Type 2 SCD with Streams & Tasks](https://www.snowflake.com/en/blog/building-a-type-2-slowly-changing-dimension-in-snowflake-using-streams-and-tasks-part-1/)
- [SCD with Dynamic Tables](https://medium.com/snowflake/slowly-changing-dimensions-with-dynamic-tables-d0d76582ff31)
- [Snowflake Streams Documentation](https://docs.snowflake.com/en/user-guide/streams-intro)
- [Snowflake Dynamic Tables Documentation](https://docs.snowflake.com/en/user-guide/dynamic-tables-about)

## Uninstall

Via Snowpack:
1. Go to "Installed Demos"
2. Find "SCD Type 2 Demo"
3. Click "Uninstall"
4. Confirm

This will remove all resources including the database, schemas, tables, streams, tasks, dynamic tables, and Streamlit app.

---

**Version**: 1.0.0  
**Author**: Snowflake SE Team  
**Category**: Data Engineering  
**Tags**: SCD, CDC, Streams, Tasks, Dynamic Tables, Tableau, Change Tracking
