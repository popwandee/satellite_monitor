#!/bin/bash
# System startup configuration for satellite monitor service
# Creates systemd-compatible startup script in user's home directory

SERVICE_FILE="/home/cnx/.config/systemd/user/satellite-monitor.service"

echo "Creating systemd user service for satellite monitor..."

cat > "$SERVICE_FILE" << 'SERVICE_EOF'
[Unit]
Description=Thailand Satellite Overpass Monitor Service
After=network-online.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/cnx/satellite_monitor
ExecStart=/usr/bin/python3 /home/cnx/satellite_monitor/standalone_monitor.py --loop
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
RemainAfterExit=yes

[Install]
WantedBy=default.target
SERVICE_EOF

echo "✓ Service file created at: $SERVICE_FILE"

# Create required directory if it doesn't exist
mkdir -p /home/cnx/.config/systemd/user

cat > "$SERVICE_FILE" << 'EOF'
[Unit]
Description=Thailand Satellite Overpass Monitor Service
After=network-online.target multi-user.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/cnx/satellite_monitor
ExecStart=/usr/bin/python3 /home/cnx/satellite_monitor/standalone_monitor.py --loop
Restart=always
RestartSec=10
StandardOutput=journal+console
StandardError=journal+console
Environment="PYTHONUNBUFFERED=1"

[Install]
WantedBy=default.target
EOF

echo "✓ Service file finalized"
