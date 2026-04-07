"""
Signals: auto-create Notifications when a new Alert is saved,
based on each user's SubscriptionAlert preferences.

Also sends email notifications to subscribers who have email_notify=True.
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Alert, SubscriptionAlert, Notification
from .notification_service import create_new_alert_notifications, create_resolved_alert_notifications

RISK_ORDER = {'Low': 1, 'Medium': 2, 'High': 3, 'Critical': 4}

# Track previous status to detect changes
_alert_prev_status = {}


@receiver(post_save, sender=Alert)
def notify_subscribers_on_new_alert(sender, instance, created, **kwargs):
    """
    When an Alert is created:
      - Create in-app Notifications for all matching subscribers.
      - Send email to subscribers who have email_notify=True.

    When an Alert is updated to 'resolved':
      - Create in-app Notifications.
      - Send resolved email to email_notify subscribers.
    """
    if created:
        create_new_alert_notifications(instance)

    else:
        # Alert updated — notify if status changed to resolved
        prev_status = _alert_prev_status.pop(instance.pk, None)
        if prev_status and prev_status != instance.status and instance.status == 'resolved':
            create_resolved_alert_notifications(instance)


@receiver(pre_save, sender=Alert)
def cache_alert_status(sender, instance, **kwargs):
    """Cache the current status before save so we can detect changes."""
    if instance.pk:
        try:
            old = Alert.objects.get(pk=instance.pk)
            _alert_prev_status[instance.pk] = old.status
        except Alert.DoesNotExist:
            pass
