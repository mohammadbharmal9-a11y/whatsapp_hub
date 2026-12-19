#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench
echo "===== whatsapp_hub public assets (follow symlinks) ====="
find -L sites/assets/whatsapp_hub -type f | sort | head -20
echo "===== any whatsapp-hub built files ====="
find -L sites/assets -name '*whatsapp-hub*' 2>/dev/null | head -20
echo "===== assets manifests ====="
find sites/assets -maxdepth 2 -name '*.json' | head -10
echo "===== Page doc exists? ====="
bench --site test.localhost execute frappe.db.exists --args '["Page", "whatsapp-hub"]' 2>&1 | tail -3
bench --site test.localhost execute frappe.get_value --args '["Page", "whatsapp-hub", "title"]' 2>&1 | tail -3
