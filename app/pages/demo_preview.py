"""Demo preview page for Snowpack."""

import os
import streamlit as st
from manifest.preview import generate_installation_preview, build_hierarchy
from installer.file_ops import read_file_from_stage
from installer.directory_installer import install_demo_from_directory


def show_demo_preview_page(session):
    """
    Dedicated page for previewing a demo before installation.
    Shows only the selected demo with full preview and install/cancel options.
    """
    if 'preview_demo_info' not in st.session_state:
        st.error("No demo selected for preview")
        if st.button("← Back to Available Demos"):
            st.session_state['page'] = 'browser'
            st.rerun()
        return
    
    demo_info = st.session_state['preview_demo_info']
    manifest = demo_info['manifest']
    demo_name = manifest['metadata']['name']
    demo_id = manifest['metadata']['demo_id']
    source = demo_info['source']
    
    # Header with back button
    col_back, col_title = st.columns([1, 5])
    with col_back:
        if st.button("← Back", use_container_width=True):
            if 'preview_demo_info' in st.session_state:
                del st.session_state['preview_demo_info']
            if 'preview_data' in st.session_state:
                del st.session_state['preview_data']
            st.session_state['page'] = 'browser'
            st.rerun()
    with col_title:
        st.title(f"🔍 Installation Preview")
    
    # Demo info header
    location_badge = "📦 Stage" if source == 'stage' else "💻 Local"
    st.markdown(f"### {demo_name} {location_badge}")
    st.caption(f"ID: `{demo_id}` | Version: {manifest['metadata']['version']} | Category: {manifest['metadata']['category']}")
    st.markdown(f"_{manifest['metadata']['description']}_")
    
    st.markdown("---")
    
    # Generate preview data if not already cached
    if 'preview_data' not in st.session_state:
        setup_sql_content = None
        demo_path = demo_info.get('path')
        
        # For legacy single-script format, try to read setup.sql directly
        artifacts = manifest.get('artifacts', {})
        if 'setup_script' in artifacts and 'scripts' not in artifacts:
            try:
                setup_script_path = artifacts.get('setup_script', 'scripts/setup.sql')
                if source == 'local':
                    local_setup_path = os.path.join(demo_path, setup_script_path)
                    if os.path.exists(local_setup_path):
                        with open(local_setup_path, 'r') as f:
                            setup_sql_content = f.read()
                else:
                    stage_path = f"{demo_path}/{setup_script_path}"
                    setup_sql_content = read_file_from_stage(session, stage_path)
            except Exception as e:
                st.warning(f"Could not read setup.sql for preview: {str(e)}")
        
        # Generate preview with multi-script support
        st.session_state['preview_data'] = generate_installation_preview(
            manifest, 
            setup_sql_content=setup_sql_content,
            demo_path=demo_path,
            source=source,
            session=session
        )
    
    preview_data = st.session_state['preview_data']
    
    # Summary metrics
    col_total, col_time, col_author = st.columns(3)
    with col_total:
        st.metric("Total Objects", preview_data['summary']['total_objects'])
    with col_time:
        st.metric("Est. Time", f"~{preview_data['summary']['estimated_time']} min")
    with col_author:
        st.metric("Author", manifest['metadata'].get('author', 'Unknown'))
    
    st.markdown("---")
    
    # Build hierarchy for display
    hierarchy = build_hierarchy(preview_data)
    
    # Render preview sections
    _render_security_section(preview_data)
    _render_warehouses_section(preview_data)
    _render_databases_section(preview_data, hierarchy)
    _render_other_objects_section(preview_data)
    
    st.markdown("---")
    
    # Action buttons
    st.markdown("### Ready to Install?")
    
    col_install, col_cancel, col_spacer = st.columns([1, 1, 2])
    with col_install:
        if st.button("✅ Install Demo", type="primary", use_container_width=True):
            st.session_state['installing_from_preview'] = True
            st.rerun()
    with col_cancel:
        if st.button("❌ Cancel", use_container_width=True):
            if 'preview_demo_info' in st.session_state:
                del st.session_state['preview_demo_info']
            if 'preview_data' in st.session_state:
                del st.session_state['preview_data']
            st.session_state['page'] = 'browser'
            st.rerun()
    
    # Handle installation if triggered
    if st.session_state.get('installing_from_preview', False):
        st.markdown("---")
        result = install_demo_from_directory(session, demo_info)
        st.session_state['installing_from_preview'] = False
        
        if result:
            st.success("🎉 Demo installed successfully!")
            st.balloons()
            
            col_view, col_another = st.columns(2)
            with col_view:
                if st.button("View Installed Demos", type="primary", use_container_width=True):
                    if 'preview_demo_info' in st.session_state:
                        del st.session_state['preview_demo_info']
                    if 'preview_data' in st.session_state:
                        del st.session_state['preview_data']
                    st.session_state['page'] = 'installed'
                    st.rerun()
            with col_another:
                if st.button("Install Another Demo", use_container_width=True):
                    if 'preview_demo_info' in st.session_state:
                        del st.session_state['preview_demo_info']
                    if 'preview_data' in st.session_state:
                        del st.session_state['preview_data']
                    st.session_state['page'] = 'browser'
                    st.rerun()


def _render_security_section(preview_data):
    """Render security & access section."""
    roles = preview_data['security']['roles']
    users = preview_data['security']['users']
    grants = preview_data['security']['grants']
    
    with st.container(border=True):
        st.markdown("#### 🔐 Security & Access")
        
        if not roles and not users and not grants:
            st.caption("_No security objects will be installed._")
        else:
            if roles:
                st.markdown(f"**👤 Roles** ({len(roles)})")
                for role in roles:
                    with st.popover(f"👤 {role['name']}", use_container_width=True):
                        st.code(role.get('sql', f"CREATE ROLE {role['name']}"), language='sql')
            
            if users:
                st.markdown(f"**👥 Users** ({len(users)})")
                for user in users:
                    with st.popover(f"👥 {user['name']}", use_container_width=True):
                        st.code(user.get('sql', f"CREATE USER {user['name']}"), language='sql')
            
            if grants:
                st.markdown(f"**🔑 Grants** ({len(grants)})")
                for grant in grants:
                    grant_sql = grant.get('sql', grant.get('name', ''))
                    grant_label = grant_sql[:60] + "..." if len(grant_sql) > 60 else grant_sql
                    with st.popover(f"🔑 {grant_label}", use_container_width=True):
                        st.code(grant_sql, language='sql')


def _render_warehouses_section(preview_data):
    """Render warehouses section."""
    warehouses = preview_data['infrastructure']['warehouses']
    with st.container(border=True):
        st.markdown("#### 🏭 Warehouses")
        if not warehouses:
            st.caption("_No warehouses will be installed._")
        else:
            for wh in warehouses:
                with st.popover(f"🏭 {wh['name']}", use_container_width=True):
                    st.code(wh.get('sql', f"CREATE WAREHOUSE {wh['name']}"), language='sql')
                    if wh.get('size'):
                        st.caption(f"Size: {wh['size']}")

# Define the custom CSS to remove the popover border
hide_popover_border = """
<style>
[data-testid="stPopover"] {
    border: none !important;
}
</style>
"""

def _render_databases_section(preview_data, hierarchy):
    """Render databases and schemas section."""
    dbs = preview_data['infrastructure']['databases']
    schemas = preview_data['infrastructure']['schemas']
    
    # Create schema mapping
    schema_by_db = {}
    for schema in schemas:
        db_name = schema.get('full_name', '').split('.')[0].upper() if '.' in schema.get('full_name', '') else '_default'
        if db_name not in schema_by_db:
            schema_by_db[db_name] = []
        schema_by_db[db_name].append(schema)
    
    with st.container(border=True):
        st.markdown("#### 📁 Databases")
        if not dbs:
            st.caption("_No databases will be installed._")

        for db in dbs:
            db_name = db['name']
            db_name_upper = db_name.upper()
            
            # Database container - includes database popover AND all schemas

            with st.container(border=True):
                st.markdown(f"#### 📁 Database: **{db_name}**")
                # with st.popover(f"📁 Database: **{db_name}** ▾", use_container_width=False):
                st.code(db.get('sql', f"CREATE DATABASE {db_name}"), language='sql')
                if db.get('comment'):
                    st.caption(db['comment'])
            
                db_schemas = schema_by_db.get(db_name_upper, [])
                db_hierarchy = hierarchy.get(db_name_upper, {'schemas': {}})
                
                for schema in db_schemas:
                    schema_name = schema.get('name', schema.get('full_name', '').split('.')[-1])
                    schema_name_upper = schema_name.upper()
                    schema_objects = db_hierarchy.get('schemas', {}).get(schema_name_upper, {})
                    
                    # Schema - just the popover, no border
                    with st.container(border=True):
                        st.markdown(f"#### 📂 Schema: **{schema_name}**")
                        #with st.popover(f"📂 Schema: **{schema_name}** ▾", use_container_width=False):
                        st.code(schema.get('sql', f"CREATE SCHEMA {db_name}.{schema_name}"), language='sql')
                        if schema.get('comment'):
                            st.caption(schema['comment'])
                
                        _render_schema_objects(schema_objects)


def _render_schema_objects(schema_objects):
    """Render objects within a schema."""
    obj_cols = st.columns(3)
    col_idx = 0
    
    # Object type configurations
    object_types = [
        ('tables', '📋', 'Tables'),
        ('views', '👁️', 'Views'),
        ('functions', '🔧', 'Functions'),
        ('procedures', '📜', 'Procedures'),
        ('streams', '🌊', 'Streams'),
        ('tasks', '⏰', 'Tasks'),
        ('dynamic_tables', '🔄', 'Dynamic Tables'),
        ('file_formats', '📄', 'File Formats'),
        ('stages', '📦', 'Stages'),
        ('agents', '🤖', 'Agents'),
        ('cortex_search', '🔍', 'Cortex Search'),
        ('semantic_models', '📐', 'Semantic Models'),
        ('data_files', '📁', 'Data Files'),
        ('streamlit_apps', '🎯', 'Streamlit Apps'),
    ]
    
    for obj_type, icon, label in object_types:
        objs = schema_objects.get(obj_type, [])
        if objs:
            with obj_cols[col_idx % 3]:
                st.markdown(f"**{icon} {label}** ({len(objs)})")
                for obj in objs:
                    _render_object_popover(obj, obj_type, icon)
            col_idx += 1


def _render_object_popover(obj, obj_type, icon):
    """Render a popover for a single object."""
    with st.popover(f"{icon} {obj['name']}", use_container_width=True):
        if obj_type in ('functions', 'procedures'):
            func_type = obj.get('func_type', 'UDF')
            lang = obj.get('language', 'SQL')
            st.markdown(f"**Type:** {func_type} | **Language:** {lang}")
            st.code(obj.get('sql', ''), language='sql')
        elif obj_type in ('semantic_models', 'data_files'):
            st.write(f"**Target Stage:** {obj.get('target_stage', 'N/A')}")
            if obj.get('load_table'):
                load_table = obj['load_table']
                table_parts = load_table.split('.')
                simple_table = table_parts[2] if len(table_parts) == 3 else load_table
                st.write(f"**Loads into table:** `{simple_table}`")
        elif obj_type == 'streamlit_apps':
            st.write(f"**Main File:** {obj.get('main_file', 'N/A')}")
            st.write(f"**Warehouse:** {obj.get('warehouse', 'N/A')}")
        else:
            st.code(obj.get('sql', ''), language='sql')


def _render_other_objects_section(preview_data):
    """Render orphan objects without schema context."""
    orphan_data_files = [df for df in preview_data.get('data_files', []) if not df.get('database') or not df.get('schema')]
    orphan_semantic = [sm for sm in preview_data['cortex_ai']['semantic_models'] if not sm.get('database') or not sm.get('schema')]
    orphan_apps = [app for app in preview_data.get('streamlit_apps', []) if not app.get('full_name') or len(app.get('full_name', '').split('.')) < 2]
    
    if orphan_data_files or orphan_semantic or orphan_apps:
        with st.container(border=True):
            st.markdown("#### 📦 Other Objects")
            
            if orphan_data_files:
                st.markdown(f"**📁 Data Files** ({len(orphan_data_files)})")
                for df in orphan_data_files:
                    with st.popover(f"📁 {df['name']}", use_container_width=True):
                        st.write(f"**Target:** {df.get('target_stage', 'N/A')}")
                        if df.get('load_table'):
                            st.write(f"**Load to:** {df['load_table']}")
            
            if orphan_semantic:
                st.markdown(f"**📐 Semantic Models** ({len(orphan_semantic)})")
                for sm in orphan_semantic:
                    with st.popover(f"📐 {sm['name']}", use_container_width=True):
                        st.write(f"**Stage:** {sm.get('target_stage', 'N/A')}")
            
            if orphan_apps:
                st.markdown(f"**🎯 Streamlit Apps** ({len(orphan_apps)})")
                for app in orphan_apps:
                    with st.popover(f"🎯 {app['name']}", use_container_width=True):
                        st.write(f"**Full Name:** {app.get('full_name', 'N/A')}")
                        st.write(f"**Main File:** {app.get('main_file', 'N/A')}")

