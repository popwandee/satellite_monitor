# Satellite Overpass Monitor for Thailand AOI

Sends a Telegram message shortly before a WorldView or WorldView Legion satellite
passes over 9–21°N, 90–105°E.

## Setup (Linux server)

The shell scripts expect the project at `/home/cnx/satellite_monitor/`.

```bash
cd /home/cnx/satellite_monitor
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env && chmod 600 .env    # then fill in both values
```

`.env`:

```
TELEGRAM_BOT_TOKEN=your_token_from_BotFather
TELEGRAM_CHAT_ID=@your_channel_or_numeric_id
```

## Use

```bash
.venv/bin/python standalone_monitor.py --predict 48   # list passes, sends nothing
.venv/bin/python standalone_monitor.py --dry-run      # print alerts due now
.venv/bin/python standalone_monitor.py                # check once and send
bash install_cron.sh                                  # check every 5 minutes
bash remove_cron.sh                                   # stop
```

Use cron **or** a service running `standalone_monitor.py --loop`, not both.
`satellite_monitor.service` uses the system `/usr/bin/python3`, so install the
requirements there or point `ExecStart` at `.venv/bin/python`.

## How it works

1. Orbit data (TLE) comes from CelesTrak, cached for 6 hours in `tle_cache.json`.
   Data older than 7 days is not used.
2. SGP4 propagates each orbit in 10-second steps.
3. A pass is when the point directly below the satellite is inside the AOI.
4. Alerts go out roughly 5–10 minutes ahead, once per pass (`alert_state.json`).

## Settings

`satellite_monitor_config.json` holds the AOI, the satellites (name and NORAD
catalogue number), `notification_delay_minutes` and `check_interval_minutes`.
If you change the interval, change the cron schedule to match.

## Limitations

- A pass does not mean an image was taken.
- Satellites can image off to the side, so they may cover the AOI without passing
  directly over it. Those cases are not reported.
- Night passes are reported too, although optical imaging needs daylight.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -t .
```
