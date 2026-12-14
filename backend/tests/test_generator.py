"""The sensor emulator run as a separate process against the API served over HTTP."""

import subprocess
import sys
from pathlib import Path

GENERATOR = Path(__file__).resolve().parents[2] / "generator" / "generator.py"


def run_generator(*args):
    return subprocess.run([sys.executable, str(GENERATOR), *args], capture_output=True, text=True, timeout=60)


def test_history_mode_sends_past_measurements(client, server_url, create_series, register_sensor):
    series = create_series(min_value=10, max_value=20)
    key = register_sensor(series["id"])["apiKey"]

    result = run_generator("--api", server_url, "--key", key, "--count", "15", "--interval", "3600",
                           "--mode", "sine", "--min", "12", "--max", "18")

    assert result.returncode == 0
    assert "Accepted 15 measurement(s)." in result.stdout
    measurements = client.get("/api/measurements", params={"series": series["id"]}).json()
    assert len(measurements) == 15
    assert all(12 <= m["value"] <= 18 for m in measurements)
    timestamps = [m["timestamp"] for m in measurements]
    assert len(set(timestamps)) == 15


def test_live_mode_sends_current_measurements(client, server_url, create_series, register_sensor):
    series = create_series()
    key = register_sensor(series["id"])["apiKey"]

    result = run_generator("--api", server_url, "--key", key, "--live", "--count", "2", "--interval", "0.1",
                           "--mode", "random", "--min", "20", "--max", "22")

    assert result.returncode == 0
    assert len(client.get("/api/measurements", params={"series": series["id"]}).json()) == 2


def test_rejected_measurement_is_reported(server_url, create_series, register_sensor):
    key = register_sensor(create_series(min_value=0, max_value=50)["id"])["apiKey"]

    result = run_generator("--api", server_url, "--key", key, "--count", "1", "--mode", "random",
                           "--min", "60", "--max", "70")

    assert result.returncode == 1
    assert "REJECTED" in result.stdout
    assert "outside the allowed range" in result.stdout


def test_unknown_key_is_reported(server_url):
    result = run_generator("--api", server_url, "--key", "0" * 64, "--count", "1")

    assert result.returncode == 1
    assert "REJECTED" in result.stdout
    assert "HTTP 401" in result.stdout


def test_key_is_required(server_url):
    result = run_generator("--api", server_url)

    assert result.returncode == 2
    assert "sensor API key is required" in result.stderr
