"""Manifest parsing functions for Snowpack."""

import yaml
import re
import os
import streamlit as st


def parse_manifest(manifest_content):
    """Parse YAML manifest content."""
    try:
        return yaml.safe_load(manifest_content)
    except yaml.YAMLError as e:
        st.error(f"Failed to parse manifest: {str(e)}")
        return None


def get_scripts_from_manifest(manifest):
    """
    Extract scripts configuration from manifest.
    
    Supports both old format (setup_script) and new format (scripts categories).
    
    Returns:
        dict with categories: {
            'pre_setup': [{'path': ..., 'description': ...}, ...],
            'setup': [...],
            'post_setup': [...],
            'cleanup': [...]
        }
    """
    artifacts = manifest.get('artifacts', {})
    
    # Check for new scripts format
    if 'scripts' in artifacts:
        scripts = artifacts['scripts']
        return {
            'pre_setup': scripts.get('pre_setup', []),
            'setup': scripts.get('setup', []),
            'post_setup': scripts.get('post_setup', []),
            'cleanup': scripts.get('cleanup', [])
        }
    
    # Fall back to old setup_script format (convert to new structure)
    if 'setup_script' in artifacts:
        return {
            'pre_setup': [],
            'setup': [{'path': artifacts['setup_script'], 'description': 'Main setup script'}],
            'post_setup': [],
            'cleanup': []
        }
    
    return {
        'pre_setup': [],
        'setup': [],
        'post_setup': [],
        'cleanup': []
    }


def read_script_content(script_path, demo_path, source='local', session=None):
    """
    Read SQL script content from local filesystem or Snowflake stage.
    
    Args:
        script_path: Relative path to script within demo
        demo_path: Base path to demo (local directory or stage path)
        source: 'local' or 'stage'
        session: Snowpark session (required for stage source)
    
    Returns:
        Script content as string, or None if not found
    """
    if source == 'local':
        full_path = os.path.join(demo_path, script_path)
        if os.path.exists(full_path):
            try:
                with open(full_path, 'r') as f:
                    return f.read()
            except Exception as e:
                st.warning(f"Could not read script {script_path}: {str(e)}")
                return None
        return None
    else:
        # Stage source - needs session
        if session is None:
            return None
        try:
            from installer.file_ops import read_file_from_stage
            stage_path = f"{demo_path}/{script_path}"
            return read_file_from_stage(session, stage_path)
        except Exception as e:
            st.warning(f"Could not read script from stage {script_path}: {str(e)}")
            return None


def parse_multi_script_objects(scripts_config, demo_path, source='local', session=None):
    """
    Parse multiple SQL scripts and build unified object inventory.
    
    Parses all scripts from all categories (pre_setup, setup, post_setup)
    and merges the extracted objects into a single inventory.
    
    Args:
        scripts_config: Dict with category keys from get_scripts_from_manifest()
        demo_path: Base path to demo files
        source: 'local' or 'stage'
        session: Snowpark session (required for stage source)
    
    Returns:
        dict with:
            - 'objects': merged object inventory (same structure as parse_setup_sql_objects)
            - 'scripts_parsed': list of successfully parsed script paths
            - 'scripts_failed': list of scripts that couldn't be parsed
    """
    result = {
        'objects': {
            'tables': [],
            'views': [],
            'functions': [],
            'procedures': [],
            'streams': [],
            'tasks': [],
            'dynamic_tables': [],
            'agents': [],
            'cortex_search': [],
            'file_formats': [],
            'grants': [],
            'stages': [],
            'databases': [],
            'schemas': [],
            'warehouses': [],
            'roles': [],
            'users': []
        },
        'scripts_parsed': [],
        'scripts_failed': []
    }
    
    # Track seen objects to avoid duplicates (by full_name)
    seen = {obj_type: set() for obj_type in result['objects'].keys()}
    
    # Process scripts in category order: pre_setup -> setup -> post_setup
    # (cleanup is not parsed for preview - it's for uninstall)
    for category in ['pre_setup', 'setup', 'post_setup']:
        scripts = scripts_config.get(category, [])
        for script_entry in scripts:
            script_path = script_entry.get('path') if isinstance(script_entry, dict) else script_entry
            if not script_path:
                continue
            
            content = read_script_content(script_path, demo_path, source, session)
            if content is None:
                result['scripts_failed'].append(script_path)
                continue
            
            result['scripts_parsed'].append(script_path)
            
            # Parse this script's objects
            script_objects = parse_setup_sql_objects(content)
            
            # Merge into result, avoiding duplicates
            for obj_type, objs in script_objects.items():
                for obj in objs:
                    obj_key = obj.get('full_name', obj.get('name', '')).upper()
                    if obj_key and obj_key not in seen[obj_type]:
                        seen[obj_type].add(obj_key)
                        obj['source_script'] = script_path
                        result['objects'][obj_type].append(obj)
    
    return result


def parse_setup_sql_objects(script_content):
    """
    Parse setup.sql to extract CREATE statements and categorize objects.
    Tracks USE DATABASE/SCHEMA statements to determine context for unqualified names.
    
    Returns dict with object_type -> list of {name, sql, object_type} dicts.
    """
    if not script_content:
        return {}
    
    objects = {
        'tables': [],
        'views': [],
        'functions': [],
        'procedures': [],
        'streams': [],
        'tasks': [],
        'dynamic_tables': [],
        'agents': [],
        'cortex_search': [],
        'file_formats': [],
        'grants': [],
        'stages': [],
        'databases': [],
        'schemas': [],
        'warehouses': [],
        'roles': [],
        'users': []
    }
    
    # Track current context from USE statements
    current_database = None
    current_schema = None
    
    # Regex patterns for different object types
    patterns = {
        'dynamic_tables': r'CREATE\s+(?:OR\s+REPLACE\s+)?DYNAMIC\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s(]+)',
        'cortex_search': r'CREATE\s+(?:OR\s+REPLACE\s+)?CORTEX\s+SEARCH\s+SERVICE\s+([^\s(]+)',
        'agents': r'CREATE\s+(?:OR\s+REPLACE\s+)?AGENT\s+([^\s(]+)',
        'tables': r'CREATE\s+(?:OR\s+REPLACE\s+)?(?:TRANSIENT\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s(]+)',
        'views': r'CREATE\s+(?:OR\s+REPLACE\s+)?(?:SECURE\s+)?(?:MATERIALIZED\s+)?VIEW\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s(]+)',
        'functions': r'CREATE\s+(?:OR\s+REPLACE\s+)?(?:SECURE\s+)?FUNCTION\s+([^\s(]+)',
        'procedures': r'CREATE\s+(?:OR\s+REPLACE\s+)?PROCEDURE\s+([^\s(]+)',
        'streams': r'CREATE\s+(?:OR\s+REPLACE\s+)?STREAM\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s(]+)',
        'tasks': r'CREATE\s+(?:OR\s+REPLACE\s+)?TASK\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s(]+)',
        'file_formats': r'CREATE\s+(?:OR\s+REPLACE\s+)?FILE\s+FORMAT\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s(]+)',
        'stages': r'CREATE\s+(?:OR\s+REPLACE\s+)?STAGE\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s@(]+)',
        'databases': r'CREATE\s+(?:OR\s+REPLACE\s+)?(?:TRANSIENT\s+)?DATABASE\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s;(]+)',
        'schemas': r'CREATE\s+(?:OR\s+REPLACE\s+)?(?:TRANSIENT\s+)?SCHEMA\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s;(]+)',
        'warehouses': r'CREATE\s+(?:OR\s+REPLACE\s+)?WAREHOUSE\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s;(]+)',
        'roles': r'CREATE\s+(?:OR\s+REPLACE\s+)?ROLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s;(]+)',
        'users': r'CREATE\s+(?:OR\s+REPLACE\s+)?USER\s+(?:IF\s+NOT\s+EXISTS\s+)?([^\s;(]+)',
        'grants': r'(GRANT\s+[^;]+)'
    }
    
    # Patterns to detect USE statements
    use_database_pattern = r'USE\s+DATABASE\s+([^\s;]+)'
    use_schema_pattern = r'USE\s+SCHEMA\s+([^\s;]+)'
    
    # Split into statements for context
    statements = []
    current_stmt = []
    in_dollar_quote = False
    
    for line in script_content.split('\n'):
        stripped = line.strip()
        
        # Skip blank lines when not building a statement
        if not stripped and not current_stmt:
            continue
        
        # Skip pure comment lines when not building a statement
        if stripped.startswith('--') and not current_stmt:
            continue
            
        # Track $$ quoted blocks (for procedures, agents, etc.)
        dollar_count = stripped.count('$$')
        if dollar_count % 2 == 1:
            in_dollar_quote = not in_dollar_quote
        
        current_stmt.append(line)
        
        # Statement ends with ; and we're not in a $$ block
        if stripped.endswith(';') and not in_dollar_quote:
            stmt = '\n'.join(current_stmt)
            statements.append(stmt)
            current_stmt = []
    
    # Handle remaining statement
    if current_stmt:
        stmt = '\n'.join(current_stmt)
        if stmt.strip():
            statements.append(stmt)
    
    # Process each statement
    for stmt in statements:
        stmt_upper = stmt.upper()
        stmt_clean = stmt.strip()
        
        # Check for USE DATABASE statement
        use_db_match = re.search(use_database_pattern, stmt_clean, re.IGNORECASE)
        if use_db_match:
            current_database = use_db_match.group(1).strip().strip('"\'`').rstrip(';')
            continue
        
        # Check for USE SCHEMA statement
        use_schema_match = re.search(use_schema_pattern, stmt_clean, re.IGNORECASE)
        if use_schema_match:
            schema_val = use_schema_match.group(1).strip().strip('"\'`').rstrip(';')
            # Schema might be DB.SCHEMA or just SCHEMA
            if '.' in schema_val:
                parts = schema_val.split('.')
                current_database = parts[0]
                current_schema = parts[1]
            else:
                current_schema = schema_val
            continue
        
        # Skip other USE statements (USE WAREHOUSE, USE ROLE, etc.)
        if stmt_upper.strip().startswith('USE '):
            continue
        
        # Check each pattern (order matters - check specific patterns first)
        for obj_type, pattern in patterns.items():
            match = re.search(pattern, stmt, re.IGNORECASE | re.MULTILINE)
            if match:
                if obj_type == 'grants':
                    # For grants, the full match is the name
                    name = match.group(1).strip()
                else:
                    name = match.group(1).strip()
                
                # Clean up the name (remove quotes, trailing characters)
                name = name.strip('"\'`').rstrip(',;')
                
                # Extract just the object name (last part after dots)
                short_name = name.split('.')[-1] if '.' in name else name
                
                # Build the object entry
                obj_entry = {
                    'name': short_name,
                    'full_name': name,
                    'sql': stmt.strip()
                }
                
                # Extract language for functions and procedures
                if obj_type in ('functions', 'procedures'):
                    lang_match = re.search(r'LANGUAGE\s+(SQL|PYTHON|JAVA|SCALA|JAVASCRIPT|JS)\b', stmt, re.IGNORECASE)
                    if lang_match:
                        obj_entry['language'] = lang_match.group(1).upper()
                        if obj_entry['language'] == 'JS':
                            obj_entry['language'] = 'JAVASCRIPT'
                    else:
                        obj_entry['language'] = 'SQL'  # Default
                    
                    # Determine if it's a UDF, UDTF, or stored procedure
                    if obj_type == 'functions':
                        if 'RETURNS TABLE' in stmt_upper:
                            obj_entry['func_type'] = 'UDTF'
                        else:
                            obj_entry['func_type'] = 'UDF'
                    else:
                        obj_entry['func_type'] = 'Procedure'
                
                # Extract database and schema from full_name for hierarchy
                parts = name.split('.')
                if len(parts) >= 3:
                    obj_entry['database'] = parts[0]
                    obj_entry['schema'] = parts[1]
                elif len(parts) == 2:
                    # Could be DB.OBJECT or SCHEMA.OBJECT - assume SCHEMA.OBJECT
                    obj_entry['schema'] = parts[0]
                    # Apply current database context if available
                    if current_database:
                        obj_entry['database'] = current_database
                else:
                    # Unqualified name - apply current context
                    if current_database:
                        obj_entry['database'] = current_database
                    if current_schema:
                        obj_entry['schema'] = current_schema
                
                objects[obj_type].append(obj_entry)
                break  # Only match one pattern per statement
    
    return objects

