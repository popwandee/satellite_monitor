#!/bin/bash
# Simple satellite overpass monitor for Thailand AOI
# Runs every minute, checks when Vantor/WorldView satellites pass overhead

ENV_FILE="$(dirname "$0")/.env"
[ -f "$ENV_FILE" ] && { set -a; . "$ENV_FILE"; set +a; }

BOT_TOKEN="${TELEGRAM_BOT_TOKEN:-}"
CHANNEL_ID="${TELEGRAM_CHAT_ID:-}"

# AOI bounds: Thailand + neighbors
LAT_MIN=9.0
LAT_MAX=21.0  
LON_MIN=90.0
LON_MAX=105.0

check_overpasses() {
    # Simple approach: ping Vantor Hub to check for recent imagery
    # This provides an alternative if satellite TLE tracking is complex
    
    echo "Checking Vantor Hub for Thailand area imagery..."
    
    # Try to query Maxar/Vantor Discovery API with Thailand bbox
    RESPONSE=$(curl -s "https://api.maxar.com/discovery/v1/search" \
        -H "Accept: application/geojson+json" \
        "bbox=${LON_MIN},${LAT_MIN},${LON_MAX},21&limit=5" 2>/dev/null || true)
    
    if [[ "$RESPONSE" == *"data"* ]]; then
        echo "✓ Found recent imagery in AOI!"
        # You can parse and notify here
    fi
    
    echo ""
}

# Send Telegram notification test
send_test() {
    if [[ -n "$BOT_TOKEN" ]]; then
        curl -s -X POST "https://api.telegram.org/bot$BOT_TOKEN/sendMessage" \
            -d "chat_id=$CHANNEL_ID" \
            -d "text=🛰️ *Satellite Monitor Active*" \
            -d "parse_mode=Markdown" >/dev/null 2>&1
    fi
}

# Check every minute
while true; do
    check_overpasses
    sleep 60
done
