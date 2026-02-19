import time
import datetime
import psutil
import psycopg2
import json
import sys
from pathlib import Path

try:
    import win32gui
    import win32process
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pywin32"])
    import win32gui
    import win32process

class N8NProductivityTracker:
    def __init__(self, db_config=None):
        self.db_config = db_config or self.get_db_config()
        self.current_window = None
        self.start_time = None
        self.setup_database()
        
    def get_db_config(self):
        """Get database configuration from environment or default"""
        import os
        return {
            'host': os.getenv('DB_HOST', 'localhost'),
            'database': os.getenv('DB_NAME', 'productivity'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'password'),
            'port': os.getenv('DB_PORT', '5432')
        }
    
    def setup_database(self):
        """Initialize PostgreSQL table"""
        try:
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            
            cur.execute("""
                CREATE TABLE IF NOT EXISTS activity_log (
                    id SERIAL PRIMARY KEY,
                    date DATE NOT NULL,
                    start_time TIME NOT NULL,
                    end_time TIME NOT NULL,
                    duration_minutes DECIMAL(10,2) NOT NULL,
                    application VARCHAR(255) NOT NULL,
                    window_title TEXT,
                    category VARCHAR(50) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            cur.close()
            conn.close()
            print("✅ Database table ready")
            
        except Exception as e:
            print(f"❌ Database setup error: {e}")
            raise
    
    def get_active_window(self):
        """Get currently active window and process name"""
        try:
            hwnd = win32gui.GetForegroundWindow()
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            process = psutil.Process(pid)
            window_title = win32gui.GetWindowText(hwnd)
            app_name = process.name()
            return app_name, window_title
        except:
            return "Unknown", "Unknown"
    
    def categorize_activity(self, app_name):
        """Categorize application as Productive/Unproductive/Neutral"""
        productive = ["code.exe", "excel.exe", "winword.exe", "powerpnt.exe", "chrome.exe", "firefox.exe", "pycharm64.exe", "devenv.exe"]
        unproductive = ["spotify.exe", "netflix.exe", "steam.exe", "discord.exe"]
        
        app_lower = app_name.lower()
        if any(p in app_lower for p in productive):
            return "Productive"
        elif any(u in app_lower for u in unproductive):
            return "Unproductive"
        return "Neutral"
    
    def log_activity(self, app_name, window_title, duration_seconds):
        """Log activity to PostgreSQL"""
        try:
            conn = psycopg2.connect(**self.db_config)
            cur = conn.cursor()
            
            now = datetime.datetime.now()
            start_time = now - datetime.timedelta(seconds=duration_seconds)
            duration_min = round(duration_seconds / 60, 2)
            category = self.categorize_activity(app_name)
            
            cur.execute("""
                INSERT INTO activity_log (date, start_time, end_time, duration_minutes, application, window_title, category)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                now.date(),
                start_time.time(),
                now.time(),
                duration_min,
                app_name,
                window_title,
                category
            ))
            
            conn.commit()
            cur.close()
            conn.close()
            
            print(f"✅ Logged: {app_name} - {duration_min} min - {category}")
            return True
            
        except Exception as e:
            print(f"❌ Database error: {e}")
            return False
    
    def get_current_activity(self):
        """Get current activity data for n8n webhook"""
        app_name, window_title = self.get_active_window()
        category = self.categorize_activity(app_name)
        
        return {
            "timestamp": datetime.datetime.now().isoformat(),
            "application": app_name,
            "window_title": window_title,
            "category": category
        }
    
    def run_single_check(self):
        """Single check for n8n workflow integration"""
        activity = self.get_current_activity()
        print(json.dumps(activity))
        return activity
    
    def run_continuous(self, check_interval=5):
        """Continuous tracking mode"""
        print(f"🚀 N8N Productivity Tracker Started!")
        print(f"📊 Logging to PostgreSQL database")
        print(f"⏱️  Check interval: {check_interval} seconds")
        print("Press Ctrl+C to stop\n")
        
        try:
            while True:
                app_name, window_title = self.get_active_window()
                
                if self.current_window != (app_name, window_title):
                    if self.current_window and self.start_time:
                        duration = time.time() - self.start_time
                        if duration >= check_interval:
                            self.log_activity(self.current_window[0], self.current_window[1], duration)
                    
                    self.current_window = (app_name, window_title)
                    self.start_time = time.time()
                
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            if self.current_window and self.start_time:
                duration = time.time() - self.start_time
                self.log_activity(self.current_window[0], self.current_window[1], duration)
            print("\n✅ Tracker stopped. Data saved to database.")

def main():
    """Main function for n8n execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='N8N Productivity Tracker')
    parser.add_argument('--mode', choices=['single', 'continuous'], default='single',
                       help='Run mode: single check or continuous tracking')
    parser.add_argument('--interval', type=int, default=5,
                       help='Check interval in seconds for continuous mode')
    
    args = parser.parse_args()
    
    tracker = N8NProductivityTracker()
    
    if args.mode == 'single':
        return tracker.run_single_check()
    else:
        tracker.run_continuous(args.interval)

if __name__ == "__main__":
    main()