@echo off
setlocal
cd /d "%~dp0"

echo Starting DisasterWatch fresh project...
python manage.py migrate
if errorlevel 1 (
  echo Migration failed.
  pause
  exit /b 1
)

python manage.py runserver
