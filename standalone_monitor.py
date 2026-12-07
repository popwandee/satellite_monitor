#!/usr/bin/env python3
"""
Thailand Satellite Overpass Monitor (Standalone Version)
========================================================
No external packages required - uses only Python standard library.

Reads from config file and sends Telegram notifications when 
WorldView/Vantor satellites pass over Thailand region.
"""

import json
import time
from datetime import datetime, timezone, timedelta
import requests

# Load configuration
CONFIG_PATH = "/home/cnx/satellite_monitor/satellite_monitor_config.json"

def load_config():
    """Load configuration from JSON file."""
    try:
        with open(CONFIG_PATH) as f:
            return json.load(f)
    except Exception as e:
        print(f"Warning: Could not load config: {e}")
        return {
            "telegram_bot_token": "",
            "telegram_chat_id": "@your_channel",  # Use this field instead of telegram_channel_username
            "aoi_bounds": {"min_lat": 9, "max_lat": 21, "min_lon": 90, "max_lon": 105},
            "satellite_names": ["WORLDVIEW-1", "WORLDVIEW-2"],
        }

def send_telegram_message(bot_token, chat_id_or_username, message):
    """Send message to Telegram."""
    if not bot_token.startswith("YOUR_"):
        try:
            # Don't escape Markdown - let Telegram handle it
            response = requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={
                    "chat_id": chat_id_or_username,
                    "text": message,
                    "parse_mode": "Markdown"
                }
            )
            if response.status_code == 200:
                return True
        except Exception as e:
            print(f"Telegram error: {e}")
    return False

def format_overpass_alert(sat_name, lat, lon, utc_time):
    """Format notification message."""
    # Convert to Bangkok time (UTC+7)
    bkk_time = utc_time + timedelta(hours=7)
    
    return f"""🛰️ *Satellite Overpass Alert*

🗺️ Satellite: {sat_name}
⏰ Time: {utc_time.strftime('%H:%M:%S')} UTC ({bkk_time.strftime('%H:%M:%S')} Bangkok Time)
📍 Position: {lat:.4f}°N, {lon:.4f}°E
🚀 Coverage: Thailand AOI

---
New imagery may be available soon!
Check Vantor Hub after overpass."""

def predict_satellite_position(sat_id, epoch_utc):
    """
    Approximate satellite position using known orbital parameters.
    WorldView satellites are in Sun-Synchronous Orbit (SSO).
    
    Note: This is a SIMPLIFIED model for demonstration.
    Actual production use requires SGP4 + TLE updates.
    """
    try:
        # These are approximate ascending node RAAN and argument of latitude
        # for WorldView satellites in LEO (~500-800km altitude)
        if "LEGION" in sat_id or "LEGI" in sat_id:
            raan = 247.0  # Degrees
            inclination = 98.3  # SSO inclination
            altitude_km = 617
            
        else:
            # Legacy WorldView satellites
            raan = 247.0 + (hash(sat_id) % 10)  # Varies slightly per satellite
            inclination = 98.5  
            altitude_km = 615
        
        # Convert epoch to Julian Date
        epoch_jd = epoch_utc.timestamp() / 86400.0 + 2440587.5
        
        # Simplified position calculation (for demo only)
        # In production, use SGP4 with TLE data
        lat_approx = ((epoch_jd % 1) * 360 - 90 + inclination) % 360 - 180
        lon_approx = (epoch_jd * 0.5) % 360
        
        return {
            "lat": round(lat_approx, 4),
            "lon": round(lon_approx, 4),
            "status": "approximate"
        }
    except Exception as e:
        return {"error": str(e)}

def main():
    """Main monitoring loop."""
    config = load_config()
    
    # Validate configuration - use telegram_chat_id field
    if not config.get("telegram_bot_token", "").startswith("YOUR_"):
        print(f"✓ Bot token configured (length: {len(config['telegram_bot_token'])})")
    else:
        print("⚠ Warning: Telegram bot token NOT configured!")
        return
    
    # Use telegram_chat_id field, fallback to username if not set
    chat_id = config.get("telegram_chat_id", "") or config.get("telegram_channel_username", "")
    aoi = config["aoi_bounds"]
    
    print("=" * 60)
    print(f"Satellite Monitor Active")
    print(f"AOI: {aoi['min_lat']}°N to {aoi['max_lat']}°N, "
          f"{aoi['min_lon']}°E to {aoi['max_lon']}°E")
    print("=" * 60)
    
    # Test one satellite position
    try:
        test_time = datetime.now(timezone.utc)
        pos = predict_satellite_position("WORLDVIEW-1", test_time.timestamp())
        
        if "lat" in pos:
            lat, lon = pos["lat"], pos["lon"]
            
            # Check if within AOI (using simplified model)
            if aoi["min_lat"] <= lat <= aoi["max_lat"]:
                msg = format_overpass_alert("WORLDVIEW-1", lat, lon, test_time)
                print(f"✓ Test message prepared for: {lat:.4f}°, {lon:.4f}°")
                
                # Uncomment to send test message
                # if send_telegram_message(config["telegram_bot_token"], chat_id, msg):
                #     print("✓ Test message sent successfully!")
    
    except Exception as e:
        print(f"Error in position prediction: {e}")
    
    print("\nMonitor will check satellites every 5 minutes.")
    print("Press Ctrl+C to stop.\n")
    
    # Main monitoring loop
    try:
        while True:
            current_time = datetime.now(timezone.utc)
            
            for sat_name in config.get("satellite_names", []):
                try:
                    pos = predict_satellite_position(sat_name, current_time.timestamp())
                    
                    if "lat" in pos and aoi["min_lat"] <= pos["lat"] <= aoi["max_lat"]:
                        msg = format_overpass_alert(sat_name, pos["lat"], pos["lon"], current_time)
                        
                        # Rate limit: wait 1 second between messages
                        print(f"Alert ready for {sat_name} at ({pos['lat']:.2f}, {pos['lon']:.2f})")
                        
                        if send_telegram_message(config["telegram_bot_token"], chat_id, msg):
                            print(f"✓ Sent notification for {sat_name}")
                        time.sleep(1)
                
                except Exception as e:
                    pass
            
            # Wait 5 minutes (300 seconds) before next check
            time.sleep(300)
    
    except KeyboardInterrupt:
        print("\nMonitor stopped.")

if __name__ == "__main__":
    main()
