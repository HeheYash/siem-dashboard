<div align="center">

# 🛡️ Sentryline

**A self-hosted SIEM dashboard — log ingestion, event correlation, and real-time alerting in one stack.**

[![CI](https://github.com/HeheYash/siem-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/HeheYash/siem-dashboard/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](requirements.txt)
[![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/frontend-React%20%2B%20Vite-61DAFB)](frontend/package.json)
[![Code style: flake8](https://img.shields.io/badge/lint-flake8-black)](.flake8)

[Features](#features) · [Screenshots](#screenshots) · [Architecture](#architecture) · [Quickstart](#quickstart) · [Detection rules](#how-detection-works) · [Testing](#testing)

</div>

---

Sentryline ingests logs from multiple sources, normalizes them into one event schema, correlates them against a declarative rule set to catch real attack patterns (brute force, port scans, SQL injection attempts, malware detections), raises alerts, and surfaces all of it in a live dashboard.

Built as a portfolio project to demonstrate log ingestion pipelines, detection engineering, REST API design with auth, and a real-time security operations UI — not a production SIEM (see [Scope](#scope--limitations)).

## Screenshots

**Overview** — event volume, severity breakdown, and recent alerts at a glance

![Overview dashboard](screenshots/overview.png)

**Alerts** — a brute-force attack caught by the correlation engine, ranked by severity and risk score

![Alerts feed](screenshots/alerts.png)

**Event log** — searchable, filterable stream of every normalized event

![Event log](screenshots/events.png)

## Features

| | |
|---|---|
| 🌐 **Multi-source ingestion** | Real-time syslog receiver (UDP + TCP) plus a file-upload endpoint for existing logs (`auth.log`, firewall logs, IDS dumps) |
| 🧩 **Normalization** | Every log line, regardless of source format, maps onto one `Event` schema — timestamp, source/dest IP, user, event type, severity, message |
| 🔎 **Declarative correlation engine** | Detection logic lives in [`rules/correlation_rules.yaml`](rules/correlation_rules.yaml) — no code changes to add or tune a rule |
| 🔗 **Sequence-aware detection** | Catches patterns like "5 failed logins *followed by* a success from the same IP" — a far stronger brute-force signal than failures alone |
| 🔔 **Fatigue-aware alerting** | Configurable webhook notifications (Slack-compatible) with a severity threshold, so low-priority alerts don't page anyone at 3am |
| 🔐 **JWT auth** | Bcrypt password hashing, role-based access (admin vs. analyst) |
| 📊 **Live dashboard** | Event volume timeline, severity breakdown, an incident-ticket-style alert feed with one-click acknowledge, searchable event log |
| ✅ **Tested + CI'd** | Pytest suite covering auth, ingestion, and correlation logic; GitHub Actions runs it on every push across Python 3.11–3.13 |

## Architecture

```
syslog UDP/TCP ──┐
                  ├──▶ normalize_event() ──▶ Event (SQLite/Postgres) ──▶ correlation engine ──▶ Alert ──▶ webhook
file upload ──────┘                              │                         (rules.yaml)
                                                  ▼
                                            FastAPI REST API ──▶ React dashboard
```

Full design writeup, including why it's built this way and how a single brute-force attack flows end to end through the system: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Project structure

```
siem-dashboard/
├── backend/
│   ├── main.py              FastAPI app, REST endpoints, background correlation loop
│   ├── models.py             SQLAlchemy models: Event, Alert, User
│   ├── schemas.py             Pydantic request/response models
│   ├── database.py           DB engine/session setup (SQLite by default)
│   ├── auth.py                 JWT auth, password hashing
│   ├── ingestion.py           Syslog UDP/TCP receiver, log file parser, normalization
│   ├── correlation.py         Rule engine that evaluates rules against stored events
│   ├── alerting.py             Webhook notification dispatch
│   └── sample_data/            Generates realistic demo data + a planted attack scenario
├── frontend/                   React (Vite) dashboard
├── tests/                       Pytest suite (auth, ingestion, correlation)
├── rules/correlation_rules.yaml     Declarative detection rules
├── docs/ARCHITECTURE.md         System design writeup
└── .github/workflows/ci.yml    Lint + test + build, on every push
```

## Quickstart

### Backend

```bash
git clone https://github.com/HeheYash/siem-dashboard.git
cd siem-dashboard

python3 -m venv .venv
source .venv/bin/activate        # .venv\Scripts\activate on Windows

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

Set `SIEM_ADMIN_PASSWORD` before running this anywhere but your own machine. Interactive API docs (Swagger UI): `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` and sign in with the admin credentials above. The dashboard polls the API every 15 seconds; use the **Run correlation** button to trigger a detection pass on demand instead of waiting for the background loop (every 30s by default).

### Feeding it real logs

**Syslog** — point any device or `rsyslog`/`syslog-ng` config at this host on UDP or TCP port `5140` (unprivileged port; remap to the standard 514 with a firewall rule, or run as root and set `SIEM_SYSLOG_UDP_PORT`/`SIEM_SYSLOG_TCP_PORT`):

```bash
# Quick manual test
logger -n localhost -P 5140 -T "Failed password for root from 203.0.113.5 port 4444 ssh2"
```

**File upload** — `POST /ingest/file` with a log file and a `source_name` query param, or use the **Ingest log file** button in the dashboard's top bar.

## Configuration

| Env var | Default | Purpose |
|---|---|---|
| `SIEM_DATABASE_URL` | `sqlite:///./siem.db` | SQLAlchemy DSN — swap for Postgres in production |
| `SIEM_SECRET_KEY` | dev key | JWT signing secret — **set this** before deploying |
| `SIEM_ADMIN_PASSWORD` | `change-me-now` | Password for the auto-created admin user |
| `SIEM_CORRELATION_INTERVAL` | `30` | Seconds between background correlation passes |
| `SIEM_SYSLOG_UDP_PORT` / `SIEM_SYSLOG_TCP_PORT` | `5140` | Syslog receiver ports |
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

This groups events by `source_ip`, waits for 5+ `auth_failure` events within a 5-minute window, then checks whether an `auth_success` from the *same IP* follows within 60 seconds. If it does, a critical alert is raised referencing every contributing event for forensic drill-down.

## Testing

```bash
pip install -r requirements-dev.txt
pytest tests/ --cov=backend --cov-report=term-missing
flake8 backend/
```

The suite covers login/auth failure paths, event ingestion and normalization, and — the part that actually matters — that the correlation engine both catches a real brute-force sequence *and* doesn't cry wolf on scattered, unrelated failures. Runs automatically via [GitHub Actions](.github/workflows/ci.yml) on every push, across Python 3.11, 3.12, and 3.13, plus a frontend production build check.

## Scope & limitations

This is a portfolio/demo project, not a production SIEM. A real deployment would additionally need: horizontal scaling for high-volume ingestion (this uses a single SQLite/Postgres instance), a time-series store for the event table at scale, rate limiting and refresh tokens on auth, and a broader parser library for vendor-specific log formats (this uses regex/keyword heuristics that work well for common formats like `sshd` and `iptables` but won't perfectly parse every proprietary format).

## Contributing

Bug reports and PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
