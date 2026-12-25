import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.flags.in_test = True

from whatsapp_hub.api import chat as hub_chat

# pp.manager has NO WhatsApp Hub User role (other project's user).
frappe.set_user("pp.manager@test.localhost")
print("user:", frappe.session.user)
print("roles:", frappe.get_roles())
hub_chat.ensure_hub_access()
print("ensure_hub_access: OK (no Hub role needed)")
print("whatsapp chats (expect [] or only assigned):", len(hub_chat.get_chats(mode="whatsapp")))
print("team chats:", len(hub_chat.get_chats(mode="team")))
print("unread counts:", hub_chat.get_unread_counts())
print("page permitted:", frappe.get_doc("Page", "whatsapp-hub").is_permitted())
