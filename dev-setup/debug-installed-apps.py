import json

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

cfg = json.load(open("/home/frappe/frappe-bench/sites/erterp.localhost/site_config.json"))
print("site_config installed_apps:", cfg.get("installed_apps"))
print("get_installed_apps():", frappe.get_installed_apps())
print("get_installed_apps(bench=True):", frappe.get_installed_apps(_ensure_on_bench=True))
print("apps on bench (frappe.get_all_apps?):")
try:
    print(" ", frappe.get_all_apps())
except Exception as exc:  # noqa: BLE001
    print("  get_all_apps failed:", exc)
from frappe.utils.change_log import get_versions

print("get_versions keys:", list(get_versions().keys()))
