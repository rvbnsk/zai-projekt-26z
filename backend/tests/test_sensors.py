import re

from sqlalchemy import select

from app import models
from app.db import SessionLocal
from app.security import sha256


def test_register_sensor_returns_api_key_once(client, admin, create_series):
    series = create_series()

    response = client.post("/api/sensors", headers=admin, json={"name": "Czujnik 1", "seriesId": series["id"]})

    assert response.status_code == 201
    body = response.json()
    assert response.headers["location"] == f"/api/sensors/{body['id']}"
    assert re.fullmatch(r"[0-9a-f]{64}", body["apiKey"])
    assert "apiKey" not in client.get(f"/api/sensors/{body['id']}", headers=admin).json()
    assert all("apiKey" not in sensor for sensor in client.get("/api/sensors", headers=admin).json())


def test_api_key_is_stored_only_as_sha256(client, create_series, register_sensor):
    key = register_sensor(create_series()["id"])["apiKey"]

    with SessionLocal() as db:
        stored = db.scalar(select(models.Sensor.api_key_hash))

    assert stored == sha256(key)


def test_sensors_require_login(client, create_series, register_sensor):
    sensor = register_sensor(create_series()["id"])

    assert client.get("/api/sensors").status_code == 401
    assert client.get(f"/api/sensors/{sensor['id']}").status_code == 401
    assert client.post("/api/sensors", json={"name": "X", "seriesId": sensor["seriesId"]}).status_code == 401
    assert client.delete(f"/api/sensors/{sensor['id']}").status_code == 401


def test_sensor_for_missing_series_is_422(client, admin):
    response = client.post("/api/sensors", headers=admin, json={"name": "X", "seriesId": 999})

    assert response.status_code == 422


def test_unregistered_sensor_key_stops_working_and_measurements_stay(client, admin, create_series, register_sensor):
    sensor = register_sensor(create_series()["id"])
    key_headers = {"X-API-Key": sensor["apiKey"]}
    measurement_id = client.post("/api/measurements", headers=key_headers, json={"value": 20}).json()["id"]

    assert client.delete(f"/api/sensors/{sensor['id']}", headers=admin).status_code == 204

    assert client.post("/api/measurements", headers=key_headers, json={"value": 21}).status_code == 401
    measurement = client.get(f"/api/measurements/{measurement_id}").json()
    assert measurement["value"] == 20
    assert measurement["sensorId"] is None
    assert client.get(f"/api/sensors/{sensor['id']}", headers=admin).status_code == 404
