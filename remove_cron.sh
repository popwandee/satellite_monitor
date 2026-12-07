#!/bin/bash
# Remove only the monitor's cron entry.
set -euo pipefail

MARK="# satellite-monitor"
CURRENT="$(crontab -l)"
printf '%s\n' "$CURRENT" | { grep -vF "$MARK" || true; } | crontab -
echo "✅ Satellite monitor cron entry removed."
