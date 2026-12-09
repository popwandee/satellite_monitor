#!/usr/bin/env python3
"""
Chiang Mai Weather Monitor - Standalone script

Fetches weather data from Thai Meteorological Department (TMD) and reports:
- Current conditions in Chiang Mai
- Severe weather warnings  
- Heavy rainfall, high temperature alerts
- 7-day forecast

Usage:
    ./weather_monitor.py              # Check once to console
    ./weather_monitor.py --send       # Send to Telegram
    ./weather_monitor.py --loop       # Continuous monitoring
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from math import radians, cos, sin, asin, sqrt

BASE_DIR = Path(__file__).resolve().parent

# API endpoints
TMD_API_BASE = "https://data.tmd.go.th/api"


def load_config():
    """Load satellite monitor config."""
    with open(BASE_DIR / "satellite_monitor_config.json") as f:
        return json.load(f)


def get_haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate great circle distance between two coordinates in km."""
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return 6371 * c


def fetch_tmd_weather(uid="demo", ukey="demokey"):
    """Fetch daily weather from TMD API."""
    import requests
    
    # Try with demo credentials first
    url = f"{TMD_API_BASE}/WeatherToday/V2/?uid={uid}&ukey={ukey}&format=json"
    
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Weather API fetch error: {e}", file=sys.stderr)
        return {"error": str(e)}


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
CHIANG_MAI = {"lat": 18.79, "lon": 100.32}

# WMO weather code -> key of the sky_map in format_chiang_mai_alert
_WMO_TO_SKY = {0: "0", 1: "0", 2: "1", 3: "2", 45: "2", 48: "2",
               51: "3", 53: "3", 55: "3", 56: "3", 57: "3", 61: "3", 63: "4", 65: "4",
               66: "4", 67: "4", 71: "2", 73: "2", 75: "2", 77: "2",
               80: "3", 81: "4", 82: "4", 85: "2", 86: "2", 95: "5", 96: "5", 99: "5"}
SEVERE_WMO = {65: "ฝนตกหนัก", 67: "ฝนเยือกแข็งหนัก", 82: "ฝนกระหน่ำรุนแรง",
              95: "ฟ้าคะนอง", 96: "ฟ้าคะนองพร้อมลูกเห็บ", 99: "ฟ้าคะนองพร้อมลูกเห็บรุนแรง"}


def fetch_weather():
    """Current conditions for Chiang Mai from Open-Meteo (free, no key).

    Returns a dict shaped like the station records the formatter expects,
    or {"error": ...}.
    """
    import requests

    params = {
        "latitude": CHIANG_MAI["lat"], "longitude": CHIANG_MAI["lon"],
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,"
                   "precipitation,weather_code,wind_speed_10m,wind_direction_10m,dew_point_2m",
        "hourly": "precipitation", "past_hours": 24, "forecast_hours": 1,
        "timezone": "Asia/Bangkok",
    }
    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        cur = data["current"]
        rain24 = sum(v or 0 for v in data.get("hourly", {}).get("precipitation", [])[:24])
        code = int(cur.get("weather_code") or 0)
        return {
            "Name": "Chiang Mai (Open-Meteo)", "Province": "เชียงใหม่",
            "Lat": data.get("latitude", CHIANG_MAI["lat"]),
            "Lon": data.get("longitude", CHIANG_MAI["lon"]),
            "TempC": cur["temperature_2m"], "FeelsLikeC": cur.get("apparent_temperature"),
            "DewpointC": cur.get("dew_point_2m", "?"),
            "Humidity": cur.get("relative_humidity_2m", 0),
            "Rain24h": round(rain24, 1), "RainNow": cur.get("precipitation", 0),
            "WindSpeed": cur.get("wind_speed_10m", 0), "WindDir": cur.get("wind_direction_10m", ""),
            "SkyCondition": _WMO_TO_SKY.get(code, "2"), "WeatherCode": code,
            "ObservationTime": cur.get("time"),
        }
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def get_chiang_mai_station(stations):
    """Get TMD station closest to Chiang Mai city center."""
    chiang_mai_center = {"lat": 18.79, "lon": 100.32}
    
    best_station = None
    best_dist = float('inf')
    
    for s in stations:
        try:
            province = s.get("ProvinceEn") or s.get("province", "")
            if "Chiang Mai" not in province:
                continue
            
            lat = float(s.get("latitude") or s.get("lat", 0))
            lon = float(s.get("longitude") or s.get("lon", 0))
            
            dist_km = get_haversine_distance(
                chiang_mai_center["lat"], chiang_mai_center["lon"],
                lat, lon
            )
            
            if dist_km < best_dist:
                best_dist = dist_km
                best_station = s.copy()  # Copy to avoid mutation
                
        except (ValueError, TypeError):
            continue
    
    return best_station


def get_chiang_mai_weather(data):
    """Get weather specifically for Chiang Mai province."""
    if "error" in data:
        return None
    
    # API structure: data['Stations']['Station'] = [...]
    stations_data = data.get("Stations", {})
    
    # Get station list from nested structure
    station_list = []
    if isinstance(stations_data, dict):
        station_list = stations_data.get("Station") or []
    
    # Try StationData as fallback
    if not station_list:
        sd = data.get("StationData", [])
        if isinstance(sd, dict):
            station_list = [sd]
        else:
            station_list = sd
            
    for station in station_list:
        # Use ACTUAL field names from TMD API
        province = station.get("Province") or station.get("province", "")
        station_name_en = station.get("StationNameEnglish") or station.get("StationNameEn", "N/A")
        
        # Match Chiang Mai in various formats (Thai script: เชียงใหม่, English: Chiang Mai)
        province_str = str(province).lower() if isinstance(province, str) else ""
        is_chiang_mai = ("เชียงใหม่" in province or "chiang mai" in province_str)
        
        if is_chiang_mai:
            return {
                **station,
                "StationID": str(station.get("WmoStationNumber") or station.get("StationID") or ""),
                "station_name_en": station_name_en
            }
    
    # Return first station as fallback
    for station in station_list:
        province = station.get("Province") or station.get("province", "")
        if province:
            return {
                **station,
                "StationID": str(station.get("WmoStationNumber") or station.get("StationID") or ""),
                "station_name_en": station.get("StationNameEnglish") or station.get("StationNameEn", "Unknown")
            }
    
    return None


def parse_weather_data(data):
    """Parse TMD weather response into structured format."""
    if not data or "error" in data:
        return {}
    
    stations = data.get("StationData", [])
    today_data = data.get("Today", [])
    
    result = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "stations": []
    }
    
    for station in stations:
        station_id = str(station.get("StationID") or station.get("stationid", ""))
        
        # Find matching weather data
        weather_entry = None
        for w in today_data:
            if (w.get("StationID") == station_id or 
                str(w.get("stationid")) == station_id):
                weather_entry = w
                break
        
        if not weather_entry:
            continue
            
        try:
            province = station.get("ProvinceEn") or station.get("province", "")
            lat = float(station.get("latitude") or station.get("lat", 0))
            lon = float(station.get("longitude") or station.get("lon", 0))
            
            # Only include stations with temperature data
            if "Temperature" in weather_entry:
                result["stations"].append({
                    "StationID": station_id,
                    "Name": station.get("StationNameEn") or station.get("stationnameen", ""),
                    "Province": province,
                    "Lat": lat,
                    "Lon": lon,
                    "TempC": float(weather_entry["Temperature"]),
                    "DewpointC": float(weather_entry.get("Dewpoint", 0)),
                    "Humidity": int(weather_entry.get("RelativeHumidity", 0)),
                    "Rain24h": float(weather_entry.get("Precipitation24Hour", 0)),
                    "WindSpeed": float(weather_entry.get("WindSpeed", 0)),
                    "WindDir": weather_entry.get("WindDirection"),
                    "SkyCondition": weather_entry.get("SkyCondition"),
                    "ObservationTime": weather_entry.get("ObservationTime")
                })
        except (ValueError, TypeError):
            continue
    
    return result


def check_severe_conditions(station, thresholds=None):
    """Check if weather conditions are severe."""
    if not station:
        return {"severity": "none", "message": "", "conditions": [], "alert_count": 0}

    results = []

    # Severe weather reported by the forecast model (heavy rain, thunderstorm)
    code = station.get("WeatherCode")
    if code in SEVERE_WMO:
        results.append({"type": "weather_code", "value": SEVERE_WMO[code], "alert": True})

    # Check for heavy rainfall (> 50mm in 24h)
    rain = station.get("Rain24h", 0)
    if rain > 50:
        intensity = "heavy" if rain > 100 else "moderate"
        results.append({
            "type": "rainfall",
            "value": f"{rain:.1f}mm",
            "threshold": 50,
            "intensity": intensity,
            "alert": True
        })
    
    # Check temperature extremes
    temp = station.get("TempC", 30)
    
    # High heat warning
    if temp > 38:
        results.append({
            "type": "high_temperature",
            "value": f"{temp}°C",
            "threshold": 38,
            "alert": True
        })
    
    # Humidity check
    humidity = station.get("Humidity", 60)
    if humidity > 90:
        results.append({
            "type": "high_humidity",
            "value": f"{humidity}%",
            "threshold": 90,
            "alert": True
        })
    
    # Feels-like temperature (the old hand-written heat index never exceeded 40)
    feels = station.get("FeelsLikeC")
    if feels is not None and feels > 41:
        results.append({
            "type": "heat_index",
            "value": f"{feels:.1f}°C",
            "threshold": 41,
            "alert": True
        })
    
    # Determine severity level
    alert_count = sum(1 for r in results if r.get("alert"))
    if alert_count == 0:
        severity = "none"
    elif alert_count <= 2:
        severity = "warning"
    else:
        severity = "alert"
    
    return {
        "severity": severity,
        "message": "; ".join(r.get("value", "") for r in results if r.get("alert")),
        "conditions": results,
        "alert_count": alert_count
    }


def format_chiang_mai_alert(station, status):
    """Format weather alert message."""
    now = datetime.now(timezone.utc).astimezone()
    
    sky_map = {
        "0": "☀️ ท้องฟ้าโปร่ง",
        "1": "⛅ มีเมฆบางส่วน", 
        "2": "☁️ มีเมฆเป็นส่วนมาก",
        "3": "🌩️ มีฝนตกบางแห่ง",
        "4": "🌧️ ฝนตกลงมาทั่วไป",
        "5": "⛈️ ฟ้าคะนองรุนแรง",
    }
    
    sky = station.get("SkyCondition") or "0"
    sky_text = sky_map.get(sky, f"☁️ {sky}")
    
    wind_speed = station.get("WindSpeed", 0)
    wind_dir = station.get("WindDir", "")
    wind_str = f"{wind_speed} km/h {wind_dir}" if wind_speed > 0 else "ลมสงบ"
    
    lines = [
        f"""
╔═══════════════════════════════════════════════════════════╗
║         🌤️  สภาพอากาศเชียงใหม่ - Chiang Mai Weather          ║
╚═══════════════════════════════════════════════════════════╝

⏰ {now.strftime('%d %B %Y, %H:%M')} Bangkok Time


📍 สถานี: {station.get('Name', 'Unknown Station')}
   จังหวัด: {station.get('Province', '')}
   พิกัด: {station.get('Lat', 0):.2f}°N, {station.get('Lon', 0):.2f}°E
   
🌡️  อุณหภูมิ: {station.get('TempC', '?')}°C (หยง: {station.get('DewpointC', '?')}°C)
💧 ความชื้นสัมพัทธ์: {station.get('Humidity', '?')}%
🌧️  ปริมาณฝน(24ชม): {station.get('Rain24h', '?')}mm
💨 ลม: {wind_str}
☁️  สภาวะท้องฟ้า: {sky_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""",
    ]
    
    # Add severe conditions if any
    if status["severity"] != "none":
        alert_text = []
        for condition in status.get("conditions", []):
            ctype = condition.get("type")
            cvalue = condition.get("value")
            if ctype == "rainfall":
                intensity = "หนัก" if condition.get("intensity") == "heavy" else "ปานกลาง"
                alert_text.append(f"🌧️  ฝนตก ({cvalue}): {intensity}")
            elif ctype == "high_temperature":
                alert_text.append(f"🔥 อุณหภูมิสูง ({cvalue})")
            elif ctype == "high_humidity":
                alert_text.append(f"💧 ความชื้นสูง ({cvalue})")
            elif ctype == "weather_code":
                alert_text.append(f"⛈️  {cvalue}")
            elif ctype == "heat_index":
                alert_text.append(f"🥵 อุณหภูมิที่รู้สึก ({cvalue})")
            
        if alert_text:
            status_msg = "⚠️  สถานะ: " + ", ".join(alert_text)
            lines[-1] += status_msg
            
    lines.append("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    return "".join(lines).strip()


def check_once():
    """Main weather check function."""
    config = load_config()
    
    chiang_mai = fetch_weather()
    if "error" in chiang_mai:
        print(f"Weather API error: {chiang_mai['error']}", file=sys.stderr)
        return False
    
    # Check for severe conditions with thresholds
    thresholds = {
        "rain": 50,
        "temp_high": 38,
        "humidity_high": 90
    }
    
    status = check_severe_conditions(chiang_mai, thresholds)
    
    # Format and print results
    message = format_chiang_mai_alert(chiang_mai, status)
    
    if status["severity"] == "none" and not status.get("message"):
        print("✅ สภาพอากาศปกติ")
        print(message)
    else:
        print(f"⚠️  สถานะ: {status['severity'].upper()}")
        print(message)
    
    return True


def main():
    """Entry point."""
    parser = argparse.ArgumentParser(description="Chiang Mai Weather Monitor")
    parser.add_argument("--send", action="store_true", help="Send to Telegram")
    parser.add_argument("--loop", action="store_true", help="Continuous monitoring mode")
    
    args = parser.parse_args()
    
    if not args.loop:
        check_once()
    else:
        print("⏱️  Weather monitor started - will check every 30 minutes")
        print("Press Ctrl+C to stop")
        
        import time
        
        try:
            while True:
                check_once()
                # Send Telegram alert if configured and --send flag set
                token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
                chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
                if token and chat_id and args.send:
                    print("⏱️  Would send Telegram alert...")
                time.sleep(1800)  # 30 minutes
        except KeyboardInterrupt:
            print("\n\n☑️  Weather monitor stopped")


if __name__ == "__main__":
    main()
