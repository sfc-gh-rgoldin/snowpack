# Demo Manifest Schema Documentation

## Overview

The `demo_manifest.yml` file is the central configuration file for each Snowflake demo. It defines metadata and artifacts for the demo.

**SQL-First Approach:** The Snowpack derives resource requirements (databases, schemas, warehouses, stages, etc.) by parsing SQL scripts. You do NOT need to declare these in the manifest - they are extracted automatically from CREATE statements in your setup scripts.

## Schema Version

Current version: **1**

## Top-Level Sections

### 1. `manifest_version` (required)
Specifies the schema version of this manifest file.

```yaml
manifest_version: 1
```

### 2. `metadata` (required)
Core information about the demo.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Human-readable demo name |
| `demo_id` | string | Yes | Unique identifier (lowercase, hyphens) |
| `version` | string | Yes | Semantic version (e.g., "1.2.0") |
| `description` | string | Yes | Brief description of the demo |
| `category` | string | Yes | Category: analytics, ai-ml, data-engineering, data-apps |
| `tags` | list[string] | No | Keywords for searching |
| `author` | string | Yes | Creator name or team |
| `created_date` | string | Yes | ISO date format (YYYY-MM-DD) |
| `updated_date` | string | Yes | ISO date format (YYYY-MM-DD) |
| `estimated_install_time_minutes` | integer | No | Expected installation duration |

### 3. `git` (optional)
Git repository information (used when demo is stored in Git).

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source_id` | string | No | Reference to git source in catalog |
| `repo_url` | string | No | Full Git repository URL |
| `repo_path` | string | No | Path within repo (for monorepos) |
| `branch` | string | No | Git branch to use (default: main) |
| `api_integration` | string | No | Snowflake API integration name |
| `authentication.type` | string | No | Auth type: secret, none, oauth |
| `authentication.secret_name` | string | No | Snowflake secret name for Git auth |

### 4. `artifacts` (required)
Files and objects to be deployed.

#### `scripts` (recommended - new format)
Categorized SQL scripts for installation and cleanup.

```yaml
scripts:
  pre_setup:                          # Optional: runs before main setup
    - path: "scripts/01_roles.sql"
      description: "Create demo role"
  setup:                              # Required: main setup scripts
    - path: "scripts/02_tables.sql"
      description: "Create tables"
    - path: "scripts/03_data.sql"
      description: "Insert data"
  post_setup:                         # Optional: runs after main setup
    - path: "scripts/05_cortex.sql"
      description: "Create Cortex components"
  cleanup:                            # Required: uninstall scripts
    - path: "scripts/cleanup.sql"
      description: "Drop all demo objects"
```

Script entry fields:
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `path` | string | Yes | Path to SQL script (relative to manifest) |
| `description` | string | No | Human-readable description of what script does |

Categories:
- `pre_setup`: Scripts that run before main setup (e.g., role creation)
- `setup`: Main setup scripts (required - at least one)
- `post_setup`: Scripts that run after main setup (e.g., Cortex components)
- `cleanup`: Scripts for uninstall (DROP statements)

#### `setup_script` (legacy format)
Path to single SQL setup script. **Deprecated** - use `scripts` section instead.

```yaml
setup_script: "scripts/setup.sql"
```

#### `streamlit_apps`
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Streamlit object name |
| `main_file` | string | Yes | Path to main .py file |
| `database` | string | Yes | Target database |
| `schema` | string | Yes | Target schema |
| `warehouse` | string | Yes | Query warehouse |
| `environment` | string | No | Path to environment.yml |
| `comment` | string | No | Streamlit comment |

#### `data_files`
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source` | string | Yes | Path to data file |
| `target_stage` | string | Yes | Target stage path |
| `target_path` | string | No | Filename in stage |
| `load_table` | string | No | Table to load data into |
| `file_format` | string | No | Format: CSV, JSON, PARQUET |
| `load_options` | object | No | COPY INTO options |

#### `notebooks`
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `source` | string | Yes | Path to .ipynb file |
| `target_stage` | string | Yes | Target stage path |
| `target_path` | string | No | Filename in stage |

#### `readme`
Path to README.md file (relative to manifest location).

### 5. `telemetry` (optional)
Usage tracking configuration.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `enabled` | boolean | No | Enable telemetry (default: true) |
| `collection_points` | list[object] | No | Events to track |

Collection point object:
- `event`: Event name (string)
- `data`: List of data fields to collect

**Standard Events:**
- `demo_installed`: Tracks demo installations
- `demo_uninstalled`: Tracks demo removals
- `demo_updated`: Tracks demo updates
- `demo_accessed`: Tracks demo usage

## Example Minimal Manifest

```yaml
manifest_version: 1

metadata:
  name: "Simple Analytics Demo"
  demo_id: "simple-analytics"
  version: "1.0.0"
  description: "Basic analytics dashboard"
  category: "analytics"
  author: "SE Team"
  created_date: "2025-01-15"
  updated_date: "2025-01-15"

# Note: databases, schemas, warehouses, stages are derived from SQL scripts

artifacts:
  scripts:
    setup:
      - path: "scripts/setup.sql"
        description: "Create tables, load data, create views"
    cleanup:
      - path: "scripts/cleanup.sql"
        description: "Drop all demo objects"
  
  streamlit_apps:
    - name: "SIMPLE_APP"
      main_file: "app.py"
      database: "SIMPLE_DEMO_DB"
      schema: "DATA"
      warehouse: "SIMPLE_DEMO_WH"
      
  readme: "README.md"
```

## Validation Rules

1. **Naming Conventions:**
   - `demo_id`: Lowercase, hyphens only, no spaces
   - Object names: Uppercase recommended (Snowflake convention)
   
2. **Version Format:**
   - Must follow semantic versioning: MAJOR.MINOR.PATCH
   
3. **Required Files:**
   - All script files in `artifacts.scripts` must exist
   - All referenced artifact files must exist
   - `readme` file should exist

4. **Cleanup Scripts:**
   - Must include DROP statements for all objects created
   - Should drop objects in reverse dependency order

## Best Practices

1. **Idempotent Scripts:** Use `CREATE OR REPLACE` and `IF NOT EXISTS` in setup scripts
2. **Resource Naming:** Use demo-specific prefixes to avoid conflicts
3. **Cleanup:** Ensure cleanup scripts remove all created resources
4. **Telemetry:** Enable telemetry to track demo usage and improve quality
