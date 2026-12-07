#!/bin/bash
# Interactive setup script for Thailand Satellite Monitor
# Guides you through adding Telegram bot credentials

CONFIG_FILE="/home/cnx/satellite_monitor/satellite_monitor_config.json"

echo "=========================================="
echo "🛰️  Satellite Monitor Setup"
echo "=========================================="
echo ""

# Read current config
TOKEN=$(grep -o '"telegram_bot_token": "[^"]*"' "$CONFIG_FILE" | cut -d'"' -f4)
CHAT_ID=$(grep -o '"telegram_chat_id": "[^"]*"' "$CONFIG_FILE" | cut -d'"' -f4)

if [ -n "$TOKEN" ] && [ "$TOKEN" != "" ]; then
    echo "✅ Bot token already configured:"
    echo "$TOKEN"
else
    echo "Step 1: Get your Telegram Bot Token"
    echo "------------------------------------"
    echo "1. Open Telegram and find @BotFather"
    echo "2. Send /newbot and follow the prompts"
    echo "3. Copy the token it gives you (looks like: 1234567890:ABCdef...)"
    echo ""
    read -p "Enter your bot token: " NEW_TOKEN
    
    if [ -n "$NEW_TOKEN" ]; then
        TOKEN="$NEW_TOKEN"
        echo "✓ Token saved"
    else
        echo "✗ Empty token, exiting..."
        exit 1
    fi
fi

echo ""
echo "Step 2: Set your Telegram Chat ID/Channel"
echo "-------------------------------------------"
if [ -z "$CHAT_ID" ] || [ "$CHAT_ID" == "" ]; then
    echo "Your group/channel username (starts with @) or numeric chat ID:"
    echo "Example: @thailand_alerts  or  123456789"
    echo ""
    read -p "Enter your Telegram channel/chat ID: " NEW_CHAT_ID
    
    if [ -n "$NEW_CHAT_ID" ]; then
        CHAT_ID="$NEW_CHAT_ID"
        echo "✓ Chat ID saved"
    else
        echo "✗ Empty chat ID, exiting..."
        exit 1
    fi
fi

echo ""
echo "Step 3: Save Configuration"
echo "---------------------------"

# Update config file using Python to avoid shell quoting issues
python3 << EOF
import json

config = {}
with open("$CONFIG_FILE") as f:
    config = json.load(f)

config["telegram_bot_token"] = "$TOKEN"
config["telegram_chat_id"] = "$CHAT_ID"

with open("$CONFIG_FILE", "w") as f:
    json.dump(config, f, indent=2)

print("✅ Configuration saved to:", "$CONFIG_FILE")
EOF

echo ""
echo "=========================================="
echo "✅ Setup Complete!"
echo "=========================================="
echo ""
echo "Your configuration:"
echo "  - Bot Token: [SET]"
echo "  - Chat ID: $CHAT_ID"
echo ""
echo "Next steps:"
echo "1. Start the monitor: python /home/cnx/satellite_monitor/standalone_monitor.py"
echo "2. Or run in background: nohup python /home/cnx/satellite_monitor/standalone_monitor.py &"
echo "3. Set up cron: crontab -e  then add: */5 * * * * python /home/cnx/satellite_monitor/standalone_monitor.py >> monitor.log 2>&1"
echo ""
echo "Files in /home/cnx/satellite_monitor/:"
ls /home/cnx/satellite_monitor/
