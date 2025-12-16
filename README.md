# Snowpack

A centralized system for Snowflake Sales Engineers to distribute and manage custom demos for customers.

## 🎯 Overview

Snowpack replaces the current methods of distributing demos (zip files, GitHub downloads) with a streamlined solution that enables:

- ✅ Easy installation and management of demos through a Streamlit UI
- ✅ Support for multiple Git sources (GitHub, GitLab, Azure DevOps, Bitbucket)
- ✅ Standardized demo packaging with manifest-driven deployment
- ✅ Telemetry tracking to monitor demo usage
- ✅ Version management and updates
- ✅ One-click uninstall with complete cleanup

## 📁 Project Structure

```
snowpack/
├── README.md                          # This file
├── app/
│   ├── snowpack_app.py               # Main Streamlit application
│   └── environment.yml               # Python dependencies
├── schemas/
│   ├── demo_manifest.yml             # Manifest template
│   └── README.md                     # Complete schema documentation
├── scripts/
│   └── deploy_snowpack.sql       # Deployment script
├── docs/
│   ├── DEPLOYMENT_GUIDE.md           # How to deploy Snowpack
│   └── CONVERSION_GUIDE.md           # How to convert existing demos
└── examples/
    └── simple-analytics-demo/        # Complete example demo
        ├── demo_manifest.yml
        ├── README.md
        ├── scripts/
        │   └── setup.sql
        ├── app/
        │   ├── streamlit_app.py
        │   └── environment.yml
        └── data/
            └── customers.csv
```

## 🚀 Quick Start

### For Sales Engineers (Deploying Snowpack)

1. **Deploy the infrastructure:**
   ```sql
   -- Run the deployment script in your Snowflake account
   -- File: scripts/deploy_snowpack.sql
   ```

2. **Upload the Streamlit app:**
   ```bash
   cd demo-manager
   snow stage put app/snowpack_app.py @SNOWPACK.STAGING.APP_FILES/snowpack/
   snow stage put app/environment.yml @SNOWPACK.STAGING.APP_FILES/snowpack/
   ```

3. **Create the Streamlit app:**
   ```sql
   CREATE STREAMLIT SNOWPACK.APPS.SNOWPACK
   ROOT_LOCATION = '@SNOWPACK.STAGING.APP_FILES/snowpack'
   MAIN_FILE = 'snowpack_app.py'
   QUERY_WAREHOUSE = 'SNOWPACK_WH';
   ```

4. **Access in Snowsight:**
   - Navigate to Projects → Streamlit
   - Open `SNOWPACK` in `SNOWPACK.APPS`

See [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) for detailed instructions.

### For Sales Engineers (Converting Demos)

1. **Review the example:**
   ```bash
   cd examples/simple-analytics-demo
   ```

2. **Follow the conversion guide:**
   See [CONVERSION_GUIDE.md](docs/CONVERSION_GUIDE.md)

3. **Create manifest for your demo:**
   ```bash
   cp schemas/demo_manifest.yml my-demo/
   # Edit with your demo details
   ```

4. **Package and test:**
   ```bash
   cd my-demo
   zip -r ../my-demo-v1.0.0.zip .
   # Upload via Snowpack UI
   ```

### For Customers (Using Demos)

1. **Access Snowpack:**
   - Your SE will provide a Streamlit app URL
   - Open it in your Snowflake account

2. **Browse available demos:**
   - View installed demos
   - See details, resources, and documentation

3. **Install a demo:**
   
   - Go to "Add Demo"
   
   **Option A: From Git Repository (Install from Git tab)**
   - Enter the Git repository URL
   - Select or create an API integration
   - Preview the demo
   - Click "Install Demo from Git"
   
   **Option B: From ZIP File (Upload ZIP tab)**
   - Upload the provided zip file
   - Review installation details
   - Click "Install Demo"

4. **Check for updates (Git-sourced demos):**
   - Go to "Installed Demos"
   - Click "Check Updates" for git-sourced demos
   - If updates available, click "Upgrade Now"

5. **Use the demo:**
   - Access installed Streamlit apps in Snowsight
   - Run sample queries
   - Explore the data

6. **Clean up:**
   - Use Snowpack to uninstall
   - All resources are removed automatically

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) | Deploy Snowpack to Snowflake |
| [CONVERSION_GUIDE.md](docs/CONVERSION_GUIDE.md) | Convert existing demos to new format |
| [schemas/README.md](schemas/README.md) | Complete manifest schema reference |
| [examples/simple-analytics-demo/](examples/simple-analytics-demo/) | Working example demo |

## 🎨 Features

### Current Features (Phase 1 & 2)

- ✅ **Zip Upload Support** - Upload packaged demos via UI
- ✅ **Git Integration** - Install directly from GitHub/GitLab/Bitbucket
- ✅ **Version Management** - Semantic versioning and commit hash tracking
- ✅ **Update Detection** - Automatic checking for demo updates
- ✅ **Upgrade Support** - One-click upgrade for git-sourced demos
- ✅ **API Integration Management** - Create and manage Git API integrations
- ✅ **Manifest-Driven Deployment** - Standardized configuration
- ✅ **Automated Resource Creation** - Databases, schemas, warehouses, stages
- ✅ **Progress Tracking** - Real-time installation progress
- ✅ **Metadata Tracking** - Track all installed demos with git info
- ✅ **One-Click Uninstall** - Complete cleanup of all resources
- ✅ **Demo Browser** - View and manage installed demos
- ✅ **Telemetry Framework** - Track demo usage (ready for reporting)

### Planned Features (Phase 3)

- 🚧 **Private Repository Support** - Install from private Git repos with authentication
- 🚧 **Demo Catalog** - Browse available demos from multiple sources
- 🚧 **Usage Analytics** - Report demo usage to Snowflake account
- 🚧 **Role-Based Access** - Control who can install/manage demos
- 🚧 **Demo Dependencies** - Handle demos that depend on other demos
- 🚧 **Automated Testing** - Pre-deployment validation

## 🏗️ Architecture

### Demo Package Structure

```
my-demo.zip
├── demo_manifest.yml          # Required: Configuration
├── README.md                  # Recommended: Documentation
├── scripts/
│   └── setup.sql             # Required: Setup script
├── app/
│   ├── streamlit_app.py      # Optional: Streamlit app
│   └── environment.yml       # Optional: Dependencies
└── data/
    └── sample.csv            # Optional: Sample data
```

### Deployment Flow

```
┌─────────────────┐
│  Upload Demo    │
│  (ZIP File)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Parse & Validate│
│    Manifest     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Extract Files  │
│   to Stage      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Create Database │
│    Objects      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Execute Setup  │
│     Script      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Record Metadata │
│  & Telemetry    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Demo Installed! │
└─────────────────┘
```

## 🔧 Technical Details

### Infrastructure

- **Metadata Database:** `SNOWPACK`
- **Metadata Schema:** `SNOWPACK.METADATA`
- **Staging Schema:** `SNOWPACK.STAGING`
- **Apps Schema:** `SNOWPACK.APPS`
- **Warehouse:** `SNOWPACK_WH` (SMALL)

### Metadata Tables

- `INSTALLED_DEMOS` - Tracks all installed demos
- `TELEMETRY_EVENTS` - Records usage events

### Staging Areas

- `@SNOWPACK.STAGING.DEMO_UPLOADS` - Demo packages
- `@SNOWPACK.STAGING.APP_FILES` - Streamlit app files

## 🎓 Example Demo

The `simple-analytics-demo` provides a complete reference:

**What it includes:**
- Customer data analysis
- Multiple analytical views
- Interactive Streamlit dashboard
- Sample data loading
- Complete documentation

**What it demonstrates:**
- Proper manifest structure
- Idempotent SQL scripts
- Streamlit app integration
- Data loading patterns
- Clean uninstall process

Try it:
```bash
cd examples/simple-analytics-demo
zip -r ../simple-analytics-v1.0.0.zip .
# Upload via Snowpack
```

## 📊 Telemetry

Snowpack tracks usage to help improve demos:

**Events tracked:**
- `demo_installed` - When a demo is installed
- `demo_uninstalled` - When a demo is removed
- `demo_updated` - When a demo is upgraded
- `demo_accessed` - When a demo is used

**Data collected:**
- Demo ID and version
- Timestamp
- User account (anonymized)
- User role
- No sensitive or customer data

*Note: Phase 2 will include reporting back to Snowflake demo account*

## 🔐 Security

- No credentials stored in manifests
- Secrets managed via Snowflake Secrets
- API integrations for Git authentication
- Role-based access control (planned)
- Audit trail via telemetry

## 🤝 Contributing

For Sales Engineers adding demos:

1. Follow the [CONVERSION_GUIDE.md](docs/CONVERSION_GUIDE.md)
2. Test thoroughly before sharing
3. Include comprehensive README
4. Add validation checks to manifest
5. Test uninstall process

For improving Snowpack:

1. Test with various demo types
2. Report issues and suggestions
3. Contribute example demos
4. Improve documentation

## 📝 Manifest Schema

Key sections:

```yaml
manifest_version: 1

metadata:
  name: "Demo Name"
  demo_id: "unique-id"
  version: "1.0.0"
  # ...

requirements:
  databases: [...]
  schemas: [...]
  warehouses: [...]
  
artifacts:
  setup_script: "scripts/setup.sql"
  streamlit_apps: [...]
  
uninstall:
  remove_objects: [...]
```

See [schemas/README.md](schemas/README.md) for complete reference.

## 🐛 Troubleshooting

### Common Issues

**"Manifest not found"**
- Ensure `demo_manifest.yml` is in root of zip

**"Setup script failed"**
- Check for non-idempotent statements
- Use fully qualified object names
- Test script independently

**"Permission denied"**
- Verify role has CREATE privileges
- Check warehouse access

**"Streamlit app won't start"**
- Verify paths in manifest
- Check environment.yml packages
- Test locally first

See documentation for detailed troubleshooting.

## 🗺️ Roadmap

### Phase 1: Local Upload (Completed ✅)
- ✅ Zip file upload
- ✅ Manifest parsing and validation
- ✅ Resource creation
- ✅ Installation tracking
- ✅ Uninstall support

### Phase 2: Git Integration (Completed ✅)
- ✅ GitHub/GitLab/Bitbucket integration
- ✅ Snowflake Native Git Repository support
- ✅ API Integration management
- ✅ Version comparison (semantic + commit hash)
- ✅ Automatic update detection
- ✅ One-click upgrade for git-sourced demos
- ✅ Public repository support

### Phase 3: Advanced Features (Planned)
- 🚧 Private repository support with authentication
- 🚧 Demo catalog from multiple sources
- 🚧 Usage reporting to Snowflake
- 🔮 Demo marketplace
- 🔮 Demo dependencies
- 🔮 A/B testing support
- 🔮 Customer feedback collection
- 🔮 Automated testing

## 📞 Support

- **Documentation:** See `docs/` directory
- **Examples:** See `examples/` directory
- **Issues:** Contact SE team lead
- **Questions:** Review troubleshooting sections

## 📄 License

Internal use for Snowflake Sales Engineers and customers.

## 🎉 Getting Started

Ready to try it? Here's your path:

1. **Deploy Snowpack** → See [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)
2. **Test with example** → Try `simple-analytics-demo`
3. **Convert your demo** → Follow [CONVERSION_GUIDE.md](docs/CONVERSION_GUIDE.md)
4. **Share with customers** → Send them the app URL

Questions? Start with the documentation or reach out to the SE team!

---

**Version:** 1.0.0  
**Last Updated:** January 2025  
**Maintained by:** Snowflake SE Team
