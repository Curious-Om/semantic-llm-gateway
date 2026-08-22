import os
import pytest
from fastapi.testclient import TestClient

# Force test-safe configuration BEFORE any app modules are imported
# This ensures that tests do not require real credentials or a running Redis instance
os.environ["ACTIVE_PROVIDER"] = "mock"
os.environ["REDIS_ENABLED"] = "false"

# Import app after setting env vars so settings initialize safely
from app.main import app

@pytest.fixture
def client():
    """Provides a TestClient for testing the FastAPI application."""
    with TestClient(app) as test_client:
        yield test_client
