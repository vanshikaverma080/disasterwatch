# DisasterWatch — Complete Fix Log

## All Bugs Fixed

### 🔗 Broken Links / Unclickable Buttons

| Page | What was broken | Fix |
|------|-----------------|-----|
| `home.html` | Active alert cards linked to `/login/` for everyone | Now link to `/alerts/<pk>/` (public detail page) |
| `alerts_public.html` | Alert cards were plain `<div>` — not clickable at all | Wrapped in `<a href="/alerts/<pk>/">` with "View Detail →" indicator |
| `response.html` | Emergency numbers (112, 100, 101…) were plain text | Wrapped in `<a href="tel:XXX">` — tap to call on mobile |
| `preparedness.html` | Checkboxes had no state — reset on every page load | Checkboxes now persist via `localStorage`; progress bar tracks completion |
| `profile.html` | Avatar field missing from form — couldn't upload photo | Added `avatar` to `ProfileForm` fields and template |
| `dashboard.html` | "My Alerts" and "My Reports" count boxes were dead divs | Made clickable — link to `/dashboard/alerts/` and `/dashboard/report/` |

### 📄 Missing Pages

| What was missing | Fix |
|-----------------|-----|
| Public alert detail page | New view `alert_detail_public` at `/alerts/<pk>/` — no login required |
| Public alert detail template | New `alert_detail_public.html` with map, risk badge, emergency contacts |

### 🔔 Notification System (added in previous session)
- Bell icon in navbar with live unread badge (polls every 30s)
- Dropdown showing latest 10 notifications
- Full inbox at `/dashboard/notifications/`
- Auto-notifies subscribers when an alert is created or resolved
- Unread count box on dashboard

### ✅ Subscription Form Fix
- Risk level dropdowns now correctly pre-select your saved preference
- Email notify checkbox remembers your saved setting

## Additional Fixes (Round 2)

| Feature | Bug | Fix |
|---------|-----|-----|
| **Subscriptions** | Wildfire risk-level dropdown missing "Critical only" option — saving a Critical wildfire sub was impossible | Added `<option value="Critical">` to `subscriptions.html` wildfire block |
| **Reports** | "My Reports" count box on dashboard linked to the *submit* form (`/dashboard/report/`) instead of a reports list | Added `my_reports_list` view + `/dashboard/reports/` URL + new `my_reports_list.html` template |
| **Notifications** | `api/notifications/` and `api/notifications/read/` were decorated `@login_required`, which redirects expired sessions to `/login/` (HTML) instead of JSON — the bell silently froze | Replaced `@login_required` with explicit `is_authenticated` check returning JSON 401 |

## Setup (fresh clone)

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then visit http://127.0.0.1:8000
