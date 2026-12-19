#!/usr/bin/env bash
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

# byte-compile check of the synced source first
~/frappe-bench/env/bin/python -m compileall -q ~/frappe-bench/apps/whatsapp_hub/whatsapp_hub || exit 1
echo "compileall OK"

cd ~/frappe-bench
bench --site test.localhost install-app whatsapp_hub
bench --site test.localhost migrate
echo "===== list-apps ====="
bench --site test.localhost list-apps
echo "===== run-tests whatsapp_hub ====="
set -o pipefail
bench --site test.localhost run-tests --app whatsapp_hub 2>&1 | tail -120
