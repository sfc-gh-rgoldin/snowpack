# Converting Existing Demos to Snowpack Format

## Overview

This guide shows how to convert your existing Snowflake demos to work with the Snowpack.

## Directory Structure

Your demo should follow this structure:

```
my-demo/
├── demo_manifest.yml          # Required: Demo configuration
├── README.md                  # Recommended: Demo documentation
├── scripts/
│   └── setup.sql             # Required: Setup script
├── app/
│   ├── streamlit_app.py      # Optional: Streamlit app
│   └── environment.yml       # Optional: Python dependencies
├── data/
│   ├── sample_data.csv       # Optional: Sample data files
│   └── reference_data.json
└── notebooks/
    └── analysis.ipynb        # Optional: Jupyter notebooks
```

## Step-by-Step Conversion

### Step 1: Create demo_manifest.yml

Copy the template from `schemas/demo_manifest.yml` and customize:

```yaml
manifest_version: 1

metadata:
  name: "Your Demo Name"
  demo_id: "your-demo-id"              # Lowercase, hyphens only
  version: "1.0.0"
  description: "What your demo does"
  category: "analytics"                 # analytics, ai-ml, data-engineering, data-apps
  tags: ["cortex", "streamlit"]
  author: "Your Name"
  created_date: "2025-01-15"
  updated_date: "2025-01-15"
  estimated_install_time_minutes: 5

requirements:
  databases:
    - name: "MY_DEMO_DB"
      comment: "Main database"
      
  schemas:
    - database: "MY_DEMO_DB"
      name: "DATA"
      
  warehouses:
    - name: "MY_DEMO_WH"
      size: "SMALL"
      auto_suspend: 300

artifacts:
  setup_script: "scripts/setup.sql"
  
  streamlit_apps:
    - name: "MY_DEMO_APP"
      main_file: "app/streamlit_app.py"
      database: "MY_DEMO_DB"
      schema: "DATA"
      warehouse: "MY_DEMO_WH"
      environment: "app/environment.yml"
  
  readme: "README.md"

uninstall:
  remove_objects:
    - type: "STREAMLIT"
      name: "MY_DEMO_DB.DATA.MY_DEMO_APP"
      order: 1
    - type: "DATABASE"
      name: "MY_DEMO_DB"
      cascade: true
      order: 2
    - type: "WAREHOUSE"
      name: "MY_DEMO_WH"
      order: 3
```

### Step 2: Create or Update Setup Script

Your `scripts/setup.sql` should be idempotent (safe to run multiple times):

```sql
-- Use CREATE OR REPLACE or IF NOT EXISTS
CREATE OR REPLACE TABLE MY_DEMO_DB.DATA.CUSTOMERS (
    customer_id INT,
    customer_name VARCHAR(100),
    email VARCHAR(255)
);

CREATE VIEW IF NOT EXISTS MY_DEMO_DB.DATA.CUSTOMER_SUMMARY AS
SELECT 
    COUNT(*) as total_customers,
    COUNT(DISTINCT email) as unique_emails
FROM MY_DEMO_DB.DATA.CUSTOMERS;

-- Grant permissions to roles
GRANT USAGE ON DATABASE MY_DEMO_DB TO ROLE PUBLIC;
GRANT USAGE ON SCHEMA MY_DEMO_DB.DATA TO ROLE PUBLIC;
GRANT SELECT ON ALL TABLES IN SCHEMA MY_DEMO_DB.DATA TO ROLE PUBLIC;
```

**Best Practices:**
- Use `CREATE OR REPLACE` for views, procedures, functions
- Use `IF NOT EXISTS` for tables, databases, schemas
- Qualify all object names (DATABASE.SCHEMA.OBJECT)
- Add comments explaining complex logic
- Test the script multiple times to ensure idempotency

### Step 3: Organize Files

Move files into the standard structure:

```bash
# Create directories
mkdir -p my-demo/{scripts,app,data,notebooks}

# Move files
mv setup.sql my-demo/scripts/
mv streamlit_app.py my-demo/app/
mv *.csv my-demo/data/
mv *.ipynb my-demo/notebooks/
```

### Step 4: Create README.md

Document your demo:

```markdown
# Demo Name

## Overview
Brief description of what this demo showcases.

## Features
- Feature 1
- Feature 2
- Feature 3

## Prerequisites
- Snowflake Enterprise Edition
- ACCOUNTADMIN role for installation
- Cortex enabled (if using AI features)

## What Gets Installed
- Database: MY_DEMO_DB
- Warehouse: MY_DEMO_WH (SMALL)
- Streamlit App: MY_DEMO_DB.DATA.MY_DEMO_APP

## Usage
1. After installation, navigate to Streamlit in Snowsight
2. Open MY_DEMO_APP
3. Follow the in-app instructions

## Sample Queries
```sql
SELECT * FROM MY_DEMO_DB.DATA.CUSTOMERS LIMIT 10;
SELECT * FROM MY_DEMO_DB.DATA.CUSTOMER_SUMMARY;
```

## Cleanup
Use the Snowpack to uninstall, or manually run:
```sql
DROP DATABASE MY_DEMO_DB CASCADE;
DROP WAREHOUSE MY_DEMO_WH;
```
```

### Step 5: Package as ZIP

Create a zip file with all demo contents:

```bash
cd my-demo
zip -r ../my-demo-v1.0.0.zip .
```

**Important:** 
- `demo_manifest.yml` must be in the root of the zip
- Preserve the directory structure
- Don't include hidden files (.git, .DS_Store, etc.)

## Common Conversion Scenarios

### Scenario 1: Simple Streamlit App Demo

**Before:**
```
demo/
├── app.py
└── setup.sql
```

**After:**
```
demo/
├── demo_manifest.yml
├── README.md
├── scripts/
│   └── setup.sql
└── app/
    └── streamlit_app.py
```

### Scenario 2: Demo with Data Files

**Before:**
```
demo/
├── app.py
├── setup.sql
└── customers.csv
```

**After:**
```
demo/
├── demo_manifest.yml
├── README.md
├── scripts/
│   └── setup.sql
├── app/
│   └── streamlit_app.py
└── data/
    └── customers.csv
```

Add to manifest:
```yaml
artifacts:
  data_files:
    - source: "data/customers.csv"
      target_stage: "@MY_DEMO_DB.DATA.DATA_STAGE"
      load_table: "MY_DEMO_DB.DATA.CUSTOMERS"
      file_format: "CSV"
```

### Scenario 3: Multi-Component Demo

**Before:**
```
demo/
├── streamlit/
│   ├── app1.py
│   └── app2.py
├── notebooks/
│   └── analysis.ipynb
├── sql/
│   ├── setup.sql
│   └── views.sql
└── data/
    ├── data1.csv
    └── data2.json
```

**After:**
```
demo/
├── demo_manifest.yml
├── README.md
├── scripts/
│   ├── setup.sql
│   └── views.sql
├── app/
│   ├── app1.py              # Rename one as streamlit_app.py
│   ├── app2.py
│   └── environment.yml
├── data/
│   ├── data1.csv
│   └── data2.json
└── notebooks/
    └── analysis.ipynb
```

Consolidate SQL scripts into one `setup.sql` or use `SOURCE` commands.

## Validation Checklist

Before packaging, verify:

- [ ] `demo_manifest.yml` exists in root
- [ ] All paths in manifest match actual file locations
- [ ] Setup script is idempotent (safe to run multiple times)
- [ ] Object names don't conflict with common names
- [ ] README.md provides clear documentation
- [ ] Uninstall section lists all created objects
- [ ] Version follows semantic versioning (X.Y.Z)
- [ ] demo_id is lowercase with hyphens only
- [ ] No sensitive data (passwords, tokens, API keys)

## Testing Your Demo Package

1. **Validate Manifest:**
   ```bash
   # Use a YAML validator
   yamllint demo_manifest.yml
   ```

2. **Test Idempotency:**
   Run your setup script 2-3 times to ensure it doesn't fail on subsequent runs.

3. **Test Installation:**
   - Upload via Snowpack
   - Verify all objects were created
   - Test the Streamlit app
   - Test uninstall process

4. **Test in Clean Environment:**
   Use a fresh Snowflake account or drop all demo objects before testing installation.

## Common Issues and Fixes

### Issue: "Missing demo_manifest.yml"
**Fix:** Ensure manifest is in root of zip, not in subdirectory

### Issue: "Setup script failed"
**Fix:** 
- Check for non-idempotent statements
- Use fully qualified object names
- Verify all referenced objects exist

### Issue: "Streamlit app won't start"
**Fix:**
- Check file path in manifest matches actual location
- Verify database/schema/warehouse names are correct
- Check environment.yml for missing packages

### Issue: "Objects already exist"
**Fix:**
- Use `CREATE OR REPLACE` or `IF NOT EXISTS`
- Add unique prefix to object names

## Advanced: Adding Data Loading

To load CSV data from your demo package:

1. Add to manifest:
```yaml
requirements:
  stages:
    - database: "MY_DEMO_DB"
      schema: "DATA"
      name: "DATA_STAGE"

artifacts:
  data_files:
    - source: "data/customers.csv"
      target_stage: "@MY_DEMO_DB.DATA.DATA_STAGE"
      load_table: "MY_DEMO_DB.DATA.CUSTOMERS"
      file_format: "CSV"
      load_options:
        skip_header: 1
        field_optionally_enclosed_by: '"'
```

2. Add to setup.sql:
```sql
-- Create table
CREATE OR REPLACE TABLE MY_DEMO_DB.DATA.CUSTOMERS (
    customer_id INT,
    name VARCHAR,
    email VARCHAR
);

-- Create file format
CREATE OR REPLACE FILE FORMAT MY_DEMO_DB.DATA.CSV_FORMAT
    TYPE = 'CSV'
    SKIP_HEADER = 1
    FIELD_OPTIONALLY_ENCLOSED_BY = '"';

-- Load data (Snowpack will handle this, but you can also do it in script)
COPY INTO MY_DEMO_DB.DATA.CUSTOMERS
FROM @MY_DEMO_DB.DATA.DATA_STAGE/customers.csv
FILE_FORMAT = MY_DEMO_DB.DATA.CSV_FORMAT;
```

## Next Steps

1. Convert your first demo using this guide
2. Test installation via Snowpack
3. Share feedback on what worked/didn't work
4. Help improve this guide for other SEs

## Need Help?

Common resources:
- Snowpack schemas: `demo-manager/schemas/`
- Example demos: `demo-manager/examples/`
- Full manifest reference: `schemas/README.md`
