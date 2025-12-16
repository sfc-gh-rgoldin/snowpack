"""Directory-based demo installation for Snowpack."""

import os
import json
import streamlit as st
from config import METADATA_TABLE, STAGING_AREA
from core.logging import log_action
from installer.database_objects import create_database_objects
from installer.file_ops import read_file_from_stage
from installer.sql_executor import execute_setup_script, execute_categorized_scripts
from installer.streamlit_deployer import deploy_streamlit_apps
from manifest.parser import get_scripts_from_manifest


def install_demo_from_directory(session, demo_info):
    """Install demo from local directory or stage."""
    manifest = demo_info['manifest']
    demo_id = manifest['metadata']['demo_id']
    demo_name = manifest['metadata']['name']
    source = demo_info['source']
    
    # Track if installation had any failures
    has_errors = False
    error_details = []
    
    # Full-width dialog for installation
    st.markdown("---")
    st.markdown(f"## 🚀 Installing: {demo_name}")
    
    with st.container():
        with st.status(f"Installing demo: {demo_name}", expanded=True) as status:
            st.write("📂 Copying files to staging area...")
        
        if source == 'local':
            local_path = demo_info['path']
            uploaded_files = []
            try:
                for root, dirs, files in os.walk(local_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        relative_path = os.path.relpath(file_path, local_path)
                        
                        relative_dir = os.path.dirname(relative_path)
                        if relative_dir:
                            target_stage = f"{STAGING_AREA}/{demo_id}/{relative_dir}/"
                        else:
                            target_stage = f"{STAGING_AREA}/{demo_id}/"
                        
                        session.file.put(
                            file_path,
                            target_stage,
                            auto_compress=False,
                            overwrite=True
                        )
                        uploaded_files.append(relative_path)
                st.success(f"✅ Uploaded {len(uploaded_files)} files from local directory")
            except Exception as e:
                error_msg = f"Failed to upload files: {str(e)}"
                st.error(error_msg)
                has_errors = True
                error_details.append(error_msg)
                status.update(label=f"❌ Installation FAILED", state="error")
                log_action(session, demo_id, demo_name, 'INSTALL_FAILED', {'reason': 'File upload failed', 'error': str(e)})
                return False
        else:
            stage_path = demo_info['path']
            try:
                result = session.sql(f"LIST {stage_path}").collect()
                files = [row['name'] for row in result]
                
                for file in files:
                    file_name = file.split('/')[-1]
                    session.sql(f"""
                        COPY FILES INTO {STAGING_AREA}/{demo_id}/
                        FROM {stage_path}/{file_name}
                    """).collect()
                
                st.success(f"✅ Copied {len(files)} files from stage")
            except Exception as e:
                st.error(f"Failed to copy files: {str(e)}")
                return False
        
        st.write("🏗️ Creating database objects...")
        created, errors = create_database_objects(session, manifest.get('requirements', {}))
        
        for obj in created:
            st.write(f"  ✅ {obj}")
        
        for err in errors:
            st.warning(f"  ⚠️ {err}")
            has_errors = True
            error_details.append(f"Database object creation: {err}")
        
        # Process data files declared in manifest
        st.write("🗃️ Preparing data files...")
        try:
            data_files = manifest.get('artifacts', {}).get('data_files', [])
            copied_files = 0
            for df in data_files:
                source_rel = df.get('source')
                target_stage = df.get('target_stage')
                target_path = df.get('target_path', os.path.basename(source_rel))
                if not source_rel or not target_stage:
                    continue
                src_stage_file = f"{STAGING_AREA}/{demo_id}/{source_rel}"
                session.sql(f"COPY FILES INTO {target_stage}/{target_path} FROM {src_stage_file}").collect()
                copied_files += 1
            st.success(f"✅ Prepared {copied_files} data file(s)")
        except Exception as e:
            error_msg = f"Failed preparing data files: {str(e)}"
            st.warning(f"⚠️ {error_msg}")
            has_errors = True
            error_details.append(error_msg)

        st.write("📜 Executing SQL scripts...")
        
        # Check for new scripts format or fall back to legacy setup_script
        scripts_config = get_scripts_from_manifest(manifest)
        has_scripts = any(scripts_config.get(cat) for cat in ['pre_setup', 'setup', 'post_setup'])
        
        if has_scripts:
            # New format: execute categorized scripts
            script_result = execute_categorized_scripts(
                session, 
                scripts_config, 
                demo_id, 
                demo_info['path'] if source == 'local' else f"{STAGING_AREA}/{demo_id}",
                source='local' if source == 'local' else 'stage',
                phase='install'  # pre_setup, setup, post_setup (not cleanup)
            )
            
            if script_result['total_failed'] > 0:
                has_errors = True
                for script in script_result['scripts']:
                    if script['failed']:
                        for f in script['failed']:
                            if isinstance(f, dict):
                                error_details.append(f"Script {script['path']}: {f.get('error', str(f))}")
                            else:
                                error_details.append(f"Script {script['path']}: {f}")
                
                st.error(f"❌ {script_result['total_failed']} SQL statement(s) failed across scripts")
            else:
                st.info(f"✅ Executed {script_result['total_executed']} statements successfully across {len(script_result['scripts'])} script(s)")
        else:
            # Legacy format: single setup_script
            setup_script_path = manifest['artifacts'].get('setup_script')
            if setup_script_path:
                stage_script_path = f"{STAGING_AREA}/{demo_id}/{setup_script_path}"
                script_content = read_file_from_stage(session, stage_script_path)
                
                if script_content:
                    executed, failed = execute_setup_script(session, script_content, demo_id)
                    
                    if failed:
                        has_errors = True
                        st.error(f"❌ {len(failed)} SQL statement(s) failed")
                        with st.expander(f"View {len(failed)} failed statement(s)", expanded=True):
                            for f in failed:
                                st.error(f"**Statement {f['statement_num']}:** {f['error']}")
                                st.code(f['statement'], language='sql')
                                error_details.append(f"SQL Statement {f['statement_num']}: {f['error']}")
                    
                    st.info(f"✅ Executed {executed}/{executed + len(failed)} statements successfully")
                else:
                    error_msg = "Could not read setup script"
                    st.error(f"❌ {error_msg}")
                    has_errors = True
                    error_details.append(error_msg)
            else:
                error_msg = "No setup script defined in manifest"
                st.error(f"❌ {error_msg}")
                has_errors = True
                error_details.append(error_msg)
        
        st.write("📱 Deploying Streamlit apps...")
        deployed_apps, app_errors = deploy_streamlit_apps(session, manifest, demo_id)
        
        streamlit_url = None
        for app in deployed_apps:
            st.success(f"  ✅ Deployed: {app['name']}")
            if not streamlit_url:
                streamlit_url = app['url']
        
        for err in app_errors:
            st.warning(f"  ⚠️ {err}")
            has_errors = True
            error_details.append(f"Streamlit deployment: {err}")
        
        # Determine final installation status
        install_status = 'FAILED' if has_errors else 'INSTALLED'
        
        st.write("💾 Recording installation metadata...")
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
            
            manifest_json_str = json.dumps(manifest)
            
            session.sql(f"""
                INSERT INTO {METADATA_TABLE} (
                    demo_id, demo_name, version, category, 
                    installed_date, installed_by, source_type, source_location,
                    manifest_json, status, streamlit_app_url
                )
                SELECT 
                    ?, ?, ?, ?,
                    CURRENT_TIMESTAMP(), CURRENT_USER(), ?, ?,
                    PARSE_JSON(?), ?, ?
            """, params=[
                demo_id,
                demo_name,
                manifest['metadata']['version'],
                manifest['metadata']['category'],
                'LOCAL_DIR' if source == 'local' else 'STAGE',
                str(demo_info['path']),
                manifest_json_str,
                install_status,
                streamlit_url or ''
            ]).collect()
            
            st.success(f"✅ Metadata recorded (Status: {install_status})")
            log_action(session, demo_id, demo_name, 'INSTALL' if not has_errors else 'INSTALL_FAILED', {
                'version': manifest['metadata']['version'],
                'source': 'LOCAL_DIR' if source == 'local' else 'STAGE',
                'streamlit_apps': len(deployed_apps),
                'has_errors': has_errors,
                'error_count': len(error_details),
                'errors': error_details[:10]
            })
        except Exception as e:
            error_msg = f"Failed to record metadata: {str(e)}"
            st.error(f"❌ {error_msg}")
            has_errors = True
            error_details.append(error_msg)
            import traceback
            st.code(traceback.format_exc())
        
        # Update final status
        if has_errors:
            status.update(label=f"❌ Demo installation FAILED with {len(error_details)} error(s)", state="error")
            st.error(f"❌ Installation FAILED: {demo_name}")
            with st.expander("📋 Error Summary", expanded=True):
                for i, err in enumerate(error_details[:20], 1):
                    st.error(f"{i}. {err}")
                if len(error_details) > 20:
                    st.warning(f"... and {len(error_details) - 20} more errors")
        else:
            status.update(label=f"✅ Demo installed successfully!", state="complete")
            st.success(f"🎉 Demo '{demo_name}' installed successfully!")
            st.info("Refreshing page to show updated status...")
    
    return not has_errors

