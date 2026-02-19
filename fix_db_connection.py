import psycopg2

def fix_connection():
    passwords = ['postgres', 'admin', '123456', 'password', 'laxman786', '']
    
    for password in passwords:
        try:
            conn = psycopg2.connect(
                host='localhost',
                port=5432,
                database='postgres',
                user='postgres',
                password=password
            )
            
            print(f"SUCCESS! Password: {password if password else '(empty)'}")
            
            # Create productivity_db if not exists
            conn.autocommit = True
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = 'productivity_db'")
            if not cursor.fetchone():
                cursor.execute("CREATE DATABASE productivity_db;")
                print("Created productivity_db database")
            
            # Update config
            config = f"""# PostgreSQL Configuration
DB_CONFIG = {{
    'host': 'localhost',
    'port': 5432,
    'database': 'productivity_db',
    'user': 'postgres',
    'password': '{password}'
}}
"""
            with open('db_config.py', 'w') as f:
                f.write(config)
            print("Updated db_config.py")
            
            cursor.close()
            conn.close()
            return True
            
        except psycopg2.OperationalError:
            continue
    
    print("FAILED: No password worked")
    return False

if __name__ == "__main__":
    fix_connection()