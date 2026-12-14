def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_security_headers(client):
    response = client.get("/api/series")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_cors_allows_only_frontend_origin(client):
    allowed = client.get("/api/series", headers={"Origin": "http://localhost:5173"})
    other = client.get("/api/series", headers={"Origin": "https://evil.example"})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in other.headers


def test_non_json_accept_is_406(client):
    response = client.get("/api/series", headers={"Accept": "text/html"})

    assert response.status_code == 406
    assert response.headers["content-type"] == "application/problem+json"


def test_non_json_body_is_415(client, admin):
    response = client.post("/api/series", headers={**admin, "Content-Type": "text/plain"}, content="name=Salon")

    assert response.status_code == 415


def test_responses_do_not_expose_secrets(client, admin, create_series, register_sensor):
    series = create_series()
    sensor = register_sensor(series["id"])
    client.post("/api/measurements", headers={"X-API-Key": sensor["apiKey"]}, json={"value": 20})

    bodies = [client.get(path, headers=admin).text for path in (
        "/api/series", f"/api/series/{series['id']}", "/api/sensors", f"/api/sensors/{sensor['id']}",
        "/api/measurements",
    )]

    for body in bodies:
        assert sensor["apiKey"] not in body
        assert "hash" not in body.lower()
        assert "password" not in body.lower()
