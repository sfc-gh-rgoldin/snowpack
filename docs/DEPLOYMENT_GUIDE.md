# Snowpack Deployment Guide

## Overview

This guide explains how to deploy the Snowpack Streamlit application to your Snowflake account.

## Prerequisites

- Snowflake account with Streamlit enabled
- Role with the following privileges:
  - `CREATE DATABASE`
  - `CREATE WAREHOUSE`
  - `CREATE STREAMLIT`
  - `CREATE STAGE`
- Snowflake CLI installed (optional, for command-line deployment)

## Deployment Steps

### Option 1: Using Snowflake CLI (Recommended)

1. **Ensure you're in the snowpack directory:**
   ```bash
   cd snowpack
   ```

2. **Deploy using the deployment script:**
   ```bash
   ../scripts/deploy_snowpack.sql
   ```

3. **Or use Snowflake CLI:**
   ```bash
   snow sql -f scripts/deploy_snowpack.sql
   ```

### Option 2: Manual Deployment via Snowsight

1. **Create the infrastructure:**

   ```sql
   -- Create database and schemas
   CREATE DATABASE IF NOT EXISTS SNOWPACK;
   CREATE SCHEMA IF NOT EXISTS SNOWPACK.METADATA;
   CREATE SCHEMA IF NOT EXISTS SNOWPACK.STAGING;
   CREATE SCHEMA IF NOT EXISTS SNOWPACK.APPS;
   
   -- Create warehouse
   CREATE WAREHOUSE IF NOT EXISTS SNOWPACK_WH
   WITH WAREHOUSE_SIZE = 'SMALL'
   AUTO_SUSPEND = 300
   AUTO_RESUME = TRUE
   INITIALLY_SUSPENDED = TRUE;
   
   -- Create metadata table
   CREATE TABLE IF NOT EXISTS SNOWPACK.METADATA.INSTALLED_DEMOS (
       demo_id VARCHAR(255) PRIMARY KEY,
       demo_name VARCHAR(500),
       version VARCHAR(50),
       category VARCHAR(100),
       installed_date TIMESTAMP_NTZ,
       installed_by VARCHAR(255),
       source_type VARCHAR(50),
       source_location VARCHAR(2000),
       manifest_json VARIANT,
       status VARCHAR(50)
   );
   
   -- Create staging areas
   CREATE STAGE IF NOT EXISTS SNOWPACK.STAGING.DEMO_UPLOADS;
   CREATE STAGE IF NOT EXISTS SNOWPACK.STAGING.APP_FILES;
   ```

2. **Upload application files:**

   ```bash
   # Upload Streamlit app
   snow stage put app/snowpack_app.py @SNOWPACK.STAGING.APP_FILES/snowpack/
   snow stage put app/environment.yml @SNOWPACK.STAGING.APP_FILES/snowpack/
   ```

3. **Create the Streamlit app:**

   ```sql
   CREATE OR REPLACE STREAMLIT SNOWPACK.APPS.SNOWPACK
   ROOT_LOCATION = '@SNOWPACK.STAGING.APP_FILES/snowpack'
   MAIN_FILE = 'snowpack_app.py'
   QUERY_WAREHOUSE = 'SNOWPACK_WH'
   COMMENT = 'Snowpack - Centralized demo deployment and management';
   ```

4. **Grant permissions (for shared usage):**

   ```sql
   -- Grant usage on database and schema
   GRANT USAGE ON DATABASE SNOWPACK TO ROLE PUBLIC;
   GRANT USAGE ON SCHEMA SNOWPACK.APPS TO ROLE PUBLIC;
   GRANT USAGE ON SCHEMA SNOWPACK.METADATA TO ROLE PUBLIC;
   GRANT USAGE ON SCHEMA SNOWPACK.STAGING TO ROLE PUBLIC;
   
   -- Grant access to Streamlit app
   GRANT USAGE ON STREAMLIT SNOWPACK.APPS.SNOWPACK TO ROLE PUBLIC;
   
   -- Grant warehouse usage
   GRANT USAGE ON WAREHOUSE SNOWPACK_WH TO ROLE PUBLIC;
   
   -- Grant access to metadata
   GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE SNOWPACK.METADATA.INSTALLED_DEMOS TO ROLE PUBLIC;
   
   -- Grant access to stages
   GRANT READ, WRITE ON STAGE SNOWPACK.STAGING.DEMO_UPLOADS TO ROLE PUBLIC;
   ```

### Option 3: Automated Script

Use the provided deployment script:

```bash
cd /Users/rgoldin/Downloads/demo_deployment
bash scripts/deploy.sh
```

## Verification

1. **Navigate to Streamlit in Snowsight:**
   - Open Snowsight
   - Go to "Projects" → "Streamlit"
   - Find "SNOWPACK" in `SNOWPACK.APPS`

2. **Test the application:**
   - Click on the Snowpack app
   - Verify all three pages load: "Installed Demos", "Upload Demo", "Settings"
   - Check the Settings page to confirm infrastructure is initialized

## Post-Deployment Configuration

### For Sales Engineers

1. **Upload the example demo:**
   - Navigate to the "Upload Demo" page
   - Upload `examples/simple-analytics-demo` (zip it first)
   - Verify successful installation

2. **Share with your team:**
   ```sql
   -- Grant access to specific role
   GRANT USAGE ON STREAMLIT SNOWPACK.APPS.SNOWPACK TO ROLE SE_TEAM;
   ```

### For Customers

Share the Streamlit app URL with your customers:
```
https://<your-account>.snowflakecomputing.com/streamlit/SNOWPACK.APPS.SNOWPACK
```

Ensure customers have:
- Role with privileges to create databases, warehouses, and schemas
- Access to the Snowpack Streamlit app
- Access to the SNOWPACK_WH warehouse

## Customization

### Change Warehouse Size

```sql
ALTER WAREHOUSE SNOWPACK_WH SET WAREHOUSE_SIZE = 'MEDIUM';
```

### Change Permissions

To restrict to specific roles:

```sql
-- Revoke public access
REVOKE USAGE ON STREAMLIT SNOWPACK.APPS.SNOWPACK FROM ROLE PUBLIC;

-- Grant to specific roles
GRANT USAGE ON STREAMLIT SNOWPACK.APPS.SNOWPACK TO ROLE SE_ROLE;
GRANT USAGE ON STREAMLIT SNOWPACK.APPS.SNOWPACK TO ROLE CUSTOMER_ROLE;
```

### Setup Git Integration

Git integration is now fully supported! To enable it:

1. **Create API integrations:**
   
   **For GitHub public repos:**
   ```sql
   CREATE OR REPLACE API INTEGRATION demo_git_github
   API_PROVIDER = git_https_api
   API_ALLOWED_PREFIXES = ('https://github.com/')
   ENABLED = TRUE
   COMMENT = 'Git integration for public GitHub repositories';
   ```
   
   **For GitLab public repos:**
   ```sql
   CREATE OR REPLACE API INTEGRATION demo_git_gitlab
   API_PROVIDER = git_https_api
   API_ALLOWED_PREFIXES = ('https://gitlab.com/')
   ENABLED = TRUE
   COMMENT = 'Git integration for public GitLab repositories';
   ```
   
   **For multiple providers:**
   ```sql
   CREATE OR REPLACE API INTEGRATION demo_git_all_public
   API_PROVIDER = git_https_api
   API_ALLOWED_PREFIXES = (
     'https://github.com/',
     'https://gitlab.com/',
     'https://bitbucket.org/'
   )
   ENABLED = TRUE
   COMMENT = 'Git integration for all public repositories';
   ```

2. **Verify the integration:**
   ```sql
   SHOW API INTEGRATIONS LIKE 'demo_git%';
   DESCRIBE API INTEGRATION demo_git_github;
   ```

3. **Grant permissions (if sharing with other roles):**
   ```sql
   GRANT USAGE ON INTEGRATION demo_git_github TO ROLE PUBLIC;
   ```

4. **For private repositories (Future feature):**
   ```sql
   -- This will be supported in Phase 3
   CREATE OR REPLACE SECRET demo_github_token
   TYPE = PASSWORD
   USERNAME = 'github_username'
   PASSWORD = 'github_pat_token';
   ```

**Note:** Git integration can also be created directly from the Snowpack UI:
- Navigate to "Add Demo"
- Select the "Install from Git" tab
- Click "Create New API Integration"
- Fill in the details and click "Create"

## Troubleshooting

### Issue: "Streamlit app not found"

**Solution:**
- Verify the stage contains the files:
  ```sql
  LIST @SNOWPACK.STAGING.APP_FILES/snowpack/;
  ```
- Re-upload if needed

### Issue: "Permission denied"

**Solution:**
- Check your role has necessary privileges:
  ```sql
  SHOW GRANTS TO ROLE <your_role>;
  ```
- Contact ACCOUNTADMIN to grant required privileges

### Issue: "Warehouse suspended"

**Solution:**
- Warehouse auto-suspends after 5 minutes of inactivity
- It will automatically resume on first query
- Or manually resume:
  ```sql
  ALTER WAREHOUSE SNOWPACK_WH RESUME;
  ```

### Issue: "Infrastructure not initialized"

**Solution:**
- Click "Reinitialize Infrastructure" in Settings page
- Or manually run the DDL statements above

### Issue: "No Git API integrations found"

**Solution:**
- Create an API integration using the SQL above
- Or use the "Create New API Integration" form in the "Add Demo" page (Install from Git tab)
- Verify with: `SHOW API INTEGRATIONS;`

### Issue: "Repository URL does not match allowed prefixes"

**Solution:**
- The API integration's allowed prefixes must match the repository URL
- Update the integration:
  ```sql
  ALTER API INTEGRATION demo_git_github
  SET API_ALLOWED_PREFIXES = ('https://github.com/', 'https://gitlab.com/');
  ```

### Issue: "Failed to create git repository"

**Solution:**
- Check that the repository URL is correct (must start with https://)
- Verify the repository is public
- Ensure the API integration is enabled
- Check network connectivity from Snowflake

## Updating the Snowpack

To deploy updates:

1. **Upload new files:**
   ```bash
   snow stage put app/snowpack_app.py @SNOWPACK.STAGING.APP_FILES/snowpack/ --overwrite
   ```

2. **Refresh the Streamlit app:**
   ```sql
   ALTER STREAMLIT SNOWPACK.APPS.SNOWPACK REFRESH;
   ```

Or use `CREATE OR REPLACE STREAMLIT` to redeploy completely.

## Cleanup

To completely remove Snowpack:

```sql
-- Drop Streamlit app
DROP STREAMLIT IF EXISTS SNOWPACK.APPS.SNOWPACK;

-- Drop database (cascades to all schemas, tables, stages)
DROP DATABASE IF EXISTS SNOWPACK CASCADE;

-- Drop warehouse
DROP WAREHOUSE IF EXISTS SNOWPACK_WH;

-- Drop API integrations (if created)
DROP API INTEGRATION IF EXISTS demo_git_public;
DROP SECRET IF EXISTS demo_github_token;
```

## Next Steps

1. Read the [Conversion Guide](CONVERSION_GUIDE.md) to learn how to package your demos
2. Try the [Simple Analytics Demo](../examples/simple-analytics-demo/) as a reference
3. Convert your first demo and test the upload process
4. Share feedback to improve the Snowpack

## Support

For questions or issues:
- Review this documentation
- Check the schemas README: `schemas/README.md`
- Contact the SE team lead
