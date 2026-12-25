import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

role = frappe.get_doc("Role", "WhatsApp Hub User")
print("role disabled:", role.disabled)
if role.disabled:
    role.disabled = 0
    role.save(ignore_permissions=True)
    frappe.db.commit()
    print("re-enabled role")

for email in ("mohammadbharmal9@gmail.com", "miyatraanil7@gmail.com"):
    doc = frappe.get_doc("User", email)
    print(email, "roles before:", [r.role for r in doc.roles])
    doc.add_roles("WhatsApp Hub User")
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    fresh = frappe.get_doc("User", email)
    print(email, "roles after :", [r.role for r in fresh.roles])

print("Has Role rows:")
for row in frappe.get_all(
    "Has Role",
    filters={"role": "WhatsApp Hub User", "parenttype": "User"},
    fields=["parent", "role"],
):
    print(" ", row.parent)
