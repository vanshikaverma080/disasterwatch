Fresh runnable project notes:

- This package is intended to start with no old alerts, reports, notifications, or local user data.
- The database file is intentionally excluded from the fresh release ZIP.
- On first run, Django will create a new SQLite database when migrations are executed.

Run options:

1. Double-click `start_project.bat`
2. Or run manually:

```bat
cd /d C:\path\to\project
python manage.py migrate
python manage.py runserver
```

Restart:

1. Double-click `restart_project.bat`

Email setup:

- Add your environment variables before running if you want real SMTP email notifications.
