#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
bench build --app whatsapp_hub 2>&1 | tail -8
echo "===== built whatsapp_hub files ====="
find -L sites/assets/whatsapp_hub -type f | grep -E "dist|bundle" | sort | head -15
echo "===== git status of public sources (bench copy) ====="
ls -la apps/whatsapp_hub/whatsapp_hub/public/js/ apps/whatsapp_hub/whatsapp_hub/public/css/
