import time
import datetime
import psutil
import psycopg2
from psycopg2 import sql

try:
    import win32gui
    import win32process
except ImportError:
    print("Installing pywin32...")
    import os
    os.system("pip install pywin32")
    import win32gui
    import win32process

class ProductivityTrackerDB:
    def __init__(self, db_config):
        """
        db_config = {
            'host': 'localhost',
            'database': 'productivity_db',
            'user': 'postgres',
            'password': 'your_password',
            'port': 5432
        }
        """
        self.db_config = db_config
        self.current_window = None
        self.start_time = None
        self.setup_database()
        
    def get_connection(self):
        """Create database connection"""
        return psycopg2.connect(**self.db_config)
    
    def setup_database(self):
        """Verify database connection"""
        try:
            conn = self.get_connection()
            conn.close()
            print("✅ Database connected successfully!")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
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
        conn = self.get_connection()
        cursor = conn.cursor()
        
        now = datetime.datetime.now()
        start_time = now - datetime.timedelta(seconds=duration_seconds)
        duration_min = round(duration_seconds / 60, 2)
        category = self.categorize_activity(app_name)
        
        query = """
            INSERT INTO activity_log (date, start_time, end_time, duration_minutes, application, window_title, category)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(query, (
            now.date(),
            start_time.time(),
            now.time(),
            duration_min,
            app_name,
            window_title,
            category
        ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print(f"Logged: {app_name} - {duration_min} min - {category}")
    
    def run(self, check_interval=5):
        """Main tracking loop"""
        print(f"🚀 Productivity Tracker Started!")
        print(f"📊 Logging to PostgreSQL: {self.db_config['database']}")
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
            print("\n✅ Tracker stopped. Data saved to PostgreSQL.")

if __name__ == "__main__":
    # Import configuration
    try:
        from db_config import DB_CONFIG
        db_config = DB_CONFIG
    except ImportError:
        print("❌ Configuration not found!")
        print("Run: python setup_productivity_db.py")
        exit(1)
    
    tracker = ProductivityTrackerDB(db_config)
    tracker.run(check_interval=5)
