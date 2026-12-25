#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
bench --site test.localhost set-config allow_tests true >/dev/null 2>&1 || true
bench --site test.localhost run-tests --app whatsapp_hub > /tmp/wa-test-out.txt 2>&1
echo "exit=$?"
grep -nE "ERROR:|FAIL:|PermissionError|AssertionError|test_.*\(" /tmp/wa-test-out.txt | head -30
echo "----- tail -----"
tail -60 /tmp/wa-test-out.txt
