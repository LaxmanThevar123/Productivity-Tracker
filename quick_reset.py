import subprocess
import os

def quick_reset():
    try:
        # Stop PostgreSQL
        print("Stopping PostgreSQL...")
        subprocess.run(['net', 'stop', 'postgresql-x64-13'], capture_output=True)
        
        # Modify pg_hba.conf to trust
        pg_hba_path = r"C:\Program Files\PostgreSQL\13\data\pg_hba.conf"
        
        if os.path.exists(pg_hba_path):
            print("Modifying pg_hba.conf...")
            with open(pg_hba_path, 'r') as f:
                content = f.read()
            
            # Backup
            with open(pg_hba_path + '.backup', 'w') as f:
                f.write(content)
            
            # Replace md5 with trust
            modified = content.replace('md5', 'trust')
            
            with open(pg_hba_path, 'w') as f:
                f.write(modified)
            
            print("Starting PostgreSQL...")
            subprocess.run(['net', 'start', 'postgresql-x64-13'], capture_output=True)
            
            print("Try running the tracker now - password should be bypassed")
            
        else:
            print(f"pg_hba.conf not found at {pg_hba_path}")
            
    except Exception as e:
        print(f"Error: {e}")
        print("Run as Administrator for this to work")

if __name__ == "__main__":
    quick_reset()