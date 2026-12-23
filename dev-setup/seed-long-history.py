"""Seed a long team history so loaded-window (50) vs full-history search can be proven.

Creates/reuses hub2 direct room, adds 65 filler messages with one needle
message ("needle-in-haystack-42") near the start. Run from the site dir:
  ~/frappe-bench/env/bin/python ".../dev-setup/seed-long-history.py"
"""

import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.flags.in_test = True
frappe.set_user("hub1@example.com")

from whatsapp_hub.api import chat as hub_chat

room = hub_chat.open_direct_chat("hub2@example.com")["room"]

if not frappe.db.exists("WA Hub Chat Message", {"room": room, "content": "needle-in-haystack-42"}):
    hub_chat.send_team_message(room, "needle-in-haystack-42")
    for index in range(1, 66):
        hub_chat.send_team_message(room, f"filler message {index:02d}")
    print("seeded 66 messages into", room)
else:
    print("already seeded", room)

frappe.db.commit()
print("room:", room)
