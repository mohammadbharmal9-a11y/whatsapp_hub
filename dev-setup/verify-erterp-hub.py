"""Post-install verification on erterp: grant Hub role to pool owner + you, exercise read APIs.

Run from ~/frappe-bench/sites/erterp.localhost with the bench env python.
Read-only except role grants (intended production change, reversible).
"""

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

from whatsapp_hub.api import chat as hub_chat

# Grant Hub role: you (owner) + bridge pool member Anil.
for email in ("mohammadbharmal9@gmail.com", "miyatraanil7@gmail.com"):
    if frappe.db.exists("User", email):
        frappe.get_doc("User", email).add_roles("WhatsApp Hub User")
        print("granted WhatsApp Hub User ->", email)
frappe.db.commit()

print("\n=== As Administrator: real WhatsApp chats ===")
chats = hub_chat.get_chats(mode="whatsapp")
print(f"chats visible: {len(chats)}")
for chat in chats[:5]:
    print(
        " -",
        chat["name"],
        "|",
        chat["phone"][-4:],
        "| unread:",
        chat["unread_count"],
        "| contact:",
        chat.get("contact_doctype"),
        chat.get("contact_name"),
        "| last:",
        (chat.get("last_message") or "")[:50],
    )

if chats:
    top_phone = chats[0]["phone"]
    conv = hub_chat.get_whatsapp_conversation(top_phone, limit=5)
    print(f"\nconversation {top_phone[-4:]}: {len(conv['messages'])} msgs, name={conv['name']!r}, in_window={conv['in_window']}")
    full = hub_chat.search_conversation_messages(mode="whatsapp", key=top_phone, q="a")
    print(f"full-history search 'a' in top chat: total={full['total']}")

print("\n=== Global search (real data) ===")
for query in ("invoice", "payment"):
    hits = hub_chat.search_messages(q=query, mode="whatsapp", limit=3)
    print(f" search {query!r}: {len(hits)} hits")
    for hit in hits[:2]:
        print("   ", hit.get("name"), "|", (hit.get("text") or "")[:70])

print("\n=== As Anil (bridge pool): pool visibility ===")
frappe.set_user("miyatraanil7@gmail.com")
anil_chats = hub_chat.get_chats(mode="whatsapp")
print(f"Anil visible chats: {len(anil_chats)}")
team = hub_chat.get_chats(mode="team")
print(f"Anil team chats: {len(team)} (expect 0 until he chats)")

print("\n=== As Administrator: team empty-state + state writes ===")
frappe.set_user("Administrator")
print("admin team chats:", len(hub_chat.get_chats(mode="team")))
print("counts:", hub_chat.get_unread_counts())
