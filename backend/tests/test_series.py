import pytest


def series_body(**overrides):
    return {"name": "Salon", "minValue": 0, "maxValue": 50, "color": "#1f77b4", **overrides}


def test_create_series_returns_location(client, admin):
    response = client.post("/api/series", headers=admin, json=series_body(icon="star", unit="°C"))

    assert response.status_code == 201
    body = response.json()
    assert response.headers["location"] == f"/api/series/{body['id']}"
    assert body == {"id": body["id"], "name": "Salon", "minValue": 0, "maxValue": 50,
                    "color": "#1f77b4", "icon": "star", "unit": "°C"}


def test_series_are_public_to_read(client, create_series):
    series = create_series()

    assert client.get("/api/series").json() == [series]
    assert client.get(f"/api/series/{series['id']}").json() == series


def test_missing_series_is_404(client):
    assert client.get("/api/series/999").status_code == 404
    assert client.get("/api/series/abc").status_code == 404


@pytest.mark.parametrize("method", ["post", "put", "delete"])
def test_series_changes_require_login(client, create_series, method):
    series = create_series()
    path = "/api/series" if method == "post" else f"/api/series/{series['id']}"
    kwargs = {} if method == "delete" else {"json": series_body()}

    response = getattr(client, method)(path, **kwargs)

    assert response.status_code == 401
    assert client.get("/api/series").json() == [series]


@pytest.mark.parametrize("body", [
    series_body(minValue=10, maxValue=10),
    series_body(color="blue"),
    series_body(name=""),
    {"name": "Salon"},
])
def test_invalid_series_is_rejected(client, admin, body):
    response = client.post("/api/series", headers=admin, json=body)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"


def test_update_series(client, admin, create_series):
    series = create_series()

    response = client.put(f"/api/series/{series['id']}", headers=admin,
                          json=series_body(name="Kuchnia", minValue=-10, color="#d62728"))

    assert response.status_code == 200
    assert response.json()["name"] == "Kuchnia"
    assert client.get(f"/api/series/{series['id']}").json()["minValue"] == -10


def test_update_range_excluding_stored_measurements_is_409(client, admin, create_series, register_sensor):
    series = create_series()
    key = register_sensor(series["id"])["apiKey"]
    client.post("/api/measurements", headers={"X-API-Key": key}, json={"value": 30})

    response = client.put(f"/api/series/{series['id']}", headers=admin, json=series_body(maxValue=25))

    assert response.status_code == 409
    assert client.get(f"/api/series/{series['id']}").json()["maxValue"] == 50


def test_delete_series_removes_its_sensors_and_measurements(client, admin, create_series, register_sensor):
    series = create_series()
    key = register_sensor(series["id"])["apiKey"]
    measurement_id = client.post("/api/measurements", headers={"X-API-Key": key}, json={"value": 20}).json()["id"]

    assert client.delete(f"/api/series/{series['id']}", headers=admin).status_code == 204

    assert client.get(f"/api/series/{series['id']}").status_code == 404
    assert client.get(f"/api/measurements/{measurement_id}").status_code == 404
    assert client.get("/api/sensors", headers=admin).json() == []
    assert client.post("/api/measurements", headers={"X-API-Key": key}, json={"value": 20}).status_code == 401
