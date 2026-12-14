"""Tests run against a real PostgreSQL database, by default `zai_test` in the docker compose server.

The database is created when missing; every test starts with empty tables and the admin account.
"""

import os
import socket
import threading
import time

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ADMIN_PASSWORD = "test-password"

# Set before the app is imported: the app reads its configuration at import and startup.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql://zai:zai@localhost:5432/zai_test")
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = ADMIN_PASSWORD
os.environ["FRONTEND_ORIGIN"] = "http://localhost:5173"

import pytest  # noqa: E402
import uvicorn  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import SessionLocal, database_url  # noqa: E402
from app.main import app, create_admin  # noqa: E402


def create_test_database():
    url = make_url(database_url())
    server = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with server.connect() as conn:
        if conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}) is None:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    server.dispose()


@pytest.fixture(scope="session")
def client():
    create_test_database()
    with TestClient(app) as test_client:  # runs startup: schema and admin account
        yield test_client


@pytest.fixture
def server_url(client):
    """The app served over real HTTP, for clients outside the test process and for endless SSE streams,
    which TestClient cannot follow because it reads whole responses."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=10)


@pytest.fixture(autouse=True)
def clean_database(client):
    with SessionLocal() as db:
        db.execute(text("TRUNCATE users, sessions, series, sensors, measurements RESTART IDENTITY CASCADE"))
        db.commit()
    create_admin()


@pytest.fixture
def admin(client):
    """Authorization headers of a logged-in admin."""
    response = client.post("/api/auth/login", json={"username": "admin", "password": ADMIN_PASSWORD})
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}


@pytest.fixture
def create_series(client, admin):
    def create(name="Salon", min_value=0.0, max_value=50.0):
        response = client.post("/api/series", headers=admin, json={
            "name": name, "minValue": min_value, "maxValue": max_value, "color": "#1f77b4", "unit": "°C",
        })
        assert response.status_code == 201
        return response.json()

    return create


@pytest.fixture
def register_sensor(client, admin):
    """Registers a sensor for the series; returns the response body with the one-time API key."""

    def register(series_id, name="czujnik"):
        response = client.post("/api/sensors", headers=admin, json={"name": name, "seriesId": series_id})
        assert response.status_code == 201
        return response.json()

    return register
