import json
from unittest.mock import patch

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

from frappe.model.document import Document
from frappe_whatsapp.frappe_whatsapp.doctype.whatsapp_notification import (
    whatsapp_notification as wn,
)
from whatsapp_hub.api import chat as hub_chat

TEST_PHONE = "919876543299"
QUOTATION = "SAL-QTN-2026-00299"
TEMPLATE = "Quotationwithfile-"

for leftover in frappe.get_all("WhatsApp Message", filters={"to": TEST_PHONE}, pluck="name"):
    frappe.delete_doc("WhatsApp Message", leftover, ignore_permissions=True, force=True)
if frappe.db.exists("WhatsApp Profiles", {"number": TEST_PHONE}):
    frappe.delete_doc("WhatsApp Profiles", frappe.db.get_value("WhatsApp Profiles", {"number": TEST_PHONE}, "name"), ignore_permissions=True, force=True)
frappe.db.commit()

print("controller:", type(frappe.get_doc("WhatsApp Notification", "Quotation Sending on Submit")).__mro__[:2])

quotation = frappe.get_doc("Quotation", QUOTATION)
notif = frappe.get_doc("WhatsApp Notification", "Quotation Sending on Submit")

posted = {}


class FakeResponse:
    def json(self):
        return {"messages": [{"id": "wamid.wa_hub_quote_verify"}]}


def fake_post(url, headers=None, data=None, **kwargs):
    posted["url"] = url
    posted["data"] = json.loads(data)
    frappe.flags.integration_request = FakeResponse()
    return {"messages": [{"id": "wamid.wa_hub_quote_verify"}]}


before_logs = set(
    frappe.get_all(
        "WhatsApp Notification Log",
        filters={"template": TEMPLATE},
        pluck="name",
    )
)
before_msgs = set(
    frappe.get_all(
        "WhatsApp Message",
        filters={"template": TEMPLATE, "to": TEST_PHONE},
        pluck="name",
    )
)

with patch.object(wn, "make_post_request", fake_post), patch.object(
    Document, "get_password", lambda self, fieldname, raise_exception=True: "test-token"
):
    notif.send_template_message(quotation, phone_no=TEST_PHONE)

frappe.db.commit()

new_logs = frappe.get_all(
    "WhatsApp Notification Log",
    filters={"template": TEMPLATE, "name": ["not in", list(before_logs)]},
    fields=["name", "meta_data"],
)
print("\nnew notification logs:", new_logs)

messages = frappe.get_all(
    "WhatsApp Message",
    filters={"template": TEMPLATE, "to": TEST_PHONE},
    fields=[
        "name",
        "type",
        "to",
        "message",
        "attach",
        "content_type",
        "template",
        "template_parameters",
        "reference_doctype",
        "reference_name",
        "message_id",
        "status",
    ],
)
print("\ncreated messages:", messages)
if not messages:
    raise SystemExit("FAIL: no WhatsApp Message created")

msg = messages[0]
assert posted["data"]["template"]["components"][0]["type"] == "body", posted["data"]

conversation = hub_chat.get_whatsapp_conversation(TEST_PHONE)
hub_msg = next(m for m in conversation["messages"] if m["name"] == msg.name)
print("\nhub message:", {k: hub_msg.get(k) for k in ("name", "message", "attach", "content_type", "template", "template_name", "template_body", "outgoing")})

chats = hub_chat.get_chats(mode="whatsapp")
chat = next(c for c in chats if c["key"][-10:] == TEST_PHONE[-10:])
print("\nhub chat preview:", {k: chat.get(k) for k in ("key", "last_message", "last_time")})

assert msg.attach, "attachment missing"
assert "download_pdf" in msg.attach and "SAL-QTN-2026-00299" in msg.attach, msg.attach
assert msg.message == "Greetings from Earthtech Renewables ! We have designed and curated the optimum system for you, please find the attached quotation file for the same Thanks and regards", repr(msg.message)
assert hub_msg["template_body"].startswith("Greetings from Earthtech Renewables")
assert hub_msg["template_name"] in ("Quotationwithfile", "Quotationwithfile-")
assert hub_msg["attach"] == msg.attach
assert chat["last_message"].startswith("Greetings from Earthtech Renewables")

print("\nPASS: quotation notification persisted template + PDF and Hub renders it")

# Clean up test rows from the replica
for row in messages:
    frappe.delete_doc("WhatsApp Message", row.name, ignore_permissions=True, force=True)
for log in new_logs:
    if log.name not in before_logs:
        frappe.delete_doc("WhatsApp Notification Log", log.name, ignore_permissions=True, force=True)
frappe.db.sql(
    "DELETE FROM `tabWA Hub Chat State` WHERE RIGHT(IFNULL(phone, ''), 10) = %s",
    (TEST_PHONE[-10:],),
)
if frappe.db.exists("WhatsApp Profiles", {"number": TEST_PHONE}):
    frappe.delete_doc("WhatsApp Profiles", frappe.db.get_value("WhatsApp Profiles", {"number": TEST_PHONE}, "name"), ignore_permissions=True, force=True)
frappe.db.commit()
print("cleaned up replica test rows")
