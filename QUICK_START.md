# Quick Start Guide

Get started with Snowpack in 5 minutes!

## For Sales Engineers: Deploy Snowpack

### Step 1: Deploy Infrastructure (2 minutes)

```sql
-- Copy and run this entire script in a Snowflake worksheet
-- Make sure you're using a role with CREATE DATABASE privileges

CREATE DATABASE IF NOT EXISTS SNOWPACK;
CREATE SCHEMA IF NOT EXISTS SNOWPACK.METADATA;
CREATE SCHEMA IF NOT EXISTS SNOWPACK.STAGING;
CREATE SCHEMA IF NOT EXISTS SNOWPACK.APPS;

CREATE WAREHOUSE IF NOT EXISTS SNOWPACK_WH
WITH WAREHOUSE_SIZE = 'SMALL'
AUTO_SUSPEND = 300
AUTO_RESUME = TRUE;

CREATE TABLE IF NOT EXISTS SNOWPACK.METADATA.INSTALLED_DEMOS (
    demo_id VARCHAR(255) PRIMARY KEY,
    demo_name VARCHAR(500),
    version VARCHAR(50),
    category VARCHAR(100),
    installed_date TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    installed_by VARCHAR(255),
    source_type VARCHAR(50),
    source_location VARCHAR(2000),
    manifest_json VARIANT,
    status VARCHAR(50)
);

CREATE STAGE IF NOT EXISTS SNOWPACK.STAGING.DEMO_UPLOADS;
CREATE STAGE IF NOT EXISTS SNOWPACK.STAGING.APP_FILES;

-- Grant permissions
GRANT USAGE ON DATABASE SNOWPACK TO ROLE PUBLIC;
GRANT USAGE ON ALL SCHEMAS IN DATABASE SNOWPACK TO ROLE PUBLIC;
GRANT USAGE ON WAREHOUSE SNOWPACK_WH TO ROLE PUBLIC;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE SNOWPACK.METADATA.INSTALLED_DEMOS TO ROLE PUBLIC;
GRANT READ, WRITE ON STAGE SNOWPACK.STAGING.DEMO_UPLOADS TO ROLE PUBLIC;
```

### Step 2: Upload Streamlit App (1 minute)

```bash
cd snowpack

# Upload files to Snowflake stage
snow stage put app/snowpack_app.py @SNOWPACK.STAGING.APP_FILES/snowpack/ --overwrite
snow stage put app/environment.yml @SNOWPACK.STAGING.APP_FILES/snowpack/ --overwrite
```

Or use SnowSQL:
```bash
snowsql -q "PUT file://app/snowpack_app.py @SNOWPACK.STAGING.APP_FILES/snowpack/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE"
snowsql -q "PUT file://app/environment.yml @SNOWPACK.STAGING.APP_FILES/snowpack/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE"
```

### Step 3: Create Streamlit App (1 minute)

```sql
CREATE STREAMLIT SNOWPACK.APPS.SNOWPACK
ROOT_LOCATION = '@SNOWPACK.STAGING.APP_FILES/snowpack'
MAIN_FILE = 'snowpack_app.py'
QUERY_WAREHOUSE = 'SNOWPACK_WH'
COMMENT = 'Snowpack - Centralized demo deployment';

-- Grant access
GRANT USAGE ON STREAMLIT SNOWPACK.APPS.SNOWPACK TO ROLE PUBLIC;
```

### Step 4: Access and Test (1 minute)

1. Open Snowsight
2. Navigate to: **Projects** → **Streamlit**
3. Find and open: **SNOWPACK** (in `SNOWPACK.APPS`)
4. You should see three pages:
   - 📦 Installed Demos
   - 📤 Upload Demo
   - ⚙️ Settings

### Step 5: Test with Example Demo

1. In Snowpack, go to **"Upload Demo"**
2. Upload: `examples/simple-analytics-v1.0.0.zip`
3. Review the demo details
4. Click **"Install Demo"**
5. Wait for installation to complete (~30 seconds)
6. Check **"Installed Demos"** page
7. Test the installed Streamlit app:
   - Go to Projects → Streamlit
   - Open: `SIMPLE_ANALYTICS_DB.DATA.ANALYTICS_APP`

## For Sales Engineers: Convert Your First Demo

### Method 1: Start from Example

```bash
# Copy the example demo
cp -r snowpack/examples/simple-analytics-demo my-first-demo

# Customize for your needs
cd my-first-demo
nano demo_manifest.yml  # Update metadata
nano scripts/setup.sql  # Update your SQL
nano app/streamlit_app.py  # Update your app

# Package it
zip -r ../my-first-demo-v1.0.0.zip .
```

### Method 2: Convert Existing Demo

```bash
# Create structure
mkdir -p my-existing-demo/{scripts,app,data}

# Copy manifest template
cp snowpack/schemas/demo_manifest.yml my-existing-demo/

# Move your files
mv my-old-demo/setup.sql my-existing-demo/scripts/
mv my-old-demo/app.py my-existing-demo/app/streamlit_app.py
mv my-old-demo/*.csv my-existing-demo/data/

# Edit manifest with your demo details
cd my-existing-demo
nano demo_manifest.yml

# Package it
zip -r ../my-existing-demo-v1.0.0.zip .
```

### Key Manifest Fields to Customize

```yaml
metadata:
  name: "Your Demo Name"
  demo_id: "your-demo-id"              # lowercase-with-hyphens
  version: "1.0.0"
  description: "What your demo does"
  category: "analytics"                 # or ai-ml, data-engineering, data-apps
  author: "Your Name"

requirements:
  databases:
    - name: "YOUR_DEMO_DB"             # Change this
      
  schemas:
    - database: "YOUR_DEMO_DB"         # Match database name
      name: "YOUR_SCHEMA"              # Change this
      
  warehouses:
    - name: "YOUR_DEMO_WH"             # Change this
      size: "SMALL"                    # Adjust size

artifacts:
  setup_script: "scripts/setup.sql"
  
  streamlit_apps:
    - name: "YOUR_APP_NAME"            # Change this
      main_file: "app/streamlit_app.py"
      database: "YOUR_DEMO_DB"         # Match database
      schema: "YOUR_SCHEMA"            # Match schema
      warehouse: "YOUR_DEMO_WH"        # Match warehouse

uninstall:
  remove_objects:
    - type: "STREAMLIT"
      name: "YOUR_DEMO_DB.YOUR_SCHEMA.YOUR_APP_NAME"  # Update these
      order: 1
    - type: "DATABASE"
      name: "YOUR_DEMO_DB"
      cascade: true
      order: 2
```

## For Customers: Use a Demo

### Step 1: Access Snowpack

Your SE will provide a link like:
```
https://YOUR_ACCOUNT.snowflakecomputing.com/streamlit/SNOWPACK.APPS.SNOWPACK
```

### Step 2: Upload the Demo

1. Click **"Upload Demo"**
2. Select the `.zip` file provided by your SE
3. Review what will be installed:
   - Databases
   - Schemas
   - Warehouses
   - Streamlit apps
4. Click **"Install Demo"**
5. Wait for installation (~1-2 minutes)

### Step 3: Access the Demo

1. Go to Snowsight
2. Navigate to **Projects** → **Streamlit**
3. Find your demo app (name will be in the README)
4. Click to open and use it!

### Step 4: Clean Up (When Done)

1. Open Snowpack
2. Go to **"Installed Demos"**
3. Find your demo
4. Click **"Uninstall"**
5. Confirm removal

All resources will be automatically cleaned up!

## Troubleshooting

### "Permission Denied"

You need these privileges:
```sql
-- Ask your admin to grant:
GRANT CREATE DATABASE ON ACCOUNT TO ROLE YOUR_ROLE;
GRANT CREATE WAREHOUSE ON ACCOUNT TO ROLE YOUR_ROLE;
```

### "Manifest Not Found"

Ensure `demo_manifest.yml` is in the **root** of your zip:
```
✅ Correct:
my-demo.zip
  ├── demo_manifest.yml
  ├── scripts/
  └── app/

❌ Wrong:
my-demo.zip
  └── my-demo/
      ├── demo_manifest.yml
      ├── scripts/
      └── app/
```

### "Setup Script Failed"

Make your SQL idempotent:
```sql
-- Use these patterns:
CREATE OR REPLACE TABLE ...
CREATE TABLE IF NOT EXISTS ...
CREATE OR REPLACE VIEW ...
```

### "Streamlit App Won't Start"

Check your manifest paths:
```yaml
artifacts:
  streamlit_apps:
    - name: "MY_APP"
      main_file: "app/streamlit_app.py"  # Must match actual file location!
      database: "MY_DB"                   # Must exist!
      warehouse: "MY_WH"                  # Must exist!
```

### Need More Help?

See full documentation:
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) - Detailed deployment
- [CONVERSION_GUIDE.md](CONVERSION_GUIDE.md) - Converting demos
- [schemas/README.md](../schemas/README.md) - Manifest reference

## Next Steps

1. ✅ Deploy Snowpack
2. ✅ Test with example demo
3. ✅ Convert your first demo
4. ✅ Share with customers
5. 📊 Monitor usage via metadata tables

## Success Checklist

- [ ] Snowpack deployed and accessible
- [ ] Example demo installed successfully
- [ ] Example Streamlit app works
- [ ] Uninstall works correctly
- [ ] Your first demo converted to new format
- [ ] Your demo tested end-to-end
- [ ] Documentation updated for your demo
- [ ] Shared with first customer

## Tips for Success

1. **Start Simple** - Use the example demo as a template
2. **Test Locally** - Test your setup.sql independently first
3. **Make it Idempotent** - Your scripts should run multiple times safely
4. **Document Well** - Good READMEs help customers understand your demo
5. **Clean Uninstall** - Always test that uninstall removes everything
6. **Version Your Demos** - Use semantic versioning (1.0.0, 1.1.0, 2.0.0)

## Getting Help

- **Quick Questions:** Check troubleshooting section above
- **Detailed Issues:** See full documentation
- **Can't Find Answer:** Contact SE team lead

---

**Ready?** Start with deploying Snowpack, then test the example demo! 🚀
