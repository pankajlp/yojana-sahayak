#!/bin/bash
# Run the WhatsApp bot as a background service on this Mac (starts at login, restarts if it crashes).
#
#   bash bot/install-mac-service.sh            install or update (re-run after changing the bot or its data)
#   bash bot/install-mac-service.sh uninstall  stop and remove the service (keeps the database)
#
# macOS blocks background programs from reading ~/Downloads, so the service runs from its own copy in
# ~/Library/Application Support/YojanaSahayak. The database lives there too and survives updates.
set -euo pipefail

LABEL="com.yojanasahayak.bot"
UPDATE_LABEL="com.yojanasahayak.update"
PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
HOME_DIR="$HOME/Library/Application Support/YojanaSahayak"
APP_DIR="$HOME_DIR/app"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
UPDATE_PLIST="$HOME/Library/LaunchAgents/$UPDATE_LABEL.plist"
UPDATE_LOG="$HOME/Library/Logs/yojana-sahayak-update.log"
LOG="$HOME/Library/Logs/yojana-sahayak-bot.log"
VENV="$HOME_DIR/venv"
if [[ -x "$VENV/bin/python" ]]; then PYTHON="$VENV/bin/python"; else PYTHON="$(command -v python3)"; fi
DOMAIN="gui/$(id -u)"

stop_service() {
  local label="${1:-$LABEL}"
  launchctl bootout "$DOMAIN/$label" 2>/dev/null || true
  for _ in $(seq 1 20); do launchctl print "$DOMAIN/$label" >/dev/null 2>&1 || return 0; sleep 0.5; done
}

if [[ "${1:-}" == "uninstall" ]]; then
  stop_service
  stop_service "$UPDATE_LABEL"
  rm -f "$PLIST" "$UPDATE_PLIST"
  echo "Service removed. Data kept in: $HOME_DIR"
  exit 0
fi

[[ -f "$PROJECT/bot/.env" ]] || { echo "Missing $PROJECT/bot/.env (copy bot/.env.example and fill it in)"; exit 1; }

echo "Copying the bot to $APP_DIR"
mkdir -p "$APP_DIR" "$(dirname "$PLIST")" "$(dirname "$LOG")"
# --update: the weekly job refreshes data inside APP_DIR; never replace that with older copies from here.
rsync -a --update --delete \
  --exclude ".git" --exclude "collector/raw" --exclude "__pycache__" --exclude "bot/bot.db" --exclude ".DS_Store" \
  "$PROJECT/" "$APP_DIR/"
chmod 600 "$APP_DIR/bot/.env"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PYTHON</string>
    <string>$APP_DIR/bot/server.py</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>DB_PATH</key><string>$HOME_DIR/bot.db</string>
    <key>PYTHONUNBUFFERED</key><string>1</string>
  </dict>
  <key>WorkingDirectory</key><string>$APP_DIR</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict>
</plist>
EOF

cat > "$UPDATE_PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$UPDATE_LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/bash</string><string>$APP_DIR/bot/weekly-update.sh</string></array>
  <key>EnvironmentVariables</key><dict><key>PYTHON</key><string>$PYTHON</string></dict>
  <key>WorkingDirectory</key><string>$APP_DIR</string>
  <!-- Sundays 03:00; if the Mac is asleep then, it runs on wake -->
  <key>StartCalendarInterval</key><dict><key>Weekday</key><integer>0</integer><key>Hour</key><integer>3</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>$UPDATE_LOG</string>
  <key>StandardErrorPath</key><string>$UPDATE_LOG</string>
</dict>
</plist>
PLIST
stop_service "$UPDATE_LABEL"
launchctl bootstrap "$DOMAIN" "$UPDATE_PLIST"
echo "Weekly update scheduled: $UPDATE_LABEL (Sundays 03:00, log: $UPDATE_LOG)"

stop_service
launchctl bootstrap "$DOMAIN" "$PLIST"
echo "Service started: $LABEL (python: $PYTHON)"
echo "Log: $LOG"

for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fsS http://127.0.0.1:8080/health >/dev/null 2>&1; then echo "Health check: ok"; exit 0; fi
  sleep 1
done
echo "Health check failed. Last log lines:"; tail -20 "$LOG"; exit 1
