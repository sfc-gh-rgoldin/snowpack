# Testing the Comprehensive Manifest Validator

## Quick Start

The manifest validator has been integrated into the Snowpack Streamlit app. Access it three ways:

### Method 1: Standalone Validator Page

```bash
cd /Users/rgoldin/Downloads/demo_deployment/demo-manager/app
streamlit run snowpack_app.py
```

1. Click **"🔍 Validate Manifest"** in the sidebar
2. Choose input method:
   - **Paste YAML**: Copy/paste manifest content
   - **Upload File**: Upload demo_manifest.yml
   - **Load Template**: See example structure
3. Click **"Validate"** button
4. Review results

### Method 2: ZIP Upload Flow

1. Go to **"➕ Add Demo"** → **"Upload ZIP"** tab
2. Upload a ZIP file containing demo_manifest.yml
3. Validation runs automatically
4. See score + errors/warnings before installation

### Method 3: Git Preview Flow

1. Go to **"➕ Add Demo"** → **"Install from Git"** tab
2. Enter Git repository URL
3. Click **"Preview Demo"**
4. Validation runs automatically
5. See validation summary with manifest preview

## Test Manifests

### Test 1: Valid Manifest (Should Score 95-100)

```yaml
manifest_version: 1

metadata:
  name: "Sample Analytics Demo"
  demo_id: "sample-analytics-demo"
  version: "1.0.0"
  description: "A comprehensive analytics demo showcasing Snowflake capabilities"
  category: "analytics"
  author: "Demo Team"

requirements:
  databases:
    - name: "DEMO_DB"
      comment: "Main demo database"
  
  schemas:
    - database: "DEMO_DB"
      name: "RAW_DATA"
      comment: "Raw data schema"
    - database: "DEMO_DB"
      name: "ANALYTICS"
      comment: "Analytics schema"
  
  warehouses:
    - name: "DEMO_WH"
      size: "SMALL"
      auto_suspend: 300
      auto_resume: true
  
  stages:
    - database: "DEMO_DB"
      schema: "RAW_DATA"
      name: "DATA_STAGE"

artifacts:
  setup_script: "scripts/setup.sql"
  
  streamlit_apps:
    - name: "DEMO_APP"
      main_file: "app/streamlit_app.py"
      database: "DEMO_DB"
      schema: "ANALYTICS"
      warehouse: "DEMO_WH"

installation:
  estimated_time_minutes: 5
  execution_order:
    - step: 1
      description: "Create databases and schemas"
      objects: ["databases", "schemas"]

uninstall:
  remove_objects:
    - type: "DATABASE"
      name: "DEMO_DB"
      cascade: true
  confirmation_required: true
```

**Expected Results:**
- ✅ Score: 100/100 (🟢 Excellent)
- ✅ 0 errors
- ✅ 0 warnings
- ✅ 2 info messages (has installation + uninstall sections)
- ✅ Resource preview shows: 1 database, 2 schemas, 1 warehouse, 1 stage, 1 app

---

### Test 2: Missing Required Fields (Should Score 20-40)

```yaml
manifest_version: 1

metadata:
  name: "Incomplete Demo"
  # Missing: demo_id, version, description, category, author

requirements:
  databases:
    - name: "DEMO_DB"

artifacts:
  # Missing: setup_script
  streamlit_apps: []
```

**Expected Results:**
- ❌ Score: 20/100 (🔴 Needs Work)
- ❌ 5+ errors:
  - Missing metadata.demo_id
  - Missing metadata.version
  - Missing metadata.description
  - Missing metadata.category
  - Missing metadata.author
  - Missing artifacts.setup_script
- ⚠️ 1 warning: Missing uninstall section

---

### Test 3: Invalid Snowflake Identifiers (Should Score 60-80)

```yaml
manifest_version: 1

metadata:
  name: "Invalid Names Demo"
  demo_id: "Invalid_Demo_ID"  # Should be lowercase with hyphens
  version: "1.0.0"
  description: "Testing invalid Snowflake object names"
  category: "testing"
  author: "Test"

requirements:
  databases:
    - name: "my-demo-db"  # Invalid: hyphens not allowed
    - name: "123_DATABASE"  # Invalid: starts with number
  
  schemas:
    - database: "my-demo-db"
      name: "SELECT"  # Invalid: reserved word
  
  warehouses:
    - name: "demo@warehouse"  # Invalid: @ not allowed in middle
      size: "TINY"  # Invalid: not a valid size

artifacts:
  setup_script: "setup.sql"
```

**Expected Results:**
- ❌ Score: 40-60/100 (🔴 Needs Work)
- ❌ Multiple errors:
  - demo_id format error → suggestion: "invalid-demo-id"
  - Database "my-demo-db" invalid chars → suggestion: "my_demo_db"
  - Database "123_DATABASE" starts with number → suggestion: "_123_DATABASE"
  - Schema "SELECT" is reserved word → suggestion: "SELECT_OBJ"
  - Warehouse name invalid chars → suggestion: "demo_warehouse"
  - Warehouse size "TINY" invalid → suggestion: "XSMALL"

---

### Test 4: Invalid Version Format (Should Score 85-95)

```yaml
manifest_version: 1

metadata:
  name: "Version Test"
  demo_id: "version-test"
  version: "1.0"  # Should be X.Y.Z
  description: "Testing version format validation"
  category: "testing"
  author: "Test"

requirements:
  databases:
    - name: "TEST_DB"

artifacts:
  setup_script: "setup.sql"
```

**Expected Results:**
- ⚠️ Score: 90/100 (🟡 Good)
- ❌ 0 errors
- ⚠️ 1 warning:
  - Version '1.0' should follow semantic versioning (X.Y.Z)
  - Suggestion: Use format: 1.0.0
- ⚠️ 1 warning: Missing uninstall section

---

### Test 5: Cross-Reference Errors (Should Score 50-70)

```yaml
manifest_version: 1

metadata:
  name: "Broken References"
  demo_id: "broken-refs"
  version: "1.0.0"
  description: "Testing cross-section validation"
  category: "testing"
  author: "Test"

requirements:
  databases:
    - name: "DB_A"
  
  schemas:
    - database: "DB_B"  # References non-existent database
      name: "SCHEMA_X"
  
  stages:
    - database: "DB_A"
      schema: "SCHEMA_Y"  # References non-existent schema
      name: "STAGE_Z"

artifacts:
  setup_script: "setup.sql"
```

**Expected Results:**
- ❌ Score: 60/100 (🟠 Acceptable)
- ❌ 1 error:
  - Schema references unknown database 'DB_B'
  - Suggestion: Add 'DB_B' to requirements.databases
- ⚠️ 1 warning:
  - Stage references unknown schema 'DB_A.SCHEMA_Y'
  - Suggestion: Add 'DB_A.SCHEMA_Y' to requirements.schemas

---

### Test 6: Warehouse Size Validation (Should Score 85-95)

```yaml
manifest_version: 1

metadata:
  name: "Warehouse Test"
  demo_id: "warehouse-test"
  version: "1.0.0"
  description: "Testing warehouse size validation"
  category: "testing"
  author: "Test"

requirements:
  databases:
    - name: "TEST_DB"
  
  warehouses:
    - name: "WH1"
      size: "TINY"  # Invalid
    - name: "WH2"
      size: "HUGE"  # Invalid
    - name: "WH3"
      size: "SMALL"  # Valid
    - name: "WH4"
      size: "X5LARGE"  # Invalid

artifacts:
  setup_script: "setup.sql"
```

**Expected Results:**
- ❌ Score: 50-60/100 (🔴 Needs Work)
- ❌ 3 errors:
  - Invalid warehouse size "TINY" → suggestion: Valid sizes list
  - Invalid warehouse size "HUGE" → suggestion: Valid sizes list
  - Invalid warehouse size "X5LARGE" → suggestion: Valid sizes list
- ⚠️ 1 warning: Missing uninstall section

---

## Validation Checklist

For each test manifest:

### Visual Elements
- [ ] Score displays with correct emoji (🟢🟡🟠🔴)
- [ ] Error count matches actual errors
- [ ] Warning count matches actual warnings
- [ ] Expandable sections work (errors, warnings, info)
- [ ] Resource preview shows correct counts

### Error Messages
- [ ] Errors are clear and specific
- [ ] Suggestions are helpful and actionable
- [ ] Section and field are correctly identified
- [ ] Error formatting is readable

### Functionality
- [ ] "Download Manifest" works
- [ ] "Copy to Clipboard" provides copiable text
- [ ] "Use This Manifest" only appears if valid
- [ ] Template loading works in "Load Template" tab
- [ ] File upload accepts .yml and .yaml files
- [ ] Paste YAML handles large manifests

### Integration
- [ ] ZIP upload triggers validation automatically
- [ ] Git preview triggers validation automatically
- [ ] Validation blocks installation when errors exist
- [ ] Validation allows installation with warnings only
- [ ] Score is displayed in both flows

### Performance
- [ ] Validation completes in <2 seconds
- [ ] Large manifests (500+ lines) validate without timeout
- [ ] Multiple validations don't slow down UI

## Common Issues

### Issue: Score too harsh
**Symptom**: Every manifest scores <50
**Cause**: Too many -20 point deductions
**Fix**: Adjust scoring in validate_manifest_comprehensive()

### Issue: Valid identifiers flagged as invalid
**Symptom**: Uppercase names fail validation
**Cause**: Regex pattern too restrictive
**Fix**: Check validate_snowflake_identifier() regex

### Issue: Template not loading
**Symptom**: "Template file not found" error
**Cause**: Hardcoded path incorrect
**Fix**: Update template_path in show_validate_manifest()

### Issue: Validation hangs
**Symptom**: Spinner never completes
**Cause**: SQL validation trying to execute
**Fix**: Check validate_sql_syntax() - should not execute, only check patterns

## Success Criteria

✅ **All 6 test manifests validate correctly**
✅ **Error messages are actionable**
✅ **Suggestions help users fix issues**
✅ **Validation completes in <2 seconds**
✅ **Integration with ZIP/Git flows works seamlessly**
✅ **Score correlates with manifest quality**
✅ **No false positives (valid manifests flagged as invalid)**
✅ **No false negatives (invalid manifests pass validation)**

## Next Steps After Testing

1. **Document findings** in `/memories/fix2_testing_results.md`
2. **Enhance validation** based on test results
3. **Add more checks** (Git section, prerequisites, SQL compilation)
4. **Create auto-fix feature** for common issues
5. **Update DEPLOYMENT_GUIDE.md** with validation rules
