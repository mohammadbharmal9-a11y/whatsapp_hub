#!/usr/bin/env bash
# Prepare erterp.localhost for a faithful Hub test:
#  1) full backup of erterp_prod (db + files) via bench
#  2) add cloned apps to sites/apps.txt (with backup of the original)
#  3) migrate erterp (installs missing apps' DocTypes into erterp_prod)
# Does NOT install whatsapp_hub yet.
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench || exit 1

echo "===== erterp backup ====="
bench --site erterp.localhost backup --with-files 2>&1 | tail -8

echo "===== apps.txt before ====="
cat sites/apps.txt
cp sites/apps.txt sites/apps.txt.pre-erterp-prep
for app in payments hrms india_compliance crm; do
  grep -qx "$app" sites/apps.txt || echo "$app" >> sites/apps.txt
done
echo "===== apps.txt after ====="
cat sites/apps.txt

echo "===== migrate erterp.localhost ====="
bench --site erterp.localhost migrate 2>&1 | tail -15

echo "===== erterp list-apps ====="
bench --site erterp.localhost list-apps 2>&1 | tail -20
