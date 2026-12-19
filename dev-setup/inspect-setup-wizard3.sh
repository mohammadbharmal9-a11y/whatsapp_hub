#!/usr/bin/env bash
set -uo pipefail
echo "===== erpnext wizard js files ====="
find ~/frappe-bench/apps/erpnext/erpnext/setup -name "*.js" | head -20
grep -rn "chart_of_accounts\|domain" ~/frappe-bench/apps/erpnext/erpnext/setup/setup_wizard --include='*.js' | head -30
echo "===== frappe setup wizard js defaults ====="
grep -rn "chart_of_accounts" ~/frappe-bench/apps/frappe/frappe/public/js/frappe/setup_wizard.js 2>/dev/null | head
grep -rn "domain.*=\|chart_of_accounts.*=" ~/frappe-bench/apps/erpnext/erpnext/setup/setup_wizard/setup_wizard.js 2>/dev/null | head -20
