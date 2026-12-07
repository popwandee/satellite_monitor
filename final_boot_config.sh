#!/bin/bash
# Final system startup script for continuous operation
# Ensures Hermes (satellite monitor), Ollama, and other services auto-start

set -e

CONFIG_FILE="/home/cnx/satellite_monitor/satellite_monitor_config.json"
BOOT_SCRIPT="/home/cnx/boot_startup.sh"
LOG_FILE="/home/cnx/boot.log"

echo "=========================================="
echo "🚀 System Startup Configuration"
echo "=========================================="

# 1. Create comprehensive boot startup script
mkdir -p /home/cnx/.config/systemd/user

cat > "$BOOT_SCRIPT" << 'EOF'
#!/bin/bash
# System Boot Services Script
# Runs automatically at system boot

LOG_FILE="/home/cnx/boot.log"
START_TIME=$(date '+%Y-%m-%d %H:%M:%S')

log() {
    echo "[${START_TIME}] $1" | tee -a "$LOG_FILE"
}

log "=== System Boot Services Starting ==="

# 2. Start Ollama (if not running)
if [ ! -f "/home/cnx/start_ollama.sh" ]; then
    log "Creating ollama startup script..."
    
    cat > "/home/cnx/start_ollama.sh" << 'OLLAMA_EOF'
#!/bin/bash
echo "🤖 Starting Ollama server..."
nohup /usr/local/bin/ollama serve >> /home/cnx/ollama.log 2>&1 &
sleep 10

if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama server is ready"
else
    echo "⚠️  Ollama starting, waiting for readiness..."
fi
OLLAMA_EOF
    
    chmod +x "/home/cnx/start_ollama.sh"
fi

# Start ollama if not running
if ! pgrep -x "ollama" > /dev/null 2>&1; then
    log "🔄 Starting Ollama service..."
    nohup /usr/local/bin/ollama serve >> /home/cnx/ollama.log 2>&1 &
else
    log "✓ Ollama already running (PID: $(pgrep -x ollama))"
fi

# 3. Start Satellite Monitor (only if configured)
CONFIG_FILE="/home/cnx/satellite_monitor/satellite_monitor_config.json"

if [ -f "$CONFIG_FILE" ]; then
    TOKEN=$(grep '^TELEGRAM_BOT_TOKEN=' /home/cnx/satellite_monitor/.env 2>/dev/null | cut -d= -f2-)
    CHAT_ID=$(grep '^TELEGRAM_CHAT_ID=' /home/cnx/satellite_monitor/.env 2>/dev/null | cut -d= -f2-)
    
    if [ "$TOKEN" != "" ] && [ "$CHAT_ID" != "" ]; then
        log "🛰️  Starting Satellite Monitor..."
        nohup python3 /home/cnx/satellite_monitor/standalone_monitor.py --loop >> /home/cnx/satellite_monitor/system_startup.log 2>&1 &
        
        # Save PID for monitoring
        MONITOR_PID=$!
        echo "$MONITOR_PID" > /home/cnx/satellite_monitor/.monitor.pid
        
        log "✓ Satellite monitor started (PID: $MONITOR_PID)"
    else
        log "⚠️  Satellite monitor not configured (skipping start)"
    fi
else
    log "⚠️  Config file not found at $CONFIG_FILE"
fi

# 4. Start Hermes-related Python processes if needed
if [ -d "/home/cnx/.hermes" ]; then
    log "✓ Hermes workspace detected: /home/cnx/.hermes"
else
    log "ℹ️  No Hermes workspace found (optional)"
fi

# 5. Final status
sleep 2
log "=== Boot Services Complete ==="

echo ""
echo "System startup complete!"
echo "- Ollama: $(pgrep -x ollama > /dev/null && echo 'Running' || echo 'Not started')"
echo "- Satellite Monitor: $(cat /home/cnx/satellite_monitor/.monitor.pid 2>/dev/null || echo 'Not started')"

EOF

chmod +x "$BOOT_SCRIPT"

# Add boot script to crontab for automatic execution
(crontab -l 2>/dev/null | grep -vF "boot_startup.sh"; echo "@reboot /home/cnx/boot_startup.sh") | crontab -

if crontab -l | grep -q "boot_startup.sh"; then
    echo "✓ Added to crontab @reboot"
else
    # Try alternative method if crontab fails
    echo "# Add this line to /etc/rc.local before exit 0:" >> /home/cnx/boot_manual.txt
    echo "/home/cnx/boot_startup.sh &"
fi

echo ""
echo "=========================================="
echo "✅ System Startup Configuration Complete!"
echo "=========================================="
echo ""
echo "Files created:"
echo "  - $BOOT_SCRIPT (main boot script)"
echo "  - /home/cnx/start_ollama.sh (Ollama startup)"
echo "  - Crontab entry: @reboot $BOOT_SCRIPT"
echo ""
echo "To test startup now, run:"
echo "  $BOOT_SCRIPT"
echo ""
echo "Services will start automatically on next reboot."
