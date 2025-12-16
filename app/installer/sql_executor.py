"""SQL script execution for Snowpack."""

import time
import os
import streamlit as st
from config import STAGING_AREA


def read_script_from_source(session, script_path, demo_id, demo_path, source='local'):
    """
    Read SQL script content from local filesystem or Snowflake stage.
    
    Args:
        session: Snowpark session
        script_path: Relative path to script within demo
        demo_id: Demo identifier
        demo_path: Base path to demo (local directory or original source path)
        source: 'local' or 'stage'
    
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
        # Read from staging area (files are uploaded there during install)
        try:
            from installer.file_ops import read_file_from_stage
            stage_path = f"{STAGING_AREA}/{demo_id}/{script_path}"
            return read_file_from_stage(session, stage_path)
        except Exception as e:
            st.warning(f"Could not read script from stage {script_path}: {str(e)}")
            return None


def execute_categorized_scripts(session, scripts_config, demo_id, demo_path, source='local', phase='all'):
    """
    Execute scripts by category in order.
    
    Categories are executed in order: pre_setup -> setup -> post_setup
    (cleanup is only executed during uninstall, not during install)
    
    Args:
        session: Snowpark session
        scripts_config: Dict with category keys (pre_setup, setup, post_setup, cleanup)
        demo_id: Demo identifier
        demo_path: Base path to demo files
        source: 'local' or 'stage'
        phase: 'pre_setup', 'setup', 'post_setup', 'cleanup', 'install' (all except cleanup), or 'all'
    
    Returns:
        {
            'total_executed': int,
            'total_failed': int,
            'scripts': [
                {
                    'path': str,
                    'category': str,
                    'executed': int,
                    'failed': list,
                    'success': bool
                },
                ...
            ]
        }
    """
    result = {
        'total_executed': 0,
        'total_failed': 0,
        'scripts': []
    }
    
    # Determine which categories to execute
    if phase == 'all':
        categories = ['pre_setup', 'setup', 'post_setup', 'cleanup']
    elif phase == 'install':
        categories = ['pre_setup', 'setup', 'post_setup']
    elif phase in ['pre_setup', 'setup', 'post_setup', 'cleanup']:
        categories = [phase]
    else:
        st.error(f"Unknown phase: {phase}")
        return result
    
    for category in categories:
        scripts = scripts_config.get(category, [])
        if not scripts:
            continue
        
        st.write(f"**{category.replace('_', ' ').title()}** ({len(scripts)} script(s))")
        
        for script_entry in scripts:
            # Handle both dict format and string format
            if isinstance(script_entry, dict):
                script_path = script_entry.get('path')
                description = script_entry.get('description', script_path)
            else:
                script_path = script_entry
                description = script_path
            
            if not script_path:
                continue
            
            script_result = {
                'path': script_path,
                'category': category,
                'executed': 0,
                'failed': [],
                'success': False
            }
            
            st.write(f"  📜 {description}")
            
            # Read script content
            content = read_script_from_source(session, script_path, demo_id, demo_path, source)
            
            if content is None:
                error_msg = f"Could not read script: {script_path}"
                st.error(f"    ❌ {error_msg}")
                script_result['failed'].append({'error': error_msg})
                result['total_failed'] += 1
                result['scripts'].append(script_result)
                # Stop on any script failure
                return result
            
            # Execute the script
            executed, failed = execute_setup_script(session, content, demo_id)
            
            script_result['executed'] = executed
            script_result['failed'] = failed
            script_result['success'] = len(failed) == 0
            
            result['total_executed'] += executed
            result['total_failed'] += len(failed)
            result['scripts'].append(script_result)
            
            if failed:
                st.error(f"    ❌ {len(failed)} statement(s) failed")
                # Stop on any script failure
                return result
            else:
                st.success(f"    ✅ {executed} statement(s) executed")
    
    return result


def execute_setup_script(session, script_content, demo_id):
    """Execute setup script with error handling and progress tracking."""
    statements = []
    current_statement = []
    
    for line in script_content.split('\n'):
        stripped_line = line.strip()
        
        # Skip comment-only lines
        if stripped_line.startswith('--'):
            continue
        
        # Include the line (even if empty) to preserve SQL structure
        if stripped_line:
            current_statement.append(stripped_line)
        
        # Check if this line ends a statement
        if stripped_line.endswith(';'):
            stmt = ' '.join(current_statement).rstrip(';').strip()
            if stmt:
                statements.append(stmt)
            current_statement = []
    
    # Handle any remaining statement without semicolon
    if current_statement:
        stmt = ' '.join(current_statement).strip()
        if stmt:
            statements.append(stmt)
    
    st.write(f"📊 Parsed {len(statements)} SQL statements")
    
    progress_bar = st.progress(0)
    
    executed = 0
    failed = []
    
    for i, stmt in enumerate(statements):
        # Show each statement in its own expander with real-time status
        with st.expander(f"Statement {i+1}/{len(statements)}: {stmt[:80]}...", expanded=False):
            st.code(stmt, language='sql')
            try:
                st.caption(f"⏳ Executing...")
                start_time = time.time()
                session.sql(stmt).collect()
                elapsed = time.time() - start_time
                executed += 1
                st.success(f"✅ Success ({elapsed:.2f}s)")
            except Exception as e:
                error_msg = str(e)
                st.error(f"❌ Failed: {error_msg}")
                failed.append({
                    'statement_num': i+1,
                    'statement': stmt[:100] + '...' if len(stmt) > 100 else stmt,
                    'error': error_msg
                })
        
        progress_bar.progress((i + 1) / len(statements))
    
    progress_bar.empty()
    
    return executed, failed

