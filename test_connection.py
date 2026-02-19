import psycopg2
from db_config import DB_CONFIG

def test_connection():
    try:
        print("Testing PostgreSQL connection...")
        print(f"Host: {DB_CONFIG['host']}")
        print(f"Port: {DB_CONFIG['port']}")
        print(f"Database: {DB_CONFIG['database']}")
        print(f"User: {DB_CONFIG['user']}")
        
        # Try to connect
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Test query
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"SUCCESS: Connected to PostgreSQL")
        print(f"Version: {version[0]}")
        
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_CONFIG['database'],))
        db_exists = cursor.fetchone()
        
        if db_exists:
            print(f"Database '{DB_CONFIG['database']}' exists")
        else:
            print(f"Database '{DB_CONFIG['database']}' does not exist")
        
        cursor.close()
        conn.close()
        
    except psycopg2.OperationalError as e:
        print(f"CONNECTION FAILED: {e}")
        if "password authentication failed" in str(e):
            print("\nSolutions:")
            print("1. Run: python reset_postgres_password.py")
            print("2. Or run as admin: python reset_postgres_admin.py")
        elif "database" in str(e) and "does not exist" in str(e):
            print("\nSolutions:")
            print("1. Run: python setup_productivity_db.py")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_connection()