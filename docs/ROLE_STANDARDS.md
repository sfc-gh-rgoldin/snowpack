# Role Standardization for Demos

## Problem

Most demos don't create custom roles - they either:
1. Use `SYSADMIN` or `ACCOUNTADMIN` (requires elevated privileges)
2. Use `PUBLIC` (not recommended for production)
3. Don't specify roles at all (uses installer's current role)

**Questions:**
- Should demos create custom roles?
- What should the standard role pattern be?
- How do we handle role-based access control?

## Recommended Approach: Use Current Role + Optional Demo Role

### Strategy

**Default:** Use installer's current role (no role creation needed)
- ✅ Works immediately
- ✅ No permission issues
- ✅ Respects customer's RBAC policies

**Optional:** Create demo-specific role for shared access
- ✅ Allows sharing demo with team
- ✅ Clean separation from production roles
- ✅ Easy cleanup on uninstall

### Implementation

#### Manifest Pattern

```yaml
manifest_version: 1

metadata:
  name: "SCD Type 2 Demo"
  demo_id: "scd-type2-demo"

defaults:
  database: "SCD_DEMO_DB"
  warehouse: "COMPUTE_WH"
  use_current_role: true  # Default: don't create new role

roles:
  create_demo_role: false  # Set to true if demo should create its own role
  demo_role_name: "{{DATABASE}}_ROLE"  # Template: derives from database name
  demo_role_comment: "Role for SCD Type 2 Demo access"
  
  # Privileges this role needs
  required_privileges:
    account:
      - privilege: "CREATE DATABASE"
        required: true
      - privilege: "EXECUTE TASK"
        required: true  # For tasks
    
    database:
      - privilege: "CREATE SCHEMA"
        on: "{{DATABASE}}"
        required: true
    
    warehouse:
      - privilege: "USAGE"
        on: "{{WAREHOUSE}}"
        required: true

permissions:
  # After installation, grant these privileges to the demo role
  grant_on_install:
    - object_type: "DATABASE"
      object_name: "{{DATABASE}}"
      privileges: ["USAGE"]
      to_roles: ["PUBLIC", "{{DEMO_ROLE}}"]
    
    - object_type: "SCHEMA"
      object_name: "{{DATABASE}}.SOURCE_DATA"
      privileges: ["USAGE"]
      to_roles: ["PUBLIC"]
    
    - object_type: "ALL TABLES"
      object_name: "{{DATABASE}}.SOURCE_DATA"
      privileges: ["SELECT"]
      to_roles: ["PUBLIC"]
```

#### Setup Script Pattern

```sql
-- Role management (optional, based on manifest)
-- This section is conditionally included by Snowpack

-- {{IF CREATE_DEMO_ROLE}}
CREATE ROLE IF NOT EXISTS {{DEMO_ROLE}};
GRANT ROLE {{DEMO_ROLE}} TO ROLE SYSADMIN;
GRANT USAGE ON WAREHOUSE {{WAREHOUSE}} TO ROLE {{DEMO_ROLE}};
-- {{ENDIF}}

-- Use specified role for installation
USE ROLE {{ROLE}};
USE WAREHOUSE {{WAREHOUSE}};

-- Create database
CREATE DATABASE IF NOT EXISTS {{DATABASE}};
USE DATABASE {{DATABASE}};

-- Create schemas
CREATE SCHEMA IF NOT EXISTS SOURCE_DATA;
CREATE SCHEMA IF NOT EXISTS STREAMS_TASKS_SCD;

-- Create objects
CREATE TABLE {{DATABASE}}.SOURCE_DATA.PRODUCT_SOURCE (...);

-- Grant permissions (executed at end of installation)
-- {{GRANTS_SECTION}}
GRANT USAGE ON DATABASE {{DATABASE}} TO ROLE PUBLIC;
GRANT USAGE ON SCHEMA {{DATABASE}}.SOURCE_DATA TO ROLE PUBLIC;
GRANT SELECT ON ALL TABLES IN SCHEMA {{DATABASE}}.SOURCE_DATA TO ROLE PUBLIC;

-- If demo role created, grant it full access
-- {{IF DEMO_ROLE_CREATED}}
GRANT ALL ON DATABASE {{DATABASE}} TO ROLE {{DEMO_ROLE}};
GRANT ALL ON SCHEMA {{DATABASE}}.SOURCE_DATA TO ROLE {{DEMO_ROLE}};
-- {{ENDIF}}
```

#### Installation UI

```python
# In Snowpack UI

st.markdown("### Role Configuration")

role_option = st.radio(
    "How should this demo handle roles?",
    [
        "Use my current role (recommended)",
        "Create a demo-specific role (for sharing)",
        "Use an existing role"
    ],
    help="Most demos work best with your current role"
)

if role_option == "Use my current role (recommended)":
    install_role = session.get_current_role()
    create_demo_role = False
    st.info(f"✅ Installing as: {install_role}")

elif role_option == "Create a demo-specific role (for sharing)":
    create_demo_role = True
    default_role_name = f"{custom_db}_ROLE"
    demo_role_name = st.text_input(
        "Demo Role Name",
        value=default_role_name,
        help="This role will be created and granted access to the demo"
    )
    install_role = session.get_current_role()  # Install with current, then grant to demo role
    
    st.warning(f"⚠️ Will create role: {demo_role_name}")
    st.info(f"Installing with: {install_role}, then granting access to {demo_role_name}")

else:  # Use existing role
    create_demo_role = False
    install_role = st.text_input(
        "Role Name",
        value="PUBLIC",
        help="Enter an existing role name"
    )
    st.info(f"Installing as: {install_role}")

# Check permissions
if st.button("🔍 Check My Permissions"):
    check_permissions(install_role, manifest)
```

#### Permission Checker

```python
def check_permissions(role, manifest):
    """Check if user has required privileges"""
    required = manifest.get('roles', {}).get('required_privileges', {})
    
    st.subheader("Permission Check")
    
    # Check account privileges
    account_privs = required.get('account', [])
    for priv in account_privs:
        try:
            # Query to check if role has privilege
            result = session.sql(f"""
                SHOW GRANTS TO ROLE {role}
            """).collect()
            
            has_priv = any(priv['privilege'] in str(r) for r in result)
            
            if has_priv:
                st.success(f"✅ {priv['privilege']}")
            elif priv['required']:
                st.error(f"❌ {priv['privilege']} (REQUIRED)")
            else:
                st.warning(f"⚠️ {priv['privilege']} (optional)")
        except Exception as e:
            st.error(f"Failed to check {priv['privilege']}: {e}")
```

### Standard Patterns

#### Pattern 1: No Custom Role (Default)
**Use for:** Most demos, simple installs

```yaml
roles:
  create_demo_role: false
  use_current_role: true
```

Setup script:
```sql
-- No role creation needed
USE ROLE {{ROLE}};  -- Uses installer's current role
```

#### Pattern 2: Demo-Specific Role
**Use for:** Demos meant to be shared, multi-user scenarios

```yaml
roles:
  create_demo_role: true
  demo_role_name: "{{DATABASE}}_USER"
```

Setup script:
```sql
-- Create role for demo access
CREATE ROLE IF NOT EXISTS {{DEMO_ROLE}};
GRANT ROLE {{DEMO_ROLE}} TO ROLE SYSADMIN;

-- Install with elevated role
USE ROLE {{INSTALL_ROLE}};

-- ... create objects ...

-- Grant access to demo role
GRANT USAGE ON DATABASE {{DATABASE}} TO ROLE {{DEMO_ROLE}};
GRANT USAGE ON ALL SCHEMAS IN DATABASE {{DATABASE}} TO ROLE {{DEMO_ROLE}};
GRANT SELECT ON ALL TABLES IN DATABASE {{DATABASE}} TO ROLE {{DEMO_ROLE}};

-- Allow users to switch to demo role
GRANT ROLE {{DEMO_ROLE}} TO ROLE PUBLIC;
```

#### Pattern 3: Public Access (Simple Demos)
**Use for:** Educational demos, quick POCs

```yaml
roles:
  create_demo_role: false
  grant_to_public: true
```

Setup script:
```sql
-- Install with any role
USE ROLE {{ROLE}};

-- ... create objects ...

-- Grant public access
GRANT USAGE ON DATABASE {{DATABASE}} TO ROLE PUBLIC;
GRANT USAGE ON ALL SCHEMAS IN DATABASE {{DATABASE}} TO ROLE PUBLIC;
GRANT SELECT ON ALL TABLES IN DATABASE {{DATABASE}} TO ROLE PUBLIC;
```

### Conversion: scd-demo

#### Current (hardcoded)
```sql
USE ROLE SYSADMIN;
-- Creates everything as SYSADMIN
-- No grants to other roles
```

#### Recommended Conversion

**Option 1: Use Current Role (Simplest)**
```yaml
defaults:
  use_current_role: true

roles:
  create_demo_role: false
```

```sql
USE ROLE {{ROLE}};  -- Replaced at install time with current role
-- Rest of setup unchanged
-- Add grants at end:
GRANT USAGE ON DATABASE {{DATABASE}} TO ROLE PUBLIC;
GRANT SELECT ON ALL TABLES IN SCHEMA {{DATABASE}}.SOURCE_DATA TO ROLE PUBLIC;
```

**Option 2: Create SCD_DEMO_ROLE**
```yaml
roles:
  create_demo_role: true
  demo_role_name: "SCD_DEMO_ROLE"
  grant_to_public: true  # Allow anyone to use demo role
```

```sql
-- Create demo role
CREATE ROLE IF NOT EXISTS SCD_DEMO_ROLE
  COMMENT = 'Role for SCD Type 2 Demo';
GRANT ROLE SCD_DEMO_ROLE TO ROLE SYSADMIN;

-- Install with current elevated role
USE ROLE {{INSTALL_ROLE}};
-- ... setup ...

-- Grant full access to demo role
GRANT ALL ON DATABASE {{DATABASE}} TO ROLE SCD_DEMO_ROLE;
GRANT ALL ON ALL SCHEMAS IN DATABASE {{DATABASE}} TO ROLE SCD_DEMO_ROLE;

-- Let users use the demo role
GRANT ROLE SCD_DEMO_ROLE TO ROLE PUBLIC;
```

## Best Practices

### For Demo Authors

1. **Default to current role** - Don't create roles unless needed
2. **Document role requirements** - List privileges needed in manifest
3. **Grant to PUBLIC for read access** - Make demos accessible
4. **Create demo role only for complex demos** - Multi-user scenarios

### For Customers

1. **Use your own role first** - Test with your permissions
2. **Create demo role if sharing** - Multiple team members accessing
3. **Review grants** - Check what permissions are granted before install

### For Enterprise Customers

1. **Override with your standard role** - Use existing role hierarchy
2. **Don't grant to PUBLIC** - Use specific roles only
3. **Audit permissions** - Review manifest grants before install

## Manifest Standard

Every demo manifest should include:

```yaml
roles:
  # Recommended: false for most demos
  create_demo_role: false
  
  # What role to use for installation
  use_current_role: true
  
  # Required privileges (for validation)
  required_privileges:
    account:
      - privilege: "CREATE DATABASE"
        required: true
      - privilege: "CREATE WAREHOUSE"
        required: false
    warehouse:
      - privilege: "USAGE"
        on: "{{WAREHOUSE}}"
        required: true

permissions:
  # What to grant after install
  grant_on_install:
    - object_type: "DATABASE"
      object_name: "{{DATABASE}}"
      privileges: ["USAGE"]
      to_roles: ["PUBLIC"]
```

## Summary

**Recommendation:** 
- ✅ Default: Use installer's current role (no role creation)
- ✅ Optional: Create demo-specific role for sharing
- ✅ Always: Grant PUBLIC read access to demo objects
- ✅ Validate: Check required privileges before install

**For scd-demo specifically:**
- Convert `USE ROLE SYSADMIN` to `USE ROLE {{ROLE}}`
- Add grants to PUBLIC at end of setup
- Don't create custom role unless user requests it
