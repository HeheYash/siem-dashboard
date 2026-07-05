# Sentryline — SIEM Dashboard

A self-contained Security Information and Event Management (SIEM) dashboard: it ingests logs from multiple sources, normalizes them into a common event schema, correlates them against a rule set to detect attack patterns (brute force, port scans, SQL injection attempts, malware detections), raises alerts, and surfaces everything in a live React dashboard.

Built as an intermediate-level cybersecurity portfolio project — demonstrates log ingestion pipelines, event correlation/detection engineering, REST API design with auth, and a real-time security operations UI.

## Features

- **Multi-source ingestion**: a syslog receiver (UDP + TCP) for real-time log forwarding, plus a file-upload endpoint for parsing existing log files (auth.log, firewall logs, IDS dumps).
- **Normalization**: every log line, regardless of source format, is mapped onto one `Event` schema (timestamp, source, source/dest IP, user, event type, severity, message).
- **Correlation engine**: rules are defined declaratively in [`rules/correlation_rules.yaml`](rules/correlation_rules.yaml) — no code changes needed to add or tune detections. Includes sequence-aware rules (e.g. "N failed logins *followed by* a success from the same IP" — a much stronger brute-force signal than failures alone).
- **Alerting**: configurable webhook notifications (Slack-compatible), with a severity threshold so low-priority alerts don't cause alert fatigue.
- **Auth**: JWT-based API auth with bcrypt password hashing and role-based access (admin vs analyst).
- **Dashboard**: live-polling React UI — event volume timeline, severity breakdown, an incident-style alert feed with one-click acknowledge, and a searchable/filterable event log.

## Project structure

```
siem-dashboard/
├── backend/
│   ├── main.py            FastAPI app, REST endpoints, background correlation loop
│   ├── models.py           SQLAlchemy models: Event, Alert, User
│   ├── schemas.py           Pydantic request/response models
│   ├── database.py         DB engine/session setup (SQLite by default)
│   ├── auth.py               JWT auth, password hashing
│   ├── ingestion.py         Syslog UDP/TCP receiver, log file parser, normalization
│   ├── correlation.py       Rule engine that evaluates rules against stored events
│   ├── alerting.py           Webhook notification dispatch
│   └── sample_data/          Generates realistic demo data + a planted attack scenario
├── frontend/                 React (Vite) dashboard
├── rules/correlation_rules.yaml   Declarative detection rules
├── docs/ARCHITECTURE.md      System design writeup
└── requirements.txt
```

## Quickstart

### Backend

```bash
cd siem-dashboard
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Populate the database with realistic sample events + a planted brute-force attack
python3 -m backend.sample_data.generate_sample_logs

# Start the API (also starts the syslog receiver and background correlation loop)
uvicorn backend.main:app --reload --port 8000
```

On first run this creates `siem.db` (SQLite) and a default admin user:

```
username: admin
password: change-me-now
```

Set `SIEM_ADMIN_PASSWORD` before running this anywhere but your own machine. Interactive API docs are at `http://localhost:8000/docs`.

### Frontend

```bash
cd siem-dashboard/frontend
npm install
npm run dev
```

Open `http://localhost:3000` and sign in with the admin credentials above. The dashboard polls the API every 15 seconds; use the **Run correlation** button to trigger a detection pass on demand instead of waiting for the background loop (every 30s by default).

### Feeding it real logs

**Syslog**: point any device or `rsyslog`/`syslog-ng` config at this host on UDP or TCP port `5140` (unprivileged port — remap to 514 with a firewall rule or by running as root if you want the standard port).

```bash
# Quick manual test
logger -n localhost -P 5140 -T "Failed password for root from 203.0.113.5 port 4444 ssh2"
```

**File upload**: `POST /ingest/file` with a log file and a `source_name` query param, or use the **Ingest log file** button in the dashboard's top bar.

## Configuration

| Env var | Default | Purpose |
|---|---|---|
| `SIEM_DATABASE_URL` | `sqlite:///./siem.db` | SQLAlchemy DSN — swap for Postgres in production |
| `SIEM_SECRET_KEY` | dev key | JWT signing secret — **set this** before deploying |
| `SIEM_ADMIN_PASSWORD` | `change-me-now` | Password for the auto-created admin user |
| `SIEM_CORRELATION_INTERVAL` | `30` | Seconds between background correlation passes |
| `SIEM_ALERT_WEBHOOK_URL` | unset | Slack-compatible incoming webhook for notifications |
| `SIEM_NOTIFY_MIN_SEVERITY` | `high` | Minimum severity that triggers a webhook (`low`/`medium`/`high`/`critical`) |
| `SIEM_CORS_ORIGINS` | `http://localhost:3000` | Comma-separated allowed origins for the frontend |

## How detection works

Rules live in [`rules/correlation_rules.yaml`](rules/correlation_rules.yaml) and are evaluated on a timer. Example — the brute-force-success rule:

```yaml
- name: "Brute Force Followed By Success"
  description: "5+ failed logins from a source IP, followed by a successful login."
  group_by: source_ip
  match:
    event_type: auth_failure
  threshold: 5
  window_seconds: 300
  followed_by:
    event_type: auth_success
    window_seconds: 60
  severity: critical
  risk_score: 90
```

This groups events by `source_ip`, waits for 5+ `auth_failure` events within a 5-minute window, then checks whether an `auth_success` from the *same IP* follows within 60 seconds. If it does, a critical alert is raised referencing every contributing event for forensic drill-down. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full design writeup.

## Notes on scope

This is a portfolio/demo project, not a production SIEM. A few things a real deployment would need that this intentionally keeps simple: horizontal scaling for high-volume ingestion (this uses a single SQLite/Postgres instance), a proper time-series store for the event table at scale, rate limiting and refresh tokens on auth, and a broader parser library for source-specific log formats (this uses regex/keyword heuristics that work well for common formats like sshd and iptables but won't perfectly parse every vendor's proprietary format).
