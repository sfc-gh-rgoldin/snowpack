"""Demo browser page for Snowpack."""

import streamlit as st
from config import METADATA_TABLE
from installer.demo_discovery import get_available_demos
from installer.directory_installer import install_demo_from_directory


def show_demo_browser(session, running_in_sis):
    """Display available demos."""
    st.title("📦 Available Demos")
    st.markdown(f"**Looking in:** `@SNOWPACK.STAGING.DEMOS` stage and `demos/` local directory")
    
    available_demos = get_available_demos(session)
    
    if not available_demos:
        st.info(f"No demos found in {'@demos stage' if running_in_sis else 'demos/ directory'}")
    else:
        try:
            installed_demo_ids = [demo['DEMO_ID'] for demo in session.sql(f"SELECT demo_id FROM {METADATA_TABLE}").collect()]
        except:
            installed_demo_ids = []
        
        for demo_info in available_demos:
            manifest = demo_info['manifest']
            demo_id = manifest['metadata']['demo_id']
            is_installed = demo_id in installed_demo_ids
            source = demo_info['source']
            location_badge = "📦 Stage" if source == 'stage' else "💻 Local"
            
            with st.container():
                col1, col2, col3 = st.columns([4, 1, 1])
                
                col1.markdown(f"### {manifest['metadata']['name']} {location_badge}")
                col1.caption(f"ID: `{demo_id}` | Category: {manifest['metadata']['category']}")
                col1.caption(f"📝 {manifest['metadata']['description']}")
                
                col2.metric("Version", manifest['metadata']['version'])
                col2.caption(f"By: {manifest['metadata']['author']}")
                
                with col3:
                    if is_installed:
                        st.success("✅ Installed")
                    else:
                        # Check for duplicate before allowing install
                        try:
                            demo_id_escaped = demo_id.replace("'", "''")
                            check_sql = f"SELECT COUNT(*) as cnt FROM {METADATA_TABLE} WHERE demo_id = '{demo_id_escaped}'"
                            count_result = session.sql(check_sql).collect()
                            already_exists = count_result[0]['CNT'] > 0 if count_result else False
                        except:
                            already_exists = False
                        
                        if already_exists:
                            st.warning("⚠️ Already Installed")
                            st.caption("Use Force Remove if entry is stale")
                        else:
                            # Preview Installation button
                            if st.button("🔍 Preview", key=f"preview_{demo_id}"):
                                st.session_state['preview_demo_info'] = demo_info
                                if 'preview_data' in st.session_state:
                                    del st.session_state['preview_data']
                                st.session_state['page'] = 'preview'
                                st.rerun()
                
                st.divider()
                
                # Legacy installation flow
                if st.session_state.get(f'installing_{demo_id}', False):
                    if not st.session_state.get(f'install_complete_{demo_id}', False):
                        install_result = install_demo_from_directory(session, demo_info)
                        st.session_state[f'install_result_{demo_id}'] = install_result
                        st.session_state[f'install_complete_{demo_id}'] = True
                    else:
                        install_result = st.session_state.get(f'install_result_{demo_id}', False)
                    
                    if install_result:
                        if st.button("✅ Close & Refresh", key=f"close_install_{demo_id}", type="primary"):
                            st.session_state[f'installing_{demo_id}'] = False
                            st.session_state[f'install_complete_{demo_id}'] = False
                            st.session_state[f'install_result_{demo_id}'] = None
                            st.session_state[f'show_preview_{demo_id}'] = False
                            st.rerun()
                    else:
                        col_retry, col_close = st.columns(2)
                        with col_retry:
                            if st.button("🔄 Retry Installation", key=f"retry_install_{demo_id}"):
                                st.session_state[f'install_complete_{demo_id}'] = False
                                st.session_state[f'install_result_{demo_id}'] = None
                                st.rerun()
                        with col_close:
                            if st.button("❌ Close", key=f"close_install_fail_{demo_id}"):
                                st.session_state[f'installing_{demo_id}'] = False
                                st.session_state[f'install_complete_{demo_id}'] = False
                                st.session_state[f'install_result_{demo_id}'] = None
                                st.session_state[f'show_preview_{demo_id}'] = False
                                st.rerun()
                    
                    st.markdown("---")

