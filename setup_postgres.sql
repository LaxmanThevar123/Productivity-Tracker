-- PostgreSQL setup for N8N Productivity Tracker

-- Create database (run as superuser)
CREATE DATABASE productivity;

-- Connect to the productivity database
\c productivity;

-- Create the activity_log table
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
);

-- Create indexes for better performance
CREATE INDEX idx_activity_date ON activity_log(date);
CREATE INDEX idx_activity_category ON activity_log(category);
CREATE INDEX idx_activity_app ON activity_log(application);

-- Create a view for daily summaries
CREATE OR REPLACE VIEW daily_productivity_summary AS
SELECT 
    date,
    category,
    COUNT(*) as activity_count,
    SUM(duration_minutes) as total_minutes,
    ROUND(SUM(duration_minutes) / 60.0, 2) as total_hours
FROM activity_log 
GROUP BY date, category 
ORDER BY date DESC, category;