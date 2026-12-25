"""Read-only compatibility verification of Hub logic against the real erterp DB.

Run from ~/frappe-bench/sites/erterp.localhost with the bench env python.
Pre-install paths only (Hub tables don't exist on erterp yet): contact map,
legacy map, bridge pool, phone grouping, window info, conversation search.
"""

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.flags.in_test = True
frappe.set_user("Administrator")

from whatsapp_hub.api import chat as hub_chat

print("bridge pool users:", hub_chat._bridge_pool_users())
print("legacy contact map size:", len(hub_chat._legacy_whatsapp_contact_map()))
print("hub tables present:", frappe.db.table_exists("tabwa_hub_chat_state"))

# Distinct incoming phones (real data)
rows = frappe.db.sql(
    """
    SELECT DISTINCT `from` AS phone_norm FROM `tabWhatsApp Message`
    WHERE type = 'Incoming' AND `from` != '' LIMIT 50
    """,
    as_dict=True,
)
phones = [hub_chat.normalize_phone(r["phone_norm"]) for r in rows]
print(f"distinct incoming phones (sample): {len(phones)}")

contacts = hub_chat._contact_map(phones)
named = {k: v for k, v in contacts.items() if v.get("label")}
print(f"contact labels resolved: {len(named)}/{len(phones)}")
for last10, info in list(named.items())[:8]:
    print("  ...", last10[-4:], info)

# Conversation search (full history) on a real phone
if phones:
    phone = phones[0]
    result = hub_chat.search_conversation_messages(mode="whatsapp", key=phone, q="a")
    print(f"full-history search phone={phone[-4:]} q='a': total={result['total']}")
    window = hub_chat._window_info(phone)
    print(" window info:", window)

# Global message search needs Hub state table for assignments -> skip until install.
print("global search_messages: SKIPPED until install (needs WA Hub Chat State)")

frappe.set_user("miyatraanil7@gmail.com")
print("\nAnil roles:", frappe.get_roles("miyatraanil7@gmail.com"))
try:
    hub_chat.ensure_hub_access()
    print("Anil hub access: granted")
except Exception as exc:  # noqa: BLE001
    print("Anil hub access: DENIED (expected until role granted) ->", str(exc)[:120])
