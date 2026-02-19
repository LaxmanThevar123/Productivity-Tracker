import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def setup_postgres():
    print("PostgreSQL Setup for Productivity Tracker")
    print("=" * 50)
    
    # Get connection details
    host = input("Enter PostgreSQL host [localhost]: ").strip() or "localhost"
    port = input("Enter PostgreSQL port [5432]: ").strip() or "5432"
    user = input("Enter PostgreSQL user [postgres]: ").strip() or "postgres"
    password = input("Enter PostgreSQL password: ").strip()
    
    if not password:
        print("ERROR: Password is required!")
        return
    
    try:
        # Connect to postgres database
        print("\nConnecting to PostgreSQL...")
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        print("SUCCESS: Connected!")
        
        # Create database
        print("\nCreating productivity_db database...")
        try:
            cursor.execute("CREATE DATABASE productivity_db;")
            print("SUCCESS: Database created!")
        except psycopg2.errors.DuplicateDatabase:
            print("WARNING: Database already exists")
        
        cursor.close()
        conn.close()
        
        # Connect to new database and create table
        print("\nCreating activity_log table...")
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database='productivity_db'
        )
        cursor = conn.cursor()
        
        # Create table with all required columns
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_log (
                id SERIAL PRIMARY KEY,
                date DATE,
                start_time TIME,
                end_time TIME,
                duration_minutes DECIMAL(10,2),
                application VARCHAR(255),
                window_title TEXT,
                url TEXT,
                domain VARCHAR(255),
                category VARCHAR(50),
                status VARCHAR(20),
                active_url TEXT,
                mouse_clicks INTEGER DEFAULT 0,
                mouse_scrolls INTEGER DEFAULT 0,
                mouse_distance DECIMAL(10,2) DEFAULT 0,
                mouse_activity_level VARCHAR(20),
                keyboard_presses INTEGER DEFAULT 0,
                suspicion_score INTEGER DEFAULT 0,
                suspicion_flag VARCHAR(10)
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_date ON activity_log(date)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON activity_log(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_mouse_activity ON activity_log(mouse_activity_level)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_suspicion_flag ON activity_log(suspicion_flag)")
        
        conn.commit()
        print("SUCCESS: Table and indexes created!")
        
        cursor.close()
        conn.close()
        
        # Save configuration
        print("\nSaving configuration...")
        config_content = f"""# PostgreSQL Configuration
DB_CONFIG = {{
    'host': '{host}',
    'port': {port},
    'database': 'productivity_db',
    'user': '{user}',
    'password': '{password}'
}}
"""
        with open('db_config.py', 'w') as f:
            f.write(config_content)
        print("SUCCESS: Configuration saved to db_config.py")
        
        print("\n" + "=" * 50)
        print("SETUP COMPLETE!")
        print("=" * 50)
        print("\nYou can now run:")
        print("  python combined_productivity_mouse_tracker.py")
        
    except psycopg2.OperationalError as e:
        print(f"\nERROR: Connection failed - {e}")
        print("\nTroubleshooting:")
        print("1. Check if PostgreSQL service is running")
        print("2. Verify password is correct")
        print("3. Check if port 5432 is correct")
    except Exception as e:
        print(f"\nERROR: {e}")

if __name__ == "__main__":
    setup_postgres()