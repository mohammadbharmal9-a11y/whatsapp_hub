#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
echo "companies:"
bench --site test.localhost execute frappe.db.get_all --args '["Company"]' 2>&1 | tail -5
echo "is_setup_complete:"
bench --site test.localhost execute frappe.is_setup_complete 2>&1 | tail -5
echo "system country/timezone:"
bench --site test.localhost execute frappe.db.get_single_value --args '["System Settings", "country"]' 2>&1 | tail -3
bench --site test.localhost execute frappe.db.get_single_value --args '["System Settings", "time_zone"]' 2>&1 | tail -3
