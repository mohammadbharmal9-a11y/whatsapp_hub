#!/usr/bin/env bash
# Register cloned apps in erterp site_config.installed_apps (VPS order), then migrate.
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1

cp sites/erterp.localhost/site_config.json sites/erterp.localhost/site_config.json.pre-installed-fix
python3 - <<'PY'
import json
path = "/home/frappe/frappe-bench/sites/erterp.localhost/site_config.json"
cfg = json.load(open(path))
# VPS list-apps order (frappe first): frappe, payments, erpnext, hrms, india_compliance, frappe_whatsapp, crm, wa_crm_bridge(pending), whatsapp_hub(test)
desired = ["frappe", "payments", "erpnext", "hrms", "india_compliance", "frappe_whatsapp", "crm"]
current = cfg.get("installed_apps") or []
merged = []
for app in desired:
    if app not in merged:
        merged.append(app)
for app in current:
    if app not in merged:
        merged.append(app)
cfg["installed_apps"] = merged
json.dump(cfg, open(path, "w"), indent="\t")
print("installed_apps ->", merged)
PY

echo "===== migrate erterp ====="
bench --site erterp.localhost migrate 2>&1 | tail -12
echo "===== list-apps ====="
bench --site erterp.localhost list-apps 2>&1 | tail -15
