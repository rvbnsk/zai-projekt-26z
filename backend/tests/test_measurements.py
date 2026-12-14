import logging
from datetime import datetime, timedelta, timezone

import pytest


@pytest.fixture
def sensor_headers(create_series, register_sensor):
    """X-API-Key headers of a sensor writing to a series with range [0, 50]."""
    return {"X-API-Key": register_sensor(create_series()["id"])["apiKey"]}


def iso(moment):
    return moment.isoformat().replace("+00:00", "Z")


def test_post_measurement_returns_location(client, sensor_headers):
    response = client.post("/api/measurements", headers=sensor_headers,
                           json={"value": 21.5, "timestamp": "2026-12-01T10:00:00Z"})

    assert response.status_code == 201
    body = response.json()
    assert response.headers["location"] == f"/api/measurements/{body['id']}"
    assert client.get(response.headers["location"]).json() == body
    assert body["value"] == 21.5
    assert body["timestamp"] == "2026-12-01T10:00:00Z"


def test_measurement_without_timestamp_gets_server_time(client, sensor_headers):
    before = datetime.now(timezone.utc)

    body = client.post("/api/measurements", headers=sensor_headers, json={"value": 20}).json()

    timestamp = datetime.fromisoformat(body["timestamp"].replace("Z", "+00:00"))
    assert before - timedelta(seconds=1) <= timestamp <= datetime.now(timezone.utc) + timedelta(seconds=1)


def test_series_comes_from_sensor_key(client, create_series, register_sensor):
    create_series(name="Inna")
    target = create_series(name="Docelowa")
    key = register_sensor(target["id"])["apiKey"]

    body = client.post("/api/measurements", headers={"X-API-Key": key}, json={"value": 20}).json()

    assert body["seriesId"] == target["id"]


@pytest.mark.parametrize("value", [-0.1, 50.1])
def test_value_outside_series_range_is_rejected_and_logged(client, sensor_headers, caplog, value):
    with caplog.at_level(logging.WARNING, logger="app"):
        response = client.post("/api/measurements", headers=sensor_headers, json={"value": value})

    assert response.status_code == 422
    assert "outside the allowed range" in response.json()["detail"]
    assert any("Rejected measurement" in record.message for record in caplog.records)
    assert client.get("/api/measurements").json() == []


def test_range_limits_are_inclusive(client, sensor_headers):
    for value in (0, 50):
        assert client.post("/api/measurements", headers=sensor_headers, json={"value": value}).status_code == 201


def test_timestamp_in_the_future_is_rejected(client, sensor_headers):
    future = datetime.now(timezone.utc) + timedelta(hours=1)

    response = client.post("/api/measurements", headers=sensor_headers, json={"value": 20, "timestamp": iso(future)})

    assert response.status_code == 422


@pytest.mark.parametrize("body", [{}, {"value": "abc"}, {"value": 20, "timestamp": "yesterday"}])
def test_invalid_measurement_is_rejected(client, sensor_headers, body):
    response = client.post("/api/measurements", headers=sensor_headers, json=body)

    assert response.status_code in (400, 422)
    assert response.headers["content-type"] == "application/problem+json"


def test_measurement_requires_valid_sensor_key(client, admin, sensor_headers):
    assert client.post("/api/measurements", json={"value": 20}).status_code == 401
    assert client.post("/api/measurements", headers={"X-API-Key": "0" * 64}, json={"value": 20}).status_code == 401
    # An admin token is not a sensor key.
    assert client.post("/api/measurements", headers=admin, json={"value": 20}).status_code == 401
    assert client.get("/api/measurements").json() == []


def test_measurements_cannot_be_modified_or_deleted(client, admin, sensor_headers):
    measurement = client.post("/api/measurements", headers=sensor_headers, json={"value": 20}).json()
    path = f"/api/measurements/{measurement['id']}"

    assert client.put(path, headers=admin, json={"value": 30}).status_code == 405
    assert client.patch(path, headers=admin, json={"value": 30}).status_code == 405
    assert client.delete(path, headers=admin).status_code == 405
    assert client.get(path).json() == measurement


def test_filter_by_series_and_time(client, create_series, register_sensor):
    salon = create_series(name="Salon")
    balkon = create_series(name="Balkon")
    keys = {s["id"]: {"X-API-Key": register_sensor(s["id"])["apiKey"]} for s in (salon, balkon)}
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    for hour in range(5):
        for series_id, headers in keys.items():
            client.post("/api/measurements", headers=headers,
                        json={"value": 10 + hour, "timestamp": iso(start + timedelta(hours=hour))})

    response = client.get("/api/measurements", params={
        "series": str(salon["id"]), "from": iso(start + timedelta(hours=1)), "to": iso(start + timedelta(hours=3)),
    })

    assert response.status_code == 200
    body = response.json()
    assert [m["value"] for m in body] == [11, 12, 13]
    assert {m["seriesId"] for m in body} == {salon["id"]}

    both = client.get("/api/measurements", params={"series": f"{salon['id']},{balkon['id']}"}).json()
    assert len(both) == 10


def test_sort_descending(client, sensor_headers):
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    for hour in range(3):
        client.post("/api/measurements", headers=sensor_headers,
                    json={"value": hour, "timestamp": iso(start + timedelta(hours=hour))})

    ascending = client.get("/api/measurements").json()
    descending = client.get("/api/measurements", params={"sort": "-timestamp"}).json()

    assert [m["value"] for m in ascending] == [0, 1, 2]
    assert [m["value"] for m in descending] == [2, 1, 0]


@pytest.mark.parametrize("params", [{"series": "abc"}, {"from": "not-a-date"}, {"sort": "value"}])
def test_invalid_filters_are_400(client, params):
    assert client.get("/api/measurements", params=params).status_code == 400
