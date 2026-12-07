#!/bin/bash
# Main system startup script for auto-boot of all services
# Saves to /etc/rc.local alternative in user config

cat > "/home/cnx/.config/systemd/user/boot-services" << 'BOOT_SCRIPT'
#!/bin/bash
echo "=== System Boot Services Starting ===" >> /home/cnx/.boot.log

# 1. Start Ollama
if [ -f "/home/cnx/start_ollama.sh" ]; then
    echo "Starting Ollama..." >> /home/cnx/.boot.log
    nohup /home/cnx/start_ollama.sh &
fi

# 2. Start Satellite Monitor
if [ -f "/home/cnx/satellite_monitor/standalone_monitor.py" ] && \
   grep -q '"telegram_bot_token": "[^"]*"' /home/cnx/satellite_monitor/satellite_monitor_config.json 2>/dev/null; then
    
    TOKEN=$(grep -o '"telegram_bot_token": "[^"]*"' /home/cnx/satellite_monitor/satellite_monitor_config.json | cut -d'"' -f4)
    CHAT_ID=$(grep -o '"telegram_chat_id": "[^"]*"' /home/cnx/satellite_monitor/satellite_monitor_config.json | cut -d'"' -f4)
    
    if [ "$TOKEN" != "" ] && [ "$CHAT_ID" != "" ]; then
        echo "Starting Satellite Monitor..." >> /home/cnx/.boot.log
        nohup python3 /home/cnx/satellite_monitor/standalone_monitor.py >> /home/cnx/satellite_monitor/system_startup.log 2>&1 &
        echo $$ > /home/cnx/satellite_monitor/.monitor.pid
    else
        echo "Warning: Satellite monitor not configured, skipping start" >> /home/cnx/.boot.log
    fi
fi

echo "=== Boot Services Complete ===" >> /home/cnx/.boot.log
BOOT_SCRIPT

chmod +x "/home/cnx/.config/systemd/user/boot-services"

# Create systemd user target file for auto-start on boot
cat > "/home/cnx/boot-targets.service" << 'TARGETS'
[Unit]
Description=Boot Services Target Dependencies
After=network.target multi-user.target

[Install]
WantedBy=default.target
TARGETS

echo "✓ Boot services script created"

# Add to crontab for auto-start on reboot
echo "@reboot /home/cnx/.config/systemd/user/boot-services" | crontab -

if crontab -l 2>/dev/null | grep -q "boot-services"; then
    echo "✓ Crontab updated with boot services"
else
    echo "⚠️  Crontab update failed - check permissions"
fi

echo ""
echo "=========================================="
echo "✅ System Auto-Start Configuration Complete!"
echo "=========================================="
echo ""
echo "Files created:"
echo "  /home/cnx/.config/systemd/user/boot-services   (boot startup)"
echo "  /home/cnx/start_ollama.sh                       (ollama start)"  
echo "  /home/cnx/restart_ollama.sh                     (ollama restart)"
echo "  Crontab entry added for @reboot auto-start"
echo ""
echo "Test boot services now:"
echo "  /home/cnx/.config/systemd/user/boot-services"
echo ""
echo "Check status with:"
echo "  cat /home/cnx/.boot.log"
