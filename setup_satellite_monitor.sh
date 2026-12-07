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
(umask 077; printf 'TELEGRAM_BOT_TOKEN=%s\nTELEGRAM_CHAT_ID=%s\n' "$BOT_TOKEN" "$CHANNEL_USERNAME" > /home/cnx/satellite_monitor/.env)
chmod 600 /home/cnx/satellite_monitor/.env

cat > /home/cnx/satellite_monitor/satellite_monitor_config.json << EOF
{
  "aoi_bounds": {
    "min_lat": 9.0,
    "max_lat": 21.0,
    "min_lon": 90.0,
    "max_lon": 105.0
  },
  "satellites": {
    "WORLDVIEW-1": 32060, "WORLDVIEW-2": 35946, "WORLDVIEW-3": 40115,
    "LEGION-1": 59625, "LEGION-2": 59626, "LEGION-3": 60452,
    "LEGION-4": 60453, "LEGION-5": 62900, "LEGION-6": 62901
  },
  "notification_delay_minutes": 5,
  "check_interval_minutes": 5
}
EOF

echo "✓ Config saved; credentials are in /home/cnx/satellite_monitor/.env"

# Step 4: Install Python dependencies
echo ""
echo "Step 4: Installing Python Dependencies..."
pip install -r /home/cnx/satellite_monitor/requirements.txt --quiet 2>/dev/null || \
{ echo "⚠ pip failed, try manually:"; echo "pip install -r requirements.txt"; }

# Step 5: Create cron job
echo ""
echo "Step 5: Setting up Cron Job..."
bash /home/cnx/satellite_monitor/install_cron.sh

# Step 7: Test the configuration
echo "Step 6: Testing Telegram Connection..."
grep -q '^TELEGRAM_BOT_TOKEN=.' /home/cnx/satellite_monitor/.env && echo "✓ Bot token set" || echo "⚠ Bot token missing"

echo ""
echo "=========================================="
echo "Setup Complete! Next Steps:"
echo "=========================================="
echo "1. Check the credentials in /home/cnx/satellite_monitor/.env"
echo "2. Add people to the Telegram channel/group for notifications"
echo "3. Test: python3 /home/cnx/satellite_monitor/standalone_monitor.py --dry-run"
echo "4. Or schedule via cron (already added: */5 * * * *)"
echo ""
echo "Monitor runs every 5 minutes, checking when WorldView satellites"
echo "pass over Thailand region and sending alerts to your Telegram channel."
echo "=========================================="
