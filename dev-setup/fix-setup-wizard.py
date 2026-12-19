"""Complete the ERPNext setup wizard on the local test site.

Root cause of the browser failure (country=None in ERPNext stage_fixtures):
the first wizard attempt ran with no country in args. The frappe stage was
marked complete (Installed Application.is_setup_complete) but System
Settings.country stayed empty. On later attempts frappe skips its stage and
set_missing_values() overwrites every task's args with the (empty) System
Settings values, so ERPNext receives country=None and crashes.

Fix: pre-seed System Settings region fields, reset per-app setup-complete
flags so the full wizard re-runs, then call setup_complete with the user's
submitted company data plus country=India, currency=INR,
timezone=Asia/Kolkata, language=English and India's default chart.
Run from ~/frappe-bench/sites/test.localhost with the bench env python so
the wizard's ../logs path resolves:
  cd ~/frappe-bench/sites/test.localhost
  ~/frappe-bench/env/bin/python "/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/fix-setup-wizard.py"
"""

import json

import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

print("before: companies =", frappe.db.get_all("Company", pluck="name"))
print("before: is_setup_complete =", frappe.is_setup_complete())
print("before: system country =", repr(frappe.db.get_single_value("System Settings", "country")))
print(
    "before: installed apps setup flags =",
    frappe.db.get_all(
        "Installed Application",
        fields=["app_name", "is_setup_complete"],
        order_by="app_name asc",
    ),
)

if frappe.is_setup_complete():
    print("setup already complete, nothing to do")
    raise SystemExit(0)

# 1) Pre-seed System Settings region fields (set_missing_values reads these).
country_doc = frappe.get_cached_value(
    "Country", "India", ["date_format", "time_format"], as_dict=True
)
frappe.db.set_single_value(
    "System Settings",
    {
        "country": "India",
        "currency": "INR",
        "time_zone": "Asia/Kolkata",
        "language": "en",
        "date_format": country_doc.date_format if country_doc else "dd-mm-yyyy",
        "time_format": country_doc.time_format if country_doc else "HH:mm:ss",
    },
)
# 2) Reset per-app setup-complete flags so no stage is skipped.
frappe.db.set_value("Installed Application", {"app_name": ["is", "set"]}, "is_setup_complete", 0)
frappe.db.commit()
print("pre-seeded System Settings country =", frappe.db.get_single_value("System Settings", "country"))

from erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts import (
    get_charts_for_country,
)

charts = get_charts_for_country("India", with_standard=True)
print("charts for India:", charts)
chart = "Standard" if "Standard" in charts else (charts[0] if charts else "Standard")
print("using chart:", chart)

args = {
    # exactly what the browser submitted
    "persona_industry": "Other",
    "persona_implementing_for": "My own business",
    "persona_company_size": "1-10",
    "persona_current_system": "Other",
    "module_accounting": 1,
    "module_stock": 1,
    "module_manufacturing": 1,
    "module_projects": 1,
    "company_name": "X",
    "company_abbr": "X",
    "fy_start_date": "2026-04-01",
    "fy_end_date": "2027-03-31",
    # missing region fields (root cause of the crash)
    "country": "India",
    "currency": "INR",
    "timezone": "Asia/Kolkata",
    "language": "English",
    "chart_of_accounts": chart,
    "domain": "",
}

from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

result = setup_complete(args=json.dumps(args))
print("setup_complete result:", result)
frappe.db.commit()

print("companies:", frappe.db.get_all("Company", pluck="name"))
print("is_setup_complete:", frappe.is_setup_complete())
print("system country:", frappe.db.get_single_value("System Settings", "country"))
print("system currency:", frappe.db.get_single_value("System Settings", "currency"))
