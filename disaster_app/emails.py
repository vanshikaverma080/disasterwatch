"""
Email notification helpers for DisasterWatch.

All outgoing alert emails are sent from here using Django's
core mail framework, so the EMAIL_* settings in settings.py
fully control delivery (console backend in dev, SMTP in prod).
"""
from django.core.mail import send_mail, EmailMultiAlternatives
from django.conf import settings
from django.utils.html import escape


RISK_COLORS = {
    'Low':      '#28a745',
    'Medium':   '#ffc107',
    'High':     '#fd7e14',
    'Critical': '#dc3545',
}

DISASTER_ICONS = {
    'earthquake': '🌍',
    'flood':      '🌊',
    'wildfire':   '🔥',
    'cyclone':    '🌀',
}


def send_system_test_email(user, subject, message):
    if not user.email:
        return False
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
        return True
    except Exception:
        return False


def _risk_badge(risk_level):
    color = RISK_COLORS.get(risk_level, '#6c757d')
    return (
        f'<span style="background:{color};color:#fff;padding:3px 10px;'
        f'border-radius:4px;font-weight:bold;font-size:13px;">'
        f'{escape(risk_level)}</span>'
    )


def _base_html(title, body_html):
    """Wrap content in a simple, safe HTML email shell."""
    site = getattr(settings, 'SITE_NAME', 'DisasterWatch')
    return f"""
<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:0;background:#f4f4f4;font-family:Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f4;padding:30px 0;">
    <tr><td align="center">
      <table width="600" cellpadding="0" cellspacing="0"
             style="background:#fff;border-radius:8px;overflow:hidden;
                    box-shadow:0 2px 8px rgba(0,0,0,.12);">
        <!-- Header -->
        <tr>
          <td style="background:#1a3a5c;padding:20px 30px;">
            <h1 style="margin:0;color:#fff;font-size:22px;">🚨 {escape(site)}</h1>
          </td>
        </tr>
        <!-- Body -->
        <tr>
          <td style="padding:30px;">
            <h2 style="color:#1a3a5c;margin-top:0;">{escape(title)}</h2>
            {body_html}
          </td>
        </tr>
        <!-- Footer -->
        <tr>
          <td style="background:#f8f9fa;padding:16px 30px;
                     border-top:1px solid #dee2e6;font-size:12px;color:#6c757d;">
            You are receiving this because you subscribed to {escape(site)} alerts.
            Log in to manage your subscriptions.
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>
"""


def send_new_alert_email(user, alert):
    """
    Send an email to *user* when a new Alert is created that matches
    their subscription and risk threshold.
    """
    if not user.email:
        return

    icon = DISASTER_ICONS.get(alert.disaster_type, '⚠️')
    disaster_label = alert.get_disaster_type_display()
    site_url = getattr(settings, 'SITE_URL', 'http://localhost:8000')
    alert_url = f"{site_url}/alerts/{alert.pk}/"

    subject = f"[{alert.risk_level} Risk] New {disaster_label} Alert – {alert.title}"

    # ── Plain-text version ────────────────────────────────────────────
    text_body = (
        f"New {disaster_label} Alert\n"
        f"{'=' * 50}\n\n"
        f"Title:      {alert.title}\n"
        f"Type:       {disaster_label}\n"
        f"Risk Level: {alert.risk_level}\n"
        f"Location:   {alert.location}\n"
        f"Status:     {alert.status.title()}\n\n"
        f"Details:\n{alert.description[:500]}\n\n"
        f"View full alert: {alert_url}\n\n"
        f"-- {settings.SITE_NAME} Notification System"
    )

    # ── HTML version ──────────────────────────────────────────────────
    html_body = f"""
        <p>Hello {escape(user.get_full_name() or user.username)},</p>
        <p>A new disaster alert has been issued that matches your subscription preferences.</p>

        <table cellpadding="0" cellspacing="0" width="100%"
               style="border:1px solid #dee2e6;border-radius:6px;overflow:hidden;margin:20px 0;">
          <tr style="background:#f8f9fa;">
            <td style="padding:12px 16px;font-weight:bold;color:#495057;width:130px;">Icon</td>
            <td style="padding:12px 16px;font-size:28px;">{icon}</td>
          </tr>
          <tr>
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Title</td>
            <td style="padding:12px 16px;">{escape(alert.title)}</td>
          </tr>
          <tr style="background:#f8f9fa;">
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Type</td>
            <td style="padding:12px 16px;">{escape(disaster_label)}</td>
          </tr>
          <tr>
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Risk Level</td>
            <td style="padding:12px 16px;">{_risk_badge(alert.risk_level)}</td>
          </tr>
          <tr style="background:#f8f9fa;">
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Location</td>
            <td style="padding:12px 16px;">{escape(alert.location)}</td>
          </tr>
          <tr>
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Status</td>
            <td style="padding:12px 16px;">{escape(alert.status.title())}</td>
          </tr>
        </table>

        <p style="color:#555;">{escape(alert.description[:400])}{'…' if len(alert.description) > 400 else ''}</p>

        <p>
          <a href="{alert_url}"
             style="background:#1a3a5c;color:#fff;padding:10px 22px;
                    border-radius:4px;text-decoration:none;display:inline-block;">
            View Full Alert
          </a>
        </p>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    email.attach_alternative(_base_html(f"New {disaster_label} Alert", html_body), "text/html")
    email.send(fail_silently=True)


def send_alert_resolved_email(user, alert):
    """
    Notify *user* by email when an Alert they subscribed to is resolved.
    """
    if not user.email:
        return

    icon = DISASTER_ICONS.get(alert.disaster_type, '⚠️')
    disaster_label = alert.get_disaster_type_display()
    site_url = getattr(settings, 'SITE_URL', 'http://localhost:8000')
    alert_url = f"{site_url}/alerts/{alert.pk}/"

    subject = f"[Resolved] {disaster_label} Alert – {alert.title}"

    text_body = (
        f"Alert Resolved\n"
        f"{'=' * 50}\n\n"
        f"Good news! The following alert has been resolved.\n\n"
        f"Title:    {alert.title}\n"
        f"Type:     {disaster_label}\n"
        f"Location: {alert.location}\n\n"
        f"View alert: {alert_url}\n\n"
        f"-- {settings.SITE_NAME} Notification System"
    )

    html_body = f"""
        <p>Hello {escape(user.get_full_name() or user.username)},</p>
        <p style="color:#28a745;font-weight:bold;">✅ Good news! The following alert has been resolved.</p>

        <table cellpadding="0" cellspacing="0" width="100%"
               style="border:1px solid #dee2e6;border-radius:6px;overflow:hidden;margin:20px 0;">
          <tr style="background:#f8f9fa;">
            <td style="padding:12px 16px;font-weight:bold;color:#495057;width:130px;">Icon</td>
            <td style="padding:12px 16px;font-size:28px;">{icon}</td>
          </tr>
          <tr>
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Title</td>
            <td style="padding:12px 16px;">{escape(alert.title)}</td>
          </tr>
          <tr style="background:#f8f9fa;">
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Type</td>
            <td style="padding:12px 16px;">{escape(disaster_label)}</td>
          </tr>
          <tr>
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Location</td>
            <td style="padding:12px 16px;">{escape(alert.location)}</td>
          </tr>
          <tr style="background:#f8f9fa;">
            <td style="padding:12px 16px;font-weight:bold;color:#495057;">Status</td>
            <td style="padding:12px 16px;">
              <span style="background:#28a745;color:#fff;padding:3px 10px;
                           border-radius:4px;font-weight:bold;">Resolved</span>
            </td>
          </tr>
        </table>

        <p>
          <a href="{alert_url}"
             style="background:#1a3a5c;color:#fff;padding:10px 22px;
                    border-radius:4px;text-decoration:none;display:inline-block;">
            View Alert Details
          </a>
        </p>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    email.attach_alternative(_base_html(f"Alert Resolved: {alert.title}", html_body), "text/html")
    email.send(fail_silently=True)
