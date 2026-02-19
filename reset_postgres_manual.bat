@echo off
echo PostgreSQL Password Reset Tool
echo ==============================
echo.
echo This script will reset your PostgreSQL password.
echo You need to run this as Administrator!
echo.
pause

echo Step 1: Backing up pg_hba.conf...
copy "C:\Program Files\PostgreSQL\16\data\pg_hba.conf" "C:\Program Files\PostgreSQL\16\data\pg_hba.conf.backup"

echo Step 2: Modifying authentication to trust...
powershell -Command "(Get-Content 'C:\Program Files\PostgreSQL\16\data\pg_hba.conf') -replace 'local.*all.*postgres.*md5', 'local   all             postgres                                trust' | Set-Content 'C:\Program Files\PostgreSQL\16\data\pg_hba.conf'"

echo Step 3: Starting PostgreSQL service...
net start postgresql-x64-16

echo Step 4: Resetting password...
set /p newpass=Enter your new password: 
"C:\Program Files\PostgreSQL\16\bin\psql.exe" -U postgres -c "ALTER USER postgres PASSWORD '%newpass%';"

echo Step 5: Restoring original authentication...
copy "C:\Program Files\PostgreSQL\16\data\pg_hba.conf.backup" "C:\Program Files\PostgreSQL\16\data\pg_hba.conf"

echo Step 6: Restarting PostgreSQL...
net stop postgresql-x64-16
net start postgresql-x64-16

echo.
echo Password reset complete!
echo Your new password is: %newpass%
pause