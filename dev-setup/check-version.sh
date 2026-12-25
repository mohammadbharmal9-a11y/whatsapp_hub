#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
echo "test.localhost:"
bench --site test.localhost list-apps 2>/dev/null | grep whatsapp_hub || echo "(not found)"
echo "erterp.localhost:"
bench --site erterp.localhost list-apps 2>/dev/null | grep whatsapp_hub || echo "(not found)"
curl -s -o /dev/null -w "login HTTP:%{http_code}\n" http://localhost:8000/login
