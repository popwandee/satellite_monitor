#!/usr/bin/env python3
"""
Thailand satellite overpass monitor.

Downloads orbit data (TLE) from CelesTrak, propagates it with SGP4 and sends a
Telegram message shortly before a satellite's ground track enters the AOI.

One run checks once and exits, which suits cron. Use --loop for a service.
"""

import argparse
import fcntl
import json
import math
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from sgp4.api import Satrec, jday

from env_loader import load_env

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "satellite_monitor_config.json"
TLE_CACHE = BASE_DIR / "tle_cache.json"
STATE_PATH = BASE_DIR / "alert_state.json"
LOCK_PATH = BASE_DIR / "monitor.lock"

TLE_URL = "https://celestrak.org/NORAD/elements/gp.php"
TLE_REFRESH = timedelta(hours=6)    # CelesTrak asks clients not to poll often
TLE_MAX_AGE = timedelta(days=7)     # older orbit data is not trusted
STEP = timedelta(seconds=10)        # about 70 km of ground track
BANGKOK = timezone(timedelta(hours=7))

# WGS84
EARTH_A = 6378.137
EARTH_E2 = 6.69437999014e-3


def load_config():
    with open(CONFIG_PATH) as f:
        return json.load(f)


def read_json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(path)


def fetch_tle(norad_id):
    response = requests.get(TLE_URL, params={"CATNR": norad_id, "FORMAT": "TLE"}, timeout=30)
    response.raise_for_status()
    lines = [line.rstrip() for line in response.text.splitlines() if line.strip()]
    if len(lines) != 3 or not lines[1].startswith("1 ") or not lines[2].startswith("2 "):
        raise ValueError(f"no orbit data for catalogue number {norad_id}")
    return lines[1], lines[2]


def get_tles(satellites, now):
    """Return {name: (line1, line2)}, using the cache when it is fresh enough."""
    cache = read_json(TLE_CACHE)
    tles = {}
    for name, norad_id in satellites.items():
        entry = cache.get(str(norad_id))
        age = now - datetime.fromisoformat(entry["fetched"]) if entry else None
        if age is None or age > TLE_REFRESH:
            try:
                line1, line2 = fetch_tle(norad_id)
                entry = {"fetched": now.isoformat(), "line1": line1, "line2": line2}
                cache[str(norad_id)] = entry
                age = timedelta(0)
            except (requests.RequestException, ValueError) as e:
                print(f"Warning: could not update orbit data for {name}: {e}", file=sys.stderr)
        if entry and age <= TLE_MAX_AGE:
            tles[name] = (entry["line1"], entry["line2"])
    write_json(TLE_CACHE, cache)
    return tles


def gmst(jd):
    """Greenwich mean sidereal time in radians (IAU 1982)."""
    t = (jd - 2451545.0) / 36525.0
    seconds = (67310.54841 + (876600 * 3600 + 8640184.812866) * t
               + 0.093104 * t**2 - 6.2e-6 * t**3)
    return math.radians((seconds % 86400) / 240.0)


def teme_to_geodetic(position, jd):
    """Convert an SGP4 TEME position (km) to latitude, longitude, altitude."""
    x, y, z = position
    lon = math.degrees(math.atan2(y, x) - gmst(jd))
    lon = (lon + 180) % 360 - 180
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - EARTH_E2))
    for _ in range(5):
        n = EARTH_A / math.sqrt(1 - EARTH_E2 * math.sin(lat) ** 2)
        alt = p / math.cos(lat) - n
        lat = math.atan2(z, p * (1 - EARTH_E2 * n / (n + alt)))
    return math.degrees(lat), lon, alt


def subpoint(satrec, when):
    """Point on the ground below the satellite, or None if propagation fails."""
    jd, fr = jday(when.year, when.month, when.day, when.hour, when.minute,
                  when.second + when.microsecond / 1e6)
    error, position, _ = satrec.sgp4(jd, fr)
    if error:
        return None
    return teme_to_geodetic(position, jd + fr)


def in_aoi(lat, lon, aoi):
    return (aoi["min_lat"] <= lat <= aoi["max_lat"]
            and aoi["min_lon"] <= lon <= aoi["max_lon"])


def find_passes(satrec, aoi, start, end):
    """
    Passes that begin (or are already under way) between start and end.
    Each pass is followed to its exit, even if that is after end.
    """
    passes, current, when = [], None, start
    while when <= end or current:
        point = subpoint(satrec, when)
        if point and in_aoi(point[0], point[1], aoi):
            if current is None:
                current = {"start": when, "lat": point[0], "lon": point[1]}
            current["end"] = when
        elif current:
            passes.append(current)
            current = None
        if when - start > timedelta(days=30):
            break
        when += STEP
    return passes


def format_alert(name, p):
    def clock(t):
        return f"{t:%H:%M:%S} UTC ({t.astimezone(BANGKOK):%d %b %H:%M:%S} Bangkok)"

    return (f"🛰️ Satellite Overpass Alert\n\n"
            f"🗺️ Satellite: {name}\n"
            f"⏰ Enters AOI: {clock(p['start'])}\n"
            f"🏁 Leaves AOI: {clock(p['end'])}\n"
            f"📍 Entry point: {p['lat']:.2f}°N, {p['lon']:.2f}°E\n\n"
            f"A pass does not guarantee imagery. Check Vantor Hub afterwards.")


def send_telegram_message(token, chat_id, message):
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message},
            timeout=30,
        )
    except requests.RequestException as e:
        # the exception text contains the URL, and the URL contains the token
        print(f"Telegram error: {type(e).__name__}", file=sys.stderr)
        return False
    if response.status_code != 200:
        print(f"Telegram error: HTTP {response.status_code} {response.text}", file=sys.stderr)
        return False
    return True


def check_once(config, token, chat_id, now, dry_run=False):
    """Alert for passes starting soon. Returns False if something failed."""
    horizon = now + timedelta(minutes=config["notification_delay_minutes"]
                              + config["check_interval_minutes"])
    tles = get_tles(config["satellites"], now)
    state = read_json(STATE_PATH)
    ok = len(tles) == len(config["satellites"])

    for name, tle in tles.items():
        for p in find_passes(Satrec.twoline2rv(*tle), config["aoi_bounds"], now, horizon):
            last_end = state.get(name)
            if last_end and p["start"] <= datetime.fromisoformat(last_end) + timedelta(minutes=2):
                continue  # already alerted for this pass
            message = format_alert(name, p)
            if dry_run:
                print(message, end="\n\n")
            elif send_telegram_message(token, chat_id, message):
                state[name] = p["end"].isoformat()
                write_json(STATE_PATH, state)
                print(f"{now.isoformat()} sent alert for {name}")
                time.sleep(1)
            else:
                ok = False
    return ok


def print_schedule(config, now, hours):
    tles = get_tles(config["satellites"], now)
    rows = []
    for name, tle in tles.items():
        for p in find_passes(Satrec.twoline2rv(*tle), config["aoi_bounds"],
                             now, now + timedelta(hours=hours)):
            rows.append((p["start"], p["end"], name))
    for start, end, name in sorted(rows):
        print(f"{start.astimezone(BANGKOK):%Y-%m-%d %H:%M:%S} - "
              f"{end.astimezone(BANGKOK):%H:%M:%S} Bangkok  {name}")
    print(f"{len(rows)} passes in the next {hours} hours ({len(tles)} satellites)")
    return len(tles) == len(config["satellites"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--loop", action="store_true", help="keep checking (for a service)")
    parser.add_argument("--dry-run", action="store_true", help="print alerts instead of sending")
    parser.add_argument("--predict", type=int, metavar="HOURS", help="list upcoming passes")
    args = parser.parse_args(argv)

    load_env()
    config = load_config()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")

    if args.predict:
        return 0 if print_schedule(config, datetime.now(timezone.utc), args.predict) else 1
    if not args.dry_run and not (token and chat_id):
        print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env", file=sys.stderr)
        return 1

    with open(LOCK_PATH, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Another monitor is already running; exiting.")
            return 0
        while True:
            ok = check_once(config, token, chat_id, datetime.now(timezone.utc), args.dry_run)
            if not args.loop:
                return 0 if ok else 1
            time.sleep(config["check_interval_minutes"] * 60)


if __name__ == "__main__":
    sys.exit(main())
