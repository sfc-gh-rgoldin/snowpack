"""Add demo page for Snowpack - Git and ZIP upload."""

import zipfile
import yaml
import streamlit as st
from config import METADATA_TABLE
from core.privileges import display_privilege_check
from manifest.parser import parse_manifest
from manifest.validator import validate_manifest_comprehensive
from manifest.preview import generate_installation_preview, build_hierarchy
from git.integration import (
    list_git_api_integrations,
    validate_api_integration,
    create_git_api_integration,
    create_snowflake_git_repo,
    read_manifest_from_git,
    check_for_demo_updates,
)
from installer.zip_installer import install_demo_from_zip
from installer.git_installer import install_demo_from_git


def show_add_demo(session):
    """Combined page for adding demos - Git or Upload."""
    st.title("➕ Add Demo")
    
    tab1, tab2 = st.tabs(["🔗 Install from Git", "📤 Upload ZIP"])
    
    with tab1:
        _show_install_from_git_tab(session)
    
    with tab2:
        _show_upload_demo_tab(session)


def _show_install_from_git_tab(session):
    """Install demo from Git repository (tab content)."""
    st.markdown("""
    ### Install Demo from Git Repository
    
    Install a demo directly from a Git repository (GitHub, GitLab, Bitbucket, etc.)
    """)
    
    # Git Repository Input Section
    st.markdown("### 📡 Git Repository")
    
    repo_url = st.text_input(
        "Repository URL",
        placeholder="https://github.com/username/repo.git",
        help="Enter the HTTPS URL of the Git repository"
    )
    
    col1, col2 = st.columns(2)
    with col1:
        branch = st.text_input("Branch", value="main", help="Git branch to install from")
    
    with col2:
        repo_path = st.text_input(
            "Repository Path (optional)",
            placeholder="demos/my-demo",
            help="Path within repo for monorepos (leave empty if demo is at root)"
        )
    
    # Validate URL format
    if repo_url and not repo_url.startswith('https://'):
        st.error("❌ Repository URL must start with https://")
        repo_url = None
    
    st.markdown("---")
    
    # API Integration Section
    st.markdown("### 🔐 API Integration")
    
    git_integrations = list_git_api_integrations(session)
    
    selected_integration = None
    
    if git_integrations:
        st.success(f"✅ Found {len(git_integrations)} Git API integration(s)")
        
        integration_names = [gi['name'] for gi in git_integrations]
        selected_integration = st.selectbox(
            "Select API Integration",
            integration_names,
            help="Choose an existing API integration for Git access"
        )
        
        if selected_integration:
            integration_info = next((gi for gi in git_integrations if gi['name'] == selected_integration), None)
            if integration_info:
                col1, col2 = st.columns(2)
                col1.metric("Status", "Enabled" if integration_info['enabled'] else "Disabled")
                col2.metric("Created", integration_info.get('created_on', 'N/A'))
                
                if repo_url:
                    is_valid, message = validate_api_integration(session, selected_integration, repo_url)
                    if is_valid:
                        st.success(f"✅ {message}")
                    else:
                        st.error(f"❌ {message}")
    else:
        st.warning("⚠️ No Git API integrations found")
        st.markdown("""
        **To install from Git, you need a Git API Integration.**
        
        Expand the "➕ Create New API Integration" section below to create one.
        """)
    
    # Create New Integration Expander
    with st.expander("➕ Create New API Integration"):
        st.markdown("### 🔐 Privilege Check")
        
        can_create = display_privilege_check(session, 'git_integration_create', 'create Git API integrations')
        
        if can_create:
            st.markdown("---")
            st.markdown("### Create Integration")
            
            new_integration_name = st.text_input(
                "Integration Name",
                placeholder="MY_GIT_INTEGRATION",
                help="Name for the new API integration"
            )
            
            allowed_prefixes_text = st.text_area(
                "Allowed URL Prefixes (one per line)",
                placeholder="https://github.com/myorg/\nhttps://gitlab.com/mygroup/",
                help="Git URL prefixes that this integration can access"
            )
            
            integration_comment = st.text_input(
                "Comment (optional)",
                placeholder="Git integration for public demos"
            )
            
            if st.button("Create API Integration", type="secondary"):
                if not new_integration_name:
                    st.error("Please enter an integration name")
                elif not allowed_prefixes_text:
                    st.error("Please enter at least one allowed URL prefix")
                else:
                    prefixes = [p.strip() for p in allowed_prefixes_text.split('\n') if p.strip()]
                    
                    success, message = create_git_api_integration(
                        session,
                        new_integration_name,
                        prefixes,
                        integration_comment
                    )
                    
                    if success:
                        st.success(f"✅ {message}")
                        st.info("Refreshing page...")
                        st.rerun()
                    else:
                        st.error(f"❌ {message}")
    
    st.markdown("---")
    
    # Preview Section
    st.markdown("### 👀 Preview Demo")
    
    if st.button("🔍 Preview Demo from Git", disabled=not (repo_url and selected_integration)):
        _preview_demo_from_git(session, repo_url, branch, repo_path, selected_integration)
    
    # Installation Section
    if st.session_state.get('git_preview_manifest'):
        st.markdown("---")
        st.markdown("### 🚀 Install Demo")
        
        manifest = st.session_state['git_preview_manifest']
        st.info(f"Ready to install: **{manifest['metadata']['name']}** v{manifest['metadata']['version']}")
        
        st.markdown("### 🔐 Privilege Check")
        can_install = display_privilege_check(session, 'demo_install_git', 'install demos from Git')
        
        if can_install:
            if st.button("🚀 Install Demo from Git", type="primary", use_container_width=True):
                success = install_demo_from_git(
                    session,
                    st.session_state['git_preview_repo_url'],
                    st.session_state['git_preview_branch'],
                    st.session_state['git_preview_integration'],
                    st.session_state['git_preview_repo_path'] or None,
                    manifest
                )
                
                if success:
                    st.success("🎉 Demo installed successfully!")
                    st.balloons()
                    
                    del st.session_state['git_preview_manifest']
                    del st.session_state['git_preview_repo_url']
                    del st.session_state['git_preview_branch']
                    del st.session_state['git_preview_integration']
                    del st.session_state['git_preview_repo_path']
                    
                    if st.button("Go to Installed Demos"):
                        st.session_state['page'] = 'installed'
                        st.rerun()


def _preview_demo_from_git(session, repo_url, branch, repo_path, selected_integration):
    """Preview a demo from Git repository."""
    import re
    
    with st.spinner("Fetching demo information..."):
        temp_demo_id = re.sub(r'[^a-z0-9-]', '-', repo_url.split('/')[-1].lower().replace('.git', ''))
        
        git_repo_name, error = create_snowflake_git_repo(
            session,
            repo_url,
            branch,
            selected_integration,
            f"preview_{temp_demo_id}"
        )
        
        if error:
            st.error(f"❌ {error}")
            return
        
        try:
            manifest = read_manifest_from_git(session, git_repo_name, branch, repo_path or None)
            
            if not manifest:
                st.error("❌ Could not read demo_manifest.yml from repository")
                return
            
            st.success("✅ Demo manifest loaded successfully!")
            
            with st.spinner("Validating manifest..."):
                validation_result = validate_manifest_comprehensive(manifest, session, context=None)
            
            score = validation_result['score']
            
            if validation_result['errors']:
                st.error(f"❌ Manifest has {len(validation_result['errors'])} error(s)")
                with st.expander("View validation errors", expanded=True):
                    for err in validation_result['errors']:
                        st.error(f"**[{err['section']}]** {err['message']}")
                        if err.get('suggestion'):
                            st.info(f"💡 {err['suggestion']}")
            elif validation_result['warnings']:
                st.warning(f"⚠️ Manifest has {len(validation_result['warnings'])} warning(s)")
                with st.expander("View warnings"):
                    for warn in validation_result['warnings']:
                        st.warning(f"**[{warn['section']}]** {warn['message']}")
            else:
                st.success(f"✅ Validation passed (score: {score}/100)")
            
            # Display demo information
            st.markdown("#### Demo Information")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Name", manifest['metadata']['name'])
                st.metric("Version", manifest['metadata']['version'])
            with col2:
                st.metric("Demo ID", manifest['metadata']['demo_id'])
                st.metric("Category", manifest['metadata']['category'])
            with col3:
                st.metric("Author", manifest['metadata']['author'])
                est_time = manifest['metadata'].get('estimated_install_time_minutes', '?')
                st.metric("Est. Install Time", f"{est_time} min")
            
            st.markdown("**Description:**")
            st.write(manifest['metadata']['description'])
            
            # Check if already installed
            demo_id = manifest['metadata']['demo_id']
            try:
                demo_id_escaped = demo_id.replace("'", "''")
                check_sql = f"SELECT COUNT(*) as cnt FROM {METADATA_TABLE} WHERE demo_id = '{demo_id_escaped}'"
                count_result = session.sql(check_sql).collect()
                already_exists = count_result[0]['CNT'] > 0 if count_result else False
                
                if already_exists:
                    st.warning(f"⚠️ Demo '{demo_id}' is already installed")
                    
                    comparison, update_error = check_for_demo_updates(session, demo_id)
                    if not update_error and comparison:
                        if comparison['needs_upgrade']:
                            st.info(f"🔄 Update available: {comparison['reason']}")
                        else:
                            st.info(f"✅ {comparison['reason']}")
            except:
                pass
            
            with st.expander("🏗️ Resources to be Created"):
                reqs = manifest.get('requirements', {})
                
                if reqs.get('databases'):
                    st.write("**Databases:**")
                    for db in reqs['databases']:
                        st.write(f"  • {db['name']}")
                
                if reqs.get('schemas'):
                    st.write("**Schemas:**")
                    for schema in reqs['schemas']:
                        st.write(f"  • {schema['database']}.{schema['name']}")
                
                if reqs.get('warehouses'):
                    st.write("**Warehouses:**")
                    for wh in reqs['warehouses']:
                        st.write(f"  • {wh['name']} ({wh['size']})")
                
                if reqs.get('stages'):
                    st.write("**Stages:**")
                    for stage in reqs['stages']:
                        st.write(f"  • {stage['database']}.{stage['schema']}.{stage['name']}")
            
            # Store manifest for installation
            st.session_state['git_preview_manifest'] = manifest
            st.session_state['git_preview_repo_url'] = repo_url
            st.session_state['git_preview_branch'] = branch
            st.session_state['git_preview_integration'] = selected_integration
            st.session_state['git_preview_repo_path'] = repo_path
        
        finally:
            try:
                session.sql(f"DROP GIT REPOSITORY IF EXISTS {git_repo_name}").collect()
            except:
                pass


def _show_upload_demo_tab(session):
    """Upload and install demo from zip file (tab content)."""
    st.markdown("""
    ### Upload a Demo Package
    
    Upload a `.zip` file containing:
    - `demo_manifest.yml` (required)
    - Setup scripts
    - Data files
    - Streamlit app files
    """)
    
    uploaded_file = st.file_uploader(
        "Choose a demo zip file",
        type=['zip'],
        help="Upload a zip file containing demo_manifest.yml and all demo files"
    )
    
    if uploaded_file:
        st.success(f"📦 File uploaded: {uploaded_file.name} ({uploaded_file.size:,} bytes)")
        
        with zipfile.ZipFile(uploaded_file, 'r') as zip_ref:
            file_list = zip_ref.namelist()
            
            st.write(f"📋 Files in package: {len(file_list)}")
            
            with st.expander("View file list"):
                for file in file_list:
                    st.text(f"  {file}")
            
            if 'demo_manifest.yml' not in file_list:
                st.error("❌ Missing demo_manifest.yml in root of zip file")
                return
            
            manifest_content = zip_ref.read('demo_manifest.yml').decode('utf-8')
            manifest = parse_manifest(manifest_content)
            
            if not manifest:
                return
            
            with st.spinner("Validating manifest..."):
                validation_result = validate_manifest_comprehensive(manifest, session, context=None)
            
            score = validation_result['score']
            if score >= 95:
                score_emoji = "🟢"
            elif score >= 80:
                score_emoji = "🟡"
            else:
                score_emoji = "🔴"
            
            col1, col2, col3 = st.columns(3)
            col1.metric("Validation Score", f"{score_emoji} {score}/100")
            col2.metric("❌ Errors", validation_result['stats']['errors'])
            col3.metric("⚠️ Warnings", validation_result['stats']['warnings'])
            
            if validation_result['errors']:
                st.error("❌ Manifest validation failed:")
                with st.expander(f"View {len(validation_result['errors'])} error(s)", expanded=True):
                    for err in validation_result['errors']:
                        st.error(f"**[{err['section']}]** {err['message']}")
                        if err.get('suggestion'):
                            st.info(f"💡 {err['suggestion']}")
                return
            
            if validation_result['warnings']:
                with st.expander(f"⚠️ {len(validation_result['warnings'])} warning(s)", expanded=False):
                    for warn in validation_result['warnings']:
                        st.warning(f"**[{warn['section']}]** {warn['message']}")
            
            st.success("✅ Manifest is valid")
            
            st.markdown("### Demo Information")
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Name", manifest['metadata']['name'])
                st.metric("Version", manifest['metadata']['version'])
                st.metric("Category", manifest['metadata']['category'])
            
            with col2:
                st.metric("Demo ID", manifest['metadata']['demo_id'])
                st.metric("Author", manifest['metadata']['author'])
                est_time = manifest['metadata'].get('estimated_install_time_minutes', '?')
                st.metric("Est. Install Time", f"{est_time} min")
            
            st.markdown("### Description")
            st.write(manifest['metadata']['description'])
            
            with st.expander("📋 View Full Manifest"):
                st.code(yaml.dump(manifest, default_flow_style=False), language='yaml')
            
            # Generate installation preview
            setup_sql_content = None
            setup_script_path = manifest.get('artifacts', {}).get('setup_script', 'scripts/setup.sql')
            try:
                if setup_script_path in file_list:
                    setup_sql_content = zip_ref.read(setup_script_path).decode('utf-8')
            except Exception as e:
                st.warning(f"Could not read setup.sql for preview: {str(e)}")
            
            preview_data = generate_installation_preview(manifest, setup_sql_content)
            demo_id = manifest['metadata']['demo_id']
            
            # Preview and install
            if not st.session_state.get(f'zip_preview_shown_{demo_id}', False):
                st.markdown("---")
                if st.button("🔍 Preview Installation", type="secondary", use_container_width=True, key=f"zip_preview_btn_{demo_id}"):
                    st.session_state[f'zip_preview_shown_{demo_id}'] = True
                    st.rerun()
            else:
                _render_zip_preview(session, manifest, preview_data, demo_id, uploaded_file)


def _render_zip_preview(session, manifest, preview_data, demo_id, uploaded_file):
    """Render the ZIP installation preview."""
    st.markdown("---")
    st.markdown(f"## 🔍 Installation Preview: {manifest['metadata']['name']}")
    
    col_total, col_time, col_version = st.columns(3)
    with col_total:
        st.metric("Total Objects", preview_data['summary']['total_objects'])
    with col_time:
        st.metric("Est. Time", f"~{preview_data['summary']['estimated_time']} min")
    with col_version:
        st.metric("Version", manifest['metadata'].get('version', '1.0.0'))
    
    st.markdown("---")
    
    hierarchy = build_hierarchy(preview_data)
    
    # Render preview sections (simplified)
    _render_security_preview(preview_data)
    _render_warehouses_preview(preview_data)
    _render_databases_preview(preview_data, hierarchy)
    
    st.markdown("---")
    st.markdown("### 🔐 Privilege Check")
    
    can_install = display_privilege_check(session, 'demo_install_zip', 'install demos from ZIP files')
    
    if can_install:
        col_install, col_cancel = st.columns([1, 3])
        with col_install:
            if st.button("✅ Confirm Installation", type="primary", use_container_width=True, key=f"zip_install_{demo_id}"):
                uploaded_file.seek(0)
                if install_demo_from_zip(session, uploaded_file, manifest):
                    st.success("🎉 Demo installed successfully!")
                    st.balloons()
                    st.session_state[f'zip_preview_shown_{demo_id}'] = False
                    
                    if st.button("Go to Installed Demos"):
                        st.session_state['page'] = 'browser'
                        st.rerun()
        with col_cancel:
            if st.button("❌ Cancel", use_container_width=True, key=f"zip_cancel_{demo_id}"):
                st.session_state[f'zip_preview_shown_{demo_id}'] = False
                st.rerun()


def _render_security_preview(preview_data):
    """Render security section in preview."""
    roles = preview_data['security']['roles']
    users = preview_data['security']['users']
    grants = preview_data['security']['grants']
    
    with st.container(border=True):
        st.markdown("#### 🔐 Security & Access")
        if not roles and not users and not grants:
            st.caption("_No security objects will be installed._")
        else:
            if roles:
                st.markdown(f"**👤 Roles** ({len(roles)})")
            if users:
                st.markdown(f"**👥 Users** ({len(users)})")
            if grants:
                st.markdown(f"**🔑 Grants** ({len(grants)})")


def _render_warehouses_preview(preview_data):
    """Render warehouses section in preview."""
    warehouses = preview_data['infrastructure']['warehouses']
    with st.container(border=True):
        st.markdown("#### 🏭 Warehouses")
        if not warehouses:
            st.caption("_No warehouses will be installed._")
        else:
            for wh in warehouses:
                st.write(f"🏭 {wh['name']} ({wh.get('size', 'N/A')})")


def _render_databases_preview(preview_data, hierarchy):
    """Render databases section in preview."""
    dbs = preview_data['infrastructure']['databases']
    
    with st.container(border=True):
        st.markdown("#### 📁 Databases")
        if not dbs:
            st.caption("_No databases will be installed._")
        else:
            for db in dbs:
                st.write(f"📁 {db['name']}")

