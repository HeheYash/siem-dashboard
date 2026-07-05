"""
Generates realistic-looking sample security events so the dashboard has
something to show immediately after setup, including a deliberately
planted brute-force attack pattern so the correlation engine has
something to catch.

Run from the project root:
    python -m backend.sample_data.generate_sample_logs
"""
import random
from datetime import datetime, timedelta, timezone

from faker import Faker

from ..database import SessionLocal, init_db
from .. import models

fake = Faker()

EVENT_TEMPLATES = [
    ("sshd", "auth_failure", "Failed password for {user} from {ip} port {port} ssh2"),
    ("sshd", "auth_success", "Accepted password for {user} from {ip} port {port} ssh2"),
    ("firewall", "firewall_deny", "DENY IN=eth0 SRC={ip} DST={dip} PROTO=TCP DPT={port}"),
    ("ids", "port_scan", "Possible port scan detected from {ip} targeting {dip} (nmap signature)"),
    ("webapp", "sql_injection_attempt", "Blocked request from {ip}: UNION SELECT detected in query param"),
    ("endpoint", "malware_detected", "Malware signature match on host {dip}, quarantined by agent"),
    ("app", "generic", "User {user} updated profile settings from {ip}"),
]


def random_ip():
    return fake.ipv4_public()


def generate_background_noise(db, n=300, hours_back=48):
    now = datetime.now(timezone.utc)
    for _ in range(n):
        source, event_type, template = random.choice(EVENT_TEMPLATES)
        ip = random_ip()
        dip = random_ip()
        user = fake.user_name()
        port = random.choice([22, 80, 443, 3389, 8080])
        message = template.format(user=user, ip=ip, dip=dip, port=port)
        ts = now - timedelta(seconds=random.randint(0, hours_back * 3600))

        event = models.Event(
            timestamp=ts,
            source=source,
            source_ip=ip,
            dest_ip=dip,
            user=user if "user" in template else None,
            event_type=event_type,
            severity=_severity_for(event_type),
            message=message,
            raw=message,
        )
        db.add(event)
    db.commit()


def _severity_for(event_type):
    mapping = {
        "auth_failure": models.Severity.MEDIUM,
        "auth_success": models.Severity.INFO,
        "firewall_deny": models.Severity.LOW,
        "port_scan": models.Severity.MEDIUM,
        "sql_injection_attempt": models.Severity.HIGH,
        "malware_detected": models.Severity.CRITICAL,
        "generic": models.Severity.INFO,
    }
    return mapping.get(event_type, models.Severity.INFO)


def generate_brute_force_scenario(db):
    """Plant an obvious brute-force -> success pattern from one attacker IP
    so the 'Brute Force Followed By Success' rule has something to fire on."""
    attacker_ip = "203.0.113.77"
    victim_user = "jsmith"
    now = datetime.now(timezone.utc)

    for i in range(7):
        ts = now - timedelta(seconds=(7 - i) * 20)
        msg = f"Failed password for {victim_user} from {attacker_ip} port 51000 ssh2"
        db.add(models.Event(
            timestamp=ts, source="sshd", source_ip=attacker_ip, user=victim_user,
            event_type="auth_failure", severity=models.Severity.MEDIUM,
            message=msg, raw=msg,
        ))

    success_msg = f"Accepted password for {victim_user} from {attacker_ip} port 51000 ssh2"
    db.add(models.Event(
        timestamp=now - timedelta(seconds=5), source="sshd", source_ip=attacker_ip,
        user=victim_user, event_type="auth_success", severity=models.Severity.INFO,
        message=success_msg, raw=success_msg,
    ))
    db.commit()


def main():
    init_db()
    db = SessionLocal()
    try:
        print("Generating background noise events...")
        generate_background_noise(db)
        print("Planting brute-force attack scenario...")
        generate_brute_force_scenario(db)
        print("Done. Start the API, then POST /alerts/run-correlation to trigger detection.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
