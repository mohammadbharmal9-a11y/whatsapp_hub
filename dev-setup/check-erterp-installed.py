import json

print("===== patch =====")
print(open("/home/frappe/frappe-bench/apps/frappe/frappe/patches/v16_0/sync_installed_apps_to_site_config.py").read())
print("===== erterp site_config installed_apps =====")
cfg = json.load(open("/home/frappe/frappe-bench/sites/erterp.localhost/site_config.json"))
value = cfg.get("installed_apps")
print(type(value).__name__)
print(value)
