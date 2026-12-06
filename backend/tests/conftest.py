import os
import tempfile

# Use an isolated temporary SQLite file for each pytest session
_tmp_db = os.path.join(tempfile.gettempdir(), "apix_pytest_suite.db")
if os.path.exists(_tmp_db):
    os.remove(_tmp_db)

os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db}"
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["SYNTHETIC_DEMO_MODE"] = "true"
os.environ["DEV_ADMIN_EMAIL"] = "admin@apix.gov.in"
os.environ["DEV_ADMIN_PASSWORD"] = "Admin@APIx2026"
os.environ["DEV_ANALYST_EMAIL"] = "analyst@apix.gov.in"
os.environ["DEV_ANALYST_PASSWORD"] = "Analyst@APIx2026"

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c

