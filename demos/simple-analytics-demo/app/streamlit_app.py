import streamlit as st
from snowflake.snowpark.context import get_active_session
import pandas as pd

st.set_page_config(
    page_title="Simple Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

session = get_active_session()

st.title("📊 Simple Analytics Dashboard")
st.markdown("---")

@st.cache_data
def load_customer_summary():
    return session.sql("SELECT * FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMER_SUMMARY").to_pandas()

@st.cache_data
def load_country_analysis():
    return session.sql("SELECT * FROM SIMPLE_ANALYTICS_DB.DATA.COUNTRY_ANALYSIS").to_pandas()

@st.cache_data
def load_tier_analysis():
    return session.sql("SELECT * FROM SIMPLE_ANALYTICS_DB.DATA.TIER_ANALYSIS").to_pandas()

@st.cache_data
def load_customers():
    return session.sql("SELECT * FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS ORDER BY total_purchases DESC").to_pandas()

summary_df = load_customer_summary()

st.header("📈 Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Customers",
        f"{summary_df['TOTAL_CUSTOMERS'].iloc[0]:,}"
    )

with col2:
    st.metric(
        "Countries",
        f"{summary_df['COUNTRIES'].iloc[0]:,}"
    )

with col3:
    st.metric(
        "Total Revenue",
        f"${summary_df['TOTAL_REVENUE'].iloc[0]:,.2f}"
    )

with col4:
    st.metric(
        "Avg Customer Value",
        f"${summary_df['AVG_CUSTOMER_VALUE'].iloc[0]:,.2f}"
    )

st.markdown("---")

col1, col2 = st.columns(2)

with col1:
    st.subheader("🌍 Revenue by Country")
    country_df = load_country_analysis()
    
    st.bar_chart(
        country_df.set_index('COUNTRY')['TOTAL_REVENUE'],
        use_container_width=True
    )
    
    st.dataframe(
        country_df,
        use_container_width=True,
        hide_index=True
    )

with col2:
    st.subheader("🏆 Revenue by Customer Tier")
    tier_df = load_tier_analysis()
    
    st.bar_chart(
        tier_df.set_index('CUSTOMER_TIER')['TOTAL_REVENUE'],
        use_container_width=True
    )
    
    st.dataframe(
        tier_df,
        use_container_width=True,
        hide_index=True
    )

st.markdown("---")

st.subheader("👥 Top Customers")

customers_df = load_customers()

st.dataframe(
    customers_df,
    use_container_width=True,
    hide_index=True
)

st.markdown("---")

with st.expander("🔍 Run Custom Query"):
    st.markdown("**Available Tables and Views:**")
    st.code("""
    - SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS
    - SIMPLE_ANALYTICS_DB.DATA.CUSTOMER_SUMMARY
    - SIMPLE_ANALYTICS_DB.DATA.COUNTRY_ANALYSIS
    - SIMPLE_ANALYTICS_DB.DATA.TIER_ANALYSIS
    """)
    
    custom_query = st.text_area(
        "Enter SQL Query",
        value="SELECT * FROM SIMPLE_ANALYTICS_DB.DATA.CUSTOMERS LIMIT 10",
        height=100
    )
    
    if st.button("Run Query"):
        try:
            result = session.sql(custom_query).to_pandas()
            st.success(f"Query returned {len(result)} rows")
            st.dataframe(result, use_container_width=True)
        except Exception as e:
            st.error(f"Query failed: {str(e)}")

st.sidebar.markdown("### About This Demo")
st.sidebar.info("""
This is a simple analytics demo showing:
- Customer data visualization
- Revenue analysis by country and tier
- Interactive SQL query interface

**Demo Components:**
- Database: SIMPLE_ANALYTICS_DB
- Warehouse: SIMPLE_ANALYTICS_WH
- Tables: CUSTOMERS
- Views: Multiple analytical views
""")

st.sidebar.markdown("### Demo Actions")
if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()
