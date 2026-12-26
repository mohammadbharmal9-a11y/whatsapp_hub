#!/usr/bin/env bash
set -uo pipefail
cd ~/frappe-bench/sites/test.localhost || exit 1
PY=~/frappe-bench/env/bin/python
SCRIPT="/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/repro-deadlock.py"
PHONE="${1:-919876543299}"
USER="${2:-Administrator}"

"$PY" - <<EOF
import frappe
frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.db.sql("DELETE FROM \`tabWA Hub Chat State\` WHERE phone = %s", ("$PHONE",))
frappe.db.commit()
EOF

"$PY" "$SCRIPT" test.localhost "$USER" "$PHONE" A 40 &
"$PY" "$SCRIPT" test.localhost "$USER" "$PHONE" B 40 &
wait
