#!/bin/bash
# Weekly data refresh, run by launchd (com.yojanasahayak.update, installed by install-mac-service.sh).
# Fetches fresh panchayat accounts (eGramSwaraj) and schemes (myScheme) into the service's copy of the app,
# then restarts the bot so it serves the new data. A collector that fails keeps the previous data.
#
# Run it now by hand:  launchctl kickstart gui/$(id -u)/com.yojanasahayak.update
# Log:                 ~/Library/Logs/yojana-sahayak-update.log
set -uo pipefail

APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
cd "$APP_DIR"
echo "===== $(date '+%Y-%m-%d %H:%M:%S') weekly update in $APP_DIR"

changed=0
if "$PYTHON" collector/panchayat_collect.py; then changed=1; echo "panchayats: ok"; else echo "panchayats: FAILED (previous data kept)"; fi
if "$PYTHON" collector/myscheme_collect.py 2>&1 | tail -4; then changed=1; echo "myScheme: ok"; else echo "myScheme: FAILED (previous data kept)"; fi

if [[ $changed -eq 1 ]]; then
  launchctl kickstart -k "gui/$(id -u)/com.yojanasahayak.bot" && echo "bot restarted with fresh data"
fi
echo "===== done $(date '+%H:%M:%S')"
