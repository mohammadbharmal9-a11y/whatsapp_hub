#!/usr/bin/env bash
# One-off/initial: copy scaffolded app from WSL bench into the D:\ project folder (repo root).
set -euo pipefail
SRC="$HOME/frappe-bench/apps/whatsapp_hub/"
DST="/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/"
rsync -a --exclude '.git' --exclude '__pycache__' --exclude 'node_modules' "$SRC" "$DST"
echo "synced bench -> project folder"
ls "$DST"
