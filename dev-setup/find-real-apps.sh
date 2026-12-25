#!/usr/bin/env bash
set -uo pipefail
echo "===== search WSL home + D: for app folders ====="
for name in payments hrms india_compliance print_designer crm whatsapp_chat workboard wa_crm_bridge indiamart_integration; do
  echo "--- $name ---"
  find ~/frappe-bench /mnt/d -maxdepth 5 -type d -name "$name" 2>/dev/null | grep -v node_modules | head -6
done
echo "===== any other benches? ====="
find ~ -maxdepth 3 -type d -name "apps" 2>/dev/null | head -10
ls -la ~ | head -30
