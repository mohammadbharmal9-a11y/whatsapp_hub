import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

print("DocPerms for WhatsApp Hub User:")
for row in frappe.get_all(
    "DocPerm",
    filters={"role": "WhatsApp Hub User"},
    fields=["parent", "read", "write", "create"],
    limit=20,
):
    print(" ", row.parent, "read=", row.read, "write=", row.write, "create=", row.create)

print("Custom DocPerms:")
try:
    for row in frappe.get_all(
        "Custom DocPerm",
        filters={"role": "WhatsApp Hub User"},
        fields=["parent", "read", "write", "create"],
        limit=20,
    ):
        print(" ", row.parent, "read=", row.read, "write=", row.write, "create=", row.create)
except Exception as exc:  # noqa: BLE001
    print("  (none:", exc, ")")

# Direct Has Role rows (what add_roles inserts), ignoring cache.
for email in ("miyatraanil7@gmail.com", "mohammadbharmal9@gmail.com"):
    exists = frappe.db.exists(
        "Has Role", {"parent": email, "parenttype": "User", "role": "WhatsApp Hub User"}
    )
    print(email, "HasRole exists:", bool(exists))
    if not exists:
        frappe.get_doc(
            {
                "doctype": "Has Role",
                "parent": email,
                "parentfield": "roles",
                "parenttype": "User",
                "role": "WhatsApp Hub User",
            }
        ).insert(ignore_permissions=True)
        print("  inserted")
frappe.db.commit()
frappe.clear_cache(user="miyatraanil7@gmail.com")

frappe.set_user("miyatraanil7@gmail.com")
print("Anil roles now:", frappe.get_roles())
