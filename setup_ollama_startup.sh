#!/bin/bash
# Ollama startup service configuration script
# Sets up ollama to start automatically on system boot

OLLAMA_BIN="/usr/local/bin/ollama"
OLLAMA_LOG="/home/cnx/ollama.service.log"

echo "=========================================="
echo "🤖 Setting up Ollama Auto-Startup"
echo "=========================================="

# Check if ollama exists
if [ ! -f "$OLLAMA_BIN" ]; then
    echo "Ollama not found. Please install first:"
    echo "  curl -fsSL https://ollama.com/install.sh | sh"
    exit 1
fi

# Create systemd user service for Ollama
OLLAMA_SERVICE="/home/cnx/.config/systemd/user/ollama.service"

mkdir -p /home/cnx/.config/systemd/user

cat > "$OLLAMA_SERVICE" << 'OLLAMA_SERVICE_EOF'
[Unit]
Description=Ollama Server Service
Documentation=https://ollama.com
After=network-online.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/cnx
ExecStart=/usr/local/bin/ollama serve
Restart=always
RestartSec=10
StandardOutput=journal+console
StandardError=journal+console
Environment="OLLAMA_HOST=0.0.0.0:11434"

[Install]
WantedBy=default.target
OLLAMA_SERVICE_EOF

echo "✓ Ollama service file created at: $OLLAMA_SERVICE"

# Create ollama startup wrapper script
cat > "/home/cnx/start_ollama.sh" << 'OLLAMA_STARTUP'
#!/bin/bash
echo "🤖 Starting Ollama server..."
/usr/local/bin/ollama serve > /home/cnx/ollama.log 2>&1 &
sleep 5

# Verify ollama is running
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✅ Ollama server is ready and running"
else
    echo "⚠️  Ollama started but not fully ready yet"
fi

# Save PID for monitoring
echo $! > /home/cnx/.ollama.pid
OLLAMA_STARTUP

chmod +x "/home/cnx/start_ollama.sh"

echo "✓ Ollama startup script created at: /home/cnx/start_ollama.sh"

# Add ollama to auto-start command
cat >> "/home/cnx/auto_start_all.sh" << 'BOOT_OLLAMA'

# 4. Start Ollama (add to main startup)
if [ -f "/home/cnx/start_ollama.sh" ]; then
    nohup /home/cnx/start_ollama.sh &
    log "✓ Added Ollama auto-start to boot script"
fi
BOOT_OLLAMA

echo "✓ Integrated Ollama startup into main boot script"

# Create ollama restart helper
cat > "/home/cnx/restart_ollama.sh" << 'OLLAMA_RESTART'
#!/bin/bash
if pgrep -x ollama > /dev/null 2>&1; then
    echo "Stopping existing Ollama..."
    pkill -9 ollama
    sleep 3
fi

echo "Starting fresh Ollama server..."
nohup /usr/local/bin/ollama serve >> /home/cnx/ollama.log 2>&1 &
sleep 10

if curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "✅ Ollama restarted successfully"
else
    echo "⚠️  Ollama may need more time to start"
fi

OLLAMA_RESTART

chmod +x "/home/cnx/restart_ollama.sh"

echo ""
echo "=========================================="
echo "🤖 Ollama Startup Configuration Complete"
echo "=========================================="
echo "Files created:"
echo "  - /home/cnx/.config/systemd/user/ollama.service"
echo "  - /home/cnx/start_ollama.sh (startup)"
echo "  - /home/cnx/restart_ollama.sh (restart)"
echo ""
echo "To test startup now:"
echo "  ./start_ollama.sh"
echo ""
echo "Or add to crontab for auto-start at boot:"
echo "  @reboot /home/cnx/start_ollama.sh"
