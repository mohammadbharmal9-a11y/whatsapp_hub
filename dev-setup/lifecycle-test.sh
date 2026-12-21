#!/usr/bin/env bash
# Prove clean uninstall + reinstall on the LOCAL test site.
# Snapshots frappe_whatsapp/ERPNext data before, uninstalls Hub, verifies
# only Hub artefacts vanished, reinstalls, verifies fresh Hub works.
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench/sites/test.localhost || exit 1
PY=~/frappe-bench/env/bin/python
SCRIPT="/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/lifecycle-test.py"

echo "########## BEFORE ##########"
"$PY" "$SCRIPT" before

echo
echo "########## UNINSTALL whatsapp_hub ##########"
bench --site test.localhost migrate 2>&1 | tail -2
cd ~/frappe-bench || exit 1
bench --site test.localhost uninstall-app whatsapp_hub --yes 2>&1 | tail -25

echo
echo "########## EXPORT FILE ##########"
ls -la ~/frappe-bench/sites/test.localhost/backups/whatsapp_hub_pre_uninstall_export.json 2>/dev/null || echo "EXPORT MISSING"
python3 -c "
import json
d=json.load(open('/home/frappe/frappe-bench/sites/test.localhost/backups/whatsapp_hub_pre_uninstall_export.json'))
print({k: len(v) for k, v in d.items()})
" 2>/dev/null || echo "export parse failed"

echo
echo "########## AFTER UNINSTALL ##########"
cd ~/frappe-bench/sites/test.localhost || exit 1
"$PY" "$SCRIPT" after-uninstall

echo
echo "########## REINSTALL whatsapp_hub ##########"
cd ~/frappe-bench || exit 1
bench --site test.localhost install-app whatsapp_hub 2>&1 | tail -6
bench --site test.localhost migrate 2>&1 | tail -2
bench build --app whatsapp_hub 2>&1 | tail -4

echo
echo "########## AFTER REINSTALL ##########"
cd ~/frappe-bench/sites/test.localhost || exit 1
"$PY" "$SCRIPT" after-reinstall

echo
echo "########## TESTS ##########"
cd ~/frappe-bench || exit 1
bench --site test.localhost run-tests --app whatsapp_hub 2>&1 | grep -E "Ran|OK|FAILED" | tail -3
