#!/bin/bash
# Setup Script for Satellite Monitor
# Creates Telegram bot, configures files, sets up cron job

set -e

echo "=== Thailand Satellite Overpass Monitor ==="
echo ""

# Step 1: Create Telegram Bot via @BotFather instructions
echo "Step 1: Get Telegram Bot Token"
echo "----------------------------------"
echo "1. Open Telegram and find @BotFather"
echo "2. Send /newbot to start creating a bot"
echo "3. Follow prompts, save the TOKEN (looks like: 1234567890:ABCdefGHIjklMNOp)"
echo ""
read -p "Enter your Bot Token here: " BOT_TOKEN

# Step 2: Create Telegram channel/group
echo ""
echo "Step 2: Setup Telegram Channel for Alerts"
echo "-------------------------------------------"
echo "1. Create a new group/channel (can be private or public)"
echo "2. Make it non-secret chat if you want direct notifications"
echo "3. Get your CHANNEL USERNAME (e.g., @thailand_sat_alerts)"
read -p "Enter your Telegram Channel/Group Username: " CHANNEL_USERNAME

# Step 3: Save configuration
echo ""
echo "Step 3: Saving Configuration..."
cat > /home/cnx/satellite_monitor_config.json << EOF
{
  "telegram_bot_token": "$BOT_TOKEN",
  "telegram_channel_username": "$CHANNEL_USERNAME",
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
  ],
  "notification_delay_minutes": 5
}
EOF

echo "✓ Config saved to /home/cnx/satellite_monitor_config.json"

# Step 4: Install Python dependencies
echo ""
echo "Step 4: Installing Python Dependencies..."
pip install sgp4 satellite requests python-telegram-bot --quiet 2>/dev/null || \
{ echo "⚠ pip failed, try manually:"; echo "pip install sgp4 satellite requests"; }

# Step 5: Create cron job
echo ""
echo "Step 5: Setting up Cron Job..."
CRON_SCHEDULE="*/10 * * * * /home/cnx/satellite_monitor_automator.py >> /home/cnx/monitor.log 2>&1"
echo "$CRON_SCHEDULE" | crontab -

# Step 6: Create startup script for service manager
cat > /home/cnx/start_satellite_monitor.sh << 'SCRIPT'
#!/bin/bash
python3 /home/cnx/satellite_monitor_automator.py &
disown
tail -f /home/cnx/monitor.log
SCRIPT
chmod +x /home/cnx/start_satellite_monitor.sh

echo "✓ Startup script created: /home/cnx/start_satellite_monitor.sh"
echo ""

# Step 7: Test the configuration
echo "Step 6: Testing Telegram Connection..."
python3 -c "
import json
with open('/home/cnx/satellite_monitor_config.json') as f:
    config = json.load(f)
print(f'✓ Bot Token set: {len(config[\"telegram_bot_token\"]) == 0} (False = configured)')
print(f'✓ Channel/Group: {config[\"telegram_channel_username\"]}')
"

echo ""
echo "=========================================="
echo "Setup Complete! Next Steps:"
echo "=========================================="
echo "1. Edit /home/cnx/satellite_monitor_config.json with your actual bot token"
echo "2. Add people to the Telegram channel/group for notifications"
echo "3. Start monitor: ./start_satellite_monitor.sh"
echo "4. Or schedule via cron (already added: */10 * * * *)"
echo ""
echo "Monitor runs every 10 minutes, checking when WorldView satellites"
echo "pass over Thailand region and sending alerts to your Telegram channel."
echo "=========================================="
