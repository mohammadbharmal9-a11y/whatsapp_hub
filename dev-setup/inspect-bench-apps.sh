#!/usr/bin/env bash
set -uo pipefail
echo "===== apps in bench ====="
ls -la ~/frappe-bench/apps/
echo "===== apps.txt ====="
cat ~/frappe-bench/sites/apps.txt
echo "===== erterp installed_apps backup (full parse) ====="
python3 - <<'PY'
import json
d = json.load(open("/home/frappe/frappe-bench/sites/erterp.localhost/installed_apps_v15_backup.json"))
for item in d:
    if isinstance(item, dict):
        print(item.get("app_name") or item.get("name"), "| version:", item.get("app_version") or item.get("version"), "| branch:", item.get("git_branch") or item.get("branch"))
    else:
        print(item)
PY
echo "===== flow-server site (what is it?) ====="
ls ~/frappe-bench/sites/flow-server/ 2>/dev/null | head
python3 - <<'PY'
import json, os
p = "/home/frappe/frappe-bench/sites/flow-server/site_config.json"
if os.path.exists(p):
    cfg = json.load(open(p))
    print("keys:", sorted(cfg.keys()))
    print("db_name:", cfg.get("db_name"), "db_type:", cfg.get("db_type"))
PY
