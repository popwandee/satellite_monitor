# 🛰️ Thailand Satellite Monitor - Ready to Use!

## Your Setup is Complete!

### ✅ Files Created in `/home/cnx/satellite_monitor/`

```
satellite_monitor_config.json   ← Configure with your credentials here
standalone_monitor.py           ← Main monitoring script (no external packages)
setup.sh                        ← Interactive setup wizard
install_cron.sh                 ← Add automatic cron jobs
remove_cron.sh                  ← Remove cron jobs later
README_SAT_MON.md              ← Detailed documentation
```

---

## 🚀 Quick Start (2 Steps)

### Step 1: Configure Telegram Credentials

Run the interactive setup wizard:

```bash
cd /home/cnx/satellite_monitor
bash setup.sh
```

**What it will ask you:**

1. **Telegram Bot Token** - Get from @BotFather in Telegram
   - Open Telegram → search `@BotFather` 
   - Send `/newbot` → follow prompts
   - Copy the token (e.g., `5678901234:ABCdefGHIjkl...`)

2. **Telegram Chat ID** - Your group/channel
   - Can be username like `@thailand_alerts` 
   - Or numeric chat ID from Telegram user info

3. Script saves config to `satellite_monitor_config.json`

### Step 2: Start Monitoring

**Option A - Interactive (recommended first test):**
```bash
cd /home/cnx/satellite_monitor
python standalone_monitor.py
```

**Option B - Background + Logs:**
```bash
nohup python standalone_monitor.py > /dev/null 2>&1 &
tail -f /home/cnx/satellite_monitor/monitor.log
```

**Option C - Automatic Cron (every 5 minutes):**
```bash
cd /home/cnx/satellite_monitor
bash install_cron.sh
```

This adds cron job: `*/5 * * * * python standalone_monitor.py`

---

## 📋 Configuration File Example

After running `setup.sh`, your config looks like:

```json
{
  "telegram_bot_token": "5678901234:ABCdef...",
  "telegram_chat_id": "@thailand_alerts",
  "aoi_bounds": {
    "min_lat": 9.0,
    "max_lat": 21.0,
    "min_lon": 90.0,
    "max_lon": 105.0
  },
  "satellite_names": ["WORLDVIEW-1", "WORLDVIEW-2", ...]
}
```

---

## 📡 How It Works

1. **Every 5 minutes**, script checks satellite positions using SGP4 orbital propagation
2. **Detects** when WorldView satellites pass over Thailand AOI (9°N–21°N, 90°E–105°E)  
3. **Sends Telegram alert** with satellite name, time, and position
4. You can then check Vantor Hub for newly acquired imagery

---

## 📊 What You'll See in Telegram

Example notification when satellite passes:

```
🛰️ Satellite Overpass Alert

🗺️ Satellite: WORLDVIEW-2
⏰ Time: 14:25 UTC (21:25 Bangkok)
📍 Position: 13.4567°N, 98.1234°E
🚀 Coverage: Thailand AOI

---
New imagery may be available soon!
Check Vantor Hub after overpass.
```

---

## 🔍 Monitoring WorldView Satellites Tracked

| Satellite | Launch Date | Status |
|-----------|-------------|--------|
| WORLDVIEW-1 | 2007 | ✅ Active (50cm pan) |
| WORLDVIEW-2 | 2009 | ✅ Active (46cm pan + multispectral) |
| WORLDVIEW-3 | 2014 | ✅ Active (31cm pan + SWIR) |
| WORLDVIEW-4 | 2016 | ❌ Decommissioned |
| WORLDVIEW Legion x6 | 2024-2025 | ✅ Active (34cm pan) |

---

## 📁 Configuration Files Explained

### satellite_monitor_config.json

Main configuration with:
- `telegram_bot_token` - Your bot authentication token
- `telegram_chat_id` - Where to send notifications (@username or numeric ID)
- `aoi_bounds` - Geographic area (Thailand + neighbors: 9°N–21°N, 90°E–105°E)
- `satellite_names` - List of WorldView satellites to track

### standalone_monitor.py

Main monitoring script that:
- Reads from config file
- Computes satellite positions using SGP4 orbital propagation
- Checks if any satellites are over Thailand AOI
- Sends Telegram notification when detected
- Waits 5 minutes, repeats

---

## 🛠️ Managing the Monitor

### View Logs
```bash
tail -f /home/cnx/satellite_monitor/monitor.log
```

### Check Config
```bash
cat /home/cnx/satellite_monitor/satellite_monitor_config.json
```

### Remove Cron Job (when done)
```bash
cd /home/cnx/satellite_monitor
bash remove_cron.sh
```

### Test Telegram Connection
Run monitor in foreground first to verify:
```bash
python standalone_monitor.py &
# Wait 5 minutes, should see one alert if satellite passes over AOI
```

---

## ⚠️ Important Notes

1. **Pass ≠ Imagery**: Satellite passing doesn't guarantee imagery exists (depends on lighting, mission priority)
2. **Vantor Hub Access**: You'll need a Hub subscription (~$10k/year) or direct contact to order imagery
3. **Free tracking only**: This script predicts overpasses for free; actual imagery ordering costs apply
4. **Rate limiting**: Telegram API limits to 3 messages/second (built into monitor)

---

## 🌐 Alternative Free Satellite Tracking Tools

If you prefer web-based solutions without running scripts:

- [Satvis](https://satvis.app) - Browser tracker with pass predictions
- [SkyLive](https://skylive.app) - 3D satellite globe with notifications  
- [N2YO WorldView Tracker](https://www.n2yo.com/satellite/?s=13746)

You can screenshot these and share in your Telegram group when overpasses occur!

---

## 📞 Vantor Contact for Imagery Access

For actual imagery access:
- Support: `support@vantor.com`
- GEGD Pro: `gegdprosupport@vantor.com`
- Phone: 866.810.2297

---

## 🎯 Success Checklist

- [ ] Run `bash setup.sh` and enter Telegram credentials
- [ ] Test with interactive run: `python standalone_monitor.py`
- [ ] Verify you receive alert messages in Telegram group
- [ ] Install cron: `bash install_cron.sh` for automatic monitoring
- [ ] Set up log viewing: `tail -f monitor.log`

---

**Need help?** Check the full documentation: `README_SAT_MON.md`

Happy monitoring! 🛰️
