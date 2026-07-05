from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, field_validator


class EventIn(BaseModel):
    """Payload for manually/programmatically submitting a log event."""
    source: str
    source_ip: Optional[str] = None
    dest_ip: Optional[str] = None
    user: Optional[str] = None
    event_type: str
    severity: Optional[str] = "informational"
    message: str
    raw: Optional[str] = None
    tags: Optional[List[str]] = None


class EventOut(BaseModel):
    id: str
    timestamp: datetime
    source: str
    source_ip: Optional[str]
    dest_ip: Optional[str]
    user: Optional[str]
    event_type: str
    severity: str
    message: str
    tags: List[str] = []

    @field_validator("tags", mode="before")
    @classmethod
    def _split_tags(cls, v):
        if isinstance(v, str):
            return v.split(",") if v else []
        return v or []

    class Config:
        from_attributes = True


class AlertOut(BaseModel):
    id: str
    created_at: datetime
    rule_name: str
    severity: str
    title: str
    description: str
    source_ip: Optional[str]
    user: Optional[str]
    risk_score: float
    matched_event_ids: List[str] = []
    acknowledged: bool
    notified: bool

    @field_validator("matched_event_ids", mode="before")
    @classmethod
    def _split_ids(cls, v):
        if isinstance(v, str):
            return v.split(",") if v else []
        return v or []

    class Config:
        from_attributes = True


class StatsOut(BaseModel):
    total_events: int
    events_by_severity: dict
    events_by_type: dict
    events_last_24h: int
    open_alerts: int


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    username: str
    password: str
    role: Optional[str] = "analyst"
