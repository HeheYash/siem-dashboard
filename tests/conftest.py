"""
Sets test configuration via environment variables *before* any backend
module is imported anywhere in the test session. This matters because
backend/database.py builds its SQLAlchemy engine once, at import time,
from SIEM_DATABASE_URL -- so the env var has to exist before that first
import happens, not just before each test function runs.
"""
import os
import tempfile

TEST_DB_PATH = tempfile.mktemp(suffix=".db")

os.environ["SIEM_DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["SIEM_ADMIN_PASSWORD"] = "test-password-123"
os.environ["SIEM_SECRET_KEY"] = "test-secret-key"
# Distinct, unlikely-to-collide ports so the test run doesn't fight a
# real Sentryline instance that might be running on the same machine.
os.environ["SIEM_SYSLOG_UDP_PORT"] = "15140"
os.environ["SIEM_SYSLOG_TCP_PORT"] = "15140"


def pytest_sessionfinish(session, exitstatus):
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)
