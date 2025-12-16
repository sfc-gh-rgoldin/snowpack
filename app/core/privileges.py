"""Privilege checking and display for Snowpack."""

import streamlit as st
from config import METADATA_DB, METADATA_SCHEMA


def check_required_privileges(session, operation_type='basic'):
    """
    Check if current role has required privileges for operation.
    
    Args:
        session: Snowpark session
        operation_type: Type of operation to check privileges for
            - 'basic': View installed demos (minimal privileges)
            - 'infrastructure': Initialize Snowpack infrastructure
            - 'demo_install_zip': Install demos from ZIP files
            - 'demo_install_git': Install demos from Git repositories
            - 'git_integration_create': Create new Git API integrations
            - 'git_integration_use': Use existing Git API integrations
    
    Returns:
        tuple: (has_privileges: bool, missing: list, warnings: list, suggestions: dict)
    """
    try:
        current_role = session.get_current_role()
    except:
        return False, [], ["Could not determine current role"], {}
    
    missing = []
    warnings = []
    suggestions = {}
    
    privilege_requirements = {
        'basic': {
            'description': 'View installed demos',
            'required': [
                {'privilege': 'USAGE', 'object_type': 'DATABASE', 'object_name': METADATA_DB},
                {'privilege': 'USAGE', 'object_type': 'SCHEMA', 'object_name': f'{METADATA_DB}.{METADATA_SCHEMA}'},
            ],
            'optional': []
        },
        'infrastructure': {
            'description': 'Initialize Snowpack infrastructure',
            'required': [
                {'privilege': 'CREATE DATABASE', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE SCHEMA', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE TABLE', 'object_type': 'SCHEMA', 'object_name': f'{METADATA_DB}.{METADATA_SCHEMA}'},
                {'privilege': 'CREATE STAGE', 'object_type': 'SCHEMA', 'object_name': f'{METADATA_DB}.STAGING'},
            ],
            'optional': []
        },
        'demo_install_zip': {
            'description': 'Install demos from ZIP files',
            'required': [
                {'privilege': 'CREATE DATABASE', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE SCHEMA', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE WAREHOUSE', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE STAGE', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE STREAMLIT', 'object_type': 'ACCOUNT', 'object_name': None},
            ],
            'optional': [
                {'privilege': 'CREATE INTEGRATION', 'object_type': 'ACCOUNT', 'object_name': None, 
                 'reason': 'Only needed if demo requires external access integrations'}
            ]
        },
        'demo_install_git': {
            'description': 'Install demos from Git repositories',
            'required': [
                {'privilege': 'CREATE DATABASE', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE SCHEMA', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE WAREHOUSE', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE STAGE', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE STREAMLIT', 'object_type': 'ACCOUNT', 'object_name': None},
                {'privilege': 'CREATE GIT REPOSITORY', 'object_type': 'SCHEMA', 'object_name': f'{METADATA_DB}.STAGING'},
            ],
            'optional': []
        },
        'git_integration_create': {
            'description': 'Create new Git API integrations',
            'required': [
                {'privilege': 'CREATE INTEGRATION', 'object_type': 'ACCOUNT', 'object_name': None},
            ],
            'optional': []
        },
        'git_integration_use': {
            'description': 'Use existing Git API integrations',
            'required': [
                {'privilege': 'USAGE', 'object_type': 'INTEGRATION', 'object_name': 'Git API Integration'},
            ],
            'optional': []
        }
    }
    
    if operation_type not in privilege_requirements:
        return False, [], [f"Unknown operation type: {operation_type}"], {}
    
    requirements = privilege_requirements[operation_type]
    
    try:
        grants_result = session.sql(f"SHOW GRANTS TO ROLE {current_role}").collect()
        grants = [str(row) for row in grants_result]
        grants_str = '\n'.join(grants).upper()
    except Exception as e:
        warnings.append(f"Could not retrieve role grants: {str(e)}")
        grants_str = ""
    
    for req in requirements['required']:
        privilege = req['privilege']
        object_type = req['object_type']
        object_name = req['object_name']
        
        has_privilege = False
        
        if object_type == 'ACCOUNT':
            if privilege.upper() in grants_str and 'ACCOUNT' in grants_str:
                has_privilege = True
            
            if privilege == 'CREATE DATABASE':
                try:
                    test_db = f"SNOWPACK_PRIV_TEST_{current_role.replace('.', '_')}"
                    session.sql(f"CREATE DATABASE IF NOT EXISTS {test_db}").collect()
                    session.sql(f"DROP DATABASE IF EXISTS {test_db}").collect()
                    has_privilege = True
                except:
                    pass
        
        elif object_type == 'DATABASE':
            if privilege.upper() in grants_str and (object_name.upper() in grants_str or 'ALL DATABASES' in grants_str):
                has_privilege = True
        
        elif object_type == 'SCHEMA':
            if privilege.upper() in grants_str and (object_name.upper() in grants_str or 'ALL SCHEMAS' in grants_str):
                has_privilege = True
        
        elif object_type == 'INTEGRATION':
            try:
                integrations = session.sql("SHOW API INTEGRATIONS").collect()
                git_integrations = [i for i in integrations if 'git' in str(i).lower()]
                if git_integrations:
                    has_privilege = True
            except:
                pass
        
        if not has_privilege:
            missing.append({
                'privilege': privilege,
                'object_type': object_type,
                'object_name': object_name
            })
    
    for opt in requirements.get('optional', []):
        privilege = opt['privilege']
        object_type = opt['object_type']
        
        has_privilege = False
        if privilege.upper() in grants_str and object_type.upper() in grants_str:
            has_privilege = True
        
        if not has_privilege:
            warnings.append(f"Optional: {privilege} on {object_type} - {opt.get('reason', '')}")
    
    if missing:
        if operation_type == 'git_integration_create':
            suggestions['accountadmin'] = f"""
USE ROLE ACCOUNTADMIN;
GRANT CREATE INTEGRATION ON ACCOUNT TO ROLE {current_role};
USE ROLE {current_role};
"""
            suggestions['workaround'] = "Use pre-configured integrations: DEMO_GIT_GITHUB_PUBLIC, DEMO_GIT_GITLAB_PUBLIC, DEMO_GIT_ALL_PUBLIC"
        
        elif operation_type in ['demo_install_zip', 'demo_install_git']:
            grant_statements = []
            for m in missing:
                if m['object_type'] == 'ACCOUNT':
                    grant_statements.append(f"GRANT {m['privilege']} ON ACCOUNT TO ROLE {current_role};")
                elif m['object_name']:
                    grant_statements.append(f"GRANT {m['privilege']} ON {m['object_type']} {m['object_name']} TO ROLE {current_role};")
            
            suggestions['grant_sql'] = f"""
USE ROLE ACCOUNTADMIN;
{chr(10).join(grant_statements)}
USE ROLE {current_role};
"""
        
        elif operation_type == 'infrastructure':
            suggestions['grant_sql'] = f"""
USE ROLE ACCOUNTADMIN;
GRANT CREATE DATABASE ON ACCOUNT TO ROLE {current_role};
GRANT CREATE SCHEMA ON ACCOUNT TO ROLE {current_role};
USE ROLE {current_role};
"""
            suggestions['alternative'] = f"Ask admin to run scripts/deploy_snowpack.sql as ACCOUNTADMIN, then grant usage to your role."
    
    has_all = len(missing) == 0
    return has_all, missing, warnings, suggestions


def display_privilege_check(session, operation_type, operation_name=None):
    """
    Display privilege check UI component in Streamlit.
    
    Args:
        session: Snowpark session
        operation_type: Type of operation (see check_required_privileges)
        operation_name: Human-readable operation name for display
    
    Returns:
        bool: True if has required privileges, False otherwise
    """
    if operation_name is None:
        operation_name = operation_type.replace('_', ' ').title()
    
    has_privs, missing, warnings, suggestions = check_required_privileges(session, operation_type)
    current_role = session.get_current_role()
    
    if has_privs:
        st.success(f"✅ **Privilege Check Passed** - You can {operation_name}")
        with st.expander("View privilege details", expanded=False):
            st.write(f"**Current Role:** `{current_role}`")
            st.write(f"**Operation:** {operation_name}")
            st.write("**Status:** All required privileges present")
            
            if warnings:
                st.info("**Optional privileges missing:**")
                for w in warnings:
                    st.write(f"  - {w}")
        return True
    else:
        st.error(f"❌ **Insufficient Privileges** - Cannot {operation_name}")
        
        st.write(f"**Current Role:** `{current_role}`")
        st.write(f"**Missing Privileges:**")
        
        for m in missing:
            if m['object_name']:
                st.write(f"  - `{m['privilege']}` on {m['object_type']} `{m['object_name']}`")
            else:
                st.write(f"  - `{m['privilege']}` on {m['object_type']}")
        
        if suggestions:
            st.markdown("---")
            st.markdown("### 🔧 How to Fix")
            
            if 'workaround' in suggestions:
                st.info(f"**💡 Workaround (No Admin Needed):**\n\n{suggestions['workaround']}")
            
            if 'grant_sql' in suggestions:
                st.markdown("**Ask your admin to run this SQL:**")
                st.code(suggestions['grant_sql'].strip(), language='sql')
                
                if st.button("📋 Copy SQL to Clipboard", key=f"copy_sql_{operation_type}"):
                    st.success("SQL copied! (Use Ctrl+C on the code block above)")
            
            if 'accountadmin' in suggestions:
                st.markdown("**If you have ACCOUNTADMIN access:**")
                st.code(suggestions['accountadmin'].strip(), language='sql')
            
            if 'alternative' in suggestions:
                st.info(f"**Alternative:** {suggestions['alternative']}")
        
        if warnings:
            with st.expander("⚠️ Additional warnings"):
                for w in warnings:
                    st.write(f"  - {w}")
        
        return False

