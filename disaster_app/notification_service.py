from .emails import send_alert_resolved_email, send_new_alert_email
from .models import Alert, Notification, SubscriptionAlert

RISK_ORDER = {'Low': 1, 'Medium': 2, 'High': 3, 'Critical': 4}


def create_new_alert_notifications(alert):
    subscriptions = SubscriptionAlert.objects.filter(
        disaster_type=alert.disaster_type
    ).select_related('user')
    alert_risk = RISK_ORDER.get(alert.risk_level, 0)
    notifications = []

    for sub in subscriptions:
        min_risk = RISK_ORDER.get(sub.min_risk_level, 3)
        location_match = not sub.location_keyword or sub.location_keyword.lower() in alert.location.lower()
        already_exists = Notification.objects.filter(
            user=sub.user,
            alert=alert,
            notif_type='alert_created',
        ).exists()
        if alert_risk >= min_risk and location_match and not already_exists:
            notifications.append(Notification(
                user=sub.user,
                title=f"New {alert.get_disaster_type_display()} Alert: {alert.title}",
                message=(
                    f"A {alert.risk_level} risk {alert.get_disaster_type_display()} alert "
                    f"has been issued for {alert.location}. {alert.description[:200]}"
                ),
                notif_type='alert_created',
                disaster_type=alert.disaster_type,
                alert=alert,
            ))
            if sub.email_notify:
                send_new_alert_email(sub.user, alert)

    if notifications:
        Notification.objects.bulk_create(notifications)
    return len(notifications)


def create_resolved_alert_notifications(alert):
    subscriptions = SubscriptionAlert.objects.filter(
        disaster_type=alert.disaster_type
    ).select_related('user')
    notifications = []

    for sub in subscriptions:
        if not sub.notify_on_resolution:
            continue
        if sub.location_keyword and sub.location_keyword.lower() not in alert.location.lower():
            continue
        already_exists = Notification.objects.filter(
            user=sub.user,
            alert=alert,
            notif_type='alert_updated',
        ).exists()
        if already_exists:
            continue
        notifications.append(Notification(
            user=sub.user,
            title=f"Alert Resolved: {alert.title}",
            message=(
                f"The {alert.get_disaster_type_display()} alert "
                f"for {alert.location} has been resolved."
            ),
            notif_type='alert_updated',
            disaster_type=alert.disaster_type,
            alert=alert,
        ))
        if sub.email_notify:
            send_alert_resolved_email(sub.user, alert)

    if notifications:
        Notification.objects.bulk_create(notifications)
    return len(notifications)
