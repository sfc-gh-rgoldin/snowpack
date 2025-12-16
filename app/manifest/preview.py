"""Installation preview generation for Snowpack."""

import os
from .parser import parse_setup_sql_objects, get_scripts_from_manifest, parse_multi_script_objects


def generate_installation_preview(manifest, setup_sql_content=None, demo_path=None, source='local', session=None):
    """
    Generate a comprehensive installation preview combining manifest and SQL analysis.
    
    Returns structured preview data with categories and objects.
    """
    preview = {
        'infrastructure': {
            'databases': [],
            'schemas': [],
            'warehouses': [],
            'stages': []
        },
        'data_objects': {
            'tables': [],
            'views': [],
            'file_formats': []
        },
        'code_objects': {
            'functions': [],
            'procedures': [],
            'streams': [],
            'tasks': [],
            'dynamic_tables': []
        },
        'cortex_ai': {
            'agents': [],
            'cortex_search': [],
            'semantic_models': []
        },
        'security': {
            'roles': [],
            'users': [],
            'grants': []
        },
        'streamlit_apps': [],
        'data_files': [],
        'summary': {
            'total_objects': 0,
            'estimated_time': 0
        }
    }
    
    # Track names to avoid duplicates
    seen_names = {
        'databases': set(),
        'schemas': set(),
        'warehouses': set(),
        'stages': set()
    }
    
    # 1. Extract from manifest requirements
    requirements = manifest.get('requirements', {})
    
    # Databases
    for db in requirements.get('databases', []):
        name = db.get('name', '')
        if name and name.upper() not in seen_names['databases']:
            seen_names['databases'].add(name.upper())
            preview['infrastructure']['databases'].append({
                'name': name,
                'full_name': name,
                'sql': f"CREATE DATABASE IF NOT EXISTS {name}",
                'comment': db.get('comment', ''),
                'source': 'manifest'
            })
    
    # Schemas
    for schema in requirements.get('schemas', []):
        full_name = f"{schema.get('database', '')}.{schema.get('name', '')}"
        if full_name and full_name.upper() not in seen_names['schemas']:
            seen_names['schemas'].add(full_name.upper())
            preview['infrastructure']['schemas'].append({
                'name': schema.get('name', ''),
                'full_name': full_name,
                'sql': f"CREATE SCHEMA IF NOT EXISTS {full_name}",
                'comment': schema.get('comment', ''),
                'source': 'manifest'
            })
    
    # Warehouses
    for wh in requirements.get('warehouses', []):
        name = wh.get('name', '')
        if name and name.upper() not in seen_names['warehouses']:
            seen_names['warehouses'].add(name.upper())
            size = wh.get('size', 'SMALL')
            preview['infrastructure']['warehouses'].append({
                'name': name,
                'full_name': name,
                'sql': f"CREATE WAREHOUSE IF NOT EXISTS {name}\n  WAREHOUSE_SIZE = '{size}'\n  AUTO_SUSPEND = {wh.get('auto_suspend', 300)}\n  AUTO_RESUME = {'TRUE' if wh.get('auto_resume', True) else 'FALSE'}",
                'comment': wh.get('comment', ''),
                'size': size,
                'source': 'manifest'
            })
    
    # Stages
    for stage in requirements.get('stages', []):
        full_name = f"{stage.get('database', '')}.{stage.get('schema', '')}.{stage.get('name', '')}"
        if full_name and full_name.upper() not in seen_names['stages']:
            seen_names['stages'].add(full_name.upper())
            preview['infrastructure']['stages'].append({
                'name': stage.get('name', ''),
                'full_name': full_name,
                'sql': f"CREATE STAGE IF NOT EXISTS {full_name}",
                'comment': stage.get('comment', ''),
                'source': 'manifest'
            })
    
    # Streamlit apps from manifest
    streamlit_apps = manifest.get('artifacts', {}).get('streamlit_apps', [])
    for app in streamlit_apps:
        preview['streamlit_apps'].append({
            'name': app.get('name', ''),
            'full_name': f"{app.get('database', '')}.{app.get('schema', '')}.{app.get('name', '')}",
            'main_file': app.get('main_file', ''),
            'warehouse': app.get('warehouse', ''),
            'source': 'manifest'
        })
    
    # Data files from manifest - extract database/schema from target_stage
    data_files = manifest.get('artifacts', {}).get('data_files', [])
    for df in data_files:
        target_stage = df.get('target_stage', '')
        load_table = df.get('load_table', '')
        
        # Parse database and schema from target_stage
        df_database = None
        df_schema = None
        if target_stage:
            stage_path = target_stage.lstrip('@')
            parts = stage_path.split('.')
            if len(parts) >= 2:
                df_database = parts[0]
                df_schema = parts[1]
        
        # Or from load_table if available
        if load_table and not df_database:
            parts = load_table.split('.')
            if len(parts) >= 2:
                df_database = parts[0]
                df_schema = parts[1]
        
        file_entry = {
            'name': df.get('source', ''),
            'target_stage': target_stage,
            'load_table': load_table,
            'source': 'manifest',
            'database': df_database,
            'schema': df_schema,
            'is_semantic_model': False
        }
        
        # Check if this is a semantic model file
        source_name = df.get('source', '').lower()
        if 'semantic' in source_name and (source_name.endswith('.yaml') or source_name.endswith('.yml')):
            file_entry['is_semantic_model'] = True
            preview['cortex_ai']['semantic_models'].append({
                'name': df.get('source', ''),
                'target_stage': target_stage,
                'database': df_database,
                'schema': df_schema,
                'source': 'manifest'
            })
        
        preview['data_files'].append(file_entry)
    
    # 2. Parse SQL scripts for additional objects
    # Try multi-script parsing first if demo_path is provided
    sql_objects = None
    
    if demo_path:
        scripts_config = get_scripts_from_manifest(manifest)
        multi_result = parse_multi_script_objects(scripts_config, demo_path, source, session)
        if multi_result['scripts_parsed']:
            sql_objects = multi_result['objects']
    
    # Fall back to single script content if provided
    if sql_objects is None and setup_sql_content:
        sql_objects = parse_setup_sql_objects(setup_sql_content)
    
    if sql_objects:
        
        # Add SQL objects, checking for duplicates in infrastructure
        for db in sql_objects.get('databases', []):
            if db['full_name'].upper() not in seen_names['databases']:
                seen_names['databases'].add(db['full_name'].upper())
                db['source'] = 'sql'
                preview['infrastructure']['databases'].append(db)
        
        for schema in sql_objects.get('schemas', []):
            if schema['full_name'].upper() not in seen_names['schemas']:
                seen_names['schemas'].add(schema['full_name'].upper())
                schema['source'] = 'sql'
                preview['infrastructure']['schemas'].append(schema)
        
        for wh in sql_objects.get('warehouses', []):
            if wh['full_name'].upper() not in seen_names['warehouses']:
                seen_names['warehouses'].add(wh['full_name'].upper())
                wh['source'] = 'sql'
                preview['infrastructure']['warehouses'].append(wh)
        
        for stage in sql_objects.get('stages', []):
            if stage['full_name'].upper() not in seen_names['stages']:
                seen_names['stages'].add(stage['full_name'].upper())
                stage['source'] = 'sql'
                preview['infrastructure']['stages'].append(stage)
        
        # Add data objects
        for table in sql_objects.get('tables', []):
            table['source'] = 'sql'
            preview['data_objects']['tables'].append(table)
        
        for view in sql_objects.get('views', []):
            view['source'] = 'sql'
            preview['data_objects']['views'].append(view)
        
        for ff in sql_objects.get('file_formats', []):
            ff['source'] = 'sql'
            preview['data_objects']['file_formats'].append(ff)
        
        # Add code objects
        for func in sql_objects.get('functions', []):
            func['source'] = 'sql'
            preview['code_objects']['functions'].append(func)
        
        for proc in sql_objects.get('procedures', []):
            proc['source'] = 'sql'
            preview['code_objects']['procedures'].append(proc)
        
        for stream in sql_objects.get('streams', []):
            stream['source'] = 'sql'
            preview['code_objects']['streams'].append(stream)
        
        for task in sql_objects.get('tasks', []):
            task['source'] = 'sql'
            preview['code_objects']['tasks'].append(task)
        
        for dt in sql_objects.get('dynamic_tables', []):
            dt['source'] = 'sql'
            preview['code_objects']['dynamic_tables'].append(dt)
        
        # Add Cortex/AI objects
        for agent in sql_objects.get('agents', []):
            agent['source'] = 'sql'
            preview['cortex_ai']['agents'].append(agent)
        
        for css in sql_objects.get('cortex_search', []):
            css['source'] = 'sql'
            preview['cortex_ai']['cortex_search'].append(css)
        
        # Add security objects (roles, users, grants)
        for role in sql_objects.get('roles', []):
            role['source'] = 'sql'
            preview['security']['roles'].append(role)
        
        for user in sql_objects.get('users', []):
            user['source'] = 'sql'
            preview['security']['users'].append(user)
        
        for grant in sql_objects.get('grants', []):
            grant['source'] = 'sql'
            preview['security']['grants'].append(grant)
    
    # 3. Calculate summary
    total = 0
    for category in ['infrastructure', 'data_objects', 'code_objects', 'cortex_ai', 'security']:
        for obj_list in preview[category].values():
            total += len(obj_list)
    total += len(preview['streamlit_apps'])
    total += len(preview['data_files'])
    
    preview['summary']['total_objects'] = total
    preview['summary']['estimated_time'] = manifest.get('metadata', {}).get('estimated_install_time_minutes', 5)
    
    return preview


def build_hierarchy(preview_data):
    """
    Build a hierarchical structure: DB -> Schema -> Objects
    Returns dict organized by database containing schemas containing objects.
    Keys are normalized to UPPERCASE for consistent matching.
    """
    hierarchy = {}
    
    # Helper to add object to hierarchy
    def add_to_hierarchy(obj, obj_type):
        db = obj.get('database', '_default')
        schema = obj.get('schema', '_default')
        
        # Try to extract from full_name if not set
        if db == '_default' and 'full_name' in obj:
            parts = obj['full_name'].split('.')
            if len(parts) >= 3:
                db, schema = parts[0], parts[1]
            elif len(parts) == 2:
                schema = parts[0]
        
        # Normalize to uppercase for consistent matching
        db = db.upper() if db and db != '_default' else db
        schema = schema.upper() if schema and schema != '_default' else schema
        
        if db not in hierarchy:
            hierarchy[db] = {'schemas': {}, 'objects': []}
        if schema not in hierarchy[db]['schemas']:
            hierarchy[db]['schemas'][schema] = {
                'tables': [], 'views': [], 'functions': [], 
                'procedures': [], 'streams': [], 'tasks': [],
                'dynamic_tables': [], 'file_formats': [], 'stages': [],
                'agents': [], 'cortex_search': [],
                'data_files': [], 'semantic_models': [], 'streamlit_apps': []
            }
        
        if obj_type in hierarchy[db]['schemas'][schema]:
            hierarchy[db]['schemas'][schema][obj_type].append(obj)
    
    # Add data objects
    for table in preview_data['data_objects']['tables']:
        add_to_hierarchy(table, 'tables')
    for view in preview_data['data_objects']['views']:
        add_to_hierarchy(view, 'views')
    for ff in preview_data['data_objects']['file_formats']:
        add_to_hierarchy(ff, 'file_formats')
    
    # Add code objects
    for func in preview_data['code_objects']['functions']:
        add_to_hierarchy(func, 'functions')
    for proc in preview_data['code_objects']['procedures']:
        add_to_hierarchy(proc, 'procedures')
    for stream in preview_data['code_objects']['streams']:
        add_to_hierarchy(stream, 'streams')
    for task in preview_data['code_objects']['tasks']:
        add_to_hierarchy(task, 'tasks')
    for dt in preview_data['code_objects']['dynamic_tables']:
        add_to_hierarchy(dt, 'dynamic_tables')
    
    # Add Cortex/AI objects
    for agent in preview_data['cortex_ai']['agents']:
        add_to_hierarchy(agent, 'agents')
    for css in preview_data['cortex_ai']['cortex_search']:
        add_to_hierarchy(css, 'cortex_search')
    for sm in preview_data['cortex_ai']['semantic_models']:
        add_to_hierarchy(sm, 'semantic_models')
    
    # Add stages
    for stage in preview_data['infrastructure']['stages']:
        add_to_hierarchy(stage, 'stages')
    
    # Add data files (with their database/schema context)
    for df in preview_data.get('data_files', []):
        if df.get('database') and df.get('schema'):
            add_to_hierarchy(df, 'data_files')
    
    # Add streamlit apps
    for app in preview_data.get('streamlit_apps', []):
        # Extract db/schema from full_name
        full_name = app.get('full_name', '')
        parts = full_name.split('.')
        if len(parts) >= 2:
            app['database'] = parts[0]
            app['schema'] = parts[1]
            add_to_hierarchy(app, 'streamlit_apps')
    
    return hierarchy

