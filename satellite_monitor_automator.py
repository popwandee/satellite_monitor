#!/usr/bin/env python3
"""
Satellite Overpass Monitor for Thailand AOI
==========================================
Automatically detects when Vantor/WorldView satellites pass over Thailand and neighbors,
then sends notifications to Telegram channel.

AOI Coverage: Thailand + Neighboring countries
- Latitude: 9°N to 21°N
- Longitude: 90°E to 105°E

Sends alerts via Telegram Bot API when satellites pass overhead.
"""

import json
import time
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import requests
import sgp4
from satellite import SatelliteManager  # pip install satellite


# Configuration
CONFIG = {
    "telegram_bot_token": "YOUR_TELEGRAM_BOT_TOKEN_HERE",  # Get from @BotFather
    "telegram_channel_username": "@your_telegram_channel_name",  # Replace with your channel
    "aoi_bounds": {
        "min_lat": 9.0,  # Southern Thailand border (Andaman Sea)
        "max_lat": 21.0,  # Northern Thailand
        "min_lon": 90.0,  # Western neighbor
        "max_lon": 105.0,  # Eastern neighbor
    },
    "satellite_names": [
        "WORLDVIEW-1", "WORLDVIEW-2", "WORLDVIEW-3", 
        "WORLDVIEW-4", "WORLDVIEW-LEGI001", "WORLDVIEW-LEGI002", 
        "WORLDVIEW-LEGI003", "WORLDVIEW-LEGI004",
    ],  # Common WorldView satellite designators
    "notification_delay_minutes": 5,  # Notify N minutes before overpass
}


class SatelliteOverpassMonitor:
    """Monitors satellite overpasses and sends Telegram notifications."""
    
    def __init__(self, config_path=None):
        if config_path:
            with open(config_path) as f:
                CONFIG.update(json.load(f))
        
        self.bot_token = CONFIG["telegram_bot_token"]
        self.channel_username = CONFIG["telegram_channel_username"]
        self.aoi = CONFIG["aoi_bounds"]
        self.satellite_names = CONFIG["satellite_names"]
        
        # Initialize SGP4 propagator
        try:
            sgp4.initialize()
            print("✓ SGP4 initialized")
        except Exception as e:
            print(f"✗ Failed to initialize SGP4: {e}")
            self.sgp4_loaded = False
        else:
            self.sgp4_loaded = True
        
        # Telegram headers
        self.headers = {"Authorization": f"Bot {self.bot_token}"}
        
        # Setup logging
        logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    
    def get_satellite_position(self, sat_name, epoch):
        """
        Get satellite position at a given UTC epoch.
        Returns latitude/longitude or None if not found.
        """
        if not self.sgp4_loaded:
            return None
        
        try:
            # Parse TLE from CelesTrak (or cache locally)
            # Using satellite package to fetch latest TLEs
            sat = SatelliteManager.get_satellite(sat_name)
            
            if sat is None:
                logging.warning(f"Satellite {sat_name} not found in TLE database")
                return None
            
            # Compute position using SGP4
            pos, vel = sgp4.propagate(sat.two_line_element_set.two_line_numbers(), epoch)
            
            lat = round(pos[0], 4)
            lon = round(pos[1], 4)
            alt = round(pos[2] / 1000, 1)  # Convert km to miles then approximate
            
            return {"lat": lat, "lon": lon, "alt_km": alt}
            
        except Exception as e:
            logging.error(f"Error computing position for {sat_name}: {e}")
            return None
    
    def is_over_aoi(self, lat, lon):
        """Check if satellite is within AOI bounds."""
        return (self.aoi["min_lat"] <= lat <= self.aoi["max_lat"] and
                self.aoi["min_lon"] <= lon <= self.aoi["max_lon"])
    
    def calculate_overpass_time(self, sat_name):
        """
        Find next overpass time for a satellite over AOI center.
        Uses approximation based on orbital period and ascending node.
        """
        try:
            from satellite import SatelliteManager
            
            # Get satellite TLE
            sat = SatelliteManager.get_satellite(sat_name)
            if sat is None:
                return None
            
            tle = sat.two_line_element_set.two_line_numbers()
            
            # Current time in Julian Date
            epoch_julian = datetime.now(timezone.utc).to_pydatetime().replace(tzinfo=None) / 86400.0
            
            # Get current position to determine overpass timing
            tle_index = (tle[0] - 1) * 2
            
            while True:
                epoch = epoch_julian
                pos, vel = sgp4.propagate(tle, epoch)
                
                lat, lon = pos[0], pos[1]
                
                # Check if satellite crosses AOI latitude range
                if self.aoi["min_lat"] <= lat <= self.aoi["max_lat"]:
                    # Found a time when satellite is at correct latitude
                    return datetime.fromtimestamp(epoch * 86400, tz=timezone.utc)
                
                epoch_julian += 1/24  # Advance by one day
                
        except Exception as e:
            logging.error(f"Error calculating overpass for {sat_name}: {e}")
        
        return None
    
    def format_notification(self, sat_name, lat, lon, timestamp):
        """Format the notification message."""
        msg = f"""🛰️ *Satellite Overpass Alert*

🗺️ Satellite: {sat_name}
⏰ Time: {timestamp.strftime('%H:%M:%S')} UTC ({(timestamp + timezone.timedelta(hours=7)).strftime('%H:%M:%S') + ' (GMT+7)'}")
📍 Latitude: {lat:.4f}°N
📍 Longitude: {lon:.4f}°E
🚀 Coverage: Near your Thailand AOI!

---
WorldView / Vantor imagery may be acquired during this overpass.
Visit https://hub.vantor.com to check for new imagery after acquisition."""
        
        return msg
    
    def send_telegram_message(self, message):
        """Send formatted message to Telegram channel."""
        try:
            url = "https://api.telegram.org/bot{}/sendMessage".format(
                self.bot_token.replace("YOUR_TELEGRAM_BOT_TOKEN_HERE", "")[:6]
            )
            
            # Extract actual token from CONFIG
            actual_token = self.bot_token
            
            if actual_token == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
                logging.error("Telegram bot token not configured!")
                return False
            
            response = requests.post(
                f"https://api.telegram.org/bot{actual_token}/sendMessage",
                headers=self.headers,
                json={
                    "chat_id": self.channel_username,
                    "text": message.replace("*", "\\*").replace("_", "\\_"),  # Escape markdown
                    "parse_mode": "Markdown"
                }
            )
            
            if response.status_code == 200:
                return True
            else:
                logging.error(f"Telegram API error: {response.text}")
                return False
                
        except Exception as e:
            logging.error(f"Failed to send Telegram message: {e}")
            return False
    
    def check_satellites(self):
        """Main monitoring loop - check all tracked satellites."""
        now_utc = datetime.now(timezone.utc)
        
        for sat_name in self.satellite_names:
            try:
                pos = self.get_satellite_position(sat_name, now_utc.timestamp())
                
                if pos and self.is_over_aoi(pos["lat"], pos["lon"]):
                    msg = self.format_notification(sat_name, pos["lat"], pos["lon"], now_utc)
                    
                    # Send notification (rate-limited: 3 messages per second to Telegram)
                    time.sleep(1)
                    self.send_telegram_message(msg)
                    
                    logging.info(f"✓ Sent alert for {sat_name} at ({pos['lat']:.4f}, {pos['lon']:.4f})")
                
            except Exception as e:
                logging.warning(f"Error checking {sat_name}: {e}")
        
        # Wait 5 minutes before next check (satellites move ~2-3 km/min in LEO)
        time.sleep(300)


def main():
    """Main entry point."""
    config_path = "/home/cnx/satellite_monitor_config.json" if __name__ == "__main__" else None
    
    try:
        monitor = SatelliteOverpassMonitor(config_path)
        
        print("=" * 60)
        print("Satellite Overpass Monitor for Thailand AOI")
        print("=" * 60)
        print(f"AOI Bounds: {monitor.aoi['min_lat']}°N to {monitor.aoi['max_lat']}°N, "
              f"{monitor.aoi['min_lon']}°E to {monitor.aoi['max_lon']}°E")
        print(f"Tracked Satellites: {len(monitor.satellite_names)}")
        print("=" * 60)
        
        # Initial check
        monitor.check_satellites()
        
        print("\nMonitor complete.")
        print("For continuous monitoring, run: python satellite_monitor_automator.py &")
        
    except KeyboardInterrupt:
        print("\nStopping monitor...")
    except Exception as e:
        print(f"\nError running monitor: {e}")


if __name__ == "__main__":
    main()
