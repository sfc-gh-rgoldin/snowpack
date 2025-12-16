# SQL Source Files

This directory contains the **source SQL files** for the Automotive Enterprise Concierge demo. These files are the **source of truth** for the database setup.

## File Structure

**Installation Scripts (used by Snowpack):**
- `02_create_tables.sql` - Table definitions
- `03_insert_data.sql` - Sample data generation
- `04_create_udfs.sql` - ML model UDF definitions
- `05_setup_cortex.sql` - Cortex Search, Views, and Agent setup

**Manual/Utility Scripts (NOT in automated install):**
- `01_setup_database.sql` - Role and database creation (manual, requires SECURITYADMIN)
- `06_test_queries.sql` - Test queries for validation
- `07_qa_validation.sql` - QA validation scripts
- `08_semantic_view.sql` - Semantic view creation
- `09_register_analyst.sql` - Analyst registration
- `10_export_edmunds_to_csv.sql` - EDMUNDS data export utility
- `edmunds_export.csv` - Customer review data (7.7 MB)

## Snowpack Integration

The Snowpack uses these SQL files directly via the `demo_manifest.yml` configuration:

```yaml
artifacts:
  scripts:
    setup:
      - path: "sql/02_create_tables.sql"
      - path: "sql/03_insert_data.sql"
      - path: "sql/04_create_udfs.sql"
    post_setup:
      - path: "sql/05_setup_cortex.sql"
    cleanup:
      - path: "scripts/cleanup.sql"
```

**No build step required** - Snowpack parses and executes scripts directly.

## Manual Role Setup (Optional)

If you need custom roles, run `01_setup_database.sql` manually before installation:
```sql
-- Requires SECURITYADMIN role
USE ROLE SECURITYADMIN;
\i sql/01_setup_database.sql
```

## Legacy Build Script

The `build_setup.sh` script and `../scripts/setup.sql` are kept for backward compatibility but are **no longer required**. Snowpack now uses multi-script support.

## Editing Guidelines

✅ **DO:** Edit files in this `/sql` directory
✅ **DO:** Test changes before committing
❌ **DON'T:** Edit `../scripts/setup.sql` directly (it's legacy)
