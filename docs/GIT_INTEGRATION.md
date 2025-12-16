# Git Integration for Snowpack

## Overview

Snowpack now supports installing demos directly from Git repositories (GitHub, GitLab, Bitbucket, Azure DevOps) using Snowflake's native Git Repository feature. This enables version-controlled demo distribution, automatic update detection, and seamless upgrades.

## Features

### ✅ Implemented (Phase 2)

- **Git Repository Support**: Install demos from public Git repositories
- **API Integration Management**: Create and manage Git API integrations from the UI
- **Version Tracking**: Track both semantic versions and Git commit hashes
- **Update Detection**: Automatically check for newer versions in the repository
- **One-Click Upgrades**: Upgrade installed demos with a single click
- **Multi-Provider Support**: Works with GitHub, GitLab, Bitbucket, Azure DevOps
- **Monorepo Support**: Install demos from subdirectories in repositories

### 🚧 Future (Phase 3)

- Private repository support with authentication
- Automatic background update checking
- Rollback to previous versions
- Branch/tag switching

## Prerequisites

### Required Privileges

To use Git integration, you need:

1. **CREATE INTEGRATION** - To create Git API integrations
2. **CREATE GIT REPOSITORY** - To create Snowflake Git Repository objects
3. All standard Snowpack privileges (CREATE DATABASE, CREATE WAREHOUSE, etc.)

### API Integration Setup

Before installing from Git, you must create a Git API Integration:

```sql
CREATE API INTEGRATION my_git_integration
API_PROVIDER = git_https_api
API_ALLOWED_PREFIXES = ('https://github.com/')
ENABLED = TRUE
COMMENT = 'Git integration for public repositories';
```

Or create it from the Snowpack UI:
1. Go to "Add Demo"
2. Select the "Install from Git" tab
3. Expand "Create New API Integration"
4. Fill in the details
5. Click "Create API Integration"

## Usage Guide

### Installing a Demo from Git

1. **Navigate to Add Demo**
   - Click "Add Demo" in the sidebar
   - Select the "Install from Git" tab

2. **Enter Repository Details**
   - **Repository URL**: `https://github.com/org/repo.git`
   - **Branch**: `main` (or any branch/tag)
   - **Repository Path**: Optional, for monorepos (e.g., `demos/my-demo`)

3. **Select API Integration**
   - Choose an existing integration from the dropdown
   - Or create a new one using the expander

4. **Preview the Demo**
   - Click "Preview Demo from Git"
   - Review the demo details, version, and resources
   - Check if the demo is already installed

5. **Install**
   - Click "Install Demo from Git"
   - Monitor the installation progress
   - All files are fetched from Git and processed automatically

### Checking for Updates

For demos installed from Git:

1. **Go to Installed Demos**
   - Click "Installed Demos" in the sidebar

2. **Check for Updates**
   - Click "Check Updates" button on any git-sourced demo
   - View version comparison:
     - Current version vs. Latest version
     - Current commit vs. Latest commit
     - Reason for update (if any)

3. **Upgrade**
   - If update is available, click "Upgrade Now"
   - Confirm the upgrade
   - Old version is removed, new version is installed

### Managing API Integrations

1. **View Integrations**
   - Go to Settings → Git Integration section
   - See all configured Git API integrations

2. **Test Integration**
   - Click "Test" button for any integration
   - Verifies the integration can access repositories

3. **Create New Integration**
   - Use the "Add Demo" page (Install from Git tab)
   - Or run SQL commands directly

## Architecture

### How It Works

1. **Git Repository Object**: Snowpack creates a temporary Snowflake Git Repository object for each operation
2. **File Fetching**: Files are fetched from Git to `@SNOWPACK.STAGING.DEMOS/{demo_id}/`
3. **Manifest Reading**: `demo_manifest.yml` is read directly from the Git repository
4. **Installation**: Same installation flow as ZIP uploads, but from Git-sourced files
5. **Metadata Tracking**: Git URL, branch, commit hash, and API integration are stored
6. **Cleanup**: Temporary Git Repository objects are dropped after use

### Database Schema

Git-sourced demos are tracked with additional columns:

```sql
git_repo_url VARCHAR(2000)       -- Repository URL
git_branch VARCHAR(255)           -- Branch/tag used
git_commit_hash VARCHAR(255)      -- Commit hash at install time
git_api_integration VARCHAR(255)  -- API integration name
```

### Version Comparison Logic

Updates are detected based on:

1. **Semantic Version**: Compare `manifest.metadata.version` (e.g., 1.2.0 vs 1.2.1)
2. **Commit Hash**: If versions match, compare Git commit hashes
3. **Priority**: Semantic version takes precedence over commit hash

## Supported Git Providers

### GitHub
```sql
CREATE API INTEGRATION demo_git_github
API_PROVIDER = git_https_api
API_ALLOWED_PREFIXES = ('https://github.com/')
ENABLED = TRUE;
```

### GitLab
```sql
CREATE API INTEGRATION demo_git_gitlab
API_PROVIDER = git_https_api
API_ALLOWED_PREFIXES = ('https://gitlab.com/')
ENABLED = TRUE;
```

### Bitbucket
```sql
CREATE API INTEGRATION demo_git_bitbucket
API_PROVIDER = git_https_api
API_ALLOWED_PREFIXES = ('https://bitbucket.org/')
ENABLED = TRUE;
```

### Azure DevOps
```sql
CREATE API INTEGRATION demo_git_azure
API_PROVIDER = git_https_api
API_ALLOWED_PREFIXES = ('https://dev.azure.com/')
ENABLED = TRUE;
```

### Multiple Providers
```sql
CREATE API INTEGRATION demo_git_all
API_PROVIDER = git_https_api
API_ALLOWED_PREFIXES = (
  'https://github.com/',
  'https://gitlab.com/',
  'https://bitbucket.org/',
  'https://dev.azure.com/'
)
ENABLED = TRUE;
```

## Repository Structure

Your Git repository should have this structure:

```
repo-root/
├── demo_manifest.yml          # Required: Demo configuration
├── README.md                  # Recommended: Documentation
├── scripts/
│   └── setup.sql             # Required: Setup script
├── app/
│   ├── streamlit_app.py      # Optional: Streamlit app
│   └── environment.yml       # Optional: Dependencies
└── data/
    └── sample.csv            # Optional: Sample data
```

For monorepos:

```
repo-root/
├── demos/
│   ├── demo1/
│   │   ├── demo_manifest.yml
│   │   └── scripts/setup.sql
│   └── demo2/
│       ├── demo_manifest.yml
│       └── scripts/setup.sql
└── README.md
```

Use the "Repository Path" field: `demos/demo1`

## Manifest Git Section

Add Git information to your `demo_manifest.yml`:

```yaml
git:
  source_id: "my-demo-source"
  repo_url: "https://github.com/org/repo.git"
  repo_path: "demos/my-demo/"      # Optional, for monorepos
  branch: "main"
  api_integration: "demo_git_github"
```

This section is optional but recommended for documentation purposes.

## Troubleshooting

### Error: "No Git API integrations found"

**Cause**: No Git API integrations exist in your account

**Solution**:
- Create one using the SQL examples above
- Or use the "Create New API Integration" form in the UI

### Error: "Repository URL does not match allowed prefixes"

**Cause**: The API integration doesn't allow access to this repository

**Solution**:
- Update the integration's allowed prefixes:
  ```sql
  ALTER API INTEGRATION my_git_integration
  SET API_ALLOWED_PREFIXES = ('https://github.com/', 'https://gitlab.com/');
  ```

### Error: "Failed to create git repository"

**Possible Causes**:
- Repository URL is incorrect
- Repository is private (not yet supported)
- API integration is disabled
- Network connectivity issues

**Solution**:
- Verify the repository URL (must start with `https://`)
- Ensure the repository is public
- Check integration status: `DESCRIBE API INTEGRATION my_git_integration`
- Test access manually:
  ```sql
  CREATE OR REPLACE GIT REPOSITORY test_repo
  API_INTEGRATION = my_git_integration
  ORIGIN = 'https://github.com/org/repo.git';
  
  ALTER GIT REPOSITORY test_repo FETCH;
  LIST @test_repo/branches/main/;
  ```

### Error: "Could not read demo_manifest.yml from repository"

**Possible Causes**:
- `demo_manifest.yml` is not in the repository root
- File is in a subdirectory (monorepo)

**Solution**:
- If in a subdirectory, use the "Repository Path" field
- Verify the file exists: `LIST @git_repo/branches/main/`

### Error: "Demo already installed"

**Cause**: A demo with this `demo_id` already exists

**Solution**:
- Use "Force Remove" to remove the old installation
- Or use "Check Updates" → "Upgrade" to update it

## Best Practices

### For Demo Authors

1. **Use Semantic Versioning**: Follow semver (MAJOR.MINOR.PATCH)
2. **Update Version Numbers**: Increment version in manifest for each release
3. **Tag Releases**: Use Git tags for stable releases
4. **Document Changes**: Update README.md with changelog
5. **Test Before Pushing**: Ensure manifest is valid and scripts are idempotent

### For Demo Users

1. **Check for Updates Regularly**: Use the "Check Updates" button
2. **Review Changes**: Check the repository's changelog before upgrading
3. **Test in Dev First**: Install updates in a development account first
4. **Backup Critical Data**: If the demo contains important data
5. **Report Issues**: Contact demo authors if installation fails

### For Administrators

1. **Create Broad Integrations**: Allow access to multiple providers
2. **Grant Permissions**: Share integrations with appropriate roles
3. **Monitor Usage**: Track which demos are installed from Git
4. **Security**: Only allow HTTPS URLs, no private repos yet
5. **Documentation**: Document available integrations for users

## Security Considerations

### Current Implementation (Public Repos Only)

- ✅ Only HTTPS URLs are allowed
- ✅ Only public repositories can be accessed
- ✅ No credentials or secrets are stored
- ✅ API integrations control which URLs are accessible
- ✅ All Git operations are logged in audit table

### Future Enhancements (Phase 3)

- 🔐 Private repository support with Snowflake Secrets
- 🔐 OAuth-based authentication
- 🔐 Personal Access Token (PAT) support
- 🔐 Deploy key support

## API Reference

### New Functions

#### `list_git_api_integrations()`
Returns list of Git API integrations

#### `validate_api_integration(integration_name, repo_url)`
Validates that an integration allows access to a repository

#### `create_git_api_integration(name, allowed_prefixes, comment)`
Creates a new Git API integration

#### `create_snowflake_git_repo(repo_url, branch, api_integration, demo_id)`
Creates a Snowflake Git Repository object

#### `read_manifest_from_git(git_repo_name, branch, repo_path)`
Reads demo_manifest.yml from Git repository

#### `get_git_commit_hash(git_repo_name, branch)`
Gets current commit hash from Git repository

#### `fetch_git_files(git_repo_name, demo_id, branch, repo_path)`
Copies files from Git to staging area

#### `compare_git_versions(installed_demo, latest_manifest, latest_commit_hash)`
Compares versions between installed and latest

#### `check_for_demo_updates(demo_id)`
Checks if updates are available for a demo

#### `install_demo_from_git(repo_url, branch, api_integration, repo_path, manifest)`
Installs a demo from Git repository

#### `upgrade_demo_from_git(demo_id)`
Upgrades an existing Git-sourced demo

## Examples

### Example 1: Install from GitHub

```
1. Go to "Add Demo"
2. Select "Install from Git" tab
3. Repository URL: https://github.com/myorg/snowflake-demos.git
4. Branch: main
5. Repository Path: (leave empty if demo is at root)
6. Select integration: demo_git_github
7. Click "Preview Demo from Git"
8. Click "Install Demo from Git"
```

### Example 2: Install from Monorepo

```
1. Go to "Add Demo"
2. Select "Install from Git" tab
3. Repository URL: https://github.com/myorg/all-demos.git
4. Branch: main
5. Repository Path: demos/sales-analytics
6. Select integration: demo_git_github
7. Click "Preview Demo from Git"
8. Click "Install Demo from Git"
```

### Example 3: Check for Updates

```
1. Go to "Installed Demos"
2. Find a git-sourced demo
3. Click "Check Updates"
4. Review version comparison
5. If update available, click "Upgrade Now"
6. Confirm upgrade
```

## Limitations

### Current Limitations

1. **Public Repositories Only**: Private repos not yet supported
2. **HTTPS Only**: SSH URLs are not supported
3. **No Authentication**: Cannot use credentials or tokens yet
4. **No Caching**: Each operation fetches from remote repository
5. **No Offline Mode**: Requires connectivity to Git provider

### Workarounds

1. **Private Repos**: Use ZIP upload method instead
2. **Slow Networks**: Download and use ZIP upload method
3. **Frequent Installs**: Consider using local directory method during development

## Performance Considerations

- **Network Latency**: Git operations require network calls to remote repository
- **Repository Size**: Large repositories take longer to fetch
- **Temporary Objects**: Git Repository objects are created and dropped for each operation
- **Optimization**: Future versions will cache Git Repository objects for faster repeat operations

## Future Enhancements

### Phase 3 Roadmap

1. **Private Repository Support**
   - Authentication via Snowflake Secrets
   - SSH key support
   - Personal Access Tokens (PAT)

2. **Enhanced Version Management**
   - Automatic background update checking
   - Update notifications
   - Rollback to previous versions
   - Version history tracking

3. **Advanced Features**
   - Branch/tag switching
   - Git Repository object caching
   - Differential updates (only changed files)
   - Multi-demo updates

## Support

For issues or questions:
- Check troubleshooting section above
- Review Snowflake Git documentation
- Contact Snowpack support team
- File issues in the Snowpack repository

## Resources

- [Snowflake Git Repository Documentation](https://docs.snowflake.com/en/developer-guide/git/git-overview)
- [Snowflake API Integration Documentation](https://docs.snowflake.com/en/sql-reference/sql/create-api-integration)
- [Snowpack Deployment Guide](DEPLOYMENT_GUIDE.md)
- [Demo Manifest Schema](../schemas/README.md)

---

**Version:** 2.0.0  
**Last Updated:** January 2025  
**Maintained by:** Snowflake SE Team

