"""Demo uninstallation for Snowpack."""

import json
import streamlit as st
from config import METADATA_TABLE, STAGING_AREA
from core.logging import log_action
from installer.sql_executor import execute_categorized_scripts
from manifest.parser import get_scripts_from_manifest


def uninstall_demo(session, demo_id, manifest_json):
    """Uninstall a demo using cleanup scripts or legacy remove_objects."""
    manifest = json.loads(manifest_json)
    demo_name = manifest['metadata']['name']
    uninstall_config = manifest.get('uninstall', {})
    
    # Check for cleanup scripts (new format)
    scripts_config = get_scripts_from_manifest(manifest)
    has_cleanup_scripts = bool(scripts_config.get('cleanup'))
    
    # Get warning message from uninstall config or generate default
    warning_msg = uninstall_config.get('warning_message', f'This will remove all {demo_name} resources.')
    
    # Only show confirmation buttons if uninstall hasn't started yet
    if not st.session_state.get(f'uninstalling_{demo_id}', False):
        st.warning(f"⚠️ Uninstalling demo: {demo_name}")
        st.write(warning_msg)
        
        col1, col2 = st.columns([1, 5])
        with col1:
            if st.button("Confirm Uninstall", key=f"confirm_uninstall_{demo_id}", type="primary"):
                st.session_state[f'uninstalling_{demo_id}'] = True
                st.rerun()
        with col2:
            if st.button("Cancel", key=f"cancel_uninstall_button_{demo_id}"):
                st.session_state[f'show_uninstall_{demo_id}'] = False
                st.rerun()
    
    # Execute uninstall if confirmed
    if st.session_state.get(f'uninstalling_{demo_id}', False):
        # Only run uninstall if not already completed
        if not st.session_state.get(f'uninstall_complete_{demo_id}', False):
            with st.status("Uninstalling demo...", expanded=True) as status:
                uninstall_success = True
                
                if has_cleanup_scripts:
                    # New format: Execute cleanup scripts
                    st.write("📜 Executing cleanup scripts...")
                    script_result = execute_categorized_scripts(
                        session,
                        scripts_config,
                        demo_id,
                        f"{STAGING_AREA}/{demo_id}",
                        source='stage',
                        phase='cleanup'
                    )
                    
                    if script_result['total_failed'] > 0:
                        uninstall_success = False
                        st.error(f"❌ {script_result['total_failed']} cleanup statement(s) failed")
                    else:
                        st.success(f"✅ Cleanup scripts executed ({script_result['total_executed']} statements)")
                else:
                    # Legacy format: Use remove_objects list
                    remove_objects = sorted(
                        uninstall_config.get('remove_objects', []),
                        key=lambda x: x.get('order', 999)
                    )
                    
                    if remove_objects:
                        for obj in remove_objects:
                            obj_type = obj['type']
                            obj_name = obj['name']
                            cascade = "CASCADE" if obj.get('cascade', False) else ""

                            # Normalize object type and map known special cases
                            obj_type_normalized = obj_type.upper().replace('_', ' ').strip()
                            if obj_type_normalized == "AGENT":
                                drop_sql = f"DROP AGENT IF EXISTS {obj_name}"
                            elif obj_type_normalized in ("CORTEX SEARCH SERVICE", "CORTEX SEARCH", "SEARCH SERVICE"):
                                drop_sql = f"DROP CORTEX SEARCH SERVICE IF EXISTS {obj_name}"
                            else:
                                drop_sql = f"DROP {obj_type_normalized} IF EXISTS {obj_name} {cascade}".strip()

                            try:
                                st.write(f"Dropping {obj_type_normalized}: {obj_name}")
                                session.sql(drop_sql).collect()
                                st.success(f"✅ Dropped {obj_type_normalized}: {obj_name}")
                            except Exception as e:
                                error_msg = str(e)
                                if (("unexpected 'AGENT'" in error_msg and "CORTEX AGENT" in drop_sql) or 
                                    ("unexpected 'SEARCH'" in error_msg and "CORTEX SEARCH" in drop_sql)):
                                    st.warning(f"⚠️ Skipping {obj_type_normalized}: Cortex feature not available or SQL syntax unsupported in this account. ({error_msg})")
                                else:
                                    st.error(f"❌ Failed to drop {obj_type_normalized} {obj_name}: {error_msg}")
                    else:
                        st.warning("⚠️ No cleanup scripts or remove_objects defined - only removing metadata")
                
                st.write("Cleaning up staging area...")
                try:
                    session.sql(f"REMOVE {STAGING_AREA}/{demo_id}").collect()
                    st.success("✅ Staging area cleaned")
                except Exception as e:
                    st.warning(f"⚠️ Failed to clean staging: {str(e)}")
                
                st.write("Removing metadata...")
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
                    
                    demo_id_escaped = demo_id.replace("'", "''")
                    session.sql(f"DELETE FROM {METADATA_TABLE} WHERE demo_id = '{demo_id_escaped}'").collect()
                    st.success("✅ Metadata removed")
                    log_action(session, demo_id, demo_name, 'UNINSTALL', {'version': manifest['metadata']['version']})
                except Exception as e:
                    st.error(f"❌ Failed to remove metadata: {str(e)}")
                
                status.update(label="✅ Demo uninstalled!", state="complete")
                st.session_state[f'uninstall_complete_{demo_id}'] = True
        else:
            # Show completion message again
            st.success("✅ Demo uninstalled!")
        
        # Show Close button
        if st.button("Close", key=f"close_uninstall_{demo_id}"):
            st.session_state[f'show_uninstall_{demo_id}'] = False
            st.session_state[f'uninstalling_{demo_id}'] = False
            st.session_state[f'uninstall_complete_{demo_id}'] = False
            st.rerun()

