"""
Event correlation engine.

Loads detection rules from rules/correlation_rules.yaml and evaluates
them against events stored in the database, grouping events by a shared
key (source IP or user) and looking for patterns within a time window --
e.g. "5 failed logins followed by a successful login from the same IP"
is a strong signal of a successful brute-force attack, even though each
individual login failure is unremarkable on its own.

Rules are data, not code, so security teams can tune detection logic
without a deploy.
"""
import os
from datetime import timedelta
from typing import List, Optional

import yaml
from sqlalchemy.orm import Session

from . import models

RULES_PATH = os.getenv(
    "SIEM_RULES_PATH",
    os.path.join(os.path.dirname(__file__), "..", "rules", "correlation_rules.yaml"),
)


def load_rules() -> List[dict]:
    with open(RULES_PATH, "r") as f:
        config = yaml.safe_load(f)
    return config.get("rules", [])


def _matches(event: models.Event, match: dict) -> bool:
    if "event_type" in match and event.event_type != match["event_type"]:
        return False
    if "message_contains" in match and match["message_contains"].lower() not in (event.message or "").lower():
        return False
    return True


def _group_key(event: models.Event, group_by: str) -> Optional[str]:
    return getattr(event, group_by, None)


def evaluate_rule(db: Session, rule: dict) -> List[models.Alert]:
    """
    Evaluate a single rule against recent events and return any newly
    created (and persisted) alerts.
    """
    window = timedelta(seconds=rule.get("window_seconds", 300))
    threshold = rule.get("threshold", 1)
    group_by = rule.get("group_by", "source_ip")

    cutoff = models.utcnow() - window
    candidates = (
        db.query(models.Event)
        .filter(models.Event.timestamp >= cutoff)
        .order_by(models.Event.timestamp.asc())
        .all()
    )

    matching = [e for e in candidates if _matches(e, rule["match"])]

    groups: dict[str, List[models.Event]] = {}
    for e in matching:
        key = _group_key(e, group_by)
        if key is None:
            continue
        groups.setdefault(key, []).append(e)

    new_alerts = []
    for key, events in groups.items():
        if len(events) < threshold:
            continue

        matched_ids = [e.id for e in events]
        followed_by = rule.get("followed_by")

        if followed_by:
            # Look for the follow-up event type for the same group key,
            # after the threshold-triggering events, within its own window.
            follow_window = timedelta(seconds=followed_by.get("window_seconds", 60))
            last_ts = events[-1].timestamp
            follow_cutoff_end = last_ts + follow_window
            follow_candidates = (
                db.query(models.Event)
                .filter(
                    getattr(models.Event, group_by) == key,
                    models.Event.timestamp >= last_ts,
                    models.Event.timestamp <= follow_cutoff_end,
                )
                .all()
            )
            follow_matches = [e for e in follow_candidates if _matches(e, followed_by)]
            if not follow_matches:
                continue  # sequence didn't complete -- no alert
            matched_ids += [e.id for e in follow_matches]

        # Avoid duplicate alerts for the same rule+group already raised recently
        existing = (
            db.query(models.Alert)
            .filter(
                models.Alert.rule_name == rule["name"],
                models.Alert.source_ip == (key if group_by == "source_ip" else None),
                models.Alert.user == (key if group_by == "user" else None),
                models.Alert.created_at >= cutoff,
            )
            .first()
        )
        if existing:
            continue

        alert = models.Alert(
            rule_name=rule["name"],
            severity=models.Severity(rule.get("severity", "medium")),
            title=rule["name"],
            description=rule.get("description", ""),
            source_ip=key if group_by == "source_ip" else None,
            user=key if group_by == "user" else None,
            risk_score=float(rule.get("risk_score", 50)),
            matched_event_ids=",".join(matched_ids),
        )
        db.add(alert)
        new_alerts.append(alert)

    if new_alerts:
        db.commit()
        for a in new_alerts:
            db.refresh(a)

    return new_alerts


def run_all_rules(db: Session) -> List[models.Alert]:
    """Evaluate every configured rule once. Intended to run on a schedule
    (e.g. every 30-60s via a background task) or on-demand from the API."""
    all_new_alerts = []
    for rule in load_rules():
        all_new_alerts.extend(evaluate_rule(db, rule))
    return all_new_alerts
