#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
bench --site test.localhost run-tests --app whatsapp_hub --verbose 2>&1 | grep -E "test_.*(ok|FAIL|ERROR)|Ran |OK|FAILED" | head -30
