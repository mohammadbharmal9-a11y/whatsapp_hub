import frappe
from frappe.desk.desk_page import getpage

for site, users in [
    ("test.localhost", ["hub1@example.com", "Administrator"]),
    ("erterp.localhost", ["miyatraanil7@gmail.com", "mohammadbharmal9@gmail.com", "Administrator"]),
]:
    print(f"\n===== {site} =====")
    frappe.init(site=site, sites_path="/home/frappe/frappe-bench/sites")
    frappe.connect()
    for user in users:
        frappe.set_user(user)
        frappe.clear_cache()
        print(f"-- {user}: roles={frappe.get_roles()}")
        doc = frappe.get_doc("Page", "whatsapp-hub")
        print("   is_permitted():", doc.is_permitted())
        try:
            result = getpage("whatsapp-hub")
            docs = result if isinstance(result, dict) else getattr(frappe.response, "docs", [])
            print("   getpage: OK (docs:", len(docs) if hasattr(docs, "__len__") else docs, ")")
        except Exception as exc:  # noqa: BLE001
            # getpage raises PermissionError and also sets frappe.response["403"]
            print("   getpage ERROR:", type(exc).__name__, str(exc)[:160], "| response403:", frappe.response.get("403"))
        frappe.response = frappe._dict()
    frappe.destroy()
