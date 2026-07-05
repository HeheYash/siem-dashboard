"""
ORM models for the SIEM dashboard.

Event schema is intentionally "normalized" -- logs coming from wildly
different sources (syslog, firewall, IDS, app logs) all get mapped into
this one consistent shape before they're stored, which is the whole
point of a SIEM's ingestion layer.
"""
import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, DateTime, Integer, Float, Text, Enum, ForeignKey, Boolean
)
from sqlalchemy.orm import relationship

from .database import Base


def _uuid():
    return str(uuid.uuid4())


def utcnow():
    return datetime.now(timezone.utc)


class Severity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "informational"


class Event(Base):
    """A single normalized security/log event from any source."""
    __tablename__ = "events"

    id = Column(String, primary_key=True, default=_uuid)
    timestamp = Column(DateTime, default=utcnow, index=True)
    source = Column(String, index=True)          # e.g. "firewall-01", "sshd", "ids"
    source_ip = Column(String, index=True, nullable=True)
    dest_ip = Column(String, index=True, nullable=True)
    user = Column(String, index=True, nullable=True)
    event_type = Column(String, index=True)      # e.g. "auth_failure", "auth_success", "port_scan"
    severity = Column(Enum(Severity), default=Severity.INFO, index=True)
    message = Column(Text)
    raw = Column(Text, nullable=True)             # original unparsed log line, for forensics
    tags = Column(String, nullable=True)          # comma-separated tags

    def as_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "source": self.source,
            "source_ip": self.source_ip,
            "dest_ip": self.dest_ip,
            "user": self.user,
            "event_type": self.event_type,
            "severity": self.severity.value if self.severity else None,
            "message": self.message,
            "tags": self.tags.split(",") if self.tags else [],
        }


class Alert(Base):
    """An alert raised by the correlation engine when a rule matches."""
    __tablename__ = "alerts"

    id = Column(String, primary_key=True, default=_uuid)
    created_at = Column(DateTime, default=utcnow, index=True)
    rule_name = Column(String, index=True)
    severity = Column(Enum(Severity), default=Severity.MEDIUM, index=True)
    title = Column(String)
    description = Column(Text)
    source_ip = Column(String, index=True, nullable=True)
    user = Column(String, index=True, nullable=True)
    risk_score = Column(Float, default=0.0)
    matched_event_ids = Column(Text, nullable=True)  # comma-separated Event.id list
    acknowledged = Column(Boolean, default=False)
    notified = Column(Boolean, default=False)

    def as_dict(self):
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "rule_name": self.rule_name,
            "severity": self.severity.value if self.severity else None,
            "title": self.title,
            "description": self.description,
            "source_ip": self.source_ip,
            "user": self.user,
            "risk_score": self.risk_score,
            "matched_event_ids": self.matched_event_ids.split(",") if self.matched_event_ids else [],
            "acknowledged": self.acknowledged,
            "notified": self.notified,
        }


class User(Base):
    """Analyst account for authenticating against the dashboard/API."""
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=_uuid)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="analyst")  # "analyst" | "admin"
    created_at = Column(DateTime, default=utcnow)
