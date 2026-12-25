#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
bench --site test.localhost run-tests --app whatsapp_hub --verbose --output /tmp/wa-tests.txt 2>&1 | tail -5
echo "===== verbose file tail ====="
tail -80 /tmp/wa-tests.txt 2>/dev/null || echo "(no output file)"
