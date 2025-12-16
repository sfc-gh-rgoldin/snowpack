"""Audit logging for Snowpack."""

import json
import streamlit as st
from config import AUDIT_TABLE


def log_action(session, demo_id, demo_name, action_type, details=None):
    """Log user actions to audit table."""
    try:
        # Ensure we have an active warehouse for INSERT operation
        try:
            session.sql("USE WAREHOUSE COMPUTE_WH").collect()
        except:
            try:
                warehouses = session.sql("SHOW WAREHOUSES").collect()
                if warehouses:
                    first_wh = warehouses[0]['name']
                    session.sql(f"USE WAREHOUSE {first_wh}").collect()
            except:
                pass
        
        details_json = json.dumps(details) if details else '{}'
        
        session.sql(f"""
            INSERT INTO {AUDIT_TABLE} (
                demo_id, demo_name, action_type, action_timestamp, 
                performed_by, details
            )
            SELECT ?, ?, ?, CURRENT_TIMESTAMP(), CURRENT_USER(), PARSE_JSON(?)
        """, params=[
            demo_id,
            demo_name,
            action_type,
            details_json
        ]).collect()
    except Exception as e:
        st.warning(f"Failed to log action: {str(e)}")

