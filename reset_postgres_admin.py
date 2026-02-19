import os
import subprocess
import shutil
import getpass

def reset_postgres_password():
    print("PostgreSQL Password Reset (Admin Required)")
    print("=" * 45)
    
    pg_hba_path = r"C:\Program Files\PostgreSQL\18\data\pg_hba.conf"
    pg_hba_backup = r"C:\Program Files\PostgreSQL\18\data\pg_hba.conf.backup"
    psql_path = r"C:\Program Files\PostgreSQL\18\bin\psql.exe"
    
    try:
        # Get new password
        new_password = getpass.getpass("Enter your new PostgreSQL password: ")
        confirm_password = getpass.getpass("Confirm password: ")
        
        if new_password != confirm_password:
            print("ERROR: Passwords don't match!")
            return
        
        print("\n1. Backing up pg_hba.conf...")
        shutil.copy2(pg_hba_path, pg_hba_backup)
        print("   Backup created successfully")
        
        print("\n2. Modifying authentication to 'trust'...")
        with open(pg_hba_path, 'r') as f:
            content = f.read()
        
        # Replace md5 with trust for local postgres connections
        modified_content = content.replace(
            'local   all             postgres                                md5',
            'local   all             postgres                                trust'
        )
        
        with open(pg_hba_path, 'w') as f:
            f.write(modified_content)
        print("   Authentication modified")
        
        print("\n3. Starting PostgreSQL service...")
        result = subprocess.run(['net', 'start', 'postgresql-x64-18'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("   PostgreSQL started successfully")
        else:
            print(f"   Warning: {result.stderr}")
        
        print("\n4. Resetting password...")
        cmd = [psql_path, '-U', 'postgres', '-c', f"ALTER USER postgres PASSWORD '{new_password}';"]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("   Password reset successfully!")
        else:
            print(f"   Error resetting password: {result.stderr}")
            return
        
        print("\n5. Restoring original authentication...")
        shutil.copy2(pg_hba_backup, pg_hba_path)
        print("   Authentication restored")
        
        print("\n6. Restarting PostgreSQL...")
        subprocess.run(['net', 'stop', 'postgresql-x64-18'], capture_output=True)
        subprocess.run(['net', 'start', 'postgresql-x64-18'], capture_output=True)
        print("   PostgreSQL restarted")
        
        print("\n7. Updating db_config.py...")
        config_content = f"""# PostgreSQL Configuration
DB_CONFIG = {{
    'host': 'localhost',
    'port': 5432,
    'database': 'productivity_db',
    'user': 'postgres',
    'password': '{new_password}'
}}
"""
        with open('db_config.py', 'w') as f:
            f.write(config_content)
        print("   Configuration updated")
        
        print("\n" + "=" * 45)
        print("SUCCESS: PostgreSQL password reset complete!")
        print("=" * 45)
        
    except PermissionError:
        print("ERROR: Permission denied. Please run as Administrator!")
    except Exception as e:
        print(f"ERROR: {e}")
        # Restore backup if something went wrong
        try:
            if os.path.exists(pg_hba_backup):
                shutil.copy2(pg_hba_backup, pg_hba_path)
                print("Backup restored due to error")
        except:
            pass

if __name__ == "__main__":
    reset_postgres_password()