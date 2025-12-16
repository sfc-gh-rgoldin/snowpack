"""Settings page for Snowpack."""

import streamlit as st
from config import METADATA_DB, METADATA_SCHEMA, METADATA_TABLE, STAGING_AREA
from core.privileges import check_required_privileges, display_privilege_check
from core.infrastructure import init_metadata_infrastructure
from git.integration import list_git_api_integrations, validate_api_integration


def show_settings(session):
    """Settings page."""
    st.title("⚙️ Settings")
    
    st.markdown("### 🔐 Privilege Diagnostics")
    
    with st.expander("Run Full Privilege Check", expanded=st.session_state.get('show_privilege_details', False)):
        st.markdown("Check what operations your current role can perform:")
        
        current_role = session.get_current_role()
        st.info(f"**Current Role:** `{current_role}`")
        
        operations = [
            ('demo_install_zip', 'Install Demos from ZIP'),
            ('demo_install_git', 'Install Demos from Git'),
            ('git_integration_create', 'Create Git Integrations'),
            ('git_integration_use', 'Use Git Integrations'),
            ('infrastructure', 'Initialize Infrastructure')
        ]
        
        for op_type, op_name in operations:
            with st.container():
                st.markdown(f"#### {op_name}")
                display_privilege_check(session, op_type, op_name)
                st.markdown("---")
        
        if st.session_state.get('show_privilege_details'):
            st.session_state['show_privilege_details'] = False
    
    st.markdown("### Metadata Configuration")
    st.info(f"""
    - **Metadata Database:** `{METADATA_DB}`
    - **Metadata Schema:** `{METADATA_SCHEMA}`
    - **Metadata Table:** `{METADATA_TABLE}`
    - **Staging Area:** `{STAGING_AREA}`
    """)
    
    if st.button("🔄 Reinitialize Infrastructure"):
        with st.spinner("Reinitializing..."):
            if init_metadata_infrastructure(session):
                st.success("✅ Infrastructure reinitialized")
    
    st.markdown("### 🔗 Git Integration")
    
    git_integrations = list_git_api_integrations(session)
    
    if git_integrations:
        st.success(f"✅ Found {len(git_integrations)} Git API integration(s)")
        
        for integration in git_integrations:
            with st.expander(f"📦 {integration['name']}"):
                col1, col2 = st.columns(2)
                col1.metric("Status", "✅ Enabled" if integration['enabled'] else "❌ Disabled")
                col2.metric("Created", integration.get('created_on', 'N/A'))
                
                if st.button(f"Test {integration['name']}", key=f"test_{integration['name']}"):
                    test_url = "https://github.com/snowflakedb/snowflake-connector-python.git"
                    is_valid, message = validate_api_integration(session, integration['name'], test_url)
                    if is_valid:
                        st.success(f"✅ Integration is working")
                    else:
                        st.warning(f"⚠️ {message}")
    else:
        st.warning("⚠️ No Git API integrations found")
        st.info("""
        To use Git integration, you need to create a Git API integration.
        
        Go to **Add Demo** → **Install from Git** tab and use the "Create New API Integration" form.
        """)
    
    if st.button("🔄 Refresh Integrations"):
        st.rerun()
    
    st.markdown("### 📚 Documentation")
    st.markdown("""
    **Git Integration Resources:**
    - [Snowflake Git Repository Documentation](https://docs.snowflake.com/en/developer-guide/git/git-overview)
    - [API Integration Documentation](https://docs.snowflake.com/en/sql-reference/sql/create-api-integration)
    
    **Supported Git Providers:**
    - GitHub (public repositories)
    - GitLab (public repositories)
    - Bitbucket (public repositories)
    - Azure DevOps (public repositories)
    """)
    
    st.markdown("### Telemetry")
    st.info("📊 Usage telemetry tracking coming soon!")

