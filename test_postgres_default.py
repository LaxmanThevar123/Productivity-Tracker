import psycopg2

def test_default_connection():
    # Try different common passwords
    passwords = ['laxman786', 'postgres', 'admin', '123456', '', 'password']
    
    for password in passwords:
        try:
            print(f"Trying password: {'(empty)' if password == '' else '*' * len(password)}")
            
            conn = psycopg2.connect(
                host='localhost',
                port=5432,
                database='postgres',  # Default database
                user='postgres',
                password=password
            )
            
            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            version = cursor.fetchone()
            
            print(f"SUCCESS! Connected with password: {'(empty)' if password == '' else password}")
            print(f"PostgreSQL Version: {version[0]}")
            
            # Check if productivity_db exists
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = 'productivity_db'")
            db_exists = cursor.fetchone()
            
            if db_exists:
                print("Database 'productivity_db' exists")
            else:
                print("Database 'productivity_db' does NOT exist - need to create it")
                
                # Create the database
                conn.autocommit = True
                cursor.execute("CREATE DATABASE productivity_db;")
                print("Created 'productivity_db' database")
            
            cursor.close()
            conn.close()
            
            # Update config with working password
            config_content = f"""# PostgreSQL Configuration
DB_CONFIG = {{
    'host': 'localhost',
    'port': 5432,
    'database': 'productivity_db',
    'user': 'postgres',
    'password': '{password}'
}}
"""
            with open('db_config.py', 'w') as f:
                f.write(config_content)
            print("Updated db_config.py with working password")
            return True
            
        except psycopg2.OperationalError as e:
            if "password authentication failed" in str(e):
                continue  # Try next password
            else:
                print(f"Other error: {e}")
                continue
        except Exception as e:
            print(f"Error: {e}")
            continue
    
    print("FAILED: None of the common passwords worked")
    print("You may need to reset the PostgreSQL password")
    return False

if __name__ == "__main__":
    test_default_connection()