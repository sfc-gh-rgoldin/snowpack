import streamlit as st
import pandas as pd
from datetime import datetime
import time

@st.cache_resource
def get_snowpark_session():
    try:
        from snowflake.snowpark.context import get_active_session
        return get_active_session()
    except:
        from snowflake.snowpark import Session
        return Session.builder.config('connection_name', 'default').create()

def get_session():
    try:
        session = get_snowpark_session()
        session.sql("USE WAREHOUSE COMPUTE_WH").collect()
        session.sql("SELECT 1").collect()
        return session
    except Exception as e:
        if "Authentication token has expired" in str(e) or "authenticate again" in str(e):
            st.cache_resource.clear()
            from snowflake.snowpark import Session
            return Session.builder.config('connection_name', 'default').create()
        raise e

session = get_session()

st.markdown("""
<style>
    .main .block-container {
        max-width: 95%;
        padding-left: 2rem;
        padding-right: 2rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("🔄 SCD Type 2 Demo: Blogs + Product Change Log")
st.markdown("""
**Blog Approaches**: Streams/Tasks vs Dynamic Tables  
**Product Solution**: Pivoted change log for Tableau reporting
""")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📋 Overview", 
    "🔄 Streams/Tasks", 
    "⚡ Dynamic Tables",
    "⭐ Pivoted View",
    "📊 Comparison",
    "📚 Documentation"
])

with tab1:
    st.header("Source Data & Controls")
    
    if 'refresh_requested' not in st.session_state:
        st.session_state.refresh_requested = False
    if 'refresh_time' not in st.session_state:
        st.session_state.refresh_time = None
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        if st.button("🎲 Generate Change", type="primary", use_container_width=True):
            try:
                session.sql("CALL SCD_DEMO_DB.SOURCE_DATA.GENERATE_PRODUCT_CHANGES()").collect()
                st.success("✅ Change generated!")
                st.info("⏱️ App will refresh in 2 minutes to show updates")
                st.session_state.refresh_requested = True
                st.session_state.refresh_time = time.time()
                st.rerun()
            except Exception as e:
                st.error(f"Error: {str(e)}")
        
        st.info("💡 Simulates product update")
        
        if st.session_state.refresh_requested and st.session_state.refresh_time:
            elapsed = time.time() - st.session_state.refresh_time
            remaining = 120 - elapsed
            
            if remaining > 0:
                st.warning(f"⏱️ Auto-refresh in {int(remaining)}s")
                time.sleep(1)
                st.rerun()
            else:
                st.session_state.refresh_requested = False
                st.session_state.refresh_time = None
                st.rerun()
    
    with col1:
        st.subheader("Current Source Data")
        source_df = session.sql("SELECT PRODUCT_ID, USER_NAME, ACTION, BMK_COLOR_ID, ITEM_ID, COLOR_NAME, FRAME_SIZE, COMPONENT_ID, UPDATE_DATE FROM SCD_DEMO_DB.SOURCE_DATA.PRODUCT_SOURCE ORDER BY UPDATE_DATE DESC").to_pandas()
        st.dataframe(source_df, use_container_width=True)
        st.metric("Total Source Records", len(source_df))

with tab4:
    st.header("⭐ Change Log - Pivoted View")
    
    st.markdown("""
    ### Product Requirement Solution
    **Problem**: Wide SCD tables (40+ columns) are hard to report on in Tableau  
    **Solution**: Pivoted view showing which specific columns changed
    
    **Format**: System | Table | Key | Change Type | Column | Old Value | New Value | Timestamp
    """)
    
    try:
        change_df = session.sql("""
            SELECT 
                SYSTEM_NAME,
                TABLE_NAME,
                RECORD_KEY as PRODUCT_ID,
                CHANGE_TYPE,
                COLUMN_NAME,
                OLD_VALUE,
                NEW_VALUE,
                CHANGE_TIMESTAMP
            FROM SCD_DEMO_DB.CHANGE_LOG.PRODUCT_CHANGE_LOG
            ORDER BY CHANGE_TIMESTAMP DESC, PRODUCT_ID, COLUMN_NAME
        """).to_pandas()
        
        if not change_df.empty:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Changes", len(change_df))
            with col2:
                st.metric("Products Affected", change_df['PRODUCT_ID'].nunique())
            with col3:
                updates = len(change_df[change_df['CHANGE_TYPE'] == 'UPDATE'])
                st.metric("Updates", updates)
            
            st.subheader("📋 All Changes (Tableau-Ready)")
            st.dataframe(change_df, use_container_width=True)
            
            st.subheader("Filter by Product")
            products = sorted(change_df['PRODUCT_ID'].unique())
            if len(products) > 0:
                selected = st.selectbox("Product ID:", products)
                filtered = change_df[change_df['PRODUCT_ID'] == selected]
                st.dataframe(filtered, use_container_width=True)
            
            st.subheader("📊 Changes by Column")
            summary = session.sql("""
                SELECT 
                    COLUMN_NAME,
                    COUNT(*) as CHANGE_COUNT,
                    COUNT(DISTINCT RECORD_KEY) as PRODUCTS_AFFECTED
                FROM SCD_DEMO_DB.CHANGE_LOG.PRODUCT_CHANGE_LOG
                WHERE CHANGE_TYPE = 'UPDATE'
                GROUP BY COLUMN_NAME
                ORDER BY CHANGE_COUNT DESC
            """).to_pandas()
            if not summary.empty:
                st.dataframe(summary, use_container_width=True)
                st.bar_chart(summary.set_index('COLUMN_NAME')['CHANGE_COUNT'])
        else:
            st.info("No changes yet. Click 'Generate Change' and wait ~1 minute.")
    except Exception as e:
        st.warning(f"Change log not ready yet: {str(e)}")

with tab2:
    st.header("🔄 Streams & Tasks (Blog Approach)")
    
    st.markdown("""
    **How it works**:
    1. Stream captures DML changes
    2. Task runs every minute when stream has data
    3. MERGE closes old records and inserts new versions
    """)
    
    status_placeholder = st.empty()
    
    try:
        stream_has_data = session.sql("SELECT SYSTEM$STREAM_HAS_DATA('SCD_DEMO_DB.STREAMS_TASKS_SCD.PRODUCT_STREAM') as HAS_DATA").collect()[0]['HAS_DATA']
        task_state = session.sql("SHOW TASKS LIKE 'PROCESS_PRODUCT_SCD' IN SCHEMA SCD_DEMO_DB.STREAMS_TASKS_SCD").to_pandas()
        
        with status_placeholder.container():
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Stream Status", "Has Data" if stream_has_data else "No Data")
            with col2:
                st.metric("Task Status", task_state['state'].iloc[0] if not task_state.empty else 'Unknown')
    except:
        pass
    
    scd_df = session.sql("""
        SELECT PRODUCT_SK, PRODUCT_ID, USER_NAME, ACTION, BMK_COLOR_ID, ITEM_ID, COLOR_NAME, FRAME_SIZE, COMPONENT_ID, VALID_FROM, VALID_TO, IS_CURRENT
        FROM SCD_DEMO_DB.STREAMS_TASKS_SCD.PRODUCT_SCD
        ORDER BY PRODUCT_ID, VALID_FROM DESC
    """).to_pandas()
    
    st.subheader("SCD History Table")
    st.dataframe(scd_df, use_container_width=True)
    st.metric("Total Records", len(scd_df))
    
    st.subheader("Current Records Only")
    current_df = scd_df[scd_df['IS_CURRENT'] == True]
    st.dataframe(current_df, use_container_width=True)

with tab3:
    st.header("⚡ Dynamic Tables (Blog Approach)")
    
    st.markdown("""
    **How it works**:
    1. Dynamic Table auto-refreshes (TARGET_LAG = 1 min)
    2. LEAD window function calculates VALID_TO
    3. No manual merge logic needed
    """)
    
    try:
        dt_status = session.sql("SHOW DYNAMIC TABLES LIKE 'PRODUCT_HISTORY' IN SCHEMA SCD_DEMO_DB.DYNAMIC_TABLES_SCD").collect()
        if dt_status:
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Target Lag", dt_status[0]['target_lag'])
            with col2:
                st.metric("Refresh Mode", dt_status[0]['refresh_mode'])
    except:
        pass
    
    dt_df = session.sql("""
        SELECT PRODUCT_SK, PRODUCT_ID, USER_NAME, ACTION, BMK_COLOR_ID, ITEM_ID, COLOR_NAME, FRAME_SIZE, COMPONENT_ID, VALID_FROM, VALID_TO, IS_CURRENT
        FROM SCD_DEMO_DB.DYNAMIC_TABLES_SCD.PRODUCT_HISTORY
        ORDER BY PRODUCT_ID, VALID_FROM DESC
    """).to_pandas()
    
    st.subheader("SCD History Table")
    st.dataframe(dt_df, use_container_width=True)
    st.metric("Total Records", len(dt_df))
    
    st.subheader("Current Records Only")
    current_dt = dt_df[dt_df['IS_CURRENT'] == True]
    st.dataframe(current_dt, use_container_width=True)

with tab5:
    st.header("📊 Comparison")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔄 Streams & Tasks")
        st.markdown("""
        **Pros**: Fine control, custom rules, explicit error handling  
        **Cons**: More code, manual merge, task scheduling
        """)
        streams_df = session.sql("SELECT * FROM SCD_DEMO_DB.STREAMS_TASKS_SCD.PRODUCT_SCD").to_pandas()
        st.metric("Total Records", len(streams_df))
        st.metric("Historical", len(streams_df[streams_df['IS_CURRENT'] == False]))
    
    with col2:
        st.subheader("⚡ Dynamic Tables")
        st.markdown("""
        **Pros**: Declarative SQL, auto-refresh, easier maintenance  
        **Cons**: Less control, limited to SQL transforms
        """)
        dynamic_df = session.sql("SELECT * FROM SCD_DEMO_DB.DYNAMIC_TABLES_SCD.PRODUCT_HISTORY").to_pandas()
        st.metric("Total Records", len(dynamic_df))
        st.metric("Historical", len(dynamic_df[dynamic_df['IS_CURRENT'] == False]))
    
    st.subheader("Metrics")
    comparison = pd.DataFrame({
        'Metric': ['Total Records', 'Current Records', 'Historical Records'],
        'Streams/Tasks': [len(streams_df), len(streams_df[streams_df['IS_CURRENT'] == True]), len(streams_df[streams_df['IS_CURRENT'] == False])],
        'Dynamic Tables': [len(dynamic_df), len(dynamic_df[dynamic_df['IS_CURRENT'] == True]), len(dynamic_df[dynamic_df['IS_CURRENT'] == False])]
    })
    st.dataframe(comparison, use_container_width=True)

with tab6:
    st.header("📚 Documentation & Code Examples")
    
    st.markdown("## Overview")
    st.markdown("""
    This demo implements **SCD Type 2** (Slowly Changing Dimensions) using three approaches:
    
    1. **Streams & Tasks** - Traditional CDC pattern
    2. **Dynamic Tables** - Modern declarative approach
    3. **Change Log** - Pivoted column-level tracking for Tableau
    """)
    
    st.markdown("---")
    st.markdown("### Key Takeaways")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **Streams & Tasks**  
        ✅ Full control  
        ✅ Complex logic  
        ⚠️ More code
        """)
    
    with col2:
        st.markdown("""
        **Dynamic Tables**  
        ✅ Declarative SQL  
        ✅ Auto-refresh  
        ✅ Less code
        """)
    
    with col3:
        st.markdown("""
        **Change Log**  
        ✅ Column-level detail  
        ✅ Tableau-ready  
        ✅ Audit trails
        """)

st.sidebar.header("About")
st.sidebar.markdown("""
**SCD Type 2 Demo**

Demonstrates three approaches to tracking historical changes:
- Streams/Tasks
- Dynamic Tables  
- Pivoted Change Log

Use the tabs above to explore each approach.
""")
