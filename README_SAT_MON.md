# Satellite Overpass Monitor for Thailand AOI

Automatically monitors when Vantor/WorldView satellites pass over Thailand region and sends Telegram notifications.

## Features

- Tracks WorldView/Vantor satellites (WORLDVIEW-1 through WORLDVIEW-4, Legion series)
- Detects when satellites pass over: **9°N to 21°N, 90°E to 105°E** (Thailand + neighbors)
- Sends alerts to Telegram channel/groups **5 minutes before predicted overpass**
- Uses SGP4 orbital propagation for accurate predictions

## Setup Instructions

### 1. Install Dependencies

```bash
cd /home/cnx
pip install -r requirements.txt
pip install satellite pyotp python-telegram-bot
```

### 2. Get Telegram Bot Token

1. Open Telegram and search for **@BotFather**
2. Start a new conversation: `/newbot`
3. Follow prompts to get your bot token (save it!)
4. Create a group/channel for notifications

### 3. Add Group Members

Add users who should receive alerts to the Telegram channel/group created above.

### 4. Configure Script

Edit `/home/cnx/satellite_monitor_config.json`:

```json
{
  "telegram_bot_token": "YOUR_TOKEN_HERE",
  "telegram_channel_username": "@your_channel_name"
}
```

Example: `@ThailandImageryAlerts` or your group username.

### 5. Run the Monitor

**Option A - Continuous Background Mode:**
```bash
python /home/cnx/satellite_monitor_automator.py &
```

**Option B - Scheduled via Cron (recommended):**

Edit crontab: `crontab -e`

Add this to run every 5 minutes:
```bash
*/5 * * * * /usr/bin/python3 /home/cnx/satellite_monitor_automator.py >> /home/cnx/monitor.log 2>&1
```

**Option C - One-time test run:**
```bash
python /home/cnx/satellite_monitor_automator.py
```

## How It Works

1. **Fetches latest satellite TLEs** (Two-Line Element sets) from CelesTrak or caches locally
2. **Uses SGP4 propagator** to compute satellite positions every 5 minutes
3. **Checks if any tracked satellites** are within AOI bounds
4. **Sends Telegram notification** when overpass detected

## WorldView Satellites Tracked

| Satellite | Launch Date | Status | Notes |
|-----------|-------------|--------|-------|
| WorldView-1 | 2007 | ✅ Active | Pan @ 50cm |
| WorldView-2 | 2009 | ✅ Active | Pan + 8 bands @ 46cm |
| WorldView-3 | 2014 | ✅ Active | Pan + SWIR @ 31cm |
| WorldView-4 | 2016 | ❌ Decommissioned 2019 | - |
| WorldView Legion (x6) | 2024-2025 | ✅ Active | 34cm pan + multispectral |

Note: Actual satellite names in TLE files may differ slightly. The script matches by partial name.

## Notification Format

```
🛰️ Satellite Overpass Alert

🗺️ Satellite: WORLDVIEW-1
⏰ Time: 14:23:45 UTC (21:23:45 GMT+7)
📍 Latitude: 13.2456°N
📍 Longitude: 98.7234°E
🚀 Coverage: Near your Thailand AOI!

---
WorldView / Vantor imagery may be acquired during this overpass.
Visit https://hub.vantor.com to check for new imagery after acquisition.
```

## Limitations

- **Predicts satellite passes, not actual imaging** - Satellites image based on sun/sky conditions and mission priorities
- **No guarantee of available imagery** - Just because a satellite passes doesn't mean usable images exist
- **Requires internet connection** to fetch TLE data if not cached
- **Telegram rate limits** - Script waits 1 second between messages to avoid being blocked

## Alternative: Use Satellite Tracking Web Apps

If you prefer browser-based solutions without running scripts:

- [Satvis](https://satvis.app) - Free browser tracker with notifications
- [SkyLive](https://skylive.app) - 3D globe with pass predictions
- [N2YO Satellite Tracker](https://www.n2yo.com) - Online tracking

Add those to Telegram via screenshot sharing if overpass detected.

## Monitoring WorldView Imagery Availability

Since satellite passes don't guarantee imagery, also consider:

1. **Vantor Hub Portal** (hub.vantor.com) - Subscribe for full access
2. **Monitor API** - Requires Vantor Hub subscription (~$10k/year or pay-per-credit)
3. **Third-party services** like UP42 that aggregate commercial imagery

The overpass monitor gives you advance notice when imaging *could* occur, but to see actual imagery you'll need to check Vantor's platforms.

## Logs

Check `/home/cnx/monitor.log` for execution history and errors.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Telegram token not configured" | Edit config.json with your bot token |
| Satellites don't appear | Verify TLE data is being fetched; check network |
| Messages delayed | Check rate limiting; Telegram requires 3s between messages |
| SGP4 errors | Run `python -c 'import sgp4; sgp4.initialize()'` to test |

## License

MIT License - Use freely for monitoring your AOI imagery interests.
