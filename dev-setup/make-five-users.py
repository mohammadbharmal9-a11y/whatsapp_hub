"""Create five demo users on the LOCAL test site and seed interactions between them.

Users (password Hub1234! — LOCAL DEV ONLY, WhatsApp Hub User role):
  hub1@example.com  hub2@example.com  hub3@example.com
  hub4@example.com  hub5@example.com

Seeded interactions (idempotent by message content):
- hub1 -> hub2 direct team message
- hub1 -> hub3 direct team message
- Group "Demo Team" = hub1 + hub4 + hub5 (hub3/hub2 are NOT members):
  hub1 and hub5 send group messages (privacy demo: hub3 must not see it).

Run from ~/frappe-bench/sites/test.localhost with the bench env python
while bench redis is up (bench start running):
  ~/frappe-bench/env/bin/python "/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/make-five-users.py"
"""

import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.flags.in_test = True
frappe.set_user("Administrator")

PASSWORD = "Hub1234!"
USERS = [
    ("hub1@example.com", "Hub One"),
    ("hub2@example.com", "Hub Two"),
    ("hub3@example.com", "Hub Three"),
    ("hub4@example.com", "Hub Four"),
    ("hub5@example.com", "Hub Five"),
]


def ensure_user(email, first_name):
    if not frappe.db.exists("User", email):
        doc = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first_name,
                "enabled": 1,
                "new_password": PASSWORD,
            }
        )
        doc.insert(ignore_permissions=True)
        print("created", email)
    else:
        doc = frappe.get_doc("User", email)
        doc.new_password = PASSWORD
        doc.enabled = 1
        doc.save(ignore_permissions=True)
        print("updated", email)
    if "WhatsApp Hub User" not in [row.role for row in doc.roles]:
        doc.add_roles("WhatsApp Hub User")
    return doc


for email, name in USERS:
    ensure_user(email, name)
frappe.db.commit()

from whatsapp_hub.api import chat as hub_chat

DIRECT_12 = "Demo: Hub One to Hub Two"
DIRECT_13 = "Demo: Hub One to Hub Three"
GROUP_1 = "Demo group: Hub One here - founders + ops only"
GROUP_5 = "Demo group: Hub Five replying (group only)"


def send_once(sender, room, content):
    if frappe.db.exists("WA Hub Chat Message", {"room": room, "sender": sender, "content": content}):
        print(f"already exists: {sender} in {room}")
        return
    frappe.set_user(sender)
    hub_chat.send_team_message(room, content)
    print(f"sent: {sender} -> {room}: {content[:40]}")


frappe.set_user("hub1@example.com")
room12 = hub_chat.open_direct_chat("hub2@example.com")["room"]
send_once("hub1@example.com", room12, DIRECT_12)
room13 = hub_chat.open_direct_chat("hub3@example.com")["room"]
send_once("hub1@example.com", room13, DIRECT_13)

# Group hub1+hub4+hub5 titled "Demo Team" (reuse if already seeded).
group_room = None
for row in frappe.get_all(
    "WA Hub Chat Room", filters={"room_type": "Group", "title": "Demo Team"}, fields=["name"]
):
    participants = set(
        frappe.get_all(
            "WA Hub Chat Participant",
            filters={"parent": row.name, "parenttype": "WA Hub Chat Room"},
            pluck="user",
        )
    )
    if participants == {"hub1@example.com", "hub4@example.com", "hub5@example.com"}:
        group_room = row.name
        break
if not group_room:
    frappe.set_user("hub1@example.com")
    group_room = hub_chat.create_group_chat(
        "Demo Team", ["hub4@example.com", "hub5@example.com"]
    )["room"]
    print("created group", group_room)
else:
    print("reusing group", group_room)

send_once("hub1@example.com", group_room, GROUP_1)
send_once("hub5@example.com", group_room, GROUP_5)

frappe.db.commit()
print("DONE rooms: hub1-hub2 =", room12, "| hub1-hub3 =", room13, "| group =", group_room)
print("logins: hub1..hub5@example.com password:", PASSWORD)
