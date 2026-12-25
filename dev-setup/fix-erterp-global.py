"""Align erterp's installed_apps global with bench apps (VPS order), then verify DocTypes."""

import json

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

desired = ["frappe", "payments", "erpnext", "hrms", "india_compliance", "frappe_whatsapp", "crm"]
bench_apps = frappe.get_all_apps()
ordered = [app for app in desired if app in bench_apps]
for app in frappe.get_installed_apps(_ensure_on_bench=True):
    if app not in ordered:
        ordered.append(app)

frappe.db.set_global("installed_apps", json.dumps(ordered))
frappe.db.commit()
print("global installed_apps ->", ordered)
print("now get_installed_apps(bench=True):", frappe.get_installed_apps(_ensure_on_bench=True))

frappe.get_single("Installed Applications").update_versions()
frappe.db.commit()
print("after update_versions, DB rows:")
for row in frappe.get_all(
    "Installed Application",
    fields=["app_name", "app_version", "git_branch"],
    order_by="idx asc",
):
    print(" ", row)
