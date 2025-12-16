# Snowpack - TODO and Roadmap

## ✅ Completed (Phase 1)

### Core Infrastructure
- [x] Project structure created
- [x] Metadata database schema (`SNOWPACK.METADATA`)
- [x] Staging area for uploads (`SNOWPACK.STAGING`)
- [x] Telemetry events table (`TELEMETRY_EVENTS`)
- [x] Deployment SQL scripts

### Manifest System
- [x] Complete manifest schema specification
- [x] Manifest template with all fields
- [x] Validation logic in Streamlit app
- [x] Full schema documentation

### Snowpack Application
- [x] Streamlit UI with three pages:
  - [x] Installed Demos browser
  - [x] Upload Demo interface
  - [x] Settings page
- [x] Zip file upload and extraction
- [x] Manifest parsing and validation
- [x] Database object creation (databases, schemas, warehouses, stages)
- [x] Setup script execution with progress tracking
- [x] Installation metadata recording
- [x] Demo uninstall functionality
- [x] Error handling and user feedback

### Documentation
- [x] Main README with overview
- [x] Quick Start Guide
- [x] Deployment Guide
- [x] Conversion Guide (how to convert existing demos)
- [x] Complete manifest schema reference

### Example Demos
- [x] Simple Analytics Demo created:
  - [x] Complete manifest
  - [x] Idempotent setup script
  - [x] Streamlit app with analytics dashboard
  - [x] Sample data (customers.csv)
  - [x] Comprehensive README
  - [x] Packaged as zip file
- [x] SCD Type 2 Demo converted:
  - [x] Manifest with overridable defaults
  - [x] Setup script with {{VARIABLES}}
  - [x] Conversion documentation
  - [x] Streamlit app copied (manual update needed)

### Variable Override Design
- [x] DATABASE_OVERRIDE.md specification
- [x] ROLE_STANDARDS.md best practices
- [x] SCD_DEMO_ANALYSIS.md Q&A answers
- [x] Standard variable patterns documented
- [x] Conversion examples created

## ✅ Completed (Phase 2)

### Git Integration
- [x] Database schema updates (git metadata columns)
- [x] API Integration management:
  - [x] List Git API integrations
  - [x] Validate integrations
  - [x] Create integrations from UI
- [x] Git Repository operations:
  - [x] Create Snowflake Git Repository objects
  - [x] Read manifests from Git
  - [x] Fetch files from repositories
  - [x] Monorepo support
- [x] Version comparison and upgrade detection:
  - [x] Semantic version comparison
  - [x] Commit hash tracking
  - [x] Update detection UI
- [x] Install from Git UI page
- [x] Git installation flow
- [x] Upgrade from Git flow
- [x] Settings page Git integration section
- [x] Comprehensive Git documentation
- [x] Multi-provider support (GitHub, GitLab, Bitbucket, Azure DevOps)

### Bug Fixes and Improvements
- [x] Duplicate demo handling and cleanup
- [x] Force remove feature
- [x] AGENT syntax corrections
- [x] Installation UI improvements
- [x] SQL execution visibility
- [x] Error tracking and reporting

## 📋 Pending (Phase 3)

### Variable Override Feature **[NEW - HIGH PRIORITY]**
- [ ] Implement database/warehouse/role override UI:
  - [ ] Add override form in show_upload_demo()
  - [ ] Allow customers to override {{DATABASE}}, {{WAREHOUSE}}, {{ROLE}}
  - [ ] Preview replacement values before install
- [ ] Implement variable replacement logic:
  - [ ] Create replace_variables() function
  - [ ] Replace {{VARIABLE}} placeholders in setup scripts
  - [ ] Support standard variables: DATABASE, WAREHOUSE, ROLE, SCHEMA
- [ ] Update manifest schema:
  - [ ] Add `defaults` section for default values
  - [ ] Add `overridable` section to control which values can be overridden
  - [ ] Document variable syntax in schema README
- [ ] Test with scd-demo:
  - [ ] Convert scd-demo using pattern (see examples/scd-demo-converted/)
  - [ ] Test with default values
  - [ ] Test with custom values
  - [ ] Test multiple installations with different names
- [ ] Update documentation:
  - [ ] Add DATABASE_OVERRIDE.md to conversion guide
  - [ ] Add ROLE_STANDARDS.md to best practices
  - [ ] Update CONVERSION_GUIDE.md with variable examples

### Testing
- [ ] Test with first local demo (user's demo #1)
- [ ] Test with scd-demo (already converted as example)
- [ ] Test with second local demo (user's demo #2)
- [ ] Validate manifest validation logic with edge cases
- [ ] Test data file loading from manifest
- [ ] Test with large demos (>100MB)
- [ ] Test concurrent installations
- [ ] Test installation failure recovery

### Telemetry and Usage Tracking **[PRIORITY]**
- [ ] Implement telemetry collection in Streamlit app:
  - [ ] Capture demo_installed events
  - [ ] Capture demo_uninstalled events
  - [ ] Capture demo_updated events
  - [ ] Capture demo_accessed events
- [ ] Create telemetry reporting mechanism:
  - [ ] Define target Snowflake demo account connection
  - [ ] Create secure connection method (API integration or secret)
  - [ ] Build stored procedure to send telemetry data
  - [ ] Schedule automatic telemetry sync (daily/weekly)
- [ ] Create telemetry dashboard:
  - [ ] Most popular demos
  - [ ] Installation success rates
  - [ ] Demo usage patterns
  - [ ] Customer accounts using demos
- [ ] Privacy controls:
  - [ ] Option to disable telemetry per account
  - [ ] Anonymize sensitive data
  - [ ] Clear documentation on what's collected

### Private Repository Support (Phase 3)
- [ ] Authentication with Snowflake Secrets
- [ ] SSH key support
- [ ] Personal Access Tokens (PAT)
- [ ] OAuth integration
- [ ] Deploy key support

### Enhanced Features
- [ ] Demo catalog/marketplace:
  - [ ] Browse available demos from Git sources
  - [ ] Search and filter demos
  - [ ] Demo ratings and reviews
- [ ] Version management:
  - [ ] Upgrade existing demos to newer versions
  - [ ] Rollback to previous versions
  - [ ] Track version history
- [ ] Data file loading improvements:
  - [ ] Auto-load data files from manifest
  - [ ] Support for multiple file formats (JSON, Parquet)
  - [ ] Data validation after loading
- [ ] Streamlit app deployment:
  - [ ] Auto-deploy Streamlit apps from manifest
  - [ ] Handle environment.yml dependencies
  - [ ] Verify app accessibility
- [ ] Notebook support:
  - [ ] Upload notebooks to stages
  - [ ] Create notebook objects in Snowflake
- [ ] Demo dependencies:
  - [ ] Define demo prerequisites
  - [ ] Auto-install dependent demos
  - [ ] Dependency graph visualization

### Customer Experience
- [ ] Customer setup documentation
- [ ] Video tutorial for customers
- [ ] Demo request workflow
- [ ] Feedback collection mechanism
- [ ] Demo usage reports for customers

### Deployment & Operations
- [ ] Automated testing suite
- [ ] CI/CD pipeline for Snowpack updates
- [ ] Monitoring and alerting
- [ ] Backup and recovery procedures
- [ ] Multi-region deployment support

## 🚧 In Progress

- [ ] Testing with user's two local demos (waiting for user to provide demos)

## 🎯 High Priority Next Steps

1. **Test with User's Local Demos**
   - User mentioned they have two local demos ready
   - Need to convert them using the conversion guide
   - Create manifests for each
   - Test installation via Snowpack
   - Document any issues or improvements needed

2. **Telemetry Reporting to Snowflake Account**
   - User explicitly requested this feature
   - Need to determine target Snowflake demo account
   - Design secure data transmission method
   - Implement in Snowpack app
   - Test and validate data collection

3. **Git Integration**
   - Now that local upload works, add Git support
   - Start with public GitHub repos (simplest)
   - Then add private repo support
   - Support multiple Git sources

4. **Customer Setup Documentation**
   - Create customer-facing quick start
   - Video walkthrough
   - Common troubleshooting for customers

## 💡 Future Ideas (Phase 3+)

- [ ] Demo templates generator (wizard to create manifest)
- [ ] A/B testing framework for demos
- [ ] Customer feedback collection
- [ ] Demo performance metrics
- [ ] Automated demo testing
- [ ] Demo health checks
- [ ] Cost tracking per demo
- [ ] Resource usage alerts
- [ ] Demo marketplace with ratings
- [ ] Social features (comments, sharing)
- [ ] Integration with Snowflake Partner Connect
- [ ] White-label version for partners

## 📊 Metrics to Track

### Snowpack Adoption
- Number of SE accounts with Snowpack deployed
- Number of demos converted to new format
- Number of demos in the catalog

### Customer Usage
- Number of customer accounts using Snowpack
- Total demo installations
- Most popular demos
- Average demo lifetime
- Installation success rate

### Quality Metrics
- Installation errors and failures
- Average installation time
- Demo uninstall rate
- Customer feedback scores

## 🔄 Iteration Plan

### Sprint 1 - Foundation ✅ COMPLETE
- Core infrastructure
- Local upload support
- Example demo
- Documentation

### Sprint 2 - Git Integration ✅ COMPLETE
- GitHub/GitLab/Bitbucket integration
- Multi-source support
- Version tracking and upgrades
- Enhanced UI
- Bug fixes and improvements

### Sprint 3 (Current) - Testing & Telemetry
- Test with user's demos
- Implement telemetry reporting
- Variable override feature
- Customer documentation

### Sprint 4 (Next) - Polish & Scale
- Demo catalog
- Advanced features
- Performance optimization
- Multi-region deployment

## 📝 Notes

### User Requirements
- ✅ Replace zip files/GitHub downloads with easier solution
- ✅ Support demos from multiple Git sources
- ✅ Start with local demos (zip upload)
- ✅ Add Git integration later
- ⏳ Test with two local demos (waiting for user)
- ⏳ Report demo actions back to Snowflake account (telemetry)

### Technical Decisions
- ✅ Use Snowflake Native Apps Framework: **NO** (too heavyweight for internal SE demos)
- ✅ Use Git Repository Integration: **YES** (GA feature, well-suited)
- ✅ Use manifest-driven deployment: **YES** (inspired by Native Apps)
- ✅ Start with local upload, add Git later: **YES** (phased approach)

### Open Questions
- What is the target Snowflake demo account for telemetry reporting?
- What authentication method for telemetry reporting? (API key, secret, OAuth?)
- Should telemetry be opt-in or opt-out for customers?
- How frequently should telemetry sync? (real-time, hourly, daily?)
- Should we support demo versioning with semantic versioning?

## 🎬 Next Action

**Ready for user to provide their two local demos for testing!**

The Snowpack is now fully functional for local zip uploads. The next step is:

1. User provides their two local demos
2. We create manifests for them (using conversion guide)
3. We test installation via Snowpack
4. We identify any improvements needed
5. We implement telemetry reporting to Snowflake account
6. We add Git integration

Once testing is complete and telemetry is implemented, we can move to Phase 2 with Git integration.
