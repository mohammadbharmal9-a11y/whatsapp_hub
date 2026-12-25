import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

print("installed (DB rows):", frappe.get_installed_apps())
print("installed (on bench):", frappe.get_installed_apps(_ensure_on_bench=True))
for doctype in ["CRM Lead", "CRM Deal", "CRM Contacts", "WhatsApp Contact"]:
    print(f"DocType {doctype}: exists={bool(frappe.db.exists('DocType', doctype))} table={frappe.db.table_exists('tab' + frappe.scrub(doctype))}")
print("tables sample:")
for row in frappe.db.sql("SHOW TABLES LIKE 'tabCRM%'", as_dict=True):
    print(" ", list(row.values())[0])
