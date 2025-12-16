"""Git-based demo installation for Snowpack."""

import json
import re
import streamlit as st
from config import METADATA_TABLE, STAGING_AREA
from core.logging import log_action
from git.integration import (
    create_snowflake_git_repo,
    read_manifest_from_git,
    get_git_commit_hash,
    fetch_git_files,
    check_for_demo_updates,
)
from installer.database_objects import create_database_objects
from installer.file_ops import read_file_from_stage
from installer.sql_executor import execute_setup_script
from installer.streamlit_deployer import deploy_streamlit_apps


def install_demo_from_git(session, repo_url, branch, api_integration, repo_path=None, manifest=None):
    """Install demo from Git repository."""
    
    # Generate demo_id from manifest or repo URL
    if manifest:
        demo_id = manifest['metadata']['demo_id']
        demo_name = manifest['metadata']['name']
    else:
        demo_id = re.sub(r'[^a-z0-9-]', '-', repo_url.split('/')[-1].lower().replace('.git', ''))
        demo_name = demo_id
    
    has_errors = False
    error_details = []
    
    st.markdown("---")
    st.markdown(f"## 🚀 Installing from Git: {repo_url}")
    
    with st.container():
        with st.status(f"Installing demo from Git", expanded=True) as status:
            # Step 1: Create git repository
            st.write("📡 Creating Snowflake Git Repository...")
            git_repo_name, error = create_snowflake_git_repo(session, repo_url, branch, api_integration, demo_id)
            
            if error:
                st.error(f"❌ {error}")
                status.update(label=f"❌ Installation FAILED", state="error")
                return False
            
            st.success(f"✅ Git repository created: {git_repo_name}")
            
            try:
                # Step 2: Read manifest if not provided
                if not manifest:
                    st.write("📄 Reading demo manifest...")
                    manifest = read_manifest_from_git(session, git_repo_name, branch, repo_path)
                    
                    if not manifest:
                        st.error("❌ Could not read demo_manifest.yml from repository")
                        status.update(label=f"❌ Installation FAILED", state="error")
                        return False
                    
                    demo_id = manifest['metadata']['demo_id']
                    demo_name = manifest['metadata']['name']
                    st.success(f"✅ Manifest loaded: {demo_name}")
                
                # Step 3: Get commit hash
                st.write("🔍 Getting commit hash...")
                commit_hash = get_git_commit_hash(session, git_repo_name, branch)
                st.success(f"✅ Commit: {commit_hash[:8] if commit_hash else 'N/A'}")
                
                # Step 4: Check for duplicates
                st.write("🔍 Checking for existing installation...")
                try:
                    demo_id_escaped = demo_id.replace("'", "''")
                    check_sql = f"SELECT COUNT(*) as cnt FROM {METADATA_TABLE} WHERE demo_id = '{demo_id_escaped}'"
                    count_result = session.sql(check_sql).collect()
                    already_exists = count_result[0]['CNT'] > 0 if count_result else False
                    
                    if already_exists:
                        st.error(f"❌ Demo '{demo_id}' is already installed. Use Force Remove first or use Upgrade.")
                        status.update(label=f"❌ Installation FAILED", state="error")
                        return False
                except Exception as e:
                    st.warning(f"⚠️ Could not check for duplicates: {str(e)}")
                
                # Step 5: Fetch files from git
                st.write("📥 Fetching files from Git repository...")
                copied_files, error = fetch_git_files(session, git_repo_name, demo_id, branch, repo_path)
                
                if error:
                    st.error(f"❌ {error}")
                    has_errors = True
                    error_details.append(error)
                else:
                    st.success(f"✅ Fetched {len(copied_files)} files")
                
                # Step 6: Create database objects
                st.write("🏗️ Creating database objects...")
                created, errors = create_database_objects(session, manifest.get('requirements', {}))
                
                for obj in created:
                    st.write(f"  ✅ {obj}")
                
                for err in errors:
                    st.warning(f"  ⚠️ {err}")
                    has_errors = True
                    error_details.append(f"Database object creation: {err}")
                
                # Step 7: Execute setup script
                st.write("📜 Executing setup script...")
                setup_script_path = manifest['artifacts']['setup_script']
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
                
                # Step 8: Deploy Streamlit apps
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
                
                # Step 9: Record metadata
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
                            manifest_json, status, streamlit_app_url,
                            git_repo_url, git_branch, git_commit_hash, git_api_integration
                        )
                        SELECT 
                            ?, ?, ?, ?,
                            CURRENT_TIMESTAMP(), CURRENT_USER(), 'GIT', ?,
                            PARSE_JSON(?), ?, ?,
                            ?, ?, ?, ?
                    """, params=[
                        demo_id,
                        demo_name,
                        manifest['metadata']['version'],
                        manifest['metadata']['category'],
                        repo_url,
                        manifest_json_str,
                        install_status,
                        streamlit_url or '',
                        repo_url,
                        branch,
                        commit_hash,
                        api_integration
                    ]).collect()
                    
                    st.success(f"✅ Metadata recorded (Status: {install_status})")
                    log_action(session, demo_id, demo_name, 'INSTALL' if not has_errors else 'INSTALL_FAILED', {
                        'version': manifest['metadata']['version'],
                        'source': 'GIT',
                        'git_repo': repo_url,
                        'git_branch': branch,
                        'git_commit': commit_hash[:8] if commit_hash else 'N/A',
                        'streamlit_apps': len(deployed_apps),
                        'has_errors': has_errors,
                        'error_count': len(error_details)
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
                    status.update(label=f"✅ Demo installed successfully from Git!", state="complete")
                    st.success(f"🎉 Demo '{demo_name}' installed successfully from Git!")
                    st.info("Refreshing page to show updated status...")
            
            finally:
                # Clean up git repository object
                try:
                    session.sql(f"DROP GIT REPOSITORY IF EXISTS {git_repo_name}").collect()
                except:
                    pass
    
    return not has_errors


def upgrade_demo_from_git(session, demo_id):
    """Upgrade an existing git-sourced demo to the latest version."""
    try:
        # Get current demo info
        result = session.sql(f"""
            SELECT * FROM {METADATA_TABLE} 
            WHERE demo_id = '{demo_id.replace("'", "''")}'
        """).collect()
        
        if not result:
            st.error("Demo not found")
            return False
        
        demo = result[0]
        
        if not demo.get('GIT_REPO_URL'):
            st.error("This demo is not from a git source")
            return False
        
        # Check for updates first
        comparison, error = check_for_demo_updates(session, demo_id)
        
        if error:
            st.error(f"Failed to check for updates: {error}")
            return False
        
        if not comparison['needs_upgrade']:
            st.info(f"Demo is already up to date: {comparison['reason']}")
            return False
        
        # Show upgrade confirmation
        st.warning(f"⚠️ Upgrading demo: {demo['DEMO_NAME']}")
        st.write(f"**Current version:** {comparison['current_version']} (commit: {comparison['current_commit']})")
        st.write(f"**New version:** {comparison['latest_version']} (commit: {comparison['latest_commit']})")
        st.write(f"**Reason:** {comparison['reason']}")
        
        st.info("This will reinstall the demo with the latest version from Git.")
        
        if st.button("Confirm Upgrade", type="primary"):
            # First, remove the old version
            st.write("🗑️ Removing old version...")
            
            try:
                demo_id_escaped = demo_id.replace("'", "''")
                session.sql(f"DELETE FROM {METADATA_TABLE} WHERE demo_id = '{demo_id_escaped}'").collect()
                st.success("✅ Old version removed")
            except Exception as e:
                st.error(f"Failed to remove old version: {str(e)}")
                return False
            
            # Install new version
            manifest_json = json.loads(demo['MANIFEST_JSON'])
            repo_path = manifest_json.get('git', {}).get('repo_path')
            
            success = install_demo_from_git(
                session,
                demo['GIT_REPO_URL'],
                demo.get('GIT_BRANCH', 'main'),
                demo.get('GIT_API_INTEGRATION', ''),
                repo_path
            )
            
            if success:
                log_action(session, demo_id, demo['DEMO_NAME'], 'UPGRADE', {
                    'old_version': comparison['current_version'],
                    'new_version': comparison['latest_version'],
                    'source': 'GIT'
                })
            
            return success
        
        return False
    
    except Exception as e:
        st.error(f"Upgrade failed: {str(e)}")
        import traceback
        st.code(traceback.format_exc())
        return False

