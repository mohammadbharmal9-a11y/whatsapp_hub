#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1

echo "===== migrate erterp (sync cloned apps' DocTypes) ====="
bench --site erterp.localhost migrate 2>&1 | tail -12
echo "===== list-apps ====="
bench --site erterp.localhost list-apps 2>&1 | tail -15

echo "===== install whatsapp_hub on erterp ====="
bench --site erterp.localhost install-app whatsapp_hub 2>&1 | tail -10
bench --site erterp.localhost migrate 2>&1 | tail -4
bench build --app whatsapp_hub 2>&1 | tail -4
bench --site erterp.localhost clear-cache 2>&1 | tail -2
echo "===== list-apps after Hub install ====="
bench --site erterp.localhost list-apps 2>&1 | tail -15
