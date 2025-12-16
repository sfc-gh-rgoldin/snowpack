"""Database object creation for Snowpack."""


def create_database_objects(session, requirements):
    """Create databases, schemas, warehouses, stages from requirements."""
    created = []
    errors = []
    
    for db in requirements.get('databases', []):
        try:
            transient = "TRANSIENT" if db.get('transient', False) else ""
            comment = f"COMMENT = '{db.get('comment', '')}'" if db.get('comment') else ""
            session.sql(f"CREATE {transient} DATABASE IF NOT EXISTS {db['name']} {comment}").collect()
            created.append(f"Database: {db['name']}")
        except Exception as e:
            errors.append(f"Database {db['name']}: {str(e)}")
    
    for schema in requirements.get('schemas', []):
        try:
            full_name = f"{schema['database']}.{schema['name']}"
            comment = f"COMMENT = '{schema.get('comment', '')}'" if schema.get('comment') else ""
            session.sql(f"CREATE SCHEMA IF NOT EXISTS {full_name} {comment}").collect()
            created.append(f"Schema: {full_name}")
        except Exception as e:
            errors.append(f"Schema {full_name}: {str(e)}")
    
    for wh in requirements.get('warehouses', []):
        try:
            auto_suspend = wh.get('auto_suspend', 300)
            auto_resume = "TRUE" if wh.get('auto_resume', True) else "FALSE"
            initially_suspended = "TRUE" if wh.get('initially_suspended', True) else "FALSE"
            comment = f"COMMENT = '{wh.get('comment', '')}'" if wh.get('comment') else ""
            
            session.sql(f"""
                CREATE WAREHOUSE IF NOT EXISTS {wh['name']}
                WITH WAREHOUSE_SIZE = '{wh['size']}'
                AUTO_SUSPEND = {auto_suspend}
                AUTO_RESUME = {auto_resume}
                INITIALLY_SUSPENDED = {initially_suspended}
                {comment}
            """).collect()
            created.append(f"Warehouse: {wh['name']}")
        except Exception as e:
            errors.append(f"Warehouse {wh['name']}: {str(e)}")
    
    for stage in requirements.get('stages', []):
        try:
            full_name = f"{stage['database']}.{stage['schema']}.{stage['name']}"
            comment = f"COMMENT = '{stage.get('comment', '')}'" if stage.get('comment') else ""
            session.sql(f"CREATE STAGE IF NOT EXISTS {full_name} {comment}").collect()
            created.append(f"Stage: {full_name}")
        except Exception as e:
            errors.append(f"Stage {full_name}: {str(e)}")
    
    return created, errors




