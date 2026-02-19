import time
import datetime
import psutil
import psycopg2
import os
import re
import math
from pathlib import Path
from ctypes import Structure, windll, c_uint, sizeof, byref
from pynput import mouse, keyboard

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

class CombinedTracker:
    def __init__(self, db_config=None, idle_threshold=300):
        self.db_config = db_config
        self.current_window = None
        self.start_time = None
        self.idle_threshold = idle_threshold
        self.last_active_time = time.time()
        self.total_active_time = 0
        self.total_idle_time = 0
        
        # Mouse tracking variables
        self.session_clicks = 0
        self.session_scrolls = 0
        self.session_distance = 0
        self.last_mouse_pos = None
        
        # Keyboard tracking variables
        self.session_keyboard_presses = 0
        self.key_press_history = []  # Track last 200 key presses
        self.unique_keys_pressed = set()  # Track all unique keys in session
        self.last_key = None
        self.same_key_count = 0
        
        if db_config:
            self.setup_database()
        else:
            print("ERROR: No database config provided!")
            exit(1)
        
    def get_connection(self):
        """Create database connection"""
        try:
            return psycopg2.connect(**self.db_config)
        except psycopg2.OperationalError as e:
            if "password authentication failed" in str(e):
                # Try with empty password
                config = self.db_config.copy()
                config['password'] = ''
                try:
                    return psycopg2.connect(**config)
                except:
                    # Try with 'postgres' password
                    config['password'] = 'postgres'
                    return psycopg2.connect(**config)
            raise e
    
    def setup_database(self):
        """Create PostgreSQL database with mouse tracking columns"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Create activity_log table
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
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mouse_activity ON activity_log(mouse_activity_level)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_suspicion_flag ON activity_log(suspicion_flag)")
            
            conn.commit()
            cursor.close()
            conn.close()
            print("SUCCESS: PostgreSQL database setup complete!")
        except Exception as e:
            print(f"WARNING: Database setup error: {e}")
    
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
    
    def calculate_distance(self, x1, y1, x2, y2):
        """Calculate distance between two points"""
        return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
    
    def calculate_mouse_activity_level(self, duration_min):
        """Calculate mouse activity level based on usage"""
        if duration_min <= 0:
            return "None"
        
        clicks_per_min = self.session_clicks / duration_min
        scrolls_per_min = self.session_scrolls / duration_min
        distance_per_min = self.session_distance / duration_min
        
        # Weighted score
        activity_score = (clicks_per_min * 2) + scrolls_per_min + (distance_per_min / 1000)
        
        if activity_score > 50:
            return "Very High"
        elif activity_score > 30:
            return "High"
        elif activity_score > 15:
            return "Medium"
        elif activity_score > 5:
            return "Low"
        else:
            return "Very Low"
    
    def calculate_suspicion_score(self, duration_min):
        """Calculate suspicion score to detect fake activity"""
        score = 0
        
        if duration_min <= 0:
            return 0, "Green"
        
        # Calculate rates
        clicks_per_min = self.session_clicks / duration_min
        scrolls_per_min = self.session_scrolls / duration_min
        keyboard_per_min = self.session_keyboard_presses / duration_min
        distance_per_min = self.session_distance / duration_min
        
        # Calculate key diversity using entire session
        key_diversity = 0
        unique_key_count = len(self.unique_keys_pressed)
        if self.session_keyboard_presses > 0:
            key_diversity = unique_key_count / self.session_keyboard_presses
        
        # Red Flag 1: No keyboard activity for extended period
        if duration_min > 10 and self.session_keyboard_presses == 0:
            score += 25
        
        # Red Flag 2: Mouse moves but very few clicks
        if self.session_distance > 5000 and self.session_clicks < 3:
            score += 20
        
        # Red Flag 3: No scrolls for extended period
        if duration_min > 15 and self.session_scrolls == 0 and self.session_distance > 1000:
            score += 15
        
        # Red Flag 4: Very low click rate with high movement
        if distance_per_min > 500 and clicks_per_min < 0.5:
            score += 15
        
        # Red Flag 5: No keyboard but high mouse activity (suspicious)
        if keyboard_per_min == 0 and distance_per_min > 300:
            score += 10
        
        # Red Flag 6: Extremely low interaction rate
        total_interactions = self.session_clicks + self.session_scrolls + self.session_keyboard_presses
        if duration_min > 5 and total_interactions < 5:
            score += 10
        
        # NEW Red Flag 7: Repetitive single key (object on keyboard)
        # Check if extremely low unique keys compared to total presses
        if self.session_keyboard_presses > 1000:
            if unique_key_count <= 3:
                score += 40  # Extremely suspicious: 1-3 keys with 1000+ presses
            elif unique_key_count <= 5:
                score += 35  # Very suspicious: 4-5 keys with 1000+ presses
            elif key_diversity < 0.01:
                score += 30  # Less than 1% diversity
        elif self.session_keyboard_presses > 100 and key_diversity < 0.05:
            score += 35  # Very high penalty for single key spam (1 key)
        elif self.session_keyboard_presses > 50 and key_diversity < 0.1:
            score += 30  # High penalty for very low diversity (1-2 keys)
        
        # NEW Red Flag 8: High keyboard rate but no mouse activity
        if keyboard_per_min > 10 and self.session_clicks == 0 and self.session_scrolls == 0:
            score += 15  # Suspicious: typing but no mouse use
        
        # Determine flag color
        if score >= 50:
            flag = "Red"  # Highly suspicious
        elif score >= 30:
            flag = "Yellow"  # Suspicious
        else:
            flag = "Green"  # Normal
        
        return score, flag
    
    # Mouse event handlers
    def on_mouse_move(self, x, y):
        """Track mouse movement"""
        if self.last_mouse_pos:
            distance = self.calculate_distance(
                self.last_mouse_pos[0], 
                self.last_mouse_pos[1], 
                x, y
            )
            self.session_distance += distance
        self.last_mouse_pos = (x, y)
    
    def on_mouse_click(self, x, y, button, pressed):
        """Track mouse clicks"""
        if pressed:
            self.session_clicks += 1
    
    def on_mouse_scroll(self, x, y, dx, dy):
        """Track mouse scrolls"""
        self.session_scrolls += 1
    
    def on_keyboard_press(self, key):
        """Track keyboard presses and detect repetitive keys"""
        self.session_keyboard_presses += 1
        
        # Track key repetition
        try:
            key_str = key.char if hasattr(key, 'char') else str(key)
        except:
            key_str = str(key)
        
        # Track unique keys for diversity calculation
        self.unique_keys_pressed.add(key_str)
        
        # Count consecutive same key presses
        if key_str == self.last_key:
            self.same_key_count += 1
        else:
            self.same_key_count = 1
            self.last_key = key_str
        
        # Keep history of last 200 keys for pattern analysis
        self.key_press_history.append(key_str)
        if len(self.key_press_history) > 200:
            self.key_press_history.pop(0)
    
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
        """Log activity with mouse data to PostgreSQL"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        now = datetime.datetime.now()
        start_time = now - datetime.timedelta(seconds=duration_seconds)
        duration_min = round(duration_seconds / 60, 2)
        category = self.categorize_activity(app_name, domain)
        
        # Calculate mouse activity level
        mouse_activity_level = self.calculate_mouse_activity_level(duration_min)
        
        # Calculate suspicion score and flag
        suspicion_score, suspicion_flag = self.calculate_suspicion_score(duration_min)
        
        query = """
            INSERT INTO activity_log 
            (date, start_time, end_time, duration_minutes, application, window_title, 
             url, domain, category, status, active_url,
             mouse_clicks, mouse_scrolls, mouse_distance, mouse_activity_level,
             keyboard_presses, suspicion_score, suspicion_flag)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
            active_url,
            self.session_clicks,
            self.session_scrolls,
            round(self.session_distance, 2),
            mouse_activity_level,
            self.session_keyboard_presses,
            suspicion_score,
            suspicion_flag
        ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        # Enhanced logging output with suspicion flag
        flag_emoji = "[GREEN]" if suspicion_flag == "Green" else "[YELLOW]" if suspicion_flag == "Yellow" else "[RED]"
        mouse_info = f"Mouse: {self.session_clicks}c/{self.session_scrolls}s/{int(self.session_distance)}px Keyboard: {self.session_keyboard_presses}k"
        
        # Add key diversity info for debugging
        unique_key_count = len(self.unique_keys_pressed)
        diversity_pct = (unique_key_count / self.session_keyboard_presses * 100) if self.session_keyboard_presses > 0 else 0
        key_info = f"[{unique_key_count}keys/{diversity_pct:.1f}%]" if self.session_keyboard_presses > 100 else ""
        
        suspicion_info = f"{flag_emoji} Score:{suspicion_score} {key_info}"
        
        if active_url and len(active_url) > 35:
            print(f"Logged: {active_url[:35]}... - {duration_min}min - {mouse_info} - {suspicion_info}")
        elif url:
            print(f"Logged: {domain} - {duration_min}min - {mouse_info} - {suspicion_info}")
        else:
            print(f"Logged: {app_name} - {duration_min}min - {mouse_info} - {suspicion_info}")
        
        # Reset counters for next session
        self.session_clicks = 0
        self.session_scrolls = 0
        self.session_distance = 0
        self.session_keyboard_presses = 0
        self.key_press_history = []
        self.unique_keys_pressed = set()
        self.last_key = None
        self.same_key_count = 0
    
    def run(self, check_interval=5):
        """Main tracking loop with mouse tracking"""
        print("Combined Productivity + Mouse Tracker Started!")
        print(f"Logging to PostgreSQL: {self.db_config['database']}")
        print(f"Check interval: {check_interval} seconds")
        print(f"Idle threshold: {self.idle_threshold} seconds ({self.idle_threshold/60:.1f} min)")
        print("Tracking: Apps, URLs, Idle Time")
        print("Tracking: Mouse Clicks, Scrolls, Distance")
        print("Press Ctrl+C to stop\n")
        
        session_start = time.time()
        
        # Start mouse listener in background thread
        mouse_listener = mouse.Listener(
            on_move=self.on_mouse_move,
            on_click=self.on_mouse_click,
            on_scroll=self.on_mouse_scroll
        )
        mouse_listener.start()
        
        # Start keyboard listener in background thread
        keyboard_listener = keyboard.Listener(
            on_press=self.on_keyboard_press
        )
        keyboard_listener.start()
        
        print("Mouse & Keyboard listeners started")
        print("Anti-cheat detection: ENABLED\n")
        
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
            # Stop listeners
            mouse_listener.stop()
            keyboard_listener.stop()
            
            # Log final activity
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
            
            # Print session summary
            session_duration = time.time() - session_start
            print("\n" + "="*60)
            print("SESSION SUMMARY")
            print("="*60)
            print(f"Total Time: {session_duration/60:.1f} minutes")
            print(f"Active Time: {self.total_active_time/60:.1f} minutes ({self.total_active_time/session_duration*100:.1f}%)")
            print(f"Idle Time: {self.total_idle_time/60:.1f} minutes ({self.total_idle_time/session_duration*100:.1f}%)")
            print("="*60)
            print("\nTracker stopped. Data saved to PostgreSQL.")

if __name__ == "__main__":
    try:
        from db_config import DB_CONFIG
        db_config = DB_CONFIG
    except ImportError:
        print("ERROR: Configuration not found!")
        print("Run: python setup_productivity_db.py")
        exit(1)
    
    tracker = CombinedTracker(db_config, idle_threshold=300)
    tracker.run(check_interval=5)
