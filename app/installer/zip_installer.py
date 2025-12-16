"""ZIP-based demo installation for Snowpack."""

import json
import streamlit as st
from config import METADATA_TABLE, STAGING_AREA
from core.logging import log_action
from installer.database_objects import create_database_objects
from installer.file_ops import extract_zip_to_stage, read_file_from_stage
from installer.sql_executor import execute_setup_script
from installer.streamlit_deployer import deploy_streamlit_apps


def install_demo_from_zip(session, zip_file, manifest):
    """Complete demo installation from uploaded zip file."""
    demo_id = manifest['metadata']['demo_id']
    demo_name = manifest['metadata']['name']
    
    with st.status(f"Installing demo: {demo_name}", expanded=True) as status:
        st.write("🗜️ Extracting and uploading files to stage...")
        uploaded_files = extract_zip_to_stage(session, zip_file, demo_id)
        
        if not uploaded_files:
            st.error("Failed to upload demo files")
            log_action(session, demo_id, demo_name, 'INSTALL_FAILED', {'reason': 'Failed to upload files'})
            return False
        
        st.success(f"✅ Uploaded {len(uploaded_files)} files")
        
        st.write("🏗️ Creating database objects...")
        created, errors = create_database_objects(session, manifest.get('requirements', {}))
        
        for obj in created:
            st.write(f"  ✅ {obj}")
        
        for err in errors:
            st.warning(f"  ⚠️ {err}")
        
        st.write("📜 Executing setup script...")
        setup_script_path = manifest['artifacts']['setup_script']
        stage_script_path = f"{STAGING_AREA}/{demo_id}/{setup_script_path}"
        
        script_content = read_file_from_stage(session, stage_script_path)
        
        setup_failed = False
        if script_content:
            executed, failed = execute_setup_script(session, script_content, demo_id)
            st.write(f"  ✅ Executed {executed} statements")
            
            if failed:
                setup_failed = True
                st.warning(f"  ⚠️ {len(failed)} statements failed")
                for f in failed[:5]:
                    st.error(f"Statement {f['statement_num']}: {f['error']}")
                if len(failed) > 5:
                    st.info(f"... and {len(failed) - 5} more failures")
        else:
            st.warning("Could not read setup script")
            setup_failed = True
        
        # Check if we should continue with deployment
        if setup_failed:
            st.error("❌ Installation failed due to setup script errors")
            status.update(label=f"❌ Installation failed", state="error")
            log_action(session, demo_id, demo_name, 'INSTALL_FAILED', {
                'reason': 'Setup script execution failed',
                'failed_statements': len(failed) if 'failed' in locals() else 0
            })
            return False
        
        st.write("📱 Deploying Streamlit apps...")
        deployed_apps, app_errors = deploy_streamlit_apps(session, manifest, demo_id)
        
        streamlit_url = None
        for app in deployed_apps:
            st.success(f"  ✅ Deployed: {app['name']}")
            if not streamlit_url:
                streamlit_url = app['url']
        
        for err in app_errors:
            st.warning(f"  ⚠️ {err}")
        
        st.write("💾 Recording installation metadata...")
        try:
            # Ensure we have an active warehouse for metadata INSERT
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
                    CURRENT_TIMESTAMP(), CURRENT_USER(), 'ZIP_UPLOAD', ?,
                    PARSE_JSON(?), 'INSTALLED', ?
            """, params=[
                demo_id,
                demo_name,
                manifest['metadata']['version'],
                manifest['metadata']['category'],
                f'{STAGING_AREA}/{demo_id}',
                manifest_json_str,
                streamlit_url or ''
            ]).collect()
            st.success("✅ Metadata recorded")
            log_action(session, demo_id, demo_name, 'INSTALL', {
                'version': manifest['metadata']['version'],
                'source': 'ZIP_UPLOAD',
                'streamlit_apps': len(deployed_apps)
            })
        except Exception as e:
            st.warning(f"⚠️ Failed to record metadata: {str(e)}")
        
        status.update(label=f"✅ Demo installed successfully!", state="complete")
        return True

