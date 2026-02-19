import time
import datetime
import psutil
import os
import re
import math
import json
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

class SimpleTracker:
    def __init__(self, idle_threshold=300):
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
        self.unique_keys_pressed = set()
        
        # Create log file
        self.log_file = f"productivity_log_{datetime.date.today().strftime('%Y%m%d')}.json"
        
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
        """Track keyboard presses"""
        self.session_keyboard_presses += 1
        try:
            key_str = key.char if hasattr(key, 'char') else str(key)
        except:
            key_str = str(key)
        self.unique_keys_pressed.add(key_str)
    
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
    
    def log_activity(self, app_name, window_title, duration_seconds, status="Active"):
        """Log activity to JSON file"""
        now = datetime.datetime.now()
        start_time = now - datetime.timedelta(seconds=duration_seconds)
        duration_min = round(duration_seconds / 60, 2)
        
        activity_data = {
            "timestamp": now.isoformat(),
            "date": now.date().isoformat(),
            "start_time": start_time.time().isoformat(),
            "end_time": now.time().isoformat(),
            "duration_minutes": duration_min,
            "application": app_name,
            "window_title": window_title,
            "status": status,
            "mouse_clicks": self.session_clicks,
            "mouse_scrolls": self.session_scrolls,
            "mouse_distance": round(self.session_distance, 2),
            "keyboard_presses": self.session_keyboard_presses,
            "unique_keys": len(self.unique_keys_pressed)
        }
        
        # Append to log file
        try:
            if os.path.exists(self.log_file):
                with open(self.log_file, 'r') as f:
                    data = json.load(f)
            else:
                data = []
            
            data.append(activity_data)
            
            with open(self.log_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error writing to log: {e}")
        
        # Print activity
        mouse_info = f"Mouse: {self.session_clicks}c/{self.session_scrolls}s/{int(self.session_distance)}px"
        keyboard_info = f"Keyboard: {self.session_keyboard_presses}k"
        print(f"Logged: {app_name} - {duration_min}min - {mouse_info} - {keyboard_info}")
        
        # Reset counters
        self.session_clicks = 0
        self.session_scrolls = 0
        self.session_distance = 0
        self.session_keyboard_presses = 0
        self.unique_keys_pressed = set()
    
    def run(self, check_interval=5):
        """Main tracking loop"""
        print("Simple Productivity Tracker Started!")
        print(f"Logging to: {self.log_file}")
        print(f"Check interval: {check_interval} seconds")
        print(f"Idle threshold: {self.idle_threshold} seconds")
        print("Press Ctrl+C to stop\n")
        
        session_start = time.time()
        
        # Start listeners
        mouse_listener = mouse.Listener(
            on_move=self.on_mouse_move,
            on_click=self.on_mouse_click,
            on_scroll=self.on_mouse_scroll
        )
        mouse_listener.start()
        
        keyboard_listener = keyboard.Listener(on_press=self.on_keyboard_press)
        keyboard_listener.start()
        
        print("Mouse & Keyboard listeners started\n")
        
        try:
            while True:
                idle = self.is_idle()
                idle_time = self.get_idle_time()
                
                if idle:
                    status = "Idle"
                    app_name, window_title = "System", f"Idle ({idle_time/60:.1f} min)"
                    self.total_idle_time += check_interval
                else:
                    status = "Active"
                    app_name, window_title = self.get_active_window()
                    self.total_active_time += check_interval
                
                current_state = (app_name, window_title, status)
                
                if self.current_window != current_state:
                    if self.current_window and self.start_time:
                        duration = time.time() - self.start_time
                        if duration >= check_interval:
                            self.log_activity(
                                self.current_window[0], 
                                self.current_window[1], 
                                duration,
                                self.current_window[2]
                            )
                    
                    self.current_window = current_state
                    self.start_time = time.time()
                
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            mouse_listener.stop()
            keyboard_listener.stop()
            
            if self.current_window and self.start_time:
                duration = time.time() - self.start_time
                self.log_activity(
                    self.current_window[0], 
                    self.current_window[1], 
                    duration,
                    self.current_window[2]
                )
            
            session_duration = time.time() - session_start
            print(f"\nSession Summary:")
            print(f"Total Time: {session_duration/60:.1f} minutes")
            print(f"Active Time: {self.total_active_time/60:.1f} minutes")
            print(f"Idle Time: {self.total_idle_time/60:.1f} minutes")
            print(f"Data saved to: {self.log_file}")

if __name__ == "__main__":
    tracker = SimpleTracker(idle_threshold=300)
    tracker.run(check_interval=5)