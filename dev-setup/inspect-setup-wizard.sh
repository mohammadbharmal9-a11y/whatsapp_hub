#!/usr/bin/env bash
set -uo pipefail
E=~/frappe-bench/apps/erpnext/erpnext/setup/setup_wizard
echo "===== erpnext setup_wizard.py stages ====="
grep -n "def stage_fixtures\|def get_stages\|country\|def setup_company\|def setup_defaults" "$E/setup_wizard.py" | head -40
sed -n '1,110p' "$E/setup_wizard.py"
echo "===== install_fixtures get_preset_records ====="
sed -n '130,180p' "$E/operations/install_fixtures.py"
echo "===== frappe setup_wizard setup_complete signature ====="
sed -n '70,110p' ~/frappe-bench/apps/frappe/frappe/desk/page/setup_wizard/setup_wizard.py
grep -n "country\|currency\|language\|time_zone\|timezone" ~/frappe-bench/apps/frappe/frappe/desk/page/setup_wizard/setup_wizard.py | head -40
