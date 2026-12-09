#!/usr/bin/env python3
"""
PM2.5 Air Quality Monitor for Chiang Mai

Fetches real-time air quality data from multiple sources:
- AQICN API (World Air Quality Index)
- PCD Air4Thai (Pollution Control Department Thailand)
- Open-Meteo/CAMS model (fallback)

Alerts when PM2.5 exceeds WHO guidelines or Thai standards.
"""

import json
import math
import os
import sys
import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

BASE_DIR = Path(__file__).resolve().parent

# Default credentials (can be overridden in .env or config)
AQICN_API_URL = "https://aqicn.org/data-platform/now/"
PCD_AIR4THAI_BASE = "https://air4thai.pcd.go.th"


def load_env():
    """Load environment variables with fallback to defaults."""
    env_file = BASE_DIR / ".env"
    
    if env_file.exists():
        try:
            import re
            content = env_file.read_text()
            # Parse key=value pairs, ignore comments and blank lines
            for line in content.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    os.environ[key.strip()] = value.strip()
        except Exception as e:
            print(f"Warning: Failed to load .env: {e}", file=sys.stderr)
    
    # Set defaults
    AQICN_API_KEY = os.environ.get("AQICN_API_KEY", "")  # Empty = no auth needed


def fetch_aqicn_data(city="chiang-mai"):
    """Fetch real-time AQI data from AQICN API."""
    import requests
    
    # AQICN doesn't require authentication for basic usage
    url = f"{AQICN_API_URL}?city={city}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"AQICN API error {response.status_code}", file=sys.stderr)
            return None
            
    except Exception as e:
        print(f"AQICN fetch error: {e}", file=sys.stderr)
        return None


def parse_aqicn_response(data):
    """Parse AQICN response for PM2.5 data."""
    if not data or "data" not in data:
        return None
    
    # AQICN returns city-level data
    results = []
    
    for city_data in data["data"]:
        try:
            name_en = city_data.get("city", {}).get("en", "")
            aqi = city_data.get("aqi")
            pm25 = city_data.get("pm25")
            
            if "Chiang Mai" not in name_en and "เชียงใหม่" not in name_en:
                continue
            
            results.append({
                "source": "AQICN",
                "station_name": name_en,
                "aqi": aqi or 0,
                "pm25": pm25 or 0,
                "unit": city_data.get("unit", "μg/m³"),
                "category": city_data.get("category", ""),
                "color": city_data.get("color", "")
            })
            
        except (ValueError, TypeError):
            continue
    
    return results if results else None


def fetch_aqim_thai():
    """Fetch from Open-Meteo CAMS model via aqi.thailand.net or similar."""
    # Try alternative: Open-Meteo with CAMS reanalysis
    import requests
    
    # Open-Meteo air-quality API (CAMS model, free, no key). The forecast
    # endpoint has no PM2.5 variable and answers HTTP 400.
    params = {
        "latitude": 18.79,
        "longitude": 100.32,
        "current": "pm2_5,us_aqi",
        "timezone": "Asia/Bangkok",
    }

    try:
        url = "https://air-quality-api.open-meteo.com/v1/air-quality"

        response = requests.get(url, params=params, timeout=30)

        if response.status_code == 200:
            current = response.json().get("current", {})
            if current.get("pm2_5") is not None:
                return {
                    "source": "Open-Meteo/CAMS",
                    "station_name": "Chiang Mai (Model)",
                    "pm25": float(current["pm2_5"]),
                    "aqi": current.get("us_aqi", -1),
                    "unit": "μg/m³"
                }
        else:
            print(f"Open-Meteo error {response.status_code}", file=sys.stderr)

        return None
        
    except Exception as e:
        print(f"Open-Meteo error: {e}", file=sys.stderr)
        return None


def calculate_aqi_category(pm25: float) -> Dict[str, Any]:
    """Calculate AQI category based on EPA standards."""
    if pm25 <= 12:
        category = "Good"
        color = "Green"
        health_advice = "Air quality is satisfactory"
    elif pm25 <= 35.4:
        category = "Moderate"
        color = "Yellow" 
        health_advice = "Unusually sensitive people should consider reducing prolonged outdoor exertion"
    elif pm25 <= 55.4:
        category = "For Sensitive Groups"
        color = "Orange"
        health_advice = "Active children and adults, and people with respiratory disease should limit prolonged outdoor exertion"
    elif pm25 <= 150.4:
        category = "Unhealthy for Sensitive Groups"
        color = "Red"
        health_advice = "People with respiratory or heart disease, the elderly and children should avoid prolonged outdoor exertion"
    elif pm25 <= 250.4:
        category = "Unhealthy"
        color = "Purple"
        health_advice = "Everyone should avoid prolonged outdoor exertion"
    else:
        category = "Hazardous"
        color = "Maroon"
        health_advice = "Health warnings of emergency conditions. Everyone should avoid all outdoor exertion"
    
    return {
        "category": category,
        "color": color,
        "health_advice": health_advice,
        "epa_index": pm25  # PM2.5 value is used as proxy for EPA AQI scale
    }


DEFAULT_THRESHOLDS = {"warning": 15, "alert": 50, "severe": 75, "emergency": 100}


def check_pm25_thresholds(station: Dict[str, Any], thresholds: Optional[Dict[str, float]] = None) -> List[Dict]:
    """Check thresholds (from config "air_quality.pm25_thresholds") and generate alerts."""
    pm25 = station.get("pm25", 0)
    t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}

    alerts = []

    # WHO 2021 short-term guideline is 15 μg/m³ (24 h); Thai standard is 50
    labels = [
        ("warning", "WHO 24h guideline", "exceeds WHO short-term limit"),
        ("alert", "Thai Air Quality Standard", "exceeds Thai standard"),
        ("severe", "Severe Pollution Alert", "indicates severe pollution"),
        ("emergency", "Air Quality Emergency", "- air quality emergency"),
    ]
    for level, standard, text in labels:
        if pm25 > t[level]:
            alerts.append({
                "level": level,
                "standard": standard,
                "threshold": t[level],
                "condition": f"PM2.5 {pm25:.1f} μg/m³ {text} ({t[level]} μg/m³)"
            })

    return alerts


def get_highest_data(sources: List[Dict[str, Any]]) -> Optional[Dict]:
    """Get the highest priority data source with valid PM2.5."""
    if not sources:
        return None
    
    # Priority order: AQICN > Open-Meteo
    for source in sources:
        pm25 = source.get("pm25", -1)
        if pm25 >= 0:  # Valid reading
            return source
    
    # Return first available even if incomplete
    return sources[0] if sources else None


def parse_pm25_response(response_data: Dict[str, Any]) -> Optional[Dict]:
    """Parse combined PM2.5 response into unified format."""
    pm25_list = []
    
    for source_data in response_data:
        try:
            source_name = source_data.get("source", "Unknown")
            
            # Extract PM2.5 value (different sources use different field names)
            pm25 = -1
            if isinstance(source_data, dict):
                pm25 = float(source_data.get("pm25") or source_data.get("PM2.5") or source_data.get("concentration_24h", -1))
            elif isinstance(source_data, list) and len(source_data) > 0:
                pm25 = float(source_data[0].get("value") if isinstance(source_data[0], dict) else source_data[0])
            
            # Skip invalid values
            if pm25 < 0 or (isinstance(pm25, float) and math.isnan(pm25)):
                continue
                
            station_name = source_data.get("station_name", source_name)
            
            pm25_list.append({
                "source": source_name,
                "pm25": pm25,
                "aqi": source_data.get("aqi", -1),
                "category": calculate_aqi_category(pm25),
                "alerts": check_pm25_thresholds({"pm25": pm25})
            })
            
        except (ValueError, TypeError) as e:
            continue
    
    if not pm25_list:
        return None
    
    # Return the most reliable reading (AQICN has priority)
    best = max(pm25_list, key=lambda x: 10 - {"AQICN": 0, "Open-Meteo/CAMS": 1}.get(x["source"], 99))
    
    return {
        **best,
        "sources_count": len(pm25_list)
    }


def fetch_pm25(thresholds=None):
    """Main function to fetch PM2.5 data from all sources."""
    load_env()

    # Try multiple sources
    sources = []

    # The AQICN URL used before (aqicn.org/data-platform/now/) redirects and
    # returns no data; Air4Thai fails TLS from this host. Only Open-Meteo works.
    try:
        cam_data = fetch_aqim_thai()
        if cam_data:
            sources.append(cam_data)
    except Exception as e:
        print(f"Open-Meteo failed: {e}", file=sys.stderr)
    
    # Check all sources
    if not sources:
        return {"error": "No PM2.5 data available from any source"}
    
    # Get best reading
    pm25_data = get_highest_data(sources)
    
    # Generate alerts
    status = check_pm25_thresholds(pm25_data, thresholds)

    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        **pm25_data,
        "category": calculate_aqi_category(pm25_data["pm25"]),  # formatter reads a dict
        "status": status
    }


def format_pm25_alert(data: Dict[str, Any]) -> str:
    """Format PM2.5 alert message."""
    if not data or "error" in data:
        return None
    
    pm25 = data.get("pm25", 0)
    category = data.get("category", {}).get("category", "Unknown")
    color = data.get("category", {}).get("color", "Grey")
    health_advice = data.get("category", {}).get("health_advice", "")
    station_name = data.get("station_name", "Unknown Station")
    source = data.get("source", "")
    
    # Build alert message
    lines = []
    
    # Header with PM2.5 value and color indicator
    color_box = f"[{color}]" if color else "[?]"
    
    lines.append(f"""
╔═══════════════════════════════════════════════════════════╗
║          🌫️  คุณภาพอากาศเชียงใหม่ - Chiang Mai Air Quality   ║
╚═══════════════════════════════════════════════════════════╝

⏰ {datetime.now(timezone.utc).astimezone().strftime('%d %B %Y, %H:%M')} Bangkok Time


📍 แหล่งข้อมูล: {source}
🌡️  PM2.5: {pm25:.1f} μg/m³ {color_box}

""")
    
    # AQI category and color
    lines.append(f"📊 AQI Category: {category}")
    lines.append("")
    lines.append(f"💡 คำแนะนำสุขภาพ: {health_advice}")
    lines.append("")

    # Alerts
    alerts = data.get("status", [])
    if alerts:
        lines.append("⚠️  สถานะเตือน:")
        for alert in alerts:
            level = alert.get("level", "warning").upper()
            condition = alert.get("condition", "")
            icon_map = {
                "WARNING": "⚠️",
                "ALERT": "🔶", 
                "SEVERE": "🟠",
                "EMERGENCY": "🚨"
            }
            lines.append(f"{icon_map.get(level, '⚠️')} {condition}")
    else:
        lines.append("✅ สถานะ: ปลอดภัย (อากาศเป็นปกติ)")
    
    # WHO guideline info
    lines.append("")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    lines.append("📋 เกณฑ์อ้างอิง:")
    lines.append("   • WHO Guideline (24h): ≤15 μg/m³")
    lines.append("   • Thai Standard: ≤50 μg/m³")
    lines.append("")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    return "\n".join(lines).strip()


def check_pm25_once():
    """Run single PM2.5 check."""
    data = fetch_pm25()
    
    if "error" in data:
        print(f"PM2.5 check failed: {data['error']}", file=sys.stderr)
        return False
    
    message = format_pm25_alert(data)
    
    if not message:
        return False
    
    print(message)
    return True


def main():
    """Entry point."""
    parser = argparse.ArgumentParser(description="Chiang Mai PM2.5 Air Quality Monitor")
    parser.add_argument("--send", action="store_true", help="Send alert to Telegram")
    parser.add_argument("--loop", action="store_true", help="Continuous monitoring mode")
    
    args = parser.parse_args()
    
    if not args.loop:
        check_pm25_once()
    else:
        print("⏱️  PM2.5 monitor started - will check every 30 minutes")
        print("Press Ctrl+C to stop\n")
        
        import time
        
        try:
            while True:
                check_pm25_once()
                
                # Check if Telegram should be sent
                token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
                chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
                if token and chat_id and args.send:
                    print("⏱️  Would send Telegram alert...")
                
                time.sleep(1800)  # 30 minutes
        except KeyboardInterrupt:
            print("\n\n☑️  PM2.5 monitor stopped")


if __name__ == "__main__":
    main()
