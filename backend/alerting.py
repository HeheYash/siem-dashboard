"""
Alert notification dispatch.

Sends newly-created alerts to a webhook (Slack-compatible incoming
webhook, Microsoft Teams, or a generic HTTP endpoint) and marks them as
notified so we don't spam the channel on every polling cycle.

Alert-fatigue prevention: only CRITICAL and HIGH severity alerts push a
notification by default. MEDIUM/LOW/INFO alerts still show up in the
dashboard but don't page anyone -- tune SIEM_NOTIFY_MIN_SEVERITY to
change this per deployment.
"""
import os
import httpx
from sqlalchemy.orm import Session

from . import models

WEBHOOK_URL = os.getenv("SIEM_ALERT_WEBHOOK_URL")  # e.g. a Slack incoming webhook URL

SEVERITY_RANK = {
    models.Severity.INFO: 0,
    models.Severity.LOW: 1,
    models.Severity.MEDIUM: 2,
    models.Severity.HIGH: 3,
    models.Severity.CRITICAL: 4,
}

MIN_NOTIFY_SEVERITY = models.Severity(os.getenv("SIEM_NOTIFY_MIN_SEVERITY", "high"))


def _should_notify(alert: models.Alert) -> bool:
    return SEVERITY_RANK[alert.severity] >= SEVERITY_RANK[MIN_NOTIFY_SEVERITY]


def _format_message(alert: models.Alert) -> dict:
    text = (
        f"*[{alert.severity.value.upper()}] {alert.title}*\n"
        f"{alert.description}\n"
        f"Source IP: {alert.source_ip or 'n/a'} | User: {alert.user or 'n/a'} | "
        f"Risk score: {alert.risk_score}"
    )
    return {"text": text}


def dispatch_new_alerts(db: Session, alerts: list[models.Alert]):
    """Send notifications for alerts that meet the severity threshold,
    then mark them as notified so we don't re-send on the next cycle."""
    if not WEBHOOK_URL:
        return  # no webhook configured -- alerts still land in the DB/dashboard

    for alert in alerts:
        if alert.notified or not _should_notify(alert):
            continue
        try:
            httpx.post(WEBHOOK_URL, json=_format_message(alert), timeout=5.0)
            alert.notified = True
        except httpx.HTTPError:
            # Don't let a flaky webhook block the correlation loop;
            # it'll retry next cycle since `notified` stays False.
            continue

    db.commit()
