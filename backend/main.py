"""
SIEM Dashboard -- FastAPI backend.

Run with:
    uvicorn backend.main:app --reload --port 8000

On first run this creates siem.db (SQLite) and a default admin user
(username: admin / password: change-me-now -- see console output).
"""
import asyncio
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models, schemas, correlation, alerting, ingestion
from .database import get_db, init_db, SessionLocal
from .auth import (
    authenticate_user, create_access_token, get_current_user,
    require_admin, hash_password,
)

CORRELATION_INTERVAL_SECONDS = int(os.getenv("SIEM_CORRELATION_INTERVAL", "30"))
SYSLOG_UDP_PORT = int(os.getenv("SIEM_SYSLOG_UDP_PORT", "5140"))
SYSLOG_TCP_PORT = int(os.getenv("SIEM_SYSLOG_TCP_PORT", "5140"))
syslog_server = ingestion.SyslogServer(udp_port=SYSLOG_UDP_PORT, tcp_port=SYSLOG_TCP_PORT)


async def _correlation_loop():
    while True:
        await asyncio.sleep(CORRELATION_INTERVAL_SECONDS)
        db = SessionLocal()
        try:
            new_alerts = correlation.run_all_rules(db)
            if new_alerts:
                alerting.dispatch_new_alerts(db, new_alerts)
        finally:
            db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    _ensure_default_admin()
    syslog_server.start()
    task = asyncio.create_task(_correlation_loop())
    yield
    task.cancel()
    syslog_server.stop()


def _ensure_default_admin():
    db = SessionLocal()
    try:
        if not db.query(models.User).filter(models.User.username == "admin").first():
            db.add(models.User(
                username="admin",
                hashed_password=hash_password(os.getenv("SIEM_ADMIN_PASSWORD", "change-me-now")),
                role="admin",
            ))
            db.commit()
            print("[siem] Created default admin user (username='admin'). "
                  "Set SIEM_ADMIN_PASSWORD env var before deploying anywhere real.")
    finally:
        db.close()


app = FastAPI(title="SIEM Dashboard API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("SIEM_CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------
# Auth
# --------------------------------------------------------------------------

@app.post("/auth/token", response_model=schemas.TokenOut)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    token = create_access_token({"sub": user.username, "role": user.role})
    return schemas.TokenOut(access_token=token)


@app.post("/auth/users", dependencies=[Depends(require_admin)])
def create_user(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    user = models.User(
        username=payload.username,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    return {"status": "created", "username": user.username}


# --------------------------------------------------------------------------
# Events
# --------------------------------------------------------------------------

@app.post("/events", response_model=schemas.EventOut)
def submit_event(payload: schemas.EventIn, db: Session = Depends(get_db),
                  _user: models.User = Depends(get_current_user)):
    event = models.Event(
        source=payload.source,
        source_ip=payload.source_ip,
        dest_ip=payload.dest_ip,
        user=payload.user,
        event_type=payload.event_type,
        severity=models.Severity(payload.severity or "informational"),
        message=payload.message,
        raw=payload.raw,
        tags=",".join(payload.tags) if payload.tags else None,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@app.get("/events", response_model=List[schemas.EventOut])
def list_events(
    db: Session = Depends(get_db),
    _user: models.User = Depends(get_current_user),
    source_ip: Optional[str] = None,
    user: Optional[str] = None,
    event_type: Optional[str] = None,
    severity: Optional[str] = None,
    q: Optional[str] = Query(None, description="Free-text search within message"),
    since_hours: Optional[float] = Query(None, description="Only events in the last N hours"),
    limit: int = Query(200, le=2000),
    offset: int = 0,
):
    query = db.query(models.Event)
    if source_ip:
        query = query.filter(models.Event.source_ip == source_ip)
    if user:
        query = query.filter(models.Event.user == user)
    if event_type:
        query = query.filter(models.Event.event_type == event_type)
    if severity:
        query = query.filter(models.Event.severity == models.Severity(severity))
    if q:
        query = query.filter(models.Event.message.ilike(f"%{q}%"))
    if since_hours:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=since_hours)
        query = query.filter(models.Event.timestamp >= cutoff)

    return (
        query.order_by(models.Event.timestamp.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@app.get("/events/{event_id}", response_model=schemas.EventOut)
def get_event(event_id: str, db: Session = Depends(get_db),
              _user: models.User = Depends(get_current_user)):
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@app.post("/ingest/file")
async def ingest_file(
    file: UploadFile = File(...),
    source_name: str = Query("uploaded-file"),
    db: Session = Depends(get_db),
    _user: models.User = Depends(get_current_user),
):
    """Upload a raw log file (auth.log, firewall log, IDS dump, etc.) to
    be parsed line-by-line and ingested as normalized events."""
    contents = await file.read()
    tmp_path = f"/tmp/{file.filename}"
    with open(tmp_path, "wb") as f:
        f.write(contents)
    count = ingestion.parse_log_file(tmp_path, source_name)
    return {"ingested_events": count}


# --------------------------------------------------------------------------
# Alerts
# --------------------------------------------------------------------------

@app.get("/alerts", response_model=List[schemas.AlertOut])
def list_alerts(
    db: Session = Depends(get_db),
    _user: models.User = Depends(get_current_user),
    severity: Optional[str] = None,
    acknowledged: Optional[bool] = None,
    limit: int = Query(200, le=2000),
):
    query = db.query(models.Alert)
    if severity:
        query = query.filter(models.Alert.severity == models.Severity(severity))
    if acknowledged is not None:
        query = query.filter(models.Alert.acknowledged == acknowledged)
    return query.order_by(models.Alert.created_at.desc()).limit(limit).all()


@app.post("/alerts/{alert_id}/acknowledge", response_model=schemas.AlertOut)
def acknowledge_alert(alert_id: str, db: Session = Depends(get_db),
                       _user: models.User = Depends(get_current_user)):
    alert = db.query(models.Alert).filter(models.Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    db.commit()
    db.refresh(alert)
    return alert


@app.post("/alerts/run-correlation")
def run_correlation_now(db: Session = Depends(get_db),
                         _user: models.User = Depends(get_current_user)):
    """Manually trigger a correlation pass instead of waiting for the
    background loop -- handy for demos and tests."""
    new_alerts = correlation.run_all_rules(db)
    alerting.dispatch_new_alerts(db, new_alerts)
    return {"new_alerts": len(new_alerts)}


# --------------------------------------------------------------------------
# Stats / dashboard summary
# --------------------------------------------------------------------------

@app.get("/stats", response_model=schemas.StatsOut)
def get_stats(db: Session = Depends(get_db), _user: models.User = Depends(get_current_user)):
    total_events = db.query(func.count(models.Event.id)).scalar()

    by_severity = dict(
        db.query(models.Event.severity, func.count(models.Event.id))
        .group_by(models.Event.severity)
        .all()
    )
    by_severity = {k.value: v for k, v in by_severity.items()}

    by_type = dict(
        db.query(models.Event.event_type, func.count(models.Event.id))
        .group_by(models.Event.event_type)
        .all()
    )

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    last_24h = db.query(func.count(models.Event.id)).filter(models.Event.timestamp >= cutoff).scalar()

    open_alerts = db.query(func.count(models.Alert.id)).filter(models.Alert.acknowledged == False).scalar()  # noqa: E712

    return schemas.StatsOut(
        total_events=total_events or 0,
        events_by_severity=by_severity,
        events_by_type=by_type,
        events_last_24h=last_24h or 0,
        open_alerts=open_alerts or 0,
    )


@app.get("/stats/timeline")
def get_timeline(
    db: Session = Depends(get_db),
    _user: models.User = Depends(get_current_user),
    hours: int = Query(24, le=24 * 30),
    bucket_minutes: int = Query(60, ge=1),
):
    """Event counts bucketed by time, for trend/anomaly charts."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    events = (
        db.query(models.Event.timestamp)
        .filter(models.Event.timestamp >= cutoff)
        .all()
    )
    buckets: dict[str, int] = {}
    bucket_seconds = bucket_minutes * 60
    for (ts,) in events:
        bucket_ts = datetime.fromtimestamp(
            (ts.timestamp() // bucket_seconds) * bucket_seconds
        )
        key = bucket_ts.isoformat()
        buckets[key] = buckets.get(key, 0) + 1
    return [{"timestamp": k, "count": v} for k, v in sorted(buckets.items())]


@app.get("/health")
def health():
    return {"status": "ok"}
