# Database and Schema Override Feature

## Problem

Different customers have different naming conventions:
- Some want `DEMO_DB`, others want `PROD_DB` or `CUSTOMER_DEMO_DB`
- Schema names may conflict with existing schemas
- Role and warehouse names may need customization

## Solution

Allow customers to override object names at installation time.

## Implementation

### Manifest Enhancement

Add `overridable` section to manifest:

```yaml
manifest_version: 1

metadata:
  name: "SCD Type 2 Demo"
  demo_id: "scd-type2-demo"
  version: "1.0.0"

# Default values (can be overridden at install time)
defaults:
  database: "SCD_DEMO_DB"
  warehouse: "COMPUTE_WH"
  role: "SYSADMIN"

# Define which objects can be overridden
overridable:
  database: true
  warehouse: true
  role: false  # Use installer's current role
  schemas: true

requirements:
  databases:
    - name: "{{DATABASE}}"  # Template variable
      comment: "SCD Type 2 Demo Database"
      
  schemas:
    - database: "{{DATABASE}}"
      name: "SOURCE_DATA"
    - database: "{{DATABASE}}"
      name: "STREAMS_TASKS_SCD"
    - database: "{{DATABASE}}"
      name: "DYNAMIC_TABLES_SCD"
    - database: "{{DATABASE}}"
      name: "CHANGE_LOG"
      
  warehouses:
    - name: "{{WAREHOUSE}}"
      size: "SMALL"
```

### Setup Script with Variables

In `setup.sql`, use placeholders:

```sql
-- Setup script with variable placeholders
-- These will be replaced at install time

USE ROLE {{ROLE}};
USE WAREHOUSE {{WAREHOUSE}};

CREATE DATABASE IF NOT EXISTS {{DATABASE}};
USE DATABASE {{DATABASE}};

CREATE SCHEMA IF NOT EXISTS SOURCE_DATA;
CREATE SCHEMA IF NOT EXISTS STREAMS_TASKS_SCD;
-- ... etc

CREATE TABLE {{DATABASE}}.SOURCE_DATA.PRODUCT_SOURCE (
    PRODUCT_ID INT,
    -- ... columns
);

CREATE STREAM {{DATABASE}}.STREAMS_TASKS_SCD.PRODUCT_STREAM 
    ON TABLE {{DATABASE}}.SOURCE_DATA.PRODUCT_SOURCE;

-- All references use {{DATABASE}} placeholder
```

### Installation UI Enhancement

In Snowpack, add override form:

```python
# In show_upload_demo() function

st.markdown("### Installation Options")

with st.expander("🔧 Override Default Names", expanded=False):
    col1, col2 = st.columns(2)
    
    with col1:
        custom_db = st.text_input(
            "Database Name",
            value=manifest['defaults']['database'],
            help="Override default database name"
        )
        
        custom_wh = st.text_input(
            "Warehouse Name",
            value=manifest['defaults']['warehouse'],
            help="Override default warehouse name"
        )
    
    with col2:
        use_current_role = st.checkbox(
            "Use my current role",
            value=True,
            help="Use your current role instead of creating new ones"
        )
        
        if not use_current_role:
            custom_role = st.text_input(
                "Role Name",
                value=manifest['defaults'].get('role', 'PUBLIC')
            )

# Pass overrides to installation function
overrides = {
    'DATABASE': custom_db,
    'WAREHOUSE': custom_wh,
    'ROLE': session.get_current_role() if use_current_role else custom_role
}

install_demo_from_zip(zip_file, manifest, overrides)
```

### Variable Replacement Logic

```python
def replace_variables(script_content, overrides):
    """Replace template variables in setup script"""
    for key, value in overrides.items():
        placeholder = f"{{{{{key}}}}}"  # {{VARIABLE}}
        script_content = script_content.replace(placeholder, value)
    return script_content

def install_demo_from_zip(zip_file, manifest, overrides=None):
    demo_id = manifest['metadata']['demo_id']
    
    # Get defaults from manifest
    defaults = manifest.get('defaults', {})
    
    # Merge with user overrides
    if overrides is None:
        overrides = {}
    
    variables = {
        'DATABASE': overrides.get('DATABASE', defaults.get('database', 'DEMO_DB')),
        'WAREHOUSE': overrides.get('WAREHOUSE', defaults.get('warehouse', 'COMPUTE_WH')),
        'ROLE': overrides.get('ROLE', defaults.get('role', session.get_current_role()))
    }
    
    # ... extract files ...
    
    # Read and replace variables in setup script
    script_content = read_file_from_stage(stage_script_path)
    script_content = replace_variables(script_content, variables)
    
    # Execute modified script
    execute_setup_script(script_content, demo_id)
    
    # Store actual values used in metadata
    manifest['_installed_values'] = variables
```

## Benefits

1. **Flexibility** - Customers use their naming conventions
2. **No Conflicts** - Can install multiple demos without clashing names
3. **Standards Compliant** - Meets customer governance requirements
4. **Simple for SEs** - Write demo once with placeholders

## Example Conversion: scd-demo

### Original setup.sql (hardcoded)
```sql
USE ROLE SYSADMIN;
USE WAREHOUSE COMPUTE_WH;
CREATE DATABASE SCD_DEMO_DB;
USE DATABASE SCD_DEMO_DB;
CREATE SCHEMA SOURCE_DATA;
-- etc
```

### Converted setup.sql (with variables)
```sql
USE ROLE {{ROLE}};
USE WAREHOUSE {{WAREHOUSE}};
CREATE DATABASE IF NOT EXISTS {{DATABASE}};
USE DATABASE {{DATABASE}};
CREATE SCHEMA IF NOT EXISTS SOURCE_DATA;
-- etc
```

### Customer Installation Experience

1. Upload demo zip
2. Review default names: `SCD_DEMO_DB`, `COMPUTE_WH`, `SYSADMIN`
3. Click "Override Default Names"
4. Change to: `PROD_SCD_DB`, `PROD_WH`, current role
5. Install - all references updated automatically

## Standard Variables

Define standard variable names all demos should use:

| Variable | Purpose | Default |
|----------|---------|---------|
| `{{DATABASE}}` | Main database | `DEMO_DB` |
| `{{WAREHOUSE}}` | Compute warehouse | `COMPUTE_WH` |
| `{{ROLE}}` | Installation role | Current role |
| `{{SCHEMA}}` | Default schema | `PUBLIC` |

## Validation

Snowpack validates:
- ✅ All variables in script exist in manifest defaults
- ✅ User has permission to create objects with custom names
- ✅ Custom names don't conflict with existing objects (optional check)

## Future Enhancement

Support schema-level overrides:

```yaml
schema_overrides:
  SOURCE_DATA: "{{SCHEMA_PREFIX}}_SOURCE"
  STREAMS_TASKS_SCD: "{{SCHEMA_PREFIX}}_SCD"
```

This allows customers to add their own prefixes to all schemas.
