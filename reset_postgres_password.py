import psycopg2
import getpass

def reset_postgres_password():
    print("PostgreSQL Password Reset Tool")
    print("=" * 40)
    
    # Get connection details
    host = input("Enter PostgreSQL host [localhost]: ").strip() or "localhost"
    port = input("Enter PostgreSQL port [5432]: ").strip() or "5432"
    user = input("Enter PostgreSQL user [postgres]: ").strip() or "postgres"
    
    print("\nEnter your CURRENT password (if you remember it):")
    current_password = getpass.getpass("Current password: ")
    
    print("\nEnter your NEW password:")
    new_password = getpass.getpass("New password: ")
    confirm_password = getpass.getpass("Confirm new password: ")
    
    if new_password != confirm_password:
        print("ERROR: Passwords don't match!")
        return
    
    try:
        # Try to connect with current password
        print("\nConnecting to PostgreSQL...")
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=current_password,
            database='postgres'
        )
        
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Change password
        cursor.execute(f"ALTER USER {user} PASSWORD %s;", (new_password,))
        print("SUCCESS: Password changed successfully!")
        
        # Update db_config.py
        config_content = f"""# PostgreSQL Configuration
DB_CONFIG = {{
    'host': '{host}',
    'port': {port},
    'database': 'productivity_db',
    'user': '{user}',
    'password': '{new_password}'
}}
"""
        with open('db_config.py', 'w') as f:
            f.write(config_content)
        print("SUCCESS: db_config.py updated!")
        
        cursor.close()
        conn.close()
        
    except psycopg2.OperationalError as e:
        print(f"ERROR: Connection failed - {e}")
        print("\nIf you forgot your password, you need to:")
        print("1. Stop PostgreSQL service")
        print("2. Edit pg_hba.conf to use 'trust' authentication")
        print("3. Restart PostgreSQL service")
        print("4. Connect without password and reset it")
        print("5. Restore pg_hba.conf to 'md5' authentication")
        
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    reset_postgres_password()