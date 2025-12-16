"""Git integration functions for Snowpack."""

import os
import json
import tempfile
import streamlit as st
from config import METADATA_TABLE, STAGING_AREA
from manifest.parser import parse_manifest


def list_git_api_integrations(session):
    """List all Git API integrations in the account."""
    try:
        result = session.sql("SHOW API INTEGRATIONS").collect()
        git_integrations = []
        
        for row in result:
            try:
                integration_name = row['name']
                details = session.sql(f"DESCRIBE API INTEGRATION {integration_name}").collect()
                is_git = False
                enabled = False
                api_provider_value = None
                
                for detail in details:
                    prop_name = detail['property']
                    prop_value = str(detail['property_value'])
                    
                    if prop_name == 'API_PROVIDER':
                        api_provider_value = prop_value
                        if 'git' in prop_value.lower():
                            is_git = True
                    elif prop_name == 'ENABLED':
                        enabled = prop_value.upper() == 'TRUE'
                
                if is_git:
                    try:
                        created_on_value = row['created_on'] if 'created_on' in row else ''
                        if created_on_value and hasattr(created_on_value, 'strftime'):
                            created_on = created_on_value.strftime('%Y-%m-%d %H:%M:%S')
                        else:
                            created_on = str(created_on_value) if created_on_value else ''
                    except:
                        created_on = ''
                    
                    git_integrations.append({
                        'name': integration_name,
                        'enabled': enabled,
                        'created_on': created_on,
                        'api_provider': api_provider_value
                    })
            except Exception:
                continue
        
        return git_integrations
    except Exception as e:
        st.warning(f"Could not list API integrations: {str(e)}")
        return []


def validate_api_integration(session, integration_name, repo_url):
    """Validate that an API integration allows access to the given repo URL."""
    try:
        result = session.sql(f"DESCRIBE API INTEGRATION {integration_name}").collect()
        
        allowed_prefixes = []
        enabled = False
        
        for row in result:
            if row['property'] == 'API_ALLOWED_PREFIXES':
                prefixes_str = str(row['property_value'])
                prefixes_str = prefixes_str.strip('[]').replace("'", "").replace('"', '')
                allowed_prefixes = [p.strip() for p in prefixes_str.split(',') if p.strip()]
            elif row['property'] == 'ENABLED':
                enabled = str(row['property_value']).upper() == 'TRUE'
        
        if not enabled:
            return False, "API Integration is not enabled"
        
        for prefix in allowed_prefixes:
            if repo_url.startswith(prefix):
                return True, "Valid"
        
        return False, f"Repository URL does not match allowed prefixes: {', '.join(allowed_prefixes)}"
    
    except Exception as e:
        return False, f"Error validating integration: {str(e)}"


def create_git_api_integration(session, name, allowed_prefixes, comment=""):
    """Create a new Git API integration - automatically switches to ACCOUNTADMIN if needed."""
    try:
        prefixes_sql = ", ".join([f"'{prefix}'" for prefix in allowed_prefixes])
        comment_clause = f"COMMENT = '{comment}'" if comment else ""
        
        sql = f"""
            CREATE API INTEGRATION {name}
            API_PROVIDER = git_https_api
            API_ALLOWED_PREFIXES = ({prefixes_sql})
            ENABLED = TRUE
            {comment_clause}
        """
        
        current_role = session.get_current_role()
        
        try:
            session.sql(sql).collect()
            return True, f"API Integration created successfully with role {current_role}"
        
        except Exception as e:
            error_msg = str(e)
            
            if "Insufficient privileges" in error_msg or "access control" in error_msg.lower():
                try:
                    session.sql("USE ROLE ACCOUNTADMIN").collect()
                    session.sql(sql).collect()
                    session.sql(f"GRANT USAGE ON INTEGRATION {name} TO ROLE {current_role}").collect()
                    session.sql(f"USE ROLE {current_role}").collect()
                    
                    return True, f"API Integration created successfully (switched to ACCOUNTADMIN temporarily)"
                
                except Exception as admin_error:
                    try:
                        session.sql(f"USE ROLE {current_role}").collect()
                    except:
                        pass
                    
                    admin_error_msg = str(admin_error)
                    if "does not exist" in admin_error_msg.lower() and "accountadmin" in admin_error_msg.lower():
                        return False, f"Cannot access ACCOUNTADMIN role. Original error: {error_msg}"
                    else:
                        return False, f"Failed to create integration as ACCOUNTADMIN: {admin_error_msg}"
            else:
                return False, f"Failed to create API integration: {error_msg}"
    
    except Exception as e:
        return False, f"Unexpected error: {str(e)}"


def create_snowflake_git_repo(session, repo_url, branch, api_integration, demo_id):
    """Create a Snowflake Git Repository object."""
    try:
        git_repo_name = f"SNOWPACK.STAGING.GIT_{demo_id.upper().replace('-', '_')}"
        
        sql = f"""
            CREATE OR REPLACE GIT REPOSITORY {git_repo_name}
            API_INTEGRATION = {api_integration}
            ORIGIN = '{repo_url}'
        """
        
        session.sql(sql).collect()
        session.sql(f"ALTER GIT REPOSITORY {git_repo_name} FETCH").collect()
        
        return git_repo_name, None
    
    except Exception as e:
        return None, f"Failed to create git repository: {str(e)}"


def read_manifest_from_git(session, git_repo_name, branch, repo_path=None):
    """Read demo_manifest.yml from a Snowflake Git Repository."""
    try:
        if repo_path:
            manifest_path = f"{repo_path.rstrip('/')}/demo_manifest.yml"
        else:
            manifest_path = "demo_manifest.yml"
        
        stage_path = f"@{git_repo_name}/branches/{branch}/{manifest_path}"
        
        try:
            result = session.sql(
                f"SELECT $1 FROM {stage_path} (FILE_FORMAT => (TYPE => 'CSV', FIELD_DELIMITER => '\\t', SKIP_HEADER => 0, FIELD_OPTIONALLY_ENCLOSED_BY => ''))"
            ).collect()
            
            if result:
                content_lines = [row[0] for row in result if row[0] is not None]
                manifest_content = '\n'.join(content_lines)
                return parse_manifest(manifest_content)
        except Exception:
            with tempfile.TemporaryDirectory() as tmp_dir:
                try:
                    session.file.get(stage_path, tmp_dir)
                    for root, _, files in os.walk(tmp_dir):
                        for file_name in files:
                            local_path = os.path.join(root, file_name)
                            with open(local_path, 'r', encoding='utf-8') as f:
                                return parse_manifest(f.read())
                except:
                    pass
        
        return None
    
    except Exception as e:
        st.error(f"Failed to read manifest from git: {str(e)}")
        return None


def get_git_commit_hash(session, git_repo_name, branch):
    """Get the current commit hash from a Snowflake Git Repository."""
    try:
        result = session.sql(f"SHOW GIT BRANCHES IN {git_repo_name}").collect()
        
        for row in result:
            if row['name'] == branch:
                try:
                    return row['commit_hash']
                except:
                    try:
                        return row['sha']
                    except:
                        return ''
        
        return ''
    
    except Exception as e:
        st.warning(f"Could not get commit hash: {str(e)}")
        return ''


def fetch_git_files(session, git_repo_name, demo_id, branch, repo_path=None):
    """Copy files from git repository to staging area."""
    try:
        if repo_path:
            source_path = f"@{git_repo_name}/branches/{branch}/{repo_path.rstrip('/')}/"
        else:
            source_path = f"@{git_repo_name}/branches/{branch}/"
        
        try:
            result = session.sql(f"LIST {source_path}").collect()
        except Exception as e:
            return None, f"Failed to list files in git repository: {str(e)}"
        
        if not result:
            return None, "No files found in git repository"
        
        copied_files = []
        
        for row in result:
            file_path = row['name']
            
            if repo_path:
                prefix = f"{git_repo_name}/branches/{branch}/{repo_path.rstrip('/')}/"
            else:
                prefix = f"{git_repo_name}/branches/{branch}/"
            
            relative_path = file_path.replace(prefix, '')
            
            if not relative_path or relative_path.endswith('/'):
                continue
            
            relative_dir = os.path.dirname(relative_path)
            if relative_dir:
                target_stage = f"{STAGING_AREA}/{demo_id}/{relative_dir}/"
            else:
                target_stage = f"{STAGING_AREA}/{demo_id}/"
            
            try:
                session.sql(f"""
                    COPY FILES INTO '{target_stage}'
                    FROM '@{file_path}'
                """).collect()
                copied_files.append(relative_path)
            except Exception:
                try:
                    with tempfile.TemporaryDirectory() as tmp_dir:
                        session.file.get(f"@{file_path}", tmp_dir)
                        for root, _, files in os.walk(tmp_dir):
                            for fname in files:
                                local_file = os.path.join(root, fname)
                                session.file.put(
                                    local_file,
                                    target_stage,
                                    auto_compress=False,
                                    overwrite=True
                                )
                                copied_files.append(relative_path)
                except Exception as e2:
                    st.warning(f"Could not copy {relative_path}: {str(e2)}")
        
        return copied_files, None
    
    except Exception as e:
        return None, f"Failed to fetch git files: {str(e)}"


def _compare_versions(v1, v2):
    """Compare two version strings (e.g., '1.2.3' vs '1.2.4')."""
    try:
        parts1 = [int(x) for x in v1.split('.')]
        parts2 = [int(x) for x in v2.split('.')]
        
        for i in range(max(len(parts1), len(parts2))):
            p1 = parts1[i] if i < len(parts1) else 0
            p2 = parts2[i] if i < len(parts2) else 0
            if p1 > p2:
                return 1
            elif p1 < p2:
                return -1
        return 0
    except:
        return 0


def compare_git_versions(installed_demo, latest_manifest, latest_commit_hash):
    """Compare versions between installed demo and latest from git."""
    try:
        current_version = installed_demo.get('VERSION', '0.0.0')
        latest_version = latest_manifest.get('metadata', {}).get('version', '0.0.0')
        
        version_cmp = _compare_versions(latest_version, current_version)
        
        current_commit = installed_demo.get('GIT_COMMIT_HASH', '')
        
        needs_upgrade = False
        reason = ""
        
        if version_cmp > 0:
            needs_upgrade = True
            reason = f"Newer version available: {latest_version} (current: {current_version})"
        elif version_cmp == 0 and current_commit and latest_commit_hash and current_commit != latest_commit_hash:
            needs_upgrade = True
            reason = f"Same version ({latest_version}) but commit has changed"
        elif version_cmp < 0:
            reason = f"Installed version ({current_version}) is newer than repository ({latest_version})"
        else:
            reason = "Up to date"
        
        return {
            'needs_upgrade': needs_upgrade,
            'reason': reason,
            'current_version': current_version,
            'latest_version': latest_version,
            'current_commit': current_commit[:8] if current_commit else 'N/A',
            'latest_commit': latest_commit_hash[:8] if latest_commit_hash else 'N/A'
        }
    
    except Exception as e:
        return {
            'needs_upgrade': False,
            'reason': f"Error comparing versions: {str(e)}",
            'current_version': '?',
            'latest_version': '?',
            'current_commit': '?',
            'latest_commit': '?'
        }


def check_for_demo_updates(session, demo_id):
    """Check if updates are available for a git-sourced demo."""
    try:
        result = session.sql(f"""
            SELECT * FROM {METADATA_TABLE} 
            WHERE demo_id = '{demo_id.replace("'", "''")}'
        """).collect()
        
        if not result:
            return None, "Demo not found"
        
        demo = result[0]
        
        if demo['SOURCE_TYPE'] not in ['GIT', 'GIT_REPO']:
            return None, "Demo is not from a git source"
        
        if not demo.get('GIT_REPO_URL'):
            return None, "No git repository URL found"
        
        git_repo_name, error = create_snowflake_git_repo(
            session,
            demo['GIT_REPO_URL'],
            demo.get('GIT_BRANCH', 'main'),
            demo.get('GIT_API_INTEGRATION', ''),
            f"check_{demo_id}"
        )
        
        if error:
            return None, error
        
        try:
            manifest_json = json.loads(demo['MANIFEST_JSON'])
            repo_path = manifest_json.get('git', {}).get('repo_path')
            
            latest_manifest = read_manifest_from_git(
                session,
                git_repo_name,
                demo.get('GIT_BRANCH', 'main'),
                repo_path
            )
            
            if not latest_manifest:
                return None, "Could not read manifest from git repository"
            
            latest_commit = get_git_commit_hash(session, git_repo_name, demo.get('GIT_BRANCH', 'main'))
            
            comparison = compare_git_versions(demo, latest_manifest, latest_commit)
            
            return comparison, None
        
        finally:
            try:
                session.sql(f"DROP GIT REPOSITORY IF EXISTS {git_repo_name}").collect()
            except:
                pass
    
    except Exception as e:
        return None, f"Error checking for updates: {str(e)}"

