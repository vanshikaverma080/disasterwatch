# DisasterWatch — Django Disaster Management Platform

A full-featured disaster management web application inspired by SACHET and GDAC,
built with Django. Monitors Earthquakes, Floods, Wildfires, and Cyclones with
real data from your original project.

---

## 🚀 Quick Setup (5 steps)

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Apply database migrations
```bash
python manage.py migrate
```

### 3. Create an admin/superuser account
```bash
python manage.py createsuperuser
```
Follow the prompts to set username, email, and password.

### 4. Run the development server
```bash
python manage.py runserver
```

### 5. Open your browser
Visit: **http://127.0.0.1:8000**

---

## 📄 Pages & Features

| URL | Description |
|-----|-------------|
| `/` | Home — live stats, module cards, 4 phases |
| `/prevention/` | Prevention tips for all 4 disaster types |
| `/mitigation/` | Mitigation strategies |
| `/preparedness/` | Interactive emergency preparedness checklist |
| `/response/` | Response timeline & emergency contacts |
| `/earthquakes/` | Real earthquake data table + Leaflet map |
| `/floods/` | Flood gauge readings + map |
| `/wildfires/` | MODIS satellite fire data + map |
| `/cyclones/` | Active cyclone tracker + map |
| `/alerts/` | Public live alerts (filterable) |
| `/login/` | Login page |
| `/register/` | Registration page |
| `/dashboard/` | User dashboard (authenticated) |
| `/dashboard/alerts/` | Manage all alerts |
| `/dashboard/alerts/create/` | Create & publish a new alert |
| `/dashboard/report/` | Submit a community disaster report |
| `/dashboard/subscriptions/` | Manage alert subscriptions |
| `/dashboard/profile/` | Edit user profile |
| `/admin/` | Django admin panel |
| `/api/alerts/` | JSON API — active alerts |
| `/api/stats/` | JSON API — live stats |

---

## 📦 Data Files

Your original CSV data is in `media/disaster_data/`:
- `final_earthquake_data.csv` — seismic events
- `final_flood_data.csv` — hydrological gauge readings
- `final_wildfire_data.csv` — MODIS satellite fire detections
- `final_cyclone_data.csv` — cyclone tracking data

---

## 🗂 Project Structure

```
disasterweb/
├── manage.py
├── requirements.txt
├── README.md
├── db.sqlite3          (created after migrate)
├── media/
│   └── disaster_data/  ← your CSV data files
├── disasterweb/        ← Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── disaster_app/       ← main app
    ├── models.py       ← Alert, UserProfile, Report, Subscription
    ├── views.py        ← all page views + API
    ├── forms.py        ← login, register, alert, report forms
    ├── urls.py         ← URL routing
    ├── admin.py        ← admin panel config
    ├── migrations/
    └── templates/
        └── disaster_app/
            ├── base.html           ← shared navbar, footer, ticker
            ├── home.html
            ├── login.html
            ├── register.html
            ├── dashboard.html
            ├── earthquakes.html
            ├── floods.html
            ├── wildfires.html
            ├── cyclones.html
            ├── prevention.html
            ├── mitigation.html
            ├── preparedness.html
            ├── response.html
            ├── alerts_public.html
            ├── alerts_list.html
            ├── alert_detail.html
            ├── create_alert.html
            ├── submit_report.html
            ├── profile.html
            ├── subscriptions.html
            └── confirm_delete.html
```

---

## 🔧 Admin Access

After `createsuperuser`, go to http://127.0.0.1:8000/admin/
to manage alerts, users, reports, and subscriptions via Django admin.

---

## 🌍 Tech Stack

- **Backend**: Django 4.2
- **Database**: SQLite (default) — swap for PostgreSQL in production
- **Maps**: Leaflet.js with CartoDB dark tiles
- **UI**: Bootstrap 5.3 + custom dark CSS (SACHET/GDAC inspired)
- **Icons**: Font Awesome 6
- **Data**: Your original CSV files (earthquake, flood, wildfire, cyclone)

## Notification System (Added)

### How it works
1. Users subscribe to disaster types via **Dashboard → Subscriptions**
2. When any user creates a new Alert, the system automatically notifies all subscribers
   whose `min_risk_level` threshold is met (e.g. subscribed to "High+" earthquakes → only notified for High/Critical earthquake alerts)
3. When an alert is marked **Resolved**, subscribers are notified as well

### In-app Bell 🔔
- Appears in the top navbar for logged-in users
- Shows a red badge with unread count
- Dropdown shows latest 10 notifications with disaster icon, message, and timestamp
- Clicking the bell marks all as read
- **Polls every 30 seconds** for new notifications (no page refresh needed)

### Notification Inbox
- Full inbox at `/dashboard/notifications/`
- Paginated list of all notifications
- NEW badge on unread items
- Direct link to the related alert

### Dashboard Widget
- "Unread" count box in My Activity section
- Shows ✓ in green when all are read, or count in red when unread exist

### What was fixed
- Subscription risk level dropdowns now **correctly pre-populate** your saved preferences
- Email notify checkbox now remembers your saved setting
- Notification model auto-migrates via `0002_notification.py`

### Setup (run once on fresh clone)
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
