#!/usr/bin/env bash
set -uo pipefail
E=~/frappe-bench/apps/erpnext/erpnext/setup/setup_wizard/operations/install_fixtures.py
echo "===== install_company ====="
grep -n "def install_company" "$E"
sed -n "$(grep -n 'def install_company' "$E" | cut -d: -f1),+60p" "$E"
echo "===== install_defaults head ====="
sed -n "$(grep -n 'def install_defaults' "$E" | cut -d: -f1),+30p" "$E"
