"""Local lifecycle proof: snapshot other apps -> uninstall Hub -> verify clean -> reinstall.

Run from ~/frappe-bench/sites/test.localhost with the bench env python
while bench redis is up. Uninstall/reinstall are driven from the shell
script (dev-setup/lifecycle-test.sh) because they need a fresh process;
this script only snapshots and verifies state.
"""

import sys

import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

mode = sys.argv[1] if len(sys.argv) > 1 else "before"

if mode == "before":
    print("BEFORE apps:", [a for a in frappe.get_installed_apps(_ensure_on_bench=True)])
    print("BEFORE site apps:", frappe.get_installed_apps())
    print("BEFORE companies:", frappe.db.get_all("Company", pluck="name"))
    print("BEFORE whatsapp_messages:", frappe.db.count("WhatsApp Message"))
    print("BEFORE hub_rooms:", frappe.db.count("WA Hub Chat Room"))
    print("BEFORE hub_messages:", frappe.db.count("WA Hub Chat Message"))
    print("BEFORE hub_role_exists:", bool(frappe.db.exists("Role", "WhatsApp Hub User")))
    print("BEFORE page_exists:", bool(frappe.db.exists("Page", "whatsapp-hub")))
    for table in [
        "tabWA Hub Chat Room",
        "tabWA Hub Chat Message",
        "tabWA Hub Chat State",
        "tabWA Hub Broadcast",
    ]:
        print(f"BEFORE table {table}: exists={frappe.db.table_exists(table)}")

elif mode == "after-uninstall":
    print("AFTER apps:", frappe.get_installed_apps())
    print("AFTER companies:", frappe.db.get_all("Company", pluck="name"))
    print("AFTER whatsapp_messages:", frappe.db.count("WhatsApp Message"))
    print("AFTER hub_role_exists:", bool(frappe.db.exists("Role", "WhatsApp Hub User")))
    print("AFTER page_exists:", bool(frappe.db.exists("Page", "whatsapp-hub")))
    for table in [
        "tabWA Hub Chat Room",
        "tabWA Hub Chat Message",
        "tabWA Hub Chat State",
        "tabWA Hub Broadcast",
    ]:
        print(f"AFTER table {table}: exists={frappe.db.table_exists(table)}")
    print("AFTER erpnext intact (Currency INR):", frappe.db.get_value("Currency", "INR", "enabled"))
    print("AFTER frappe_whatsapp intact (templates):", frappe.db.count("WhatsApp Templates"))

elif mode == "after-reinstall":
    print("REINSTALLED apps:", frappe.get_installed_apps())
    print("REINSTALLED companies:", frappe.db.get_all("Company", pluck="name"))
    print("REINSTALLED whatsapp_messages:", frappe.db.count("WhatsApp Message"))
    print("REINSTALLED hub_role_exists:", bool(frappe.db.exists("Role", "WhatsApp Hub User")))
    print("REINSTALLED page_exists:", bool(frappe.db.exists("Page", "whatsapp-hub")))
    print("REINSTALLED hub_rooms (fresh, expect 0):", frappe.db.count("WA Hub Chat Room"))
