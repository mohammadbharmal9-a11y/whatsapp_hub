"""Seed demo users/data on the LOCAL test site so WhatsApp Hub can be tried by hand.

Creates (idempotently):
- hub1@example.com / hub2@example.com  (password Hub1234! — LOCAL DEV ONLY)
  both with the WhatsApp Hub User role.
- WhatsApp chat with "Priya Sharma" (919876543210), ASSIGNED to hub2:
  hub2 can open it, hub1 gets a permission error (assignment privacy demo).
- An unassigned WhatsApp chat from 919876543299 whose last message is >24h
  old (template-banner demo), visible to the whole pool.
- A private team direct chat hub1 -> hub2 (only participants can see it).

Run from ~/frappe-bench/sites/test.localhost with the bench env python,
while bench redis is up (bench start running):
  ~/frappe-bench/env/bin/python "/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/seed-demo.py"
"""

import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.flags.in_test = True  # allow whitelisted api calls outside a request
frappe.set_user("Administrator")

PASSWORD = "Hub1234!"  # local dev only — never reuse elsewhere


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
        print("created user", email)
    else:
        doc = frappe.get_doc("User", email)
        doc.new_password = PASSWORD
        doc.enabled = 1
        doc.save(ignore_permissions=True)
        print("reset password/enabled", email)
    role_names = [row.role for row in doc.roles]
    if "WhatsApp Hub User" not in role_names:
        doc.add_roles("WhatsApp Hub User")
    return doc


def ensure_account():
    if frappe.db.exists("WhatsApp Account", {"account_name": "WA Hub Test"}):
        return
    frappe.get_doc(
        {
            "doctype": "WhatsApp Account",
            "account_name": "WA Hub Test",
            "url": "https://graph.facebook.com",
            "version": "v22.0",
            "phone_id": "1234567890",
            "token": "test-token",
            "business_id": "111",
            "app_id": "222",
            "webhook_verify_token": "test-verify",
            "status": "Active",
            "is_default_incoming": 1,
            "is_default_outgoing": 1,
            "allow_auto_read_receipt": 0,
        }
    ).insert(ignore_permissions=True)
    print("created WA Hub Test account")


def insert_incoming(phone, profile_name, message, backdate_hours=0):
    exists = frappe.db.exists(
        "WhatsApp Message", {"from": phone, "message": message, "type": "Incoming"}
    )
    if exists:
        print("incoming already exists", phone)
        return exists
    doc = frappe.get_doc(
        {
            "doctype": "WhatsApp Message",
            "type": "Incoming",
            "from": phone,
            "message": message,
            "content_type": "text",
            "profile_name": profile_name,
            "message_id": f"wamid.demo.{phone}.{frappe.generate_hash(length=6)}",
        }
    )
    doc.insert(ignore_permissions=True)
    if backdate_hours:
        frappe.db.set_value(
            "WhatsApp Message",
            doc.name,
            "creation",
            frappe.utils.add_to_date(doc.creation, hours=-backdate_hours),
            update_modified=False,
        )
    print("inserted incoming", phone, "backdate_hours=", backdate_hours)
    return doc.name


ensure_account()
ensure_user("hub1@example.com", "Hub One")
ensure_user("hub2@example.com", "Hub Two")
frappe.db.commit()

priya_phone = "919876543210"
insert_incoming(priya_phone, "Priya Sharma", "Hi, can you share my latest invoice?")
insert_incoming("919876543299", "Old Enquiry", "I enquired last month about pricing", backdate_hours=72)
frappe.db.commit()

from whatsapp_hub.api import chat as hub_chat

# Assign Priya's chat to hub2 (assignment privacy demo).
frappe.set_user("Administrator")
hub_chat.set_chat_state(mode="whatsapp", phone=priya_phone, assigned_to="hub2@example.com")
print("assigned", priya_phone, "-> hub2@example.com")

# Private team direct chat hub1 -> hub2 (unread for hub2).
frappe.set_user("hub1@example.com")
conversation = hub_chat.open_direct_chat("hub2@example.com")
room = conversation["room"]
existing = frappe.db.exists("WA Hub Chat Message", {"room": room, "content": "Hi Hub Two, this private team chat is only between us."})
if not existing:
    hub_chat.send_team_message(room, "Hi Hub Two, this private team chat is only between us.")
    print("sent demo team message in room", room)
else:
    print("demo team message already exists in room", room)

frappe.db.commit()
print("SEED DONE")
print("logins: hub1@example.com / hub2@example.com  password:", PASSWORD)
