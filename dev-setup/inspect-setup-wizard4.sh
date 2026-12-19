#!/usr/bin/env bash
set -uo pipefail
echo "===== domain in frappe setup_wizard.py ====="
grep -n "domain" ~/frappe-bench/apps/frappe/frappe/desk/page/setup_wizard/setup_wizard.py | head -20
echo "===== erpnext tests calling setup_complete ====="
grep -rn "setup_complete" ~/frappe-bench/apps/erpnext/erpnext --include='test_*.py' | head -10
grep -rln "def.*setup_complete\|from erpnext.setup.setup_wizard.setup_wizard import" ~/frappe-bench/apps/erpnext/erpnext/setup --include='*.py' | head
echo "===== company domain field ====="
python3 - <<'PY'
import json
d=json.load(open("/home/frappe/frappe-bench/apps/erpnext/erpnext/setup/doctype/company/company.json"))
for f in d["fields"]:
    if f["fieldname"] in ("domain","chart_of_accounts","create_chart_of_accounts_based_on","default_currency","country"):
        print(f["fieldname"], "|", f.get("fieldtype"), "| reqd=", f.get("reqd"), "| options=", f.get("options"))
PY
echo "===== get_charts_for_country signature ====="
grep -n "def get_charts_for_country" -A 25 ~/frappe-bench/apps/erpnext/erpnext/accounts/doctype/account/chart_of_accounts/chart_of_accounts.py | head -35
