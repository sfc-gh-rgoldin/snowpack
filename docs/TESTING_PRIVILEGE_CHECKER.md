# Testing the Runtime Privilege Checker

## Quick Start

The privilege checker has been implemented in `demo-manager/app/snowpack_app.py`. To test it:

### 1. Start the Streamlit App

```bash
cd /Users/rgoldin/Downloads/demo_deployment/demo-manager/app
streamlit run snowpack_app.py
```

### 2. Check Your Access Level

Look at the **sidebar** - you'll immediately see your access level:
- ✅ **Full Access**: Can do everything
- ✅ **Installer**: Can install from Git & ZIP
- ✅ **ZIP Installer**: Can install from ZIP only
- 👁️ **Viewer**: View-only access

### 3. Run Full Privilege Check

1. In the sidebar, expand **"🔍 Check Privileges"**
2. Click **"Run Full Privilege Check"**
3. Go to **Settings** page
4. See detailed privilege check for all 5 operations

## Testing Different Privilege Tiers

### Test 1: Full Access (ACCOUNTADMIN)

```sql
USE ROLE ACCOUNTADMIN;
```

**Expected Results:**
- Sidebar shows: "✅ Full Access - Can install & manage everything"
- Can create Git API integrations
- Can install from ZIP
- Can install from Git
- All privilege checks pass

### Test 2: Installer Role

Create a role with CREATE DATABASE but not CREATE INTEGRATION:

```sql
USE ROLE ACCOUNTADMIN;

-- Create installer role
CREATE ROLE IF NOT EXISTS DEMO_INSTALLER;

-- Grant database creation privileges
GRANT CREATE DATABASE ON ACCOUNT TO ROLE DEMO_INSTALLER;
GRANT CREATE SCHEMA ON ACCOUNT TO ROLE DEMO_INSTALLER;
GRANT CREATE WAREHOUSE ON ACCOUNT TO ROLE DEMO_INSTALLER;
GRANT CREATE STAGE ON ACCOUNT TO ROLE DEMO_INSTALLER;
GRANT CREATE STREAMLIT ON ACCOUNT TO ROLE DEMO_INSTALLER;

-- Grant access to Snowpack infrastructure
GRANT USAGE ON DATABASE SNOWPACK TO ROLE DEMO_INSTALLER;
GRANT ALL ON SCHEMA SNOWPACK.METADATA TO ROLE DEMO_INSTALLER;
GRANT ALL ON SCHEMA SNOWPACK.STAGING TO ROLE DEMO_INSTALLER;

-- Create a pre-configured Git integration for GitHub
CREATE OR REPLACE API INTEGRATION DEMO_GIT_GITHUB_PUBLIC
  API_PROVIDER = git_https_api
  API_ALLOWED_PREFIXES = ('https://github.com/')
  ENABLED = TRUE;

-- Grant usage on the integration
GRANT USAGE ON INTEGRATION DEMO_GIT_GITHUB_PUBLIC TO ROLE DEMO_INSTALLER;

-- Assign role to your user
GRANT ROLE DEMO_INSTALLER TO USER <YOUR_USERNAME>;

-- Switch to the role
USE ROLE DEMO_INSTALLER;
```

**Expected Results:**
- Sidebar shows: "✅ Installer - Can install from Git & ZIP"
- CANNOT create Git API integrations (blocked with workaround message)
- CAN install from ZIP
- CAN install from Git using DEMO_GIT_GITHUB_PUBLIC

### Test 3: ZIP Installer Only

```sql
USE ROLE ACCOUNTADMIN;

-- Create ZIP-only installer role
CREATE ROLE IF NOT EXISTS ZIP_INSTALLER;

-- Grant only database creation privileges (no integration access)
GRANT CREATE DATABASE ON ACCOUNT TO ROLE ZIP_INSTALLER;
GRANT CREATE SCHEMA ON ACCOUNT TO ROLE ZIP_INSTALLER;
GRANT CREATE WAREHOUSE ON ACCOUNT TO ROLE ZIP_INSTALLER;
GRANT CREATE STAGE ON ACCOUNT TO ROLE ZIP_INSTALLER;
GRANT CREATE STREAMLIT ON ACCOUNT TO ROLE ZIP_INSTALLER;

-- Grant access to Snowpack infrastructure
GRANT USAGE ON DATABASE SNOWPACK TO ROLE ZIP_INSTALLER;
GRANT ALL ON SCHEMA SNOWPACK.METADATA TO ROLE ZIP_INSTALLER;
GRANT ALL ON SCHEMA SNOWPACK.STAGING TO ROLE ZIP_INSTALLER;

-- Assign role
GRANT ROLE ZIP_INSTALLER TO USER <YOUR_USERNAME>;

-- Switch to the role
USE ROLE ZIP_INSTALLER;
```

**Expected Results:**
- Sidebar shows: "✅ ZIP Installer - Can install from ZIP only"
- CANNOT create Git API integrations
- CAN install from ZIP
- CANNOT install from Git (no integration access)

### Test 4: Viewer Only

```sql
USE ROLE ACCOUNTADMIN;

-- Create viewer role
CREATE ROLE IF NOT EXISTS DEMO_VIEWER;

-- Grant only read privileges
GRANT USAGE ON DATABASE SNOWPACK TO ROLE DEMO_VIEWER;
GRANT USAGE ON SCHEMA SNOWPACK.METADATA TO ROLE DEMO_VIEWER;
GRANT SELECT ON ALL TABLES IN SCHEMA SNOWPACK.METADATA TO ROLE DEMO_VIEWER;

-- Assign role
GRANT ROLE DEMO_VIEWER TO USER <YOUR_USERNAME>;

-- Switch to the role
USE ROLE DEMO_VIEWER;
```

**Expected Results:**
- Sidebar shows: "👁️ Viewer - View-only access"
- CANNOT create Git API integrations
- CANNOT install from ZIP
- CANNOT install from Git
- CAN view installed demos list

## Test Checklist

For each role tested:

### Sidebar
- [ ] Access level badge displays correctly
- [ ] User and role shown accurately
- [ ] "Check Privileges" button works

### Settings Page → Privilege Diagnostics
- [ ] Shows all 5 operation types
- [ ] Each shows ✅ or ❌ correctly
- [ ] SQL suggestions are accurate and copy-pasteable
- [ ] Workarounds shown when applicable

### Add Demo → Install from Git
- [ ] Git integration creation shows privilege check
- [ ] Form blocked if insufficient privileges
- [ ] Workaround message suggests pre-configured integrations
- [ ] Can proceed if has CREATE INTEGRATION

### Add Demo → Upload ZIP
- [ ] Privilege check shown before install button
- [ ] Install button only appears if check passes
- [ ] Clear error message if insufficient privileges

### Git Installation Workflow
- [ ] Privilege check appears before install
- [ ] Shows required privileges clearly
- [ ] Integration selection works when allowed

## What to Look For

### ✅ Good Signs
- Access level updates immediately when role changes
- Privilege checks complete in < 2 seconds
- SQL suggestions are syntactically correct
- Workarounds are helpful and actionable
- No Python exceptions in terminal

### ❌ Red Flags
- Privilege check takes > 5 seconds
- SQL suggestions have syntax errors
- Access level doesn't match actual capabilities
- Python exceptions or errors
- Session token expiry during checks

## Common Issues

### Issue: "Could not retrieve role grants"
**Cause**: Role might not have SHOW GRANTS privilege on itself
**Fix**: This is a warning, not an error - checks will still work via test execution

### Issue: Privilege check fails but operation succeeds
**Cause**: Privilege checking is conservative - might miss some grant patterns
**Fix**: This is acceptable - false negatives are okay, false positives are not

### Issue: Session token expired during check
**Cause**: Long-running privilege checks
**Fix**: Code already handles this with get_session() auto-refresh

## Success Criteria

✅ **All 4 privilege tiers work as documented**
✅ **No Python errors or exceptions**
✅ **UI feedback is clear and actionable**
✅ **SQL suggestions are copy-pasteable**
✅ **Privilege checks don't block legitimate operations**
✅ **Users understand what they can/cannot do**

## Next Steps After Testing

1. **Document findings** in `/memories/fix1_testing_results.md`
2. **Update DEPLOYMENT_GUIDE.md** with privilege tier documentation
3. **Create setup script** for pre-configured integrations (DEMO_GIT_*)
4. **Move to Fix #2** (Manifest Pre-Validation Tool)
