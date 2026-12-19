#!/usr/bin/env bash
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench
printf '%s\n' \
  "WhatsApp Hub" \
  "WhatsApp-like chat for ERPNext 16: customer WhatsApp via frappe_whatsapp plus internal team chat, full-page UI and Desk bubble" \
  "mohammadbharmal9-a11y" \
  "mohammadbharmal9-a11y@users.noreply.github.com" \
  "mit" \
  "n" \
  "" \
  | bench new-app whatsapp_hub

echo "===== scaffolded tree ====="
find apps/whatsapp_hub -type f -not -path '*/.git/*' | sort | head -120
echo "===== branch ====="
git -C apps/whatsapp_hub branch --show-current || true
