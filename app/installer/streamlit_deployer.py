"""Streamlit app deployment for Snowpack."""

from config import STAGING_AREA


def deploy_streamlit_apps(session, manifest, demo_id):
    """Deploy Streamlit apps from manifest."""
    deployed_apps = []
    errors = []
    
    streamlit_apps = manifest.get('artifacts', {}).get('streamlit_apps', [])
    
    for app in streamlit_apps:
        try:
            app_name = app['name']
            main_file = app['main_file']
            database = app['database']
            schema = app['schema']
            warehouse = app.get('warehouse', '')
            comment = app.get('comment', '')
            
            full_app_name = f"{database}.{schema}.{app_name}"
            
            wh_clause = f"QUERY_WAREHOUSE = '{warehouse}'" if warehouse else ""
            comment_clause = f"COMMENT = '{comment}'" if comment else ""
            
            session.sql(f"""
                CREATE STREAMLIT IF NOT EXISTS {full_app_name}
                ROOT_LOCATION = '{STAGING_AREA}/{demo_id}'
                MAIN_FILE = '{main_file}'
                {wh_clause}
                {comment_clause}
            """).collect()
            
            deployed_apps.append({
                'name': full_app_name,
                'url': f"https://app.snowflake.com/PLACEHOLDER/PLACEHOLDER/#/streamlit-apps/{database}.{schema}.{app_name}"
            })
            
        except Exception as e:
            errors.append(f"Streamlit app {app.get('name', 'unknown')}: {str(e)}")
    
    return deployed_apps, errors

