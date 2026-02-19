# 📊 Employee Productivity Tracker

Real-time application monitoring tool that tracks what users do on their system and logs time to Excel.

## 🚀 Quick Start

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Tracker**
   ```bash
   python productivity_tracker.py
   ```

3. **Stop Tracking**
   - Press `Ctrl+C` to stop
   - Data is automatically saved to `productivity_log.xlsx`

## 📊 Features

- ✅ Real-time active window tracking
- ✅ Automatic Excel logging
- ✅ Activity categorization (Productive/Unproductive/Neutral)
- ✅ Duration tracking in minutes
- ✅ Application and window title capture
- ✅ Timestamp logging

## 📁 Output Format

Excel file contains:
- **Date**: Activity date
- **Start Time**: When activity started
- **End Time**: When activity ended
- **Duration (min)**: Time spent in minutes
- **Application**: Process name (e.g., chrome.exe)
- **Window Title**: Active window title
- **Category**: Productive/Unproductive/Neutral

## ⚙️ Configuration

Edit `productivity_tracker.py` to customize:

```python
# Change check interval (default: 5 seconds)
tracker.run(check_interval=5)

# Customize productive apps
productive = ["code.exe", "excel.exe", "chrome.exe"]

# Customize unproductive apps
unproductive = ["spotify.exe", "netflix.exe", "steam.exe"]
```

## 🔒 Privacy Note

This tool tracks all active windows. Use responsibly and ensure compliance with workplace policies.

## 📈 Next Steps

- Add dashboard for visualization
- Implement idle time detection
- Create weekly/monthly reports
- Add screenshot capture (optional)
