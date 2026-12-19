#!/usr/bin/env bash
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench
bench new-app --help 2>&1 | sed -n '1,40p'
echo "===== scaffolding whatsapp_hub ====="
bench new-app whatsapp_hub \
  --app-title "WhatsApp Hub" \
  --app-publisher "mohammadbharmal9-a11y" \
  --app-email "mohammadbharmal9-a11y@users.noreply.github.com" \
  --app-license "MIT" \
  --app-description "WhatsApp-like chat for ERPNext 16: customer WhatsApp via frappe_whatsapp plus internal team chat, full-page UI and Desk bubble"
echo "===== scaffolded tree ====="
find apps/whatsapp_hub -type f | sort | head -120
