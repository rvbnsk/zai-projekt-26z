import json

import httpx


def test_stream_sends_accepted_measurements(server_url, create_series, register_sensor):
    key_headers = {"X-API-Key": register_sensor(create_series()["id"])["apiKey"]}

    with httpx.Client(base_url=server_url, timeout=5) as http:
        with http.stream("GET", "/api/measurements/stream", headers={"Accept": "text/event-stream"}) as stream:
            assert stream.status_code == 200
            assert stream.headers["content-type"].startswith("text/event-stream")
            lines = stream.iter_lines()
            assert next(lines) == ": connected"

            assert http.post("/api/measurements", headers=key_headers, json={"value": 99}).status_code == 422
            accepted = http.post("/api/measurements", headers=key_headers, json={"value": 21.5}).json()

            # The rejected value is not streamed, so the first event is the accepted one.
            event = [line for line in (next(lines) for _ in range(3)) if line]

    assert event[0] == "event: measurement"
    assert json.loads(event[1].removeprefix("data: ")) == accepted
