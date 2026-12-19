#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench
bench get-app erpnext --branch version-16
bench get-app https://github.com/shridarpatil/frappe_whatsapp

echo "--- apps ---"
ls apps
for a in erpnext frappe_whatsapp; do
  echo "== $a =="
  git -C "apps/$a" branch --show-current || true
  git -C "apps/$a" log -1 --oneline || true
done
