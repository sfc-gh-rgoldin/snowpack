"""
Snowpack - Main Entry Point

A Streamlit application for managing Snowflake demos.
This is the main entry point that handles routing and page navigation.

Module structure:
- config.py: Configuration constants
- session.py: Snowpark session management
- core/: Core functionality (privileges, infrastructure, logging)
- manifest/: Manifest parsing, validation, preview generation
- git/: Git integration functions
- installer/: Demo installation and management
- pages/: UI pages
"""

import sys
import os

# Add app directory to path for absolute imports
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import streamlit as st

# Configure page
st.set_page_config(
    page_title="Snowflake Snowpack",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Import session management
from session import get_session

# Import core functionality
from core.privileges import check_required_privileges
from core.infrastructure import init_metadata_infrastructure

# Import pages
from pages.installed_demos import show_installed_demos
from pages.demo_browser import show_demo_browser
from pages.demo_preview import show_demo_preview_page
from pages.add_demo import show_add_demo
from pages.validate_manifest import show_validate_manifest
from pages.settings import show_settings


def main():
    """Main application entry point."""
    # Initialize session
    session, running_in_sis = get_session()
    
    # Initialize page state
    if 'page' not in st.session_state:
        st.session_state['page'] = 'installed'
    
    # Render sidebar
    _render_sidebar(session)
    
    # Initialize infrastructure
    if not init_metadata_infrastructure(session):
        st.error("Failed to initialize metadata infrastructure")
        return
    
    # Route to the appropriate page
    page = st.session_state['page']
    
    if page == 'installed':
        show_installed_demos(session)
    elif page == 'browser':
        show_demo_browser(session, running_in_sis)
    elif page == 'preview':
        show_demo_preview_page(session)
    elif page == 'add_demo':
        show_add_demo(session)
    elif page == 'validate':
        show_validate_manifest(session)
    elif page == 'settings':
        show_settings(session)


def _render_sidebar(session):
    """Render the application sidebar."""
    with st.sidebar:
        st.title("🎯 Snowpack")
        st.markdown("---")
        
        # Navigation buttons
        if st.button("🎯 Installed Demos", use_container_width=True):
            st.session_state['page'] = 'installed'
        
        if st.button("📦 Available Demos", use_container_width=True):
            st.session_state['page'] = 'browser'
        
        if st.button("➕ Add Demo", use_container_width=True):
            st.session_state['page'] = 'add_demo'
        
        if st.button("🔍 Validate Manifest", use_container_width=True):
            st.session_state['page'] = 'validate'
        
        if st.button("⚙️ Settings", use_container_width=True):
            st.session_state['page'] = 'settings'
        
        st.markdown("---")
        
        # Access level display
        st.markdown("### 🔐 Your Access")
        current_role = session.get_current_role()
        st.caption(f"**User:** {session.get_current_user()}")
        st.caption(f"**Role:** {current_role}")
        
        # Check privilege levels
        has_install, _, _, _ = check_required_privileges(session, 'demo_install_zip')
        has_git, _, _, _ = check_required_privileges(session, 'git_integration_use')
        has_create_integration, _, _, _ = check_required_privileges(session, 'git_integration_create')
        
        if has_create_integration:
            st.success("✅ Full Access")
            st.caption("Can install & manage everything")
        elif has_install and has_git:
            st.info("✅ Installer")
            st.caption("Can install from Git & ZIP")
        elif has_install:
            st.info("✅ ZIP Installer")
            st.caption("Can install from ZIP only")
        else:
            st.warning("👁️ Viewer")
            st.caption("View-only access")
        
        # Privilege check expander
        with st.expander("🔍 Check Privileges", expanded=False):
            if st.button("Run Full Privilege Check", use_container_width=True):
                st.session_state['show_privilege_details'] = True
                st.rerun()


if __name__ == "__main__":
    main()
