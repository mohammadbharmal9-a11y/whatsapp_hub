#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
bench --site erterp.localhost migrate 2>&1 | tail -6
bench --site test.localhost migrate 2>&1 | tail -4
curl -s -o /dev/null -w "login HTTP:%{http_code}\n" http://localhost:8000/login
