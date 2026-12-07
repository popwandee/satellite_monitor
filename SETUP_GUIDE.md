# 🛰️ Thailand Satellite Imagery Monitor Setup Guide

## Quick Start (3 Steps)

### Step 1: Get Telegram Bot Token

1. Open **Telegram** → Search **@BotFather**
2. Send `/newbot` and follow prompts
3. Save the token (e.g., `5678901234:ABCdef...`)

### Step 2: Create Notification Channel

1. In Telegram, create a **New Group/Channel**
2. Add your team members as subscribers
3. Get channel username (starts with `@`) or note the Chat ID

### Step 3: Configure & Run

```bash
# Install dependencies
pip install sgp4 satellite requests

# Edit config
nano /home/cnx/satellite_monitor_config.json

# Add your token and run
./start_satellite_monitor.sh
```

---

## Monitoring Options

### Option A: Satellite Overpass Tracking (Recommended)

Tracks when WorldView/Vantor satellites pass over Thailand region.

**Files:**
- `/home/cnx/satellite_monitor_automator.py` - Main Python monitor
- `/home/cnx/satellite_monitor_config.json` - Configuration
- `/home/cnx/README_SAT_MON.md` - Full documentation

**Cron Job:** Already set to run every 10 minutes: `*/10 * * * *`

### Option B: Vantor Hub API Check (With Subscription)

```bash
# Requires Vantor Hub account
python3 -c "
import requests, json
config = json.load(open('/home/cnx/satellite_monitor_config.json'))
headers = {'Authorization': f'Bearer YOUR_TOKEN'}
response = requests.get('https://api.maxar.com/discovery/v1/search', params={'bbox': '90,9,105,21'})
print(response.json())
"
```

### Option C: Free Satellite Tracking Websites

Share screenshots from these free tools via Telegram Bot:
- [Satvis](https://satvis.app) - Browser tracker
- [SkyLive](https://skylive.app) - 3D satellite view  
- [N2YO](https://www.n2yo.com/satellite/?s=13746) - WorldView tracking

---

## Configuration File

Edit `/home/cnx/satellite_monitor_config.json`:

```json
{
  "telegram_bot_token": "YOUR_TOKEN_HERE",
  "telegram_channel_username": "@your_channel_or_chat_id",
  "aoi_bounds": {
    "min_lat": 9.0,
    "max_lat": 21.0,
    "min_lon": 90.0,
    "max_lon": 105.0
  },
  "satellite_names": [
    "WORLDVIEW-1",
    "WORLDVIEW-2", 
    "WORLDVIEW-3",
    "WORLDVIEW-LEGI001",
    "WORLDVIEW-LEGI002"
  ]
}
```

---

## What You Get

✅ **Advance notice** when satellites pass over Thailand (5 min before)  
✅ **Telegram notifications** sent to your group/channel  
✅ **Free tool** - No Vantor subscription required for tracking  
⚠️ **Note**: Pass ≠ Imagery - Satellite must be in sunlight and mission priority allows imaging

---

## Next Steps After Overpass Alert

When you receive an alert:

1. Visit **hub.vantor.com** → Browse your Thailand AOI
2. Check for **recently acquired** imagery
3. Download or order if available (pricing applies)
4. Or check **Vivid Mosaic** basemaps for continuous updates

---

## Files Created

| File | Purpose |
|------|---------|
| `satellite_monitor_automator.py` | Python overpass tracker |
| `satellite_monitor_config.json` | Configuration |
| `setup_satellite_monitor.sh` | Setup automation script |
| `simple_monitor.sh` | Simple curl-based checker |
| `README_SAT_MON.md` | Documentation |

---

## Important Notes

1. **Vantor Hub Subscription** costs ~$10,000/year for full API access
2. **Free tracking** = Satellite pass predictions only (not actual imagery)
3. **Imagery availability** depends on mission priority, sun/sky conditions
4. **Direct sales engagement** required for pricing discussions

---

## Need Imagery Anyway?

Contact Vantor Sales:
- Email: `support@vantor.com`  
- Phone: `866.810.2297`
- Support: `gegdprosupport@vantor.com`

Or use **Open Data Program** for humanitarian/disaster response imagery (free).

---

**Ready to start?** Edit the config file with your Telegram credentials and run the monitor!
