"""Installed demos page for Snowpack."""

import json
import streamlit as st
from config import METADATA_TABLE, STAGING_AREA
from core.logging import log_action
from git.integration import check_for_demo_updates
from installer.uninstaller import uninstall_demo
from installer.git_installer import upgrade_demo_from_git


def clean_duplicate_demo_entries(session):
    """Remove duplicate demo entries, keeping only the most recent installation."""
    try:
        # Ensure we have an active warehouse
        try:
            session.sql("USE WAREHOUSE COMPUTE_WH").collect()
        except:
            try:
                warehouses = session.sql("SHOW WAREHOUSES").collect()
                if warehouses:
                    first_wh = warehouses[0]['name']
                    session.sql(f"USE WAREHOUSE {first_wh}").collect()
            except:
                pass
        
        # Find duplicates
        duplicates_sql = f"""
            SELECT demo_id, COUNT(*) as cnt
            FROM {METADATA_TABLE}
            GROUP BY demo_id
            HAVING COUNT(*) > 1
        """
        duplicates = session.sql(duplicates_sql).collect()
        
        if duplicates:
            st.warning(f"⚠️ Found {len(duplicates)} demo(s) with duplicate entries. Cleaning up...")
            
            for dup in duplicates:
                demo_id = dup['DEMO_ID']
                delete_sql = f"""
                    DELETE FROM {METADATA_TABLE}
                    WHERE demo_id = '{demo_id.replace("'", "''")}'
                    AND installed_date NOT IN (
                        SELECT MAX(installed_date)
                        FROM {METADATA_TABLE}
                        WHERE demo_id = '{demo_id.replace("'", "''")}'
                    )
                """
                session.sql(delete_sql).collect()
                st.success(f"✅ Cleaned up duplicate entries for: {demo_id}")
            
            st.info("Refreshing page...")
            st.rerun()
    except Exception as e:
        st.error(f"Failed to clean duplicates: {str(e)}")


def show_installed_demos(session):
    """Show currently installed demos with status and Streamlit app links."""
    st.title("🎯 Installed Demos")
    
    # Clean duplicates first
    clean_duplicate_demo_entries(session)
    
    try:
        demos = session.sql(f"SELECT * FROM {METADATA_TABLE} ORDER BY installed_date DESC").collect()
        
        if not demos:
            st.info("No demos installed yet. Check the Demo Browser to install available demos!")
            return
        
        for demo in demos:
            with st.container():
                col1, col2 = st.columns([4, 1])
                
                with col1:
                    st.markdown(f"### {demo['DEMO_NAME']}")
                    
                    subcol1, subcol2, subcol3, subcol4 = st.columns(4)
                    subcol1.metric("Version", demo['VERSION'])
                    subcol2.metric("Category", demo['CATEGORY'])
                    subcol3.metric("Status", demo['STATUS'])
                    subcol4.metric("Installed", demo['INSTALLED_DATE'].strftime('%Y-%m-%d'))
                    
                    st.caption(f"**ID:** `{demo['DEMO_ID']}` | **Installed by:** {demo['INSTALLED_BY']} | **Source:** {demo['SOURCE_TYPE']}")
                    
                    if demo['STREAMLIT_APP_URL']:
                        st.markdown(f"**📱 Streamlit App:** [Open App]({demo['STREAMLIT_APP_URL']})")
                
                with col2:
                    # Show Check for Updates button for git-sourced demos
                    if demo['SOURCE_TYPE'] in ['GIT', 'GIT_REPO'] and demo.get('GIT_REPO_URL'):
                        if st.button("🔄 Check Updates", key=f"check_updates_{demo['DEMO_ID']}", use_container_width=True):
                            st.session_state[f'checking_updates_{demo["DEMO_ID"]}'] = True
                            st.rerun()
                    
                    if st.button("🗑️ Uninstall", key=f"uninstall_main_{demo['DEMO_ID']}", use_container_width=True):
                        st.session_state[f'show_uninstall_{demo["DEMO_ID"]}'] = True
                    
                    if st.button("⚡ Force Remove", key=f"force_uninstall_{demo['DEMO_ID']}", use_container_width=True, help="Remove from Snowpack without Snowflake cleanup"):
                        st.session_state[f'show_force_uninstall_{demo["DEMO_ID"]}'] = True
                    
                    if st.button("ℹ️ Details", key=f"details_main_{demo['DEMO_ID']}", use_container_width=True):
                        st.session_state[f'show_details_main_{demo["DEMO_ID"]}'] = True
                
                # Show update check results
                if st.session_state.get(f'checking_updates_{demo["DEMO_ID"]}', False):
                    st.markdown("---")
                    st.markdown("#### 🔄 Checking for Updates...")
                    
                    with st.spinner("Checking repository for updates..."):
                        comparison, error = check_for_demo_updates(session, demo['DEMO_ID'])
                    
                    if error:
                        st.error(f"❌ {error}")
                    elif comparison:
                        if comparison['needs_upgrade']:
                            st.success(f"🔄 **Update Available!**")
                            st.write(f"**Reason:** {comparison['reason']}")
                            
                            col_v1, col_v2 = st.columns(2)
                            col_v1.metric("Current Version", comparison['current_version'])
                            col_v2.metric("Latest Version", comparison['latest_version'])
                            
                            col_c1, col_c2 = st.columns(2)
                            col_c1.metric("Current Commit", comparison['current_commit'])
                            col_c2.metric("Latest Commit", comparison['latest_commit'])
                            
                            if st.button("⬆️ Upgrade Now", key=f"upgrade_{demo['DEMO_ID']}", type="primary"):
                                st.session_state[f'show_upgrade_{demo["DEMO_ID"]}'] = True
                                st.session_state[f'checking_updates_{demo["DEMO_ID"]}'] = False
                                st.rerun()
                        else:
                            st.info(f"✅ **Up to Date**")
                            st.write(f"{comparison['reason']}")
                            
                            col_v1, col_v2 = st.columns(2)
                            col_v1.metric("Version", comparison['current_version'])
                            col_v2.metric("Commit", comparison['current_commit'])
                    
                    if st.button("Close", key=f"close_check_{demo['DEMO_ID']}"):
                        st.session_state[f'checking_updates_{demo["DEMO_ID"]}'] = False
                        st.rerun()
                
                # Show upgrade dialog
                if st.session_state.get(f'show_upgrade_{demo["DEMO_ID"]}', False):
                    st.markdown("---")
                    upgrade_demo_from_git(session, demo['DEMO_ID'])
                    
                    if st.button("Cancel Upgrade", key=f"cancel_upgrade_{demo['DEMO_ID']}"):
                        st.session_state[f'show_upgrade_{demo["DEMO_ID"]}'] = False
                        st.rerun()
                
                if st.session_state.get(f'show_uninstall_{demo["DEMO_ID"]}', False):
                    st.warning("⚠️ Confirm Uninstall")
                    uninstall_demo(session, demo['DEMO_ID'], demo['MANIFEST_JSON'])
                
                if st.session_state.get(f'show_force_uninstall_{demo["DEMO_ID"]}', False):
                    st.error("⚠️ FORCE REMOVE - PROCEED WITH CAUTION")
                    st.markdown("""
                    **⚡ Force Remove will:**
                    - ✅ Remove this demo entry from Snowpack database
                    - ✅ Clean up Snowpack staging area
                    - ❌ **NOT** drop Snowflake objects (databases, warehouses, agents, etc.)
                    - ❌ **NOT** remove demo data from Snowflake
                    
                    **Use this when:**
                    - Regular uninstall failed due to Snowflake errors
                    - Demo objects were manually deleted in Snowflake
                    - You want to keep Snowflake objects but remove from Snowpack
                    
                    **⚠️ WARNING:** You will need to manually clean up Snowflake objects later!
                    """)
                    
                    col_confirm, col_cancel = st.columns(2)
                    with col_confirm:
                        if st.button("⚡ Confirm Force Remove", key=f"confirm_force_{demo['DEMO_ID']}", type="primary"):
                            try:
                                demo_id_escaped = demo['DEMO_ID'].replace("'", "''")
                                
                                st.write("🗑️ Cleaning Snowpack staging area...")
                                try:
                                    session.sql(f"REMOVE {STAGING_AREA}/{demo['DEMO_ID']}").collect()
                                    st.success("✅ Staging area cleaned")
                                except Exception as e:
                                    st.warning(f"⚠️ Staging cleanup: {str(e)}")
                                
                                st.write("🗑️ Removing from Snowpack database...")
                                try:
                                    session.sql("USE WAREHOUSE COMPUTE_WH").collect()
                                except:
                                    try:
                                        warehouses = session.sql("SHOW WAREHOUSES").collect()
                                        if warehouses:
                                            first_wh = warehouses[0]['name']
                                            session.sql(f"USE WAREHOUSE {first_wh}").collect()
                                    except:
                                        pass
                                
                                session.sql(f"DELETE FROM {METADATA_TABLE} WHERE demo_id = '{demo_id_escaped}'").collect()
                                st.success("✅ Demo removed from Snowpack")
                                
                                log_action(session, demo['DEMO_ID'], demo['DEMO_NAME'], 'FORCE_REMOVE', {
                                    'note': 'Removed from Snowpack without Snowflake cleanup',
                                    'objects_not_dropped': 'database, warehouse, agent, search service, stages'
                                })
                                
                                st.warning("⚠️ Remember to manually clean up Snowflake objects if needed!")
                                st.info("Refreshing page...")
                                st.session_state[f'show_force_uninstall_{demo["DEMO_ID"]}'] = False
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Force remove failed: {str(e)}")
                    
                    with col_cancel:
                        if st.button("Cancel", key=f"cancel_force_{demo['DEMO_ID']}"):
                            st.session_state[f'show_force_uninstall_{demo["DEMO_ID"]}'] = False
                            st.rerun()
                
                if st.session_state.get(f'show_details_main_{demo["DEMO_ID"]}', False):
                    st.markdown("---")
                    st.markdown("#### 📋 Demo Details")
                    try:
                        manifest = json.loads(demo['MANIFEST_JSON'])
                        
                        if 'metadata' in manifest:
                            st.markdown(f"**Description:** {manifest['metadata'].get('description', 'N/A')}")
                            st.markdown(f"**Author:** {manifest['metadata'].get('author', 'N/A')}")
                            
                            if 'tags' in manifest['metadata']:
                                tags = ", ".join(manifest['metadata']['tags'])
                                st.markdown(f"**Tags:** {tags}")
                        else:
                            st.warning("Manifest metadata is incomplete or corrupted.")
                        
                        with st.expander("View Full Manifest"):
                            st.json(manifest)
                    except Exception as e:
                        st.error(f"Failed to parse manifest: {str(e)}")
                    
                    if st.button("Close", key=f"close_details_{demo['DEMO_ID']}"):
                        st.session_state[f'show_details_main_{demo["DEMO_ID"]}'] = False
                        st.rerun()
                
                st.divider()
    
    except Exception as e:
        st.error(f"Failed to load installed demos: {str(e)}")

