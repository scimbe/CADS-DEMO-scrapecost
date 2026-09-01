#!/usr/bin/env bash
# Keeps scrapecost (127.0.0.1:8091) alive across reboots/crashes. Pidfile + `kill -0` ONLY — never
# pgrep -f pattern matching (lesson learned on the registry ct-agent watchdog, 2026-08-15: a pattern
# that didn't match the process's actual argv spawned a fresh instance every cycle).
cd "$(dirname "$0")"
PIDFILE="/tmp/scrapecost.pid"

is_alive() { [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; }

while true; do
  if ! is_alive; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] watchdog: scrapecost not running, starting" >> watchdog.log
    SCRAPECOST_HOST=127.0.0.1 SCRAPECOST_PORT=8091 \
      nohup .venv/bin/python src/server.py > /tmp/scrapecost.log 2>&1 &
    echo $! > "$PIDFILE"
    disown
  fi
  sleep 30
done
