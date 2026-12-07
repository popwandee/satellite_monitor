#!/bin/bash
# Add (or update) the monitor's cron entry. Other crontab entries are kept.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
MARK="# satellite-monitor"
PYTHON="$DIR/.venv/bin/python"
[ -x "$PYTHON" ] || PYTHON="$(command -v python3)"

if ! grep -q '^TELEGRAM_BOT_TOKEN=.' "$DIR/.env" 2>/dev/null; then
    echo "❌ Bot token not configured. Run setup.sh first."
    exit 1
fi

# crontab -l fails when there is no crontab; any other failure must not wipe it
if ! CURRENT="$(LC_ALL=C crontab -l 2>&1)"; then
    case "$CURRENT" in
        *"no crontab"*) CURRENT="" ;;
        *) echo "❌ Could not read crontab: $CURRENT"; exit 1 ;;
    esac
fi

{
    [ -n "$CURRENT" ] && printf '%s\n' "$CURRENT" | grep -vF "$MARK" || true
    echo "*/5 * * * * \"$PYTHON\" \"$DIR/standalone_monitor.py\" >> \"$DIR/monitor.log\" 2>&1 $MARK"
} | crontab -

echo "✅ Cron job installed (every 5 minutes). Logs: $DIR/monitor.log"
echo "Remove it with: bash $DIR/remove_cron.sh"
