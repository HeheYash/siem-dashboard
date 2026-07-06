"""
Log ingestion pipeline.

Two ingestion paths, matching how real SIEMs collect data:

1. Syslog receivers (UDP + TCP) -- network devices, servers, and appliances
   push logs to us in near-real-time on the standard syslog port (514).
2. File parsers -- for log types syslog-forwarding isn't set up for
   (app logs, firewall logs, IDS alert files), we tail/parse them from disk.

Everything funnels through `normalize_event`, which maps source-specific
fields onto the common Event schema (timestamp, source, severity,
event_type, message) so the rest of the system never has to know or
care where a log originally came from.
"""
import re
import socketserver
import socket
import threading
from datetime import datetime, timezone
from typing import Callable, Optional

from sqlalchemy.orm import Session

from . import models
from .database import SessionLocal

# --------------------------------------------------------------------------
# Normalization
# --------------------------------------------------------------------------

SEVERITY_KEYWORDS = {
    "critical": models.Severity.CRITICAL,
    "crit": models.Severity.CRITICAL,
    "alert": models.Severity.CRITICAL,
    "emerg": models.Severity.CRITICAL,
    "error": models.Severity.HIGH,
    "fail": models.Severity.HIGH,
    "warn": models.Severity.MEDIUM,
    "notice": models.Severity.LOW,
    "info": models.Severity.INFO,
    "debug": models.Severity.INFO,
}


def guess_severity(message: str) -> models.Severity:
    lower = message.lower()
    for keyword, severity in SEVERITY_KEYWORDS.items():
        if keyword in lower:
            return severity
    return models.Severity.INFO


IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
USER_RE = re.compile(r"user[= ]([\w.\-@]+)", re.IGNORECASE)


def guess_event_type(message: str) -> str:
    lower = message.lower()
    if "failed password" in lower or "authentication failure" in lower:
        return "auth_failure"
    if "accepted password" in lower or "session opened" in lower:
        return "auth_success"
    if "port scan" in lower or "nmap" in lower:
        return "port_scan"
    if "sql injection" in lower or "union select" in lower:
        return "sql_injection_attempt"
    if "denied" in lower and ("firewall" in lower or "iptables" in lower):
        return "firewall_deny"
    if "malware" in lower or "virus" in lower:
        return "malware_detected"
    return "generic"


def normalize_event(source: str, raw_line: str, timestamp: Optional[datetime] = None) -> dict:
    """Turn an arbitrary raw log line into the normalized Event fields."""
    ips = IP_RE.findall(raw_line)
    user_match = USER_RE.search(raw_line)
    return {
        "source": source,
        "timestamp": timestamp or datetime.now(timezone.utc),
        "source_ip": ips[0] if ips else None,
        "dest_ip": ips[1] if len(ips) > 1 else None,
        "user": user_match.group(1) if user_match else None,
        "event_type": guess_event_type(raw_line),
        "severity": guess_severity(raw_line),
        "message": raw_line.strip(),
        "raw": raw_line.strip(),
    }


def store_event(db: Session, event_fields: dict) -> models.Event:
    event = models.Event(**event_fields)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


# --------------------------------------------------------------------------
# Syslog receivers (UDP on 5140, TCP on 5140 by default -- unprivileged
# port so this runs without root; point real devices at 514 via a
# firewall/NAT rule, or run as root and change the port).
# --------------------------------------------------------------------------

class _SyslogUDPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        data = self.request[0].strip()
        _ingest_raw_line("syslog-udp", data.decode(errors="replace"))


class _SyslogTCPHandler(socketserver.StreamRequestHandler):
    def handle(self):
        for line in self.rfile:
            _ingest_raw_line("syslog-tcp", line.decode(errors="replace"))


class _ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def _ingest_raw_line(source: str, line: str, on_event: Optional[Callable] = None):
    if not line.strip():
        return
    db = SessionLocal()
    try:
        fields = normalize_event(source, line)
        event = store_event(db, fields)
        if on_event:
            on_event(event)
    finally:
        db.close()


class SyslogServer:
    """Runs UDP + TCP syslog receivers on background threads."""

    def __init__(self, host="0.0.0.0", udp_port=5140, tcp_port=5140):
        self.host = host
        self.udp_port = udp_port
        self.tcp_port = tcp_port
        self._udp_server = None
        self._tcp_server = None
        self._threads = []

    def start(self):
        self._udp_server = socketserver.UDPServer((self.host, self.udp_port), _SyslogUDPHandler)
        self._tcp_server = _ReusableTCPServer((self.host, self.tcp_port), _SyslogTCPHandler)

        udp_thread = threading.Thread(target=self._udp_server.serve_forever, daemon=True)
        tcp_thread = threading.Thread(target=self._tcp_server.serve_forever, daemon=True)
        udp_thread.start()
        tcp_thread.start()
        self._threads = [udp_thread, tcp_thread]

    def stop(self):
        if self._udp_server:
            self._udp_server.shutdown()
            self._udp_server.server_close()
        if self._tcp_server:
            self._tcp_server.shutdown()
            self._tcp_server.server_close()


def send_test_syslog_message(message: str, host="127.0.0.1", port=5140):
    """Helper for demos/tests: fire a UDP syslog packet at our own receiver."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto(message.encode(), (host, port))
    sock.close()


# --------------------------------------------------------------------------
# File parsers -- pluggable per log format
# --------------------------------------------------------------------------

def parse_log_file(path: str, source_name: str) -> int:
    """
    Read a plain-text log file line by line, normalize each line, and
    store it as an Event. Returns the number of events ingested.

    Works for any newline-delimited log format (auth.log, firewall logs,
    IDS alert dumps, application logs) since normalize_event() does the
    format-specific-ish field extraction via regex/keyword heuristics.
    """
    count = 0
    db = SessionLocal()
    try:
        with open(path, "r", errors="replace") as f:
            for line in f:
                if not line.strip():
                    continue
                fields = normalize_event(source_name, line)
                store_event(db, fields)
                count += 1
    finally:
        db.close()
    return count
