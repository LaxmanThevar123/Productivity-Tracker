import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def setup_database():
    """Complete database setup for Productivity Tracker"""
    
    print("🔧 PostgreSQL Setup for Productivity Tracker\n")
    
    # Get connection details
    host = input("Enter PostgreSQL host [localhost]: ").strip() or "localhost"
    port = input("Enter PostgreSQL port [5432]: ").strip() or "5432"
    user = input("Enter PostgreSQL user [postgres]: ").strip() or "postgres"
    password = input("Enter PostgreSQL password: ").strip()
    
    if not password:
        print("❌ Password is required!")
        return
    
    try:
        # Step 1: Connect to default 'postgres' database
        print("\n📡 Connecting to PostgreSQL...")
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        print("✅ Connected successfully!")
        
        # Step 2: Create database
        print("\n📦 Creating 'productivity_db' database...")
        try:
            cursor.execute("CREATE DATABASE productivity_db;")
            print("✅ Database created!")
        except psycopg2.errors.DuplicateDatabase:
            print("⚠️  Database already exists, skipping...")
        
        cursor.close()
        conn.close()
        
        # Step 3: Connect to new database and create table
        print("\n📊 Creating 'activity_log' table...")
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database='productivity_db'
        )
        cursor = conn.cursor()
        
        # Create table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_log (
                id SERIAL PRIMARY KEY,
                date DATE NOT NULL,
                start_time TIME NOT NULL,
                end_time TIME NOT NULL,
                duration_minutes DECIMAL(10, 2) NOT NULL,
                application VARCHAR(255) NOT NULL,
                window_title TEXT,
                category VARCHAR(50) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_date ON activity_log(date);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON activity_log(category);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_application ON activity_log(application);")
        
        conn.commit()
        print("✅ Table and indexes created!")
        
        # Verify
        cursor.execute("SELECT COUNT(*) FROM activity_log;")
        count = cursor.fetchone()[0]
        print(f"✅ Verification: Table has {count} records")
        
        cursor.close()
        conn.close()
        
        # Step 4: Save configuration
        print("\n💾 Saving configuration...")
        config_content = f"""# PostgreSQL Configuration for Productivity Tracker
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
        print("✅ Configuration saved to 'db_config.py'")
        
        print("\n" + "="*50)
        print("🎉 Setup Complete!")
        print("="*50)
        print("\nYou can now run:")
        print("  python productivity_tracker_postgres.py")
        print("\nOr test connection:")
        print("  python test_postgres_connection.py")
        
    except psycopg2.OperationalError as e:
        print(f"\n❌ Connection failed: {e}")
        print("\nTroubleshooting:")
        print("1. Check if PostgreSQL service is running:")
        print("   net start postgresql-x64-18")
        print("2. Verify password is correct")
        print("3. Check if port 5432 is correct")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    setup_database()
