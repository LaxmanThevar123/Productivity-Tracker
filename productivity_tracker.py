import time
import datetime
import psutil
import psycopg2
import os
import re
from pathlib import Path
from ctypes import Structure, windll, c_uint, sizeof, byref

try:
    import win32gui
    import win32process
except ImportError:
    print("Installing pywin32...")
    os.system("pip install pywin32")
    import win32gui
    import win32process

class LASTINPUTINFO(Structure):
    _fields_ = [('cbSize', c_uint), ('dwTime', c_uint)]

class ProductivityTracker:
    def __init__(self, db_config=None, idle_threshold=300):
        self.db_config = db_config
        self.current_window = None
        self.start_time = None
        self.idle_threshold = idle_threshold
        self.last_active_time = time.time()
        self.total_active_time = 0
        self.total_idle_time = 0
        if db_config:
            self.setup_database()
        else:
            print("❌ No database config provided!")
            exit(1)
        
    def get_connection(self):
        """Create database connection"""
        return psycopg2.connect(**self.db_config)
    
    def setup_database(self):
        """Update database schema with active_url column"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                ALTER TABLE activity_log 
                ADD COLUMN IF NOT EXISTS active_url TEXT;
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_active_url ON activity_log(active_url);
            """)
            
            conn.commit()
            cursor.close()
            conn.close()
            print("✅ Database schema updated successfully!")
        except Exception as e:
            print(f"⚠️  Database update: {e}")
    
    def get_idle_time(self):
        """Get idle time in seconds"""
        lastInputInfo = LASTINPUTINFO()
        lastInputInfo.cbSize = sizeof(lastInputInfo)
        windll.user32.GetLastInputInfo(byref(lastInputInfo))
        millis = windll.kernel32.GetTickCount() - lastInputInfo.dwTime
        return millis / 1000.0
    
    def is_idle(self):
        """Check if PC is idle"""
        return self.get_idle_time() > self.idle_threshold
    
    def extract_url_from_title(self, window_title, app_name):
        """Extract URL from browser window title (including web app tabs)"""
        browsers = ['chrome', 'firefox', 'msedge', 'brave', 'opera']
        if not any(b in app_name.lower() for b in browsers):
            return None, None, None
        
        url_patterns = [
            r'(https?://[^\s\|\-]+)',
            r'(http://[0-9\.]+:[0-9]+/[^\s\|\-]+)',
        ]
        
        for pattern in url_patterns:
            url_match = re.search(pattern, window_title)
            if url_match:
                url = url_match.group(1)
                domain = self.extract_domain(url)
                return url, domain, url
        
        domain_patterns = [
            r'([a-zA-Z0-9-]+\.[a-zA-Z]{2,})',
            r'www\.([a-zA-Z0-9-]+\.[a-zA-Z]{2,})',
            r'([0-9\.]+:[0-9]+)',
        ]
        
        for pattern in domain_patterns:
            match = re.search(pattern, window_title)
            if match:
                domain = match.group(1) if 'www' not in pattern else match.group(1)
                url = f"http://{domain}"
                return url, domain, window_title
        
        return None, None, window_title
    
    def extract_domain(self, url):
        """Extract domain from URL"""
        try:
            match = re.search(r'https?://(?:www\.)?([^/]+)', url)
            return match.group(1) if match else None
        except:
            return None
    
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
    
    def categorize_activity(self, app_name, domain=None):
        """Categorize application as Productive/Unproductive/Neutral"""
        if domain:
            productive_domains = ['stackoverflow.com', 'github.com', 'docs.python.org', 'aws.amazon.com', 
                                'linkedin.com', 'medium.com', 'dev.to', 'coursera.org', 'udemy.com']
            unproductive_domains = ['youtube.com', 'facebook.com', 'instagram.com', 'twitter.com', 
                                   'reddit.com', 'netflix.com', 'twitch.tv', 'tiktok.com']
            
            for prod_domain in productive_domains:
                if prod_domain in domain:
                    return "Productive"
            
            for unprod_domain in unproductive_domains:
                if unprod_domain in domain:
                    return "Unproductive"
        
        productive = ["code.exe", "excel.exe", "winword.exe", "powerpnt.exe", "pycharm64.exe", "devenv.exe"]
        unproductive = ["spotify.exe", "steam.exe", "discord.exe"]
        
        app_lower = app_name.lower()
        if any(p in app_lower for p in productive):
            return "Productive"
        elif any(u in app_lower for u in unproductive):
            return "Unproductive"
        return "Neutral"
    
    def log_activity(self, app_name, window_title, duration_seconds, status="Active", url=None, domain=None, active_url=None):
        """Log activity to PostgreSQL"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        now = datetime.datetime.now()
        start_time = now - datetime.timedelta(seconds=duration_seconds)
        duration_min = round(duration_seconds / 60, 2)
        category = self.categorize_activity(app_name, domain)
        
        query = """
            INSERT INTO activity_log 
            (date, start_time, end_time, duration_minutes, application, window_title, url, domain, category, status, active_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(query, (
            now.date(),
            start_time.time(),
            now.time(),
            duration_min,
            app_name,
            window_title,
            url,
            domain,
            category,
            status,
            active_url
        ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        if active_url and len(active_url) > 50:
            print(f"Logged: {active_url[:50]}... - {duration_min} min - {category} - {status}")
        elif url:
            print(f"Logged: {domain} - {duration_min} min - {category} - {status}")
        else:
            print(f"Logged: {app_name} - {duration_min} min - {category} - {status}")
    
    def run(self, check_interval=5):
        """Main tracking loop"""
        print(f"🚀 Productivity Tracker Started!")
        print(f"📊 Logging to PostgreSQL: {self.db_config['database']}")
        print(f"⏱️  Check interval: {check_interval} seconds")
        print(f"💤 Idle threshold: {self.idle_threshold} seconds ({self.idle_threshold/60:.1f} min)")
        print("🌐 Tracking web app tabs & URLs")
        print("Press Ctrl+C to stop\n")
        
        session_start = time.time()
        
        try:
            while True:
                idle = self.is_idle()
                idle_time = self.get_idle_time()
                
                if idle:
                    status = "Idle"
                    app_name, window_title = "System", f"Idle ({idle_time/60:.1f} min)"
                    url, domain, active_url = None, None, None
                    self.total_idle_time += check_interval
                else:
                    status = "Active"
                    app_name, window_title = self.get_active_window()
                    url, domain, active_url = self.extract_url_from_title(window_title, app_name)
                    self.total_active_time += check_interval
                
                current_state = (app_name, window_title, status, url, domain, active_url)
                
                if self.current_window != current_state:
                    if self.current_window and self.start_time:
                        duration = time.time() - self.start_time
                        if duration >= check_interval:
                            self.log_activity(
                                self.current_window[0], 
                                self.current_window[1], 
                                duration,
                                self.current_window[2],
                                self.current_window[3] if len(self.current_window) > 3 else None,
                                self.current_window[4] if len(self.current_window) > 4 else None,
                                self.current_window[5] if len(self.current_window) > 5 else None
                            )
                    
                    self.current_window = current_state
                    self.start_time = time.time()
                
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            if self.current_window and self.start_time:
                duration = time.time() - self.start_time
                self.log_activity(
                    self.current_window[0], 
                    self.current_window[1], 
                    duration,
                    self.current_window[2],
                    self.current_window[3] if len(self.current_window) > 3 else None,
                    self.current_window[4] if len(self.current_window) > 4 else None,
                    self.current_window[5] if len(self.current_window) > 5 else None
                )
            
            session_duration = time.time() - session_start
            print("\n" + "="*50)
            print("📊 SESSION SUMMARY")
            print("="*50)
            print(f"⏱️  Total Time: {session_duration/60:.1f} minutes")
            print(f"✅ Active Time: {self.total_active_time/60:.1f} minutes ({self.total_active_time/session_duration*100:.1f}%)")
            print(f"💤 Idle Time: {self.total_idle_time/60:.1f} minutes ({self.total_idle_time/session_duration*100:.1f}%)")
            print("="*50)
            print("\n✅ Tracker stopped. Data saved to PostgreSQL.")

if __name__ == "__main__":
    try:
        from db_config import DB_CONFIG
        db_config = DB_CONFIG
    except ImportError:
        print("❌ Configuration not found!")
        print("Run: python setup_productivity_db.py")
        exit(1)
    
    tracker = ProductivityTracker(db_config, idle_threshold=300)
    tracker.run(check_interval=5)
