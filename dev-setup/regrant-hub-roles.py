"""Re-grant WhatsApp Hub User role to local demo/test users (after a lifecycle test).

Run from ~/frappe-bench/sites/test.localhost with the bench env python.
"""

import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

role = frappe.get_doc("Role", "WhatsApp Hub User")
if role.disabled:
    role.disabled = 0
    role.save(ignore_permissions=True)
    print("re-enabled role WhatsApp Hub User")

emails = [
    "hub1@example.com",
    "hub2@example.com",
    "hub3@example.com",
    "hub4@example.com",
    "hub5@example.com",
    "wa-hub-user1@example.com",
    "wa-hub-user2@example.com",
    "wa-hub-user3@example.com",
]
for email in emails:
    if frappe.db.exists("User", email):
        frappe.get_doc("User", email).add_roles("WhatsApp Hub User")
        print("granted", email)
frappe.db.commit()
print("done")
