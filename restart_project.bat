@echo off
setlocal
cd /d "%~dp0"

echo Restarting DisasterWatch...
taskkill /F /IM python.exe >nul 2>nul
timeout /t 2 /nobreak >nul
start "DisasterWatch Server" cmd /k "cd /d %~dp0 && python manage.py migrate && python manage.py runserver"
echo Restarted in a new terminal window.
