#!/usr/bin/env bash
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench
~/frappe-bench/env/bin/python -m compileall -q ~/frappe-bench/apps/whatsapp_hub/whatsapp_hub || exit 1
echo "compileall OK"

set -o pipefail
bench --site test.localhost migrate 2>&1 | tail -3
echo "===== bench build --app whatsapp_hub ====="
bench build --app whatsapp_hub 2>&1 | tail -30
echo "===== built whatsapp_hub assets ====="
find sites/assets/whatsapp_hub -type f | sort | head -30
echo "===== page bundle check ====="
find sites/assets -name '*whatsapp-hub*' | head -10
grep -rl "whatsapp-hub" sites/assets/assets.json 2>/dev/null && grep -o '"whatsapp-hub[^"]*"' sites/assets/assets.json | head -5 || true
echo "===== tests ====="
bench --site test.localhost run-tests --app whatsapp_hub 2>&1 | grep -E '✔|✖|Ran|OK|FAILED' | tail -12
