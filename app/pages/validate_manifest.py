"""Manifest validation page for Snowpack."""

import yaml
import streamlit as st
from manifest.validator import validate_manifest_comprehensive


def show_validate_manifest(session):
    """Manifest validation page."""
    st.title("🔍 Validate Manifest")
    
    st.markdown("""
    Test your demo manifest for errors and best practices before packaging or installation.
    This validator checks:
    - ✅ Required fields and structure
    - ✅ Snowflake identifier rules
    - ✅ Resource dependencies
    - ✅ SQL syntax (without executing)
    - ✅ Best practices and recommendations
    """)
    
    st.markdown("---")
    
    # Input tabs
    input_tab1, input_tab2, input_tab3 = st.tabs(["📝 Paste YAML", "📁 Upload File", "📄 Load Template"])
    
    manifest_content = None
    
    with input_tab1:
        st.markdown("### Paste Manifest YAML")
        manifest_text = st.text_area(
            "Manifest Content",
            height=400,
            placeholder="Paste your demo_manifest.yml content here...",
            label_visibility="collapsed"
        )
        if st.button("Validate Pasted YAML", type="primary", use_container_width=True):
            manifest_content = manifest_text
    
    with input_tab2:
        st.markdown("### Upload Manifest File")
        uploaded_manifest = st.file_uploader(
            "Choose demo_manifest.yml file",
            type=['yml', 'yaml'],
            help="Upload your manifest YAML file"
        )
        if uploaded_manifest:
            manifest_content = uploaded_manifest.read().decode('utf-8')
            st.success(f"📁 Loaded: {uploaded_manifest.name}")
            if st.button("Validate Uploaded File", type="primary", use_container_width=True):
                pass  # manifest_content already set
    
    with input_tab3:
        st.markdown("### Load Template")
        st.info("Load the demo manifest template to see an example structure")
        
        template_path = "demo-manager/schemas/demo_manifest.yml"
        try:
            with open(template_path, 'r') as f:
                template_content = f.read()
            
            st.code(template_content[:500] + "...", language='yaml')
            
            if st.button("Load Full Template", type="secondary", use_container_width=True):
                manifest_content = template_content
                st.session_state['manifest_text'] = template_content
                st.success("✅ Template loaded! Switch to 'Paste YAML' tab to edit.")
        except:
            st.warning("Template file not found at expected location")
    
    # Validation section
    if manifest_content:
        _validate_and_display_results(session, manifest_content)
    else:
        st.info("👆 Select an input method above to begin validation")


def _validate_and_display_results(session, manifest_content):
    """Validate manifest and display results."""
    st.markdown("---")
    st.markdown("## 📊 Validation Results")
    
    # Parse YAML
    try:
        manifest = yaml.safe_load(manifest_content)
    except yaml.YAMLError as e:
        st.error(f"❌ **YAML Parsing Error**")
        st.code(str(e))
        return
    
    # Run comprehensive validation
    with st.spinner("Validating manifest..."):
        validation_result = validate_manifest_comprehensive(manifest, session, context=None)
    
    # Display score card
    score = validation_result['score']
    
    if score >= 95:
        score_color = "🟢"
        score_label = "Excellent"
    elif score >= 80:
        score_color = "🟡"
        score_label = "Good"
    elif score >= 60:
        score_color = "🟠"
        score_label = "Acceptable"
    else:
        score_color = "🔴"
        score_label = "Needs Work"
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Score", f"{score_color} {score}/100", score_label)
    col2.metric("❌ Errors", validation_result['stats']['errors'])
    col3.metric("⚠️ Warnings", validation_result['stats']['warnings'])
    col4.metric("ℹ️ Info", validation_result['stats']['info'])
    
    # Overall status
    if validation_result['valid']:
        st.success("✅ **Manifest is valid and ready for installation!**")
    else:
        st.error(f"❌ **Manifest has {validation_result['stats']['errors']} error(s) that must be fixed**")
    
    # Display errors
    if validation_result['errors']:
        with st.expander(f"❌ Errors ({len(validation_result['errors'])})", expanded=True):
            for i, err in enumerate(validation_result['errors'], 1):
                st.markdown(f"**{i}. [{err['section']}] {err['field'] or ''}**")
                st.error(err['message'])
                if err.get('suggestion'):
                    st.info(f"💡 Suggestion: {err['suggestion']}")
                st.markdown("---")
    
    # Display warnings
    if validation_result['warnings']:
        with st.expander(f"⚠️ Warnings ({len(validation_result['warnings'])})", expanded=False):
            for i, warn in enumerate(validation_result['warnings'], 1):
                st.markdown(f"**{i}. [{warn['section']}] {warn['field'] or ''}**")
                st.warning(warn['message'])
                if warn.get('suggestion'):
                    st.info(f"💡 Suggestion: {warn['suggestion']}")
                st.markdown("---")
    
    # Display info messages
    if validation_result['info']:
        with st.expander(f"ℹ️ Information ({len(validation_result['info'])})", expanded=False):
            for i, info in enumerate(validation_result['info'], 1):
                st.markdown(f"**{i}. [{info['section']}]**")
                st.info(info['message'])
                st.markdown("---")
    
    # Display resource preview
    with st.expander("📋 Resource Preview", expanded=False):
        st.markdown("### Resources that would be created:")
        
        preview = validation_result['preview']
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Databases", preview.get('databases', 0))
            st.metric("Schemas", preview.get('schemas', 0))
            st.metric("Warehouses", preview.get('warehouses', 0))
        
        with col2:
            st.metric("Stages", preview.get('stages', 0))
            st.metric("Streamlit Apps", preview.get('streamlit_apps', 0))
        
        if 'requirements' in manifest:
            reqs = manifest['requirements']
            
            if reqs.get('databases'):
                st.markdown("**Databases:**")
                for db in reqs['databases']:
                    transient = " (transient)" if db.get('transient') else ""
                    st.write(f"  • `{db['name']}`{transient}")
            
            if reqs.get('schemas'):
                st.markdown("**Schemas:**")
                for schema in reqs['schemas']:
                    st.write(f"  • `{schema['database']}.{schema['name']}`")
            
            if reqs.get('warehouses'):
                st.markdown("**Warehouses:**")
                for wh in reqs['warehouses']:
                    size = wh.get('size', 'XSMALL')
                    st.write(f"  • `{wh['name']}` ({size})")
    
    # Actions
    st.markdown("---")
    st.markdown("### Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📥 Download Manifest", use_container_width=True):
            st.download_button(
                label="Save as YAML",
                data=manifest_content,
                file_name="demo_manifest.yml",
                mime="text/yaml"
            )
    
    with col2:
        if st.button("📋 Copy to Clipboard", use_container_width=True):
            st.code(manifest_content, language='yaml')
            st.info("Select and copy the code above")
    
    with col3:
        if validation_result['valid']:
            if st.button("✅ Use This Manifest", type="primary", use_container_width=True):
                st.session_state['validated_manifest'] = manifest
                st.session_state['page'] = 'add_demo'
                st.success("Manifest validated! Redirecting to Add Demo page...")
                st.rerun()

