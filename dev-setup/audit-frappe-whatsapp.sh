#!/usr/bin/env bash
set -uo pipefail
cd ~/frappe-bench/apps/frappe_whatsapp
echo "===== pyproject [project] ====="
sed -n '1,60p' pyproject.toml
echo "===== DocTypes (name from json) ====="
for f in $(find . -path '*doctype*' -name '*.json' ! -name 'test_*' | sort); do
  python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d.get('name'), '| istable=', d.get('istable'), '| module=', d.get('module')) if 'doctype' in d or 'name' in d else None" "$f" 2>/dev/null || echo "parse-fail $f"
done
echo "===== hooks.py (key lines) ====="
grep -nE "required_apps|app_include|doc_events|scheduler_events|override|realtime|after_install|before_install" frappe_whatsapp/hooks.py | head -60
echo "===== utils tree ====="
find frappe_whatsapp/utils -maxdepth 2 -type f -name '*.py' | sort
echo "===== send-related functions ====="
grep -rnE "^def (send|mark|upload|download)" frappe_whatsapp/utils frappe_whatsapp/api 2>/dev/null | head -80
grep -rn "def send_message\|def send_template\|def mark_as_read\|def upload_media\|def send_media" frappe_whatsapp --include='*.py' | head -80
