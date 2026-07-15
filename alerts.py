"""
Alerting for the CE Application Monitoring Dashboard.
Fires on every Warning/Fail submission — both channels are attempted
independently so a failure in one doesn't block the other.
"""

import smtplib
import ssl
from email.mime.text import MIMEText

import requests

import config


def notify_teams(app_name, task, status, performed_by, comment, shift_label, actions_taken=None, ticket_ref=None):
    if not config.TEAMS_WEBHOOK_URL:
        return False, "Teams webhook not configured"

    color = "E24B4A" if status == "Fail" else "BA7517"
    facts = [
        {"name": "Check", "value": task},
        {"name": "Shift", "value": shift_label or "-"},
        {"name": "Performed by", "value": performed_by},
        {"name": "Comment", "value": comment or "-"},
        {"name": "Actions taken", "value": ", ".join(actions_taken) if actions_taken else "-"},
        {"name": "Ticket ref", "value": ticket_ref or "-"},
    ]
    payload = {
        "@type": "MessageCard",
        "@context": "http://schema.org/extensions",
        "themeColor": color,
        "summary": f"{app_name} monitoring: {status} — {task}",
        "sections": [{
            "activityTitle": f"{app_name} monitoring check: {status}",
            "facts": facts,
            "markdown": True,
        }],
    }
    try:
        resp = requests.post(config.TEAMS_WEBHOOK_URL, json=payload, timeout=10)
        return resp.status_code < 300, f"HTTP {resp.status_code}"
    except requests.RequestException as e:
        return False, str(e)


def notify_email(app_name, task, status, performed_by, comment, shift_label, actions_taken=None, ticket_ref=None):
    if not (config.SMTP_HOST and config.ALERT_EMAIL_TO):
        return False, "SMTP not configured"

    subject = f"[{status}] {app_name} monitoring — {task}"
    body = (
        f"Application: {app_name}\n"
        f"Check: {task}\n"
        f"Status: {status}\n"
        f"Shift: {shift_label or '-'}\n"
        f"Performed by: {performed_by}\n"
        f"Comment: {comment or '-'}\n"
        f"Actions taken: {', '.join(actions_taken) if actions_taken else '-'}\n"
        f"Ticket ref: {ticket_ref or '-'}\n"
    )
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = config.ALERT_EMAIL_FROM
    msg["To"] = ", ".join(config.ALERT_EMAIL_TO)

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as server:
            server.starttls(context=context)
            if config.SMTP_USER:
                server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.sendmail(config.ALERT_EMAIL_FROM, config.ALERT_EMAIL_TO, msg.as_string())
        return True, "sent"
    except Exception as e:
        return False, str(e)


def fire_alerts(escalation_id, app_name, task, status, performed_by, comment, shift_label,
                 actions_taken=None, ticket_ref=None):
    """Attempts both channels, records what succeeded against the escalation row."""
    import db

    teams_ok, teams_msg = notify_teams(app_name, task, status, performed_by, comment, shift_label,
                                        actions_taken, ticket_ref)
    email_ok, email_msg = notify_email(app_name, task, status, performed_by, comment, shift_label,
                                        actions_taken, ticket_ref)
    db.mark_escalation_notified(escalation_id, teams_sent=teams_ok, email_sent=email_ok)
    return {"teams": (teams_ok, teams_msg), "email": (email_ok, email_msg)}
