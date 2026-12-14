import os

from sqlalchemy import select

from app import models
from app.db import SessionLocal


def login(client, password):
    return client.post("/api/auth/login", json={"username": "admin", "password": password})


def test_login_returns_bearer_token(client):
    response = login(client, os.environ["ADMIN_PASSWORD"])

    assert response.status_code == 200
    body = response.json()
    assert body["tokenType"] == "Bearer"
    assert len(body["accessToken"]) >= 32
    assert body["expiresIn"] > 0


def test_login_with_wrong_password_is_401_problem(client):
    response = login(client, "wrong-password")

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["status"] == 401


def test_logout_invalidates_token(client, admin):
    assert client.post("/api/auth/logout", headers=admin).status_code == 204

    response = client.post("/api/series", headers=admin, json={
        "name": "X", "minValue": 0, "maxValue": 1, "color": "#000000",
    })
    assert response.status_code == 401


def test_change_password(client, admin):
    response = client.put("/api/auth/password", headers=admin, json={
        "currentPassword": os.environ["ADMIN_PASSWORD"], "newPassword": "new-password-123",
    })

    assert response.status_code == 204
    assert login(client, os.environ["ADMIN_PASSWORD"]).status_code == 401
    assert login(client, "new-password-123").status_code == 200


def test_change_password_requires_current_password(client, admin):
    response = client.put("/api/auth/password", headers=admin, json={
        "currentPassword": "wrong-password", "newPassword": "new-password-123",
    })

    assert response.status_code == 403
    assert login(client, os.environ["ADMIN_PASSWORD"]).status_code == 200


def test_password_is_stored_as_argon2id_hash(client):
    with SessionLocal() as db:
        password_hash = db.scalar(select(models.User.password_hash))

    assert password_hash.startswith("$argon2id$")
    assert os.environ["ADMIN_PASSWORD"] not in password_hash
