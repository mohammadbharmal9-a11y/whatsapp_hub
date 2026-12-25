#!/usr/bin/env bash
# Install the systemd service that keeps the local bench running inside WSL.
# Run as root:  sudo bash dev-setup/install-watchdog.sh
set -euo pipefail

SRC="/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/whatsapp-hub-bench.service"
DST="/etc/systemd/system/whatsapp-hub-bench.service"

cp "$SRC" "$DST"
systemctl daemon-reload
systemctl enable whatsapp-hub-bench.service
systemctl restart whatsapp-hub-bench.service
sleep 3
systemctl --no-pager --full status whatsapp-hub-bench.service | head -25
echo "--- ports ---"
ss -ltn | grep -E ':(8000|9000|11000|13000) ' || true
