#!/usr/bin/env bash
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench
bench --site test.localhost set-config allow_tests true
set -o pipefail
bench --site test.localhost migrate 2>&1 | tail -5
set -o pipefail
bench --site test.localhost run-tests --app whatsapp_hub 2>&1 | tail -80
