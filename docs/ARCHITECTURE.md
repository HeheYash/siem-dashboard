# Architecture

Sentryline is split into three stages that mirror how real SIEM platforms are built: **collect → correlate → surface**.

```
                     ┌─────────────────────────────────────────┐
                     │              INGESTION                  │
  syslog UDP/TCP ───▶│  ingestion.py: SyslogServer,             │
  log file upload ──▶│  parse_log_file(), normalize_event()     │
                     └───────────────────┬───────────────────────┘
                                         │  normalized Event rows
                                         ▼
                     ┌─────────────────────────────────────────┐
                     │            STORAGE (SQLite/Postgres)     │
                     │  models.py: Event, Alert, User            │
                     └───────────────────┬───────────────────────┘
                                         │
                       ┌─────────────────┴──────────────────┐
                       ▼                                     ▼
       ┌───────────────────────────────┐     ┌───────────────────────────────┐
       │        CORRELATION            │     │           API                 │
       │  correlation.py: loads         │     │  main.py: FastAPI REST       │
       │  rules/correlation_rules.yaml, │     │  routes for events, alerts,  │
       │  groups events by source_ip/   │     │  stats, auth (JWT)           │
       │  user within a time window,    │     └───────────────┬───────────────┘
       │  raises Alert rows              │                     │
       └───────────────┬────────────────┘                     ▼
                        │                        ┌───────────────────────────────┐
                        ▼                        │          FRONTEND              │
       ┌───────────────────────────────┐         │  React dashboard: overview,    │
       │          ALERTING              │         │  event log, alert feed         │
       │  alerting.py: webhook          │         └───────────────────────────────┘
       │  notification for              │
       │  high/critical alerts          │
       └───────────────────────────────┘
```

## Why it's built this way

**Normalization first.** Logs from sshd, a firewall, an IDS, and a web app all look nothing alike on the wire. `ingestion.normalize_event()` maps every source onto one `Event` shape (timestamp, source, source_ip, user, event_type, severity, message) so every downstream component -- storage, correlation, the API, the UI -- only ever has to reason about one schema.

**Rules are data, not code.** `rules/correlation_rules.yaml` describes detection logic declaratively: what event pattern to look for, how to group matching events (by IP or user), what threshold and time window to use, and what to do afterward. A security team can add or tune a rule without touching Python or redeploying the service.

**Sequence-aware correlation.** The most useful alerts aren't "5 failed logins" (noisy, often just a user who forgot their password) -- they're "5 failed logins *followed by* a successful login from the same IP," which is a much stronger signal of a successful brute-force attack. The `followed_by` field in a rule captures that.

**Alert fatigue is a first-class concern.** `alerting.py` only pushes a webhook notification for HIGH/CRITICAL severity by default (`SIEM_NOTIFY_MIN_SEVERITY`). Lower-severity alerts still land in the dashboard for later triage but don't page anyone at 3am.

**Auth is minimal but real.** JWT bearer tokens, bcrypt-hashed passwords, and a `require_admin` dependency for user management -- enough to demonstrate the pattern without pretending this is a production-grade IAM system.

## Data flow for a single brute-force attack

1. An attacker's failed SSH logins arrive as syslog lines (or get uploaded as an `auth.log` file).
2. Each line is normalized into an `Event` with `event_type="auth_failure"`, `source_ip=<attacker IP>`.
3. Every `SIEM_CORRELATION_INTERVAL` seconds (default 30s), the background loop in `main.py` re-evaluates every rule in `correlation_rules.yaml`.
4. The "Brute Force Followed By Success" rule groups events by `source_ip`, finds 5+ `auth_failure` events within 5 minutes, then checks for an `auth_success` from the same IP within the next 60 seconds.
5. If the sequence completes, an `Alert` row is created with `severity=critical` and the IDs of every contributing event (for forensic drill-down).
6. `alerting.dispatch_new_alerts()` sends a webhook notification since the severity clears the notify threshold.
7. The React dashboard polls `/alerts` every 15s and the new alert appears in the feed with a red rail, the attacking IP, and a one-click acknowledge action.

## Extending it

- **New log source**: no code change needed if the format is line-delimited text -- point `parse_log_file()` at it, or configure the device to forward syslog to the receiver.
- **New detection**: add a block to `rules/correlation_rules.yaml`.
- **New notification channel**: `alerting.py` posts a JSON payload to any webhook URL; swap the Slack-style formatting for Teams/PagerDuty/generic HTTP as needed.
- **Postgres instead of SQLite**: set `SIEM_DATABASE_URL` to a Postgres DSN -- SQLAlchemy handles the rest.
