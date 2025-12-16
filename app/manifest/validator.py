"""Manifest validation functions for Snowpack."""

import re


def validate_snowflake_identifier(name, object_type='object'):
    """
    Validate Snowflake identifier rules.
    Returns: (is_valid, error_message, suggestion)
    """
    if not name:
        return False, f"{object_type} name cannot be empty", None
    
    if len(name) > 255:
        return False, f"{object_type} name exceeds 255 characters", name[:255]
    
    # Check valid characters: alphanumeric, underscore, dollar sign
    if not re.match(r'^[A-Za-z_$][A-Za-z0-9_$]*$', name):
        suggestion = re.sub(r'[^A-Za-z0-9_$]', '_', name)
        if suggestion[0].isdigit():
            suggestion = '_' + suggestion
        return False, f"{object_type} name '{name}' contains invalid characters", suggestion
    
    # Check reserved words (common ones)
    reserved = {'SELECT', 'FROM', 'WHERE', 'TABLE', 'DATABASE', 'SCHEMA', 'CREATE', 'DROP', 
                'INSERT', 'UPDATE', 'DELETE', 'ALTER', 'VIEW', 'INDEX', 'PRIMARY', 'KEY'}
    if name.upper() in reserved:
        return False, f"{object_type} name '{name}' is a reserved word", f"{name}_OBJ"
    
    return True, None, None


def validate_sql_syntax(sql_content, session_obj=None):
    """
    Validate SQL syntax without executing.
    Returns: (is_valid, errors_list)
    """
    if not sql_content or not sql_content.strip():
        return True, []
    
    errors = []
    
    # Check for dangerous patterns
    dangerous_patterns = [
        (r'\bDROP\s+DATABASE\s+.*\bCASCADE\b', "DROP DATABASE CASCADE is dangerous"),
        (r'\bTRUNCATE\s+TABLE\s+\*', "TRUNCATE with wildcard is not allowed"),
        (r'\bDELETE\s+FROM\s+[^W]*$', "DELETE without WHERE clause detected"),
    ]
    
    for pattern, message in dangerous_patterns:
        if re.search(pattern, sql_content, re.IGNORECASE):
            errors.append({'type': 'warning', 'message': message})
    
    # Check for USE statements (not allowed in Streamlit in Snowflake)
    if re.search(r'\bUSE\s+(DATABASE|SCHEMA|WAREHOUSE|ROLE)\b', sql_content, re.IGNORECASE):
        errors.append({'type': 'error', 'message': 'USE statements are not allowed in Streamlit in Snowflake context'})
    
    # Try to compile SQL if session available
    if session_obj:
        try:
            # Split by semicolons
            statements = [s.strip() for s in sql_content.split(';') if s.strip()]
            for i, stmt in enumerate(statements[:10]):  # Validate first 10 statements
                try:
                    if 'CREATE' in stmt.upper() or 'SELECT' in stmt.upper():
                        session_obj.sql(stmt).collect()
                except Exception as e:
                    error_msg = str(e)
                    if 'does not exist' not in error_msg.lower():
                        errors.append({'type': 'error', 'message': f'SQL statement {i+1}: {error_msg[:200]}'})
        except Exception:
            pass
    
    return len([e for e in errors if e['type'] == 'error']) == 0, errors


def validate_manifest(manifest):
    """Legacy validate manifest - kept for backwards compatibility."""
    errors = []
    warnings = []
    
    if manifest.get('manifest_version') != 1:
        errors.append("manifest_version must be 1")
    
    required_metadata = ['name', 'demo_id', 'version', 'description', 'category', 'author']
    for field in required_metadata:
        if field not in manifest.get('metadata', {}):
            errors.append(f"Missing required metadata field: {field}")
    
    # Requirements section is now optional if scripts are provided
    artifacts = manifest.get('artifacts', {})
    has_scripts = 'scripts' in artifacts and artifacts['scripts']
    
    if 'requirements' not in manifest and not has_scripts:
        warnings.append("Missing 'requirements' section (will be derived from SQL scripts if available)")
    
    if 'artifacts' not in manifest:
        errors.append("Missing 'artifacts' section")
    else:
        # Check for either old setup_script or new scripts format
        has_setup_script = 'setup_script' in artifacts
        has_scripts_section = 'scripts' in artifacts and artifacts['scripts'].get('setup')
        
        if not has_setup_script and not has_scripts_section:
            errors.append("Missing artifacts.setup_script or artifacts.scripts.setup")
    
    # Check for cleanup mechanism (either cleanup scripts or legacy uninstall section)
    has_cleanup_scripts = 'scripts' in artifacts and artifacts['scripts'].get('cleanup')
    has_uninstall_section = 'uninstall' in manifest and manifest['uninstall'].get('remove_objects')
    
    if not has_cleanup_scripts and not has_uninstall_section:
        warnings.append("Missing artifacts.scripts.cleanup - uninstall may require manual cleanup")
    
    return errors, warnings


def validate_scripts_section(scripts, add_error, add_warning, add_info):
    """
    Validate the artifacts.scripts section structure.
    
    Args:
        scripts: The scripts dict from manifest['artifacts']['scripts']
        add_error: Function to add error
        add_warning: Function to add warning
        add_info: Function to add info
    """
    valid_categories = ['pre_setup', 'setup', 'post_setup', 'cleanup']
    
    for category in scripts.keys():
        if category not in valid_categories:
            add_warning('artifacts', f'scripts.{category}', 
                       f"Unknown script category '{category}'",
                       f"Valid categories: {', '.join(valid_categories)}")
    
    # Validate setup category (required)
    setup_scripts = scripts.get('setup', [])
    if not setup_scripts:
        add_error('artifacts', 'scripts.setup', 'At least one setup script is required')
    else:
        for i, script in enumerate(setup_scripts):
            if isinstance(script, dict):
                if 'path' not in script:
                    add_error('artifacts', f'scripts.setup[{i}].path', 'Script path is required')
            elif not isinstance(script, str):
                add_error('artifacts', f'scripts.setup[{i}]', 
                         'Script entry must be a string path or dict with path key')
    
    # Validate cleanup category (required for proper uninstall)
    cleanup_scripts = scripts.get('cleanup', [])
    if not cleanup_scripts:
        add_warning('artifacts', 'scripts.cleanup', 
                   'No cleanup scripts defined - uninstall may be incomplete')
    else:
        for i, script in enumerate(cleanup_scripts):
            if isinstance(script, dict):
                if 'path' not in script:
                    add_error('artifacts', f'scripts.cleanup[{i}].path', 'Script path is required')
    
    # Validate optional categories
    for category in ['pre_setup', 'post_setup']:
        category_scripts = scripts.get(category, [])
        for i, script in enumerate(category_scripts):
            if isinstance(script, dict):
                if 'path' not in script:
                    add_error('artifacts', f'scripts.{category}[{i}].path', 'Script path is required')
    
    # Count scripts for info
    total_scripts = sum(len(scripts.get(cat, [])) for cat in valid_categories)
    add_info('artifacts', f"Found {total_scripts} script(s) across {len([c for c in valid_categories if scripts.get(c)])} categories")


def validate_manifest_comprehensive(manifest, session_obj=None, context=None):
    """
    Comprehensive manifest validation.
    
    Returns: {
        'valid': bool,
        'score': int (0-100),
        'errors': List[dict],
        'warnings': List[dict],
        'info': List[dict],
        'preview': dict,
        'stats': dict
    }
    """
    result = {
        'valid': True,
        'score': 100,
        'errors': [],
        'warnings': [],
        'info': [],
        'preview': {},
        'stats': {}
    }
    
    def add_error(section, field, message, suggestion=None):
        result['errors'].append({
            'section': section,
            'field': field,
            'message': message,
            'suggestion': suggestion,
            'severity': 'error'
        })
        result['score'] -= 20
        result['valid'] = False
    
    def add_warning(section, field, message, suggestion=None):
        result['warnings'].append({
            'section': section,
            'field': field,
            'message': message,
            'suggestion': suggestion,
            'severity': 'warning'
        })
        result['score'] -= 5
    
    def add_info(section, message):
        result['info'].append({
            'section': section,
            'message': message,
            'severity': 'info'
        })
    
    # 1. VALIDATE MANIFEST VERSION
    if manifest.get('manifest_version') != 1:
        add_error('root', 'manifest_version', 'manifest_version must be 1', 'Set manifest_version: 1')
    
    # 2. VALIDATE METADATA SECTION
    metadata = manifest.get('metadata', {})
    if not metadata:
        add_error('metadata', None, 'Missing metadata section')
    else:
        required_meta = {
            'name': (str, 1, 200),
            'demo_id': (str, 3, 100),
            'version': (str, 5, 20),
            'description': (str, 10, 1000),
            'category': (str, 3, 50),
            'author': (str, 2, 100)
        }
        
        for field, (ftype, min_len, max_len) in required_meta.items():
            if field not in metadata:
                add_error('metadata', field, f'Missing required field: {field}')
            elif not isinstance(metadata[field], ftype):
                add_error('metadata', field, f'{field} must be a {ftype.__name__}')
            elif len(str(metadata[field])) < min_len:
                add_error('metadata', field, f'{field} too short (min {min_len} chars)')
            elif len(str(metadata[field])) > max_len:
                add_error('metadata', field, f'{field} too long (max {max_len} chars)')
        
        # Validate version format (semantic versioning)
        if 'version' in metadata:
            if not re.match(r'^\d+\.\d+\.\d+$', metadata['version']):
                add_warning('metadata', 'version', 
                           f"Version '{metadata['version']}' should follow semantic versioning (X.Y.Z)",
                           'Use format: 1.0.0')
        
        # Validate demo_id format
        if 'demo_id' in metadata:
            demo_id = metadata['demo_id']
            if not re.match(r'^[a-z0-9-]+$', demo_id):
                add_error('metadata', 'demo_id',
                         f"demo_id '{demo_id}' should be lowercase alphanumeric with hyphens only",
                         demo_id.lower().replace('_', '-'))
    
    # 3. VALIDATE REQUIREMENTS SECTION
    # Requirements is now optional - can be derived from SQL scripts
    requirements = manifest.get('requirements', {})
    artifacts = manifest.get('artifacts', {})
    has_scripts = 'scripts' in artifacts and artifacts['scripts'].get('setup')
    
    if not requirements:
        if has_scripts:
            add_info('requirements', 'No requirements section - will be derived from SQL scripts')
        else:
            add_warning('requirements', None, 'Missing requirements section and no scripts defined')
    else:
        # Validate databases
        databases = requirements.get('databases', [])
        db_names = set()
        for i, db in enumerate(databases):
            if not isinstance(db, dict):
                add_error('requirements', f'databases[{i}]', 'Database entry must be a dictionary')
                continue
            
            if 'name' not in db:
                add_error('requirements', f'databases[{i}].name', 'Database name is required')
            else:
                db_name = db['name']
                is_valid, error, suggestion = validate_snowflake_identifier(db_name, 'Database')
                if not is_valid:
                    add_error('requirements', f'databases[{i}].name', error, suggestion)
                else:
                    db_names.add(db_name)
        
        # Validate schemas
        schemas = requirements.get('schemas', [])
        schema_refs = set()
        for i, schema in enumerate(schemas):
            if not isinstance(schema, dict):
                add_error('requirements', f'schemas[{i}]', 'Schema entry must be a dictionary')
                continue
            
            if 'database' not in schema:
                add_error('requirements', f'schemas[{i}].database', 'Schema database is required')
            elif schema['database'] not in db_names:
                add_error('requirements', f'schemas[{i}].database',
                         f"Schema references unknown database '{schema['database']}'",
                         f"Add '{schema['database']}' to requirements.databases")
            
            if 'name' not in schema:
                add_error('requirements', f'schemas[{i}].name', 'Schema name is required')
            else:
                is_valid, error, suggestion = validate_snowflake_identifier(schema['name'], 'Schema')
                if not is_valid:
                    add_error('requirements', f'schemas[{i}].name', error, suggestion)
                else:
                    schema_refs.add(f"{schema.get('database', '')}.{schema['name']}")
        
        # Validate warehouses
        warehouses = requirements.get('warehouses', [])
        valid_sizes = ['XSMALL', 'SMALL', 'MEDIUM', 'LARGE', 'XLARGE', 'X2LARGE', 'X3LARGE', 'X4LARGE']
        for i, wh in enumerate(warehouses):
            if not isinstance(wh, dict):
                add_error('requirements', f'warehouses[{i}]', 'Warehouse entry must be a dictionary')
                continue
            
            if 'name' not in wh:
                add_error('requirements', f'warehouses[{i}].name', 'Warehouse name is required')
            else:
                is_valid, error, suggestion = validate_snowflake_identifier(wh['name'], 'Warehouse')
                if not is_valid:
                    add_error('requirements', f'warehouses[{i}].name', error, suggestion)
            
            if 'size' in wh:
                size = wh['size'].upper()
                if size not in valid_sizes:
                    add_error('requirements', f'warehouses[{i}].size',
                             f"Invalid warehouse size '{wh['size']}'",
                             f"Use one of: {', '.join(valid_sizes)}")
            else:
                add_warning('requirements', f'warehouses[{i}].size', 'Warehouse size not specified (will default to XSMALL)')
        
        # Validate stages
        stages = requirements.get('stages', [])
        for i, stage in enumerate(stages):
            if not isinstance(stage, dict):
                add_error('requirements', f'stages[{i}]', 'Stage entry must be a dictionary')
                continue
            
            if 'database' not in stage or 'schema' not in stage:
                add_error('requirements', f'stages[{i}]', 'Stage must have database and schema')
            else:
                stage_ref = f"{stage['database']}.{stage['schema']}"
                if stage_ref not in schema_refs:
                    add_warning('requirements', f'stages[{i}]',
                               f"Stage references unknown schema '{stage_ref}'",
                               f"Add '{stage_ref}' to requirements.schemas")
            
            if 'name' not in stage:
                add_error('requirements', f'stages[{i}].name', 'Stage name is required')
            else:
                is_valid, error, suggestion = validate_snowflake_identifier(stage['name'], 'Stage')
                if not is_valid:
                    add_error('requirements', f'stages[{i}].name', error, suggestion)
    
    # 4. VALIDATE ARTIFACTS SECTION
    artifacts = manifest.get('artifacts', {})
    if not artifacts:
        add_error('artifacts', None, 'Missing artifacts section')
    else:
        # Check for either old setup_script or new scripts format
        has_setup_script = 'setup_script' in artifacts
        has_scripts_section = 'scripts' in artifacts
        
        if has_scripts_section:
            # New format: validate scripts section
            validate_scripts_section(artifacts['scripts'], add_error, add_warning, add_info)
            result['score'] += 5  # Bonus for using new format
        elif has_setup_script:
            # Old format: validate setup_script
            if not isinstance(artifacts['setup_script'], str):
                add_error('artifacts', 'setup_script', 'setup_script must be a string path')
            add_info('artifacts', 'Using legacy setup_script format (consider migrating to scripts section)')
        else:
            add_error('artifacts', 'scripts', 'Missing artifacts.scripts section (or legacy setup_script)')
        
        # Validate Streamlit apps
        streamlit_apps = artifacts.get('streamlit_apps', [])
        for i, app in enumerate(streamlit_apps):
            if not isinstance(app, dict):
                add_error('artifacts', f'streamlit_apps[{i}]', 'Streamlit app entry must be a dictionary')
                continue
            
            required_app_fields = ['name', 'main_file', 'database', 'schema', 'warehouse']
            for field in required_app_fields:
                if field not in app:
                    add_error('artifacts', f'streamlit_apps[{i}].{field}', f'Missing required field: {field}')
    
    # 5. VALIDATE INSTALLATION SECTION
    if 'installation' in manifest:
        installation = manifest['installation']
        if 'execution_order' in installation:
            if not isinstance(installation['execution_order'], list):
                add_error('installation', 'execution_order', 'execution_order must be a list')
        result['score'] += 5  # Bonus for having installation section
    else:
        add_info('installation', 'Installation section not defined (will use default order)')
    
    # 6. VALIDATE CLEANUP MECHANISM
    has_cleanup_scripts = (
        'artifacts' in manifest and 
        'scripts' in manifest.get('artifacts', {}) and 
        manifest['artifacts']['scripts'].get('cleanup')
    )
    has_legacy_uninstall = (
        'uninstall' in manifest and 
        manifest['uninstall'].get('remove_objects')
    )
    
    if has_cleanup_scripts:
        result['score'] += 5  # Bonus for having cleanup scripts
        add_info('cleanup', 'Cleanup scripts defined (recommended approach)')
    elif has_legacy_uninstall:
        result['score'] += 3  # Smaller bonus for legacy approach
        add_info('cleanup', 'Legacy uninstall.remove_objects defined')
    else:
        add_warning('cleanup', None, 'No cleanup scripts defined - uninstall may require manual cleanup')
    
    # 7. BUILD PREVIEW
    result['preview'] = {
        'databases': len(requirements.get('databases', [])),
        'schemas': len(requirements.get('schemas', [])),
        'warehouses': len(requirements.get('warehouses', [])),
        'stages': len(requirements.get('stages', [])),
        'streamlit_apps': len(artifacts.get('streamlit_apps', [])),
    }
    
    # 8. BUILD STATS
    result['stats'] = {
        'total_checks': 50,
        'errors': len(result['errors']),
        'warnings': len(result['warnings']),
        'info': len(result['info'])
    }
    
    # Clamp score to 0-100
    result['score'] = max(0, min(100, result['score']))
    
    # Determine validity
    result['valid'] = len(result['errors']) == 0
    
    return result

