#!/usr/bin/env bash
set -uo pipefail
F=~/frappe-bench/apps/frappe/frappe/desk/page/setup_wizard/setup_wizard.py
echo "===== defs ====="
grep -n "^def \|^@frappe" "$F" | head -40
echo "===== get_setup_stages (frappe) ====="
sed -n "$(grep -n 'def get_setup_stages' "$F" | cut -d: -f1),+55p" "$F"
echo "===== parse_args / sanitize_input ====="
grep -n "def parse_args\|def sanitize_input" "$F"
sed -n "$(grep -n 'def parse_args' "$F" | cut -d: -f1),+25p" "$F"
sed -n "$(grep -n 'def sanitize_input' "$F" | cut -d: -f1),+30p" "$F"
