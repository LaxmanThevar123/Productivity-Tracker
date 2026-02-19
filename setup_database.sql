-- PostgreSQL Database Setup for Productivity Tracker
-- Run this script in pgAdmin or psql

-- Create database (run this first, then connect to the database)
CREATE DATABASE productivity_db;

-- Connect to the database
\c productivity_db

-- Create activity_log table
CREATE TABLE activity_log (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    duration_minutes DECIMAL(10, 2) NOT NULL,
    application VARCHAR(255) NOT NULL,
    window_title TEXT,
    category VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_date ON activity_log(date);
CREATE INDEX idx_category ON activity_log(category);
CREATE INDEX idx_application ON activity_log(application);

-- Verify table creation
SELECT * FROM activity_log LIMIT 5;

-- Useful queries for analysis
-- Total time by category today
-- SELECT category, SUM(duration_minutes) as total_minutes 
-- FROM activity_log 
-- WHERE date = CURRENT_DATE 
-- GROUP BY category;

-- Top applications today
-- SELECT application, SUM(duration_minutes) as total_minutes 
-- FROM activity_log 
-- WHERE date = CURRENT_DATE 
-- GROUP BY application 
-- ORDER BY total_minutes DESC 
-- LIMIT 10;
