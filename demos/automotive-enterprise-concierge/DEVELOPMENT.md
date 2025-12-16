# Development Workflow

This document explains how to maintain and modify the Automotive Enterprise Concierge demo.

## 🎯 Key Principle: Single Source of Truth

The `/sql` directory contains the **source files**. The `scripts/setup.sql` file is **auto-generated** and should never be edited directly.

## 📁 Project Structure

```
Automotive Concierge/
├── sql/                           ← SOURCE FILES (edit these)
│   ├── README.md
│   ├── 01_setup_database.sql
│   ├── 02_create_tables.sql       ← Used in build
│   ├── 03_insert_data.sql         ← Used in build
│   ├── 04_create_udfs.sql         ← Used in build
│   ├── 05_setup_cortex.sql        ← Used in build
│   ├── 06-10_*.sql                ← Testing/utilities
│   └── edmunds_export.csv
│
├── scripts/
│   └── setup.sql                  ← AUTO-GENERATED (don't edit)
│
├── data/
│   └── edmunds_export.csv         ← Symlink or copy from sql/
│
├── build_setup.sh                 ← Build automation script
├── demo_manifest.yml              ← Snowpack configuration
├── automotive_semantic.yaml       ← Cortex Analyst semantic model
└── README.md                      ← User documentation
```

## 🔧 Making Changes

### Step 1: Edit Source Files

Edit the SQL files in the `/sql` directory:

```bash
# Example: Update table definitions
vim sql/02_create_tables.sql

# Example: Modify data generation
vim sql/03_insert_data.sql

# Example: Update UDF logic
vim sql/04_create_udfs.sql

# Example: Change Cortex setup
vim sql/05_setup_cortex.sql
```

### Step 2: Rebuild setup.sql

Run the build script to regenerate `scripts/setup.sql`:

```bash
./build_setup.sh
```

Output:
```
==========================================
Building scripts/setup.sql
==========================================
✓ Added header
✓ Added table creation statements
✓ Added data insertion statements
✓ Added UDF creation statements
✓ Added view creation statements
✓ Added semantic model upload section
✓ Added Cortex components
✓ Added validation queries and completion message

==========================================
✅ Build complete!
==========================================
Generated: /Users/rgoldin/Programming/Automotive Concierge/scripts/setup.sql
Size:      418 lines
```

### Step 3: Test Changes

Run the setup script locally to verify:

```bash
snow sql -f scripts/setup.sql
```

Or test individual files:

```bash
snow sql -f sql/02_create_tables.sql
snow sql -f sql/04_create_udfs.sql
```

### Step 4: Rebuild Package

If everything works, rebuild the ZIP package:

```bash
cd /path/to/Automotive\ Concierge
rm -f automotive-concierge-v1.0.0.zip
zip -r automotive-concierge-v1.0.0.zip \
  demo_manifest.yml \
  README.md \
  automotive_semantic.yaml \
  scripts/ \
  data/ \
  build_setup.sh \
  -x "*.DS_Store" -x "__MACOSX/*"
```

### Step 5: Update Version (Optional)

If making significant changes, update the version:

1. Edit `demo_manifest.yml`: Change `version: "1.0.0"` to `version: "1.1.0"`
2. Rename ZIP: `automotive-concierge-v1.1.0.zip`
3. Update `README.md` if needed

## 🚀 Build Script Details

The `build_setup.sh` script:

1. **Reads source files** from `/sql` directory (files 02-05)
2. **Consolidates** them into a single script
3. **Transforms** SQL to be idempotent and fully qualified
4. **Adds** EDMUNDS data loading logic
5. **Includes** Cortex Search and Agent creation
6. **Writes** to `scripts/setup.sql`

### What Gets Included

| Source File | Purpose | Included in Build |
|-------------|---------|-------------------|
| `01_setup_database.sql` | Manual role/DB setup | ❌ No (manual) |
| `02_create_tables.sql` | Table definitions | ✅ Yes |
| `03_insert_data.sql` | Data generation | ✅ Yes |
| `04_create_udfs.sql` | ML model UDFs | ✅ Yes |
| `05_setup_cortex.sql` | Cortex components | ✅ Yes |
| `06_test_queries.sql` | Test queries | ❌ No (testing) |
| `07_qa_validation.sql` | QA validation | ❌ No (testing) |
| `08_semantic_view.sql` | Semantic views | ❌ No (optional) |
| `09_register_analyst.sql` | Analyst registration | ❌ No (optional) |
| `10_export_edmunds_to_csv.sql` | Data export utility | ❌ No (utility) |

## 📝 Common Tasks

### Adding a New Table

1. Edit `sql/02_create_tables.sql`:
   ```sql
   CREATE OR REPLACE TABLE AUTOMOTIVE_DEMO.ENTERPRISE_DATA.NEW_TABLE (
     ID INT,
     NAME VARCHAR(100)
   );
   ```

2. Edit `sql/03_insert_data.sql` to add sample data
3. Run `./build_setup.sh`
4. Test and rebuild package

### Modifying Data Generation

1. Edit `sql/03_insert_data.sql`
2. Update the data generation logic (e.g., increase customer count)
3. Run `./build_setup.sh`
4. Test locally

### Updating UDF Logic

1. Edit `sql/04_create_udfs.sql`
2. Modify the function definition
3. Run `./build_setup.sh`
4. Test the function

### Changing Cortex Configuration

1. Edit `sql/05_setup_cortex.sql`
2. Update Search Service or Agent configuration
3. Run `./build_setup.sh`
4. Test Cortex components

## ⚠️ Important Notes

### DO NOT Edit These Files Directly

- ❌ `scripts/setup.sql` - Auto-generated by build script
- ❌ ZIP packages - Regenerate after changes

### Always Remember To

- ✅ Edit source files in `/sql` directory
- ✅ Run `./build_setup.sh` after changes
- ✅ Test locally before packaging
- ✅ Update version numbers for releases
- ✅ Document significant changes in README.md

## 🐛 Troubleshooting

### Build Script Fails

Check that source files exist:
```bash
ls -la sql/02_create_tables.sql
ls -la sql/03_insert_data.sql
ls -la sql/04_create_udfs.sql
ls -la sql/05_setup_cortex.sql
```

### Setup Script Fails in Snowflake

1. Check for syntax errors in source files
2. Verify object names are fully qualified
3. Ensure idempotent statements (`CREATE OR REPLACE`)
4. Test individual source files first

### Changes Not Reflected

Did you forget to rebuild?
```bash
./build_setup.sh  # Regenerate scripts/setup.sql
```

## 📚 Additional Resources

- `/sql/README.md` - Detailed SQL file documentation
- `README.md` - User-facing demo documentation
- `demo_manifest.yml` - Snowpack configuration reference

## 🎓 Best Practices

1. **Test locally first** - Don't package untested changes
2. **Use semantic versioning** - Increment versions appropriately
3. **Keep source files clean** - Remove commented-out code
4. **Document changes** - Update README for significant modifications
5. **Version control** - Commit source files, not generated files
