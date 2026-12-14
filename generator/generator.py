"""Sensor emulator: sends temperature measurements to the application API.

History mode (default) sends --count values with past timestamps spaced by --interval seconds,
the last one at the current time. Live mode (--live) sends a current value every --interval seconds.
Values are generated locally (random, sine) or are real air temperatures from Open-Meteo (weather).
"""

import argparse
import json
import math
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
# Open-Meteo serves at most this many past days of hourly data.
OPEN_METEO_MAX_PAST_DAYS = 92


def parse_args():
    parser = argparse.ArgumentParser(description="Sensor emulator for the ZAI 26Z measurement API.")
    parser.add_argument("--api", default=os.environ.get("ZAI_API_URL"),
                        help="API base address, e.g. https://example.com (or ZAI_API_URL env variable)")
    parser.add_argument("--key", default=os.environ.get("ZAI_API_KEY"),
                        help="sensor API key (or ZAI_API_KEY env variable)")
    parser.add_argument("--count", type=int, default=24,
                        help="number of values to send (in live mode: 0 = until stopped), default 24")
    parser.add_argument("--interval", type=float, default=3600,
                        help="seconds between values, default 3600")
    parser.add_argument("--mode", choices=["random", "sine", "weather"], default="sine",
                        help="value generation: uniform random, sine wave or real temperature from Open-Meteo "
                             "(needs --lat and --lon), default sine")
    parser.add_argument("--min", type=float, default=15.0, help="lowest generated value, default 15")
    parser.add_argument("--max", type=float, default=25.0, help="highest generated value, default 25")
    parser.add_argument("--period", type=int, default=24,
                        help="number of values per full sine cycle, default 24")
    parser.add_argument("--lat", type=float, help="latitude of the weather location, e.g. 52.23 (Warsaw)")
    parser.add_argument("--lon", type=float, help="longitude of the weather location, e.g. 21.01 (Warsaw)")
    parser.add_argument("--live", action="store_true",
                        help="send current values every --interval seconds instead of past ones")
    args = parser.parse_args()

    if not args.api:
        parser.error("API address is required (--api or ZAI_API_URL)")
    if not args.key:
        parser.error("sensor API key is required (--key or ZAI_API_KEY)")
    if args.min > args.max:
        parser.error("--min must not be greater than --max")
    if args.mode == "weather":
        if args.lat is None or args.lon is None:
            parser.error("--mode weather requires --lat and --lon")
        if not -90 <= args.lat <= 90 or not -180 <= args.lon <= 180:
            parser.error("--lat must be within [-90, 90] and --lon within [-180, 180]")
        if not args.live and args.count * args.interval > OPEN_METEO_MAX_PAST_DAYS * 86400:
            parser.error(f"--mode weather reaches at most {OPEN_METEO_MAX_PAST_DAYS} days back")
    return args


def generate_value(args, index):
    if args.mode == "random":
        value = random.uniform(args.min, args.max)
    else:
        middle = (args.min + args.max) / 2
        amplitude = (args.max - args.min) / 2
        value = middle + amplitude * math.sin(2 * math.pi * index / args.period)
    return round(value, 2)


def fetch_weather(args, **params):
    """Calls Open-Meteo for the air temperature at --lat/--lon; returns None when it cannot be reached."""
    query = urllib.parse.urlencode({"latitude": args.lat, "longitude": args.lon, "timeformat": "unixtime", **params})
    try:
        with urllib.request.urlopen(f"{OPEN_METEO_URL}?{query}", timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        print(f"ERROR    weather service answered HTTP {error.code}")
    except urllib.error.URLError as error:
        print(f"ERROR    cannot connect to weather service ({error.reason})")
    return None


def fetch_hourly_temperatures(args, days):
    """Returns {full hour as datetime: temperature} for the last `days` days, or None on failure."""
    data = fetch_weather(args, hourly="temperature_2m", past_days=days, forecast_days=1)
    if data is None:
        return None
    hourly = data["hourly"]
    return {
        datetime.fromtimestamp(t, timezone.utc): value
        for t, value in zip(hourly["time"], hourly["temperature_2m"])
        if value is not None
    }


def fetch_current_temperature(args):
    data = fetch_weather(args, current="temperature_2m")
    return None if data is None else data["current"]["temperature_2m"]


def send(args, value, timestamp=None):
    body = {"value": value}
    if timestamp is not None:
        body["timestamp"] = timestamp.isoformat().replace("+00:00", "Z")

    request = urllib.request.Request(
        args.api.rstrip("/") + "/api/measurements",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json", "X-API-Key": args.key},
        method="POST",
    )
    label = f"value={value}" + (f" timestamp={body['timestamp']}" if timestamp else "")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            print(f"OK       {label} (HTTP {response.status})")
            return True
    except urllib.error.HTTPError as error:
        try:
            detail = json.loads(error.read()).get("detail", "")
        except ValueError:
            detail = ""
        print(f"REJECTED {label} (HTTP {error.code}) {detail}")
    except urllib.error.URLError as error:
        print(f"ERROR    {label}: cannot connect to API ({error.reason})")
    return False


def send_history(args):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    temperatures = None
    if args.mode == "weather":
        days = math.ceil(args.count * args.interval / 86400)
        temperatures = fetch_hourly_temperatures(args, days)
        if temperatures is None:
            return 0

    sent = 0
    for i in range(args.count):
        timestamp = now - timedelta(seconds=args.interval * (args.count - 1 - i))
        if temperatures is None:
            value = generate_value(args, i)
        else:
            # Weather data is hourly: a timestamp gets the temperature of the full hour it falls in.
            value = temperatures.get(timestamp.replace(minute=0, second=0))
            if value is None:
                print(f"SKIPPED  timestamp={timestamp.isoformat()}: no weather data for this hour")
                continue
        sent += send(args, value, timestamp)
    return sent


def send_live(args):
    sent = 0
    i = 0
    try:
        while args.count == 0 or i < args.count:
            value = fetch_current_temperature(args) if args.mode == "weather" else generate_value(args, i)
            if value is not None:
                sent += send(args, value)
            i += 1
            if args.count == 0 or i < args.count:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Stopped.")
    return sent


def main():
    args = parse_args()
    sent = send_live(args) if args.live else send_history(args)
    print(f"Accepted {sent} measurement(s).")
    return 0 if sent > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
