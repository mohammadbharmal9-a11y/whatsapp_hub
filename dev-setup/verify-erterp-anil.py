import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("miyatraanil7@gmail.com")
frappe.flags.in_test = True

from whatsapp_hub.api import chat as hub_chat

print("Anil roles:", frappe.get_roles())
chats = hub_chat.get_chats(mode="whatsapp")
print("Anil visible WhatsApp chats:", len(chats))
print("Anil team chats:", len(hub_chat.get_chats(mode="team")))
print("Anil unread counts:", hub_chat.get_unread_counts())
if chats:
    top = chats[0]
    print(" top:", top.get("name"), top.get("phone", "")[-4:], "unread:", top.get("unread_count"))
