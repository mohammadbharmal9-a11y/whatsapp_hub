#!/usr/bin/env bash
set -uo pipefail
S=~/frappe-bench/sites/erterp.localhost
echo "===== site_config keys only (no values/secrets) ====="
python3 - <<'PY'
import json
cfg = json.load(open("/home/frappe/frappe-bench/sites/erterp.localhost/site_config.json"))
print("keys:", sorted(cfg.keys()))
for key in ("db_name", "db_type", "db_host"):
    if key in cfg:
        print(f"{key}: {cfg[key]}")
print("db_password present:", "db_password" in cfg)
PY
echo "===== site backups ====="
ls -la "$S/private/backups" 2>/dev/null | head -20
ls -la "$S/backups" 2>/dev/null | head -10
echo "===== installed_apps backup json (top-level) ====="
python3 - <<'PY'
import json, os
p = "/home/frappe/frappe-bench/sites/erterp.localhost/installed_apps_v15_backup.json"
if os.path.exists(p):
    d = json.load(open(p))
    print(type(d).__name__)
    if isinstance(d, list):
        for item in d[:20]:
            print(item if isinstance(item, str) else item.get("app_name") or item.get("name"))
    elif isinstance(d, dict):
        print("dict keys:", list(d.keys())[:20])
        for k in list(d.keys())[:20]:
            print(k, "->", str(d[k])[:120])
else:
    print("missing")
PY
echo "===== apps.txt / apps.json ====="
cat ~/frappe-bench/sites/apps.txt
python3 -c "import json; d=json.load(open('/home/frappe/frappe-bench/sites/apps.json')); print(json.dumps(d, indent=1)[:2000])" 2>/dev/null | head -50
