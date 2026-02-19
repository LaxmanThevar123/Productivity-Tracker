-- Productivity Tracker - Useful SQL Queries

-- 1. View all activities (recent first)
SELECT * FROM activity_log 
ORDER BY created_at DESC 
LIMIT 20;

-- 2. Today's summary by category
SELECT 
    category,
    status,
    SUM(duration_minutes) as total_minutes,
    COUNT(*) as activities
FROM activity_log 
WHERE date = CURRENT_DATE 
GROUP BY category, status
ORDER BY total_minutes DESC;

-- 3. Top websites visited today
SELECT 
    domain,
    SUM(duration_minutes) as total_minutes,
    COUNT(*) as visits,
    category
FROM activity_log 
WHERE date = CURRENT_DATE 
  AND domain IS NOT NULL
GROUP BY domain, category
ORDER BY total_minutes DESC
LIMIT 10;

-- 4. Active vs Idle time today
SELECT 
    status,
    SUM(duration_minutes) as total_minutes,
    ROUND(SUM(duration_minutes) * 100.0 / (SELECT SUM(duration_minutes) FROM activity_log WHERE date = CURRENT_DATE), 2) as percentage
FROM activity_log 
WHERE date = CURRENT_DATE
GROUP BY status;

-- 5. Productivity score (last 7 days)
SELECT 
    date,
    SUM(CASE WHEN category = 'Productive' THEN duration_minutes ELSE 0 END) as productive_min,
    SUM(CASE WHEN category = 'Unproductive' THEN duration_minutes ELSE 0 END) as unproductive_min,
    SUM(CASE WHEN category = 'Neutral' THEN duration_minutes ELSE 0 END) as neutral_min,
    ROUND(
        SUM(CASE WHEN category = 'Productive' THEN duration_minutes ELSE 0 END) * 100.0 / 
        NULLIF(SUM(duration_minutes), 0), 
        2
    ) as productivity_score
FROM activity_log 
WHERE date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY date
ORDER BY date DESC;

-- 6. Most used applications today
SELECT 
    application,
    SUM(duration_minutes) as total_minutes,
    COUNT(*) as times_used,
    category
FROM activity_log 
WHERE date = CURRENT_DATE
  AND status = 'Active'
GROUP BY application, category
ORDER BY total_minutes DESC
LIMIT 10;

-- 7. Hourly productivity breakdown (today)
SELECT 
    EXTRACT(HOUR FROM start_time) as hour,
    SUM(CASE WHEN category = 'Productive' THEN duration_minutes ELSE 0 END) as productive,
    SUM(CASE WHEN category = 'Unproductive' THEN duration_minutes ELSE 0 END) as unproductive,
    SUM(CASE WHEN status = 'Idle' THEN duration_minutes ELSE 0 END) as idle
FROM activity_log 
WHERE date = CURRENT_DATE
GROUP BY EXTRACT(HOUR FROM start_time)
ORDER BY hour;

-- 8. Time spent on specific website (e.g., YouTube)
SELECT 
    date,
    SUM(duration_minutes) as total_minutes,
    COUNT(*) as visits
FROM activity_log 
WHERE domain LIKE '%youtube.com%'
GROUP BY date
ORDER BY date DESC
LIMIT 7;

-- 9. Weekly summary
SELECT 
    TO_CHAR(date, 'Day') as day_name,
    date,
    SUM(duration_minutes) as total_minutes,
    SUM(CASE WHEN status = 'Active' THEN duration_minutes ELSE 0 END) as active_minutes,
    SUM(CASE WHEN category = 'Productive' THEN duration_minutes ELSE 0 END) as productive_minutes
FROM activity_log 
WHERE date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY date
ORDER BY date DESC;

-- 10. Find time wasters (unproductive activities > 30 min)
SELECT 
    date,
    application,
    domain,
    SUM(duration_minutes) as total_minutes
FROM activity_log 
WHERE category = 'Unproductive'
  AND date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY date, application, domain
HAVING SUM(duration_minutes) > 30
ORDER BY total_minutes DESC;

-- 11. Delete old data (older than 90 days)
-- DELETE FROM activity_log WHERE date < CURRENT_DATE - INTERVAL '90 days';

-- 12. Export today's data to CSV (run in psql)
-- \copy (SELECT * FROM activity_log WHERE date = CURRENT_DATE ORDER BY start_time) TO 'productivity_today.csv' CSV HEADER;
