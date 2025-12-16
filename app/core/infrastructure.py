"""Infrastructure initialization for Snowpack."""

import streamlit as st
from config import METADATA_DB, METADATA_SCHEMA, METADATA_TABLE, AUDIT_TABLE


def init_metadata_infrastructure(session):
    """Initialize metadata database, schema, table, and staging area."""
    try:
        session.sql(f"CREATE DATABASE IF NOT EXISTS {METADATA_DB}").collect()
        session.sql(f"CREATE SCHEMA IF NOT EXISTS {METADATA_DB}.{METADATA_SCHEMA}").collect()
        session.sql(f"CREATE SCHEMA IF NOT EXISTS {METADATA_DB}.STAGING").collect()
        
        session.sql(f"""
            CREATE TABLE IF NOT EXISTS {METADATA_TABLE} (
                demo_id VARCHAR(255) PRIMARY KEY,
                demo_name VARCHAR(500),
                version VARCHAR(50),
                category VARCHAR(100),
                installed_date TIMESTAMP_NTZ,
                installed_by VARCHAR(255),
                source_type VARCHAR(50),
                source_location VARCHAR(2000),
                manifest_json VARIANT,
                status VARCHAR(50),
                streamlit_app_url VARCHAR(2000),
                git_repo_url VARCHAR(2000),
                git_branch VARCHAR(255),
                git_commit_hash VARCHAR(255),
                git_api_integration VARCHAR(255)
            )
        """).collect()
        
        session.sql(f"""
            CREATE TABLE IF NOT EXISTS {AUDIT_TABLE} (
                action_id NUMBER AUTOINCREMENT PRIMARY KEY,
                demo_id VARCHAR(255),
                demo_name VARCHAR(500),
                action_type VARCHAR(50),
                action_timestamp TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
                performed_by VARCHAR(255),
                details VARIANT
            )
        """).collect()
        
        session.sql(f"CREATE STAGE IF NOT EXISTS SNOWPACK.STAGING.DEMOS DIRECTORY = (ENABLE = TRUE)").collect()
        
        return True
    except Exception as e:
        error_msg = str(e)
        if "Insufficient privileges" in error_msg or "access control" in error_msg.lower():
            st.error(f"⚠️ Permission Error: Your role lacks privileges to create databases.")
            st.info(f"""
            **Required Privileges:**
            - CREATE DATABASE on account
            - Or pre-create: `{METADATA_DB}` database
            
            **Current Role:** `{session.get_current_role()}`
            
            **Option 1:** Switch to a role with CREATE DATABASE privilege  
            **Option 2:** Ask admin to pre-create the database
            """)
        else:
            st.error(f"Failed to initialize infrastructure: {error_msg}")
        return False

