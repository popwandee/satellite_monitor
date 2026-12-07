#!/bin/bash
# Cron job installer for Thailand Satellite Monitor

CONFIG_FILE="/home/cnx/satellite_monitor/satellite_monitor_config.json"
LOG_FILE="/home/cnx/satellite_monitor/monitor.log"

echo "Installing cron job for satellite monitor..."

# Read token to validate config
TOKEN=$(grep -o '"telegram_bot_token": "[^"]*"' "$CONFIG_FILE" | cut -d'"' -f4)

if [ "$TOKEN" == "" ]; then
    echo "❌ Bot token not configured. Please run setup.sh first."
    exit 1
fi

# Add cron job (edit current crontab)
echo "*/5 * * * * python3 /home/cnx/satellite_monitor/standalone_monitor.py >> $LOG_FILE 2>&1" | crontab -

# Verify cron was installed
CRONTAB=$(crontab -l)
if echo "$CRONTAB" | grep -q "satellite_monitor"; then
    echo "✅ Cron job installed successfully!"
    echo ""
    echo "Current crontab:"
    echo "$CRONTAB" | grep satellite_monitor
    echo ""
    echo "To remove cron later: crontab -e and delete the line, or run:"
    echo "  bash /home/cnx/satellite_monitor/remove_cron.sh"
else
    echo "⚠️  Could not verify cron installation."
fi

# Show logs location
echo ""
echo "Monitor will write logs to: $LOG_FILE"
echo "To check recent activity:"
echo "  tail -f $LOG_FILE"
