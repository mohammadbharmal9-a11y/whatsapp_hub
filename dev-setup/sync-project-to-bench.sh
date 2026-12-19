#!/usr/bin/env bash
# Dev loop: copy canonical source (D:\ project folder / repo root) into the WSL bench app for testing.
# Excludes Windows-side folders that must not enter the bench app.
set -euo pipefail
SRC="/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/"
DST="$HOME/frappe-bench/apps/whatsapp_hub/"
rsync -a --delete \
  --exclude '.git' --exclude '__pycache__' --exclude 'node_modules' \
  --exclude 'dev-setup' \
  --exclude 'context.md' --exclude 'progress.md' --exclude 'plan.md' \
  "$SRC" "$DST"
echo "synced project folder -> bench apps/whatsapp_hub"
