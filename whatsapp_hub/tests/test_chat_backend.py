# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from frappe_whatsapp.frappe_whatsapp.doctype.whatsapp_message.whatsapp_message import WhatsAppMessage
from frappe_whatsapp.frappe_whatsapp.doctype.whatsapp_templates.whatsapp_templates import WhatsAppTemplates

from whatsapp_hub import overrides as hub_overrides
from whatsapp_hub.api import chat as hub_chat

USER1 = "wa-hub-user1@example.com"
USER2 = "wa-hub-user2@example.com"
USER3 = "wa-hub-user3@example.com"
PHONE = "919876543210"
OLD_PHONE = "919876543211"


def _ensure_user(email, full_name):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": full_name, "enabled": 1}
		).insert(ignore_permissions=True)
	user = frappe.get_doc("User", email)
	if "WhatsApp Hub User" in frappe.get_all("Role", filters={"role_name": "WhatsApp Hub User"}, pluck="name"):
		user.add_roles("WhatsApp Hub User")
	return user


def _ensure_whatsapp_account():
	if frappe.db.exists("WhatsApp Account", {"account_name": "WA Hub Test"}):
		return frappe.db.get_value("WhatsApp Account", {"account_name": "WA Hub Test"}, "name")
	doc = frappe.get_doc(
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
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def _insert_incoming(phone, message, backdate_hours=0):
	doc = frappe.get_doc(
		{
			"doctype": "WhatsApp Message",
			"type": "Incoming",
			"from": phone,
			"message": message,
			"content_type": "text",
			"profile_name": "Test Customer",
			"message_id": f"wamid.incoming.{phone}.{frappe.generate_hash(length=6)}",
		}
	)
	doc.insert(ignore_permissions=True)
	if backdate_hours:
		frappe.db.set_value(
			"WhatsApp Message", doc.name, "creation",
			frappe.utils.add_to_date(doc.creation, hours=-backdate_hours),
			update_modified=False,
		)
	return doc


class TestWhatsAppHubBackend(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		_ensure_user(USER1, "Hub One")
		_ensure_user(USER2, "Hub Two")
		_ensure_user(USER3, "Hub Three Outsider")
		# Tests run in alphabetical order and share committed seed data;
		# clear any assignment/state left by earlier runs on shared phones.
		if frappe.db.table_exists("tabwa_hub_chat_state"):
			frappe.db.sql(
				"DELETE FROM `tabWA Hub Chat State` WHERE phone IN (%s, %s, %s, %s, %s)",
				(PHONE, OLD_PHONE, "919876543220", "919876543221", "919876543270"),
			)
			frappe.db.commit()
		cls.account = _ensure_whatsapp_account()
		if not frappe.db.exists("Language", "en"):
			frappe.get_doc(
				{"doctype": "Language", "language_code": "en", "language_name": "English"}
			).insert(ignore_permissions=True)
		if not frappe.db.exists("WhatsApp Templates", {"template_name": "wa_hub_hello_test"}):
			# Creating a template normally posts it to Meta; mock that out.
			with patch.object(WhatsAppTemplates, "after_insert", lambda self: None):
				frappe.get_doc(
					{
						"doctype": "WhatsApp Templates",
						"template_name": "wa_hub_hello_test",
						"language": "en",
						"language_code": "en_US",
						"category": "UTILITY",
						"status": "Approved",
						"template": "Hello {{1}}",
						"sample_values": "World",
					}
				).insert(ignore_permissions=True)
		frappe.db.commit()

	def test_team_direct_chat_flow(self):
		frappe.set_user(USER2)
		result = hub_chat.open_direct_chat(USER1)
		room = result["room"]
		self.assertEqual(result["room_type"], "Direct")
		hub_chat.mark_team_read(room)  # baseline: clear messages from other tests

		frappe.set_user(USER1)
		sent = hub_chat.send_team_message(room, "Hello from team chat")
		self.assertEqual(sent["content"], "Hello from team chat")

		frappe.set_user(USER2)
		chats = hub_chat.get_chats(mode="team")
		mine = [chat for chat in chats if chat["key"] == room]
		self.assertTrue(mine)
		self.assertEqual(mine[0]["unread_count"], 1)

		conversation = hub_chat.get_team_conversation(room)
		self.assertTrue(
			any(message["name"] == sent["name"] for message in conversation["messages"])
		)
		hub_chat.mark_team_read(room)

		chats = hub_chat.get_chats(mode="team")
		mine = [chat for chat in chats if chat["key"] == room]
		self.assertEqual(mine[0]["unread_count"], 0)

	def test_external_incoming_aggregation_and_read(self):
		frappe.set_user("Administrator")
		_insert_incoming(PHONE, "Hi from WhatsApp")

		chats = hub_chat.get_chats(mode="whatsapp")
		match = [chat for chat in chats if chat["phone"] == PHONE]
		self.assertTrue(match)
		self.assertEqual(match[0]["name"], "Test Customer")
		self.assertGreaterEqual(match[0]["unread_count"], 1)
		self.assertEqual(match[0]["in_window"], 1)

		conversation = hub_chat.get_whatsapp_conversation(PHONE)
		self.assertEqual(conversation["messages"][-1]["message"], "Hi from WhatsApp")
		self.assertEqual(conversation["messages"][-1]["outgoing"], 0)

		hub_chat.mark_whatsapp_read(PHONE)
		chats = hub_chat.get_chats(mode="whatsapp")
		match = [chat for chat in chats if chat["phone"] == PHONE]
		self.assertEqual(match[0]["unread_count"], 0)

	def test_send_blocked_outside_window(self):
		frappe.set_user("Administrator")
		_insert_incoming(OLD_PHONE, "Old message", backdate_hours=30)
		with self.assertRaises(frappe.ValidationError):
			hub_chat.send_whatsapp_text(OLD_PHONE, "Should fail")

	def test_send_text_and_template_delegate(self):
		frappe.set_user("Administrator")

		def fake_send_outgoing(doc):
			doc.status = "Success"
			doc.message_id = f"wamid.test.{frappe.generate_hash(length=4)}"

		with patch.object(WhatsAppMessage, "send_outgoing", fake_send_outgoing):
			sent = hub_chat.send_whatsapp_text(PHONE, "Hello customer")
			self.assertEqual(sent["outgoing"], 1)
			self.assertEqual(sent["status"], "Success")
			self.assertTrue(sent["message_id"])

			template_name = frappe.db.get_value(
				"WhatsApp Templates", {"template_name": "wa_hub_hello_test"}, "name"
			)
			sent_template = hub_chat.send_whatsapp_template(PHONE, template_name, ["World"])
			self.assertEqual(sent_template["template"], template_name)

	def test_phone_variants_merge_and_template_display(self):
		full = "919876543290"
		short = "9876543290"
		frappe.set_user("Administrator")
		cleanup_sql = (
			"DELETE FROM `tabWhatsApp Message` WHERE "
			"RIGHT(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE("
			"COALESCE(NULLIF(`to`, ''), `from`), ' ', ''), '-', ''), '+', ''), '(', ''), ')', ''), 10) = %s"
		)
		frappe.db.sql(cleanup_sql, (short,))
		frappe.db.sql(
			"DELETE FROM `tabWA Hub Chat State` WHERE RIGHT(IFNULL(phone, ''), 10) = %s",
			(short,),
		)
		try:
			_insert_incoming(full, "Incoming from full number")
			template_name = frappe.db.get_value(
				"WhatsApp Templates", {"template_name": "wa_hub_hello_test"}, "name"
			)

			def fake_send_outgoing(doc):
				doc.status = "Success"
				doc.message_id = f"wamid.variant.{frappe.generate_hash(length=4)}"

			with patch.object(WhatsAppMessage, "send_outgoing", fake_send_outgoing):
				hub_chat._insert_whatsapp_message(
					{
						"type": "Outgoing",
						"to": short,
						"message_type": "Template",
						"content_type": "text",
						"template": template_name,
						"body_param": '{"1": "World"}',
					}
				)
				hub_chat._insert_whatsapp_message(
					{
						"type": "Outgoing",
						"to": short,
						"message": "/files/wa_hub_test.pdf",
						"message_type": "Manual",
						"content_type": "document",
						"attach": "/files/wa_hub_test.pdf",
					}
				)

			chats = [
				chat
				for chat in hub_chat.get_chats(mode="whatsapp")
				if chat["phone"][-10:] == short
			]
			self.assertEqual(len(chats), 1)
			self.assertEqual(chats[0]["key"], full)
			self.assertEqual(chats[0]["name"], "Test Customer")

			conversation = hub_chat.get_whatsapp_conversation(short)
			self.assertEqual(conversation["phone"], full)
			template_message = next(
				message for message in conversation["messages"] if message["template"] == template_name
			)
			self.assertEqual(template_message["template_body"], "Hello World")
			self.assertTrue(
				any(
					message["content_type"] == "document"
					and message["attach"] == "/files/wa_hub_test.pdf"
					for message in conversation["messages"]
				)
			)

			hub_chat.set_chat_state(mode="whatsapp", phone=full, assigned_to=USER1)
			frappe.set_user(USER1)
			merged_chat = [
				chat for chat in hub_chat.get_chats(mode="whatsapp") if chat["key"][-10:] == short
			]
			self.assertEqual(len(merged_chat), 1)
			self.assertEqual(merged_chat[0]["key"], full)
			self.assertEqual(merged_chat[0]["unread_count"], 1)
			hub_chat.mark_whatsapp_read(short)
			merged_chat = [
				chat for chat in hub_chat.get_chats(mode="whatsapp") if chat["key"][-10:] == short
			]
			self.assertEqual(merged_chat[0]["unread_count"], 0)
			conversation = hub_chat.get_whatsapp_conversation(full)
			self.assertEqual(conversation["phone"], full)
		finally:
			frappe.set_user("Administrator")
			frappe.db.sql(cleanup_sql, (short,))
			frappe.db.sql(
				"DELETE FROM `tabWA Hub Chat State` WHERE RIGHT(IFNULL(phone, ''), 10) = %s",
				(short,),
			)
			frappe.db.commit()

	def test_quotation_notification_records_template_and_pdf(self):
		"""Header-DOCUMENT notification sends must save the message + PDF for Hub."""
		frappe.set_user("Administrator")
		phone = "9876543271"
		full = "919876543271"
		template_name = frappe.db.get_value(
			"WhatsApp Templates", {"template_name": "wa_hub_quote_pdf_test"}, "name"
		)
		if not template_name:
			with patch.object(WhatsAppTemplates, "after_insert", lambda self: None):
				template = frappe.get_doc(
					{
						"doctype": "WhatsApp Templates",
						"template_name": "wa_hub_quote_pdf_test",
						"language": "en",
						"language_code": "en_US",
						"category": "UTILITY",
						"status": "Approved",
						"template": "Please find the attached quotation.",
						"header_type": "DOCUMENT",
					}
				).insert(ignore_permissions=True)
				template_name = template.name
		notif_name = "WA Hub Quotation PDF Test"
		if frappe.db.exists("WhatsApp Notification", notif_name):
			frappe.delete_doc("WhatsApp Notification", notif_name, ignore_permissions=True, force=True)
		notif = frappe.get_doc(
			{
				"doctype": "WhatsApp Notification",
				"notification_name": notif_name,
				"notification_type": "DocType Event",
				"reference_doctype": "Quotation",
				"field_name": "contact_mobile",
				"event_frequency": "All",
				"doctype_event": "After Submit",
				"template": template_name,
				"custom_attachment": 1,
				"attach": "/files/wa_hub_quote_test.pdf",
				"whatsapp_account": self.account,
			}
		).insert(ignore_permissions=True)

		class DummyQuotation:
			doctype = "User"
			name = "Administrator"

			def as_dict(self):
				return frappe._dict({"doctype": "User", "name": self.name})

		class FakeResponse:
			def json(self):
				return {"messages": [{"id": "wamid.wa_hub_quote_test"}]}

		def fake_post(*args, **kwargs):
			frappe.flags.integration_request = FakeResponse()
			return {"messages": [{"id": "wamid.wa_hub_quote_test"}]}

		try:
			notif = frappe.get_doc("WhatsApp Notification", notif_name)
			self.assertIsInstance(notif, hub_overrides.WhatsAppNotification)
			with patch(
				"frappe_whatsapp.frappe_whatsapp.doctype.whatsapp_notification."
				"whatsapp_notification.make_post_request",
				fake_post,
			):
				notif.send_template_message(DummyQuotation(), phone_no=phone)

			message = frappe.get_all(
				"WhatsApp Message",
				filters={"template": template_name, "to": phone},
				fields=["name", "message", "attach", "content_type", "template"],
				order_by="creation desc",
				limit=1,
			)
			self.assertEqual(len(message), 1)
			self.assertEqual(message[0].message, "Please find the attached quotation.")
			self.assertTrue(message[0].attach.endswith("/files/wa_hub_quote_test.pdf"))
			self.assertEqual(message[0].content_type, "document")

			conversation = hub_chat.get_whatsapp_conversation(full)
			hub_message = next(
				item for item in conversation["messages"] if item["name"] == message[0].name
			)
			self.assertEqual(hub_message["template_body"], "Please find the attached quotation.")
			self.assertEqual(hub_message["message"], "Please find the attached quotation.")
			self.assertTrue(hub_message["attach"].endswith("/files/wa_hub_quote_test.pdf"))
			chat = next(
				item
				for item in hub_chat.get_chats(mode="whatsapp")
				if item["key"][-10:] == phone[-10:]
			)
			self.assertEqual(chat["last_message"], "Please find the attached quotation.")
		finally:
			frappe.set_user("Administrator")
			frappe.db.sql(
				"DELETE FROM `tabWhatsApp Notification Log` WHERE template = %s",
				(template_name,),
			)
			frappe.db.sql(
				"DELETE FROM `tabWhatsApp Message` WHERE template = %s AND `to` = %s",
				(template_name, phone),
			)
			frappe.db.sql(
				"DELETE FROM `tabWhatsApp Profiles` WHERE number = %s",
				(full,),
			)
			frappe.db.sql(
				"DELETE FROM `tabWA Hub Chat State` WHERE RIGHT(IFNULL(phone, ''), 10) = %s",
				(phone[-10:],),
			)
			if frappe.db.exists("WhatsApp Notification", notif_name):
				frappe.delete_doc("WhatsApp Notification", notif_name, ignore_permissions=True, force=True)
			frappe.db.commit()

	def test_chat_state_pin_and_assign(self):
		phone = "919876543220"  # dedicated number (seed data owns PHONE)
		frappe.set_user("Administrator")
		# Clear leftovers from previous suite runs (shared committed DB).
		frappe.db.sql("DELETE FROM `tabWA Hub Chat State` WHERE phone = %s", (phone,))
		_insert_incoming(phone, "Message to pin")
		frappe.set_user(USER1)
		state = hub_chat.set_chat_state(
			mode="whatsapp", phone=phone, is_pinned=1, assigned_to=USER2
		)
		self.assertEqual(state["is_pinned"], 1)
		self.assertEqual(state["assigned_to"], USER2)

		# After assignment the chat is private to the assignee (+ managers):
		# the assigner loses access, the assignee keeps it.
		phones = [chat["phone"] for chat in hub_chat.get_chats(mode="whatsapp")]
		self.assertNotIn(phone, phones)
		with self.assertRaises(frappe.PermissionError):
			hub_chat.get_whatsapp_conversation(phone)

		frappe.set_user(USER2)
		phones = [chat["phone"] for chat in hub_chat.get_chats(mode="whatsapp")]
		self.assertIn(phone, phones)
		conversation = hub_chat.get_whatsapp_conversation(phone)
		self.assertEqual(conversation["messages"][-1]["message"], "Message to pin")

	def test_whatsapp_visibility_pool_and_manager(self):
		phone = "919876543212"
		frappe.set_user("Administrator")
		frappe.db.sql("DELETE FROM `tabWA Hub Chat State` WHERE phone = %s", (phone,))
		_insert_incoming(phone, "Pool message")

		# New policy: unassigned chats are manager-only (not shared pool).
		frappe.set_user(USER3)
		self.assertFalse(any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp")))
		with self.assertRaises(frappe.PermissionError):
			hub_chat.get_whatsapp_conversation(phone)
		# Manager can see + assign it.
		frappe.set_user("Administrator")
		self.assertTrue(any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp")))
		hub_chat.set_chat_state(mode="whatsapp", phone=phone, assigned_to=USER1)

		# A different user can no longer see it; assignee + manager can.
		frappe.set_user(USER2)
		self.assertFalse(any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp")))
		frappe.set_user(USER1)
		self.assertTrue(any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp")))
		frappe.set_user("Administrator")
		self.assertTrue(any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp")))

	def test_every_user_can_open_hub_assigned_only(self):
		# A regular user WITHOUT the WhatsApp Hub User role can still use Hub,
		# but only sees WhatsApp chats assigned to them.
		phone = "919876543280"
		frappe.set_user("Administrator")
		frappe.db.sql("DELETE FROM `tabWA Hub Chat State` WHERE phone = %s", (phone,))
		_insert_incoming(phone, "Assigned only message")
		hub_chat.set_chat_state(mode="whatsapp", phone=phone, assigned_to=USER3)
		# USER3 has the Hub role in fixtures via _ensure_user; strip it to prove
		# role-less access still works for assigned chats.
		frappe.db.delete("Has Role", {"parent": USER3, "parenttype": "User", "role": "WhatsApp Hub User"})
		try:
			frappe.set_user(USER3)
			hub_chat.ensure_hub_access()  # must not throw for logged-in users
			self.assertTrue(any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp")))
			conv = hub_chat.get_whatsapp_conversation(phone)
			self.assertEqual(conv["messages"][-1]["message"], "Assigned only message")
			# Other phones' unassigned chats stay hidden.
			other = "919876543281"
			frappe.set_user("Administrator")
			_insert_incoming(other, "Unassigned other")
			frappe.set_user(USER3)
			self.assertFalse(any(c["phone"] == other for c in hub_chat.get_chats(mode="whatsapp")))
		finally:
			if not frappe.db.exists(
				"Has Role", {"parent": USER3, "parenttype": "User", "role": "WhatsApp Hub User"}
			):
				frappe.get_doc(
					{
						"doctype": "Has Role",
						"parent": USER3,
						"parentfield": "roles",
						"parenttype": "User",
						"role": "WhatsApp Hub User",
					}
				).insert(ignore_permissions=True)
			frappe.clear_cache(user=USER3)
			frappe.db.commit()

	def test_search_contacts_finds_lead(self):
		frappe.set_user("Administrator")
		if not frappe.db.exists("Lead", {"mobile_no": "919000000001"}):
			frappe.get_doc(
				{"doctype": "Lead", "lead_name": "Demo Lead Person", "mobile_no": "919000000001"}
			).insert(ignore_permissions=True)
		results = hub_chat.search_contacts(mode="whatsapp", q="Demo Lead Person")
		match = [row for row in results if row.get("linked_doctype") == "Lead"]
		self.assertTrue(match)
		self.assertEqual(match[0]["phone"], "919000000001")
		contact = hub_chat._contact_map(["919000000001"]).get("9000000001")
		self.assertEqual(contact["doctype"], "Lead")

	def test_team_room_not_visible_to_outsider(self):
		frappe.set_user(USER1)
		room = hub_chat.open_direct_chat(USER2)["room"]

		frappe.set_user(USER3)
		rooms = [row.name for row in frappe.get_list("WA Hub Chat Room", fields=["name"])]
		self.assertNotIn(room, rooms)

		frappe.set_user(USER2)
		rooms = [row.name for row in frappe.get_list("WA Hub Chat Room", fields=["name"])]
		self.assertIn(room, rooms)

	def test_state_key_reused_on_second_action(self):
		# Regression: get_or_create_state looked up by doc name after autoname
		# changed to hash, so a second action (mark-read after pin) tried to
		# insert a duplicate state_key ("State Key must be unique").
		phone = "919876543221"  # dedicated number (seed data owns PHONE)
		frappe.set_user("Administrator")
		frappe.db.sql("DELETE FROM `tabWA Hub Chat State` WHERE phone = %s", (phone,))
		_insert_incoming(phone, "State reuse check")
		# Non-managers need assignment before state changes (new policy).
		hub_chat.set_chat_state(mode="whatsapp", phone=phone, assigned_to=USER1)
		frappe.set_user(USER1)
		hub_chat.set_chat_state(mode="whatsapp", phone=phone, is_pinned=1)
		hub_chat.mark_whatsapp_read(phone)  # used to throw unique error
		hub_chat.set_chat_state(mode="whatsapp", phone=phone, is_starred=1)

		states = frappe.get_all(
			"WA Hub Chat State",
			filters={"user": USER1, "chat_mode": "WhatsApp", "phone": phone},
			fields=["name", "is_pinned", "is_starred"],
		)
		self.assertEqual(len(states), 1)
		self.assertEqual(states[0].is_pinned, 1)
		self.assertEqual(states[0].is_starred, 1)

		room = hub_chat.open_direct_chat(USER2)["room"]
		hub_chat.set_chat_state(mode="team", room=room, is_pinned=1)
		hub_chat.mark_team_read(room)  # used to throw unique error
		team_states = frappe.get_all(
			"WA Hub Chat State",
			filters={"user": USER1, "chat_mode": "Team", "room": room},
			fields=["name"],
		)
		self.assertEqual(len(team_states), 1)

	def test_create_team_group_chat(self):
		frappe.set_user(USER1)
		conversation = hub_chat.create_group_chat("Test Group", [USER2, USER3])
		self.assertEqual(conversation["room_type"], "Group")
		self.assertEqual(len(conversation["participants"]), 3)
		sent = hub_chat.send_team_message(conversation["room"], "Group hello")
		self.assertEqual(sent["content"], "Group hello")

		frappe.set_user(USER3)
		chats = hub_chat.get_chats(mode="team")
		self.assertTrue(any(chat["key"] == conversation["room"] for chat in chats))

	def test_whatsapp_broadcast_fanout(self):
		recent = "919876543230"
		old = "919876543231"
		assigned = "919876543232"
		frappe.set_user("Administrator")
		_insert_incoming(recent, "Recent hi")
		_insert_incoming(old, "Old hi", backdate_hours=30)
		_insert_incoming(assigned, "Assigned hi")
		hub_chat.set_chat_state(mode="whatsapp", phone=assigned, assigned_to=USER2)

		def fake_send_outgoing(doc):
			doc.status = "Success"
			doc.message_id = f"wamid.bcast.{frappe.generate_hash(length=4)}"

		# Broadcast as manager: non-managers may only send to chats assigned
		# to them, so pool broadcasts are a manager action under the new policy.
		frappe.set_user("Administrator")
		with patch.object(WhatsAppMessage, "send_outgoing", fake_send_outgoing):
			result = hub_chat.create_whatsapp_broadcast(
				"Test Broadcast",
				"Hello everyone",
				[
					{"phone": recent, "contact_name": "Recent Person"},
					{"phone": old, "contact_name": "Old Person"},
					{"phone": assigned, "contact_name": "Assigned Person"},
				],
			)
		# As Administrator: recent + assigned both send; old is window-skipped.
		self.assertEqual(result["total_count"], 3)
		self.assertEqual(result["sent_count"], 2)
		self.assertEqual(result["skipped_count"], 1)
		self.assertEqual(result["failed_count"], 0)
		status_by_phone = {row["phone"]: row["status"] for row in result["members"]}
		self.assertEqual(status_by_phone[recent], "Sent")
		self.assertEqual(status_by_phone[old], "Skipped")
		self.assertEqual(status_by_phone[assigned], "Sent")
		self.assertTrue(
			frappe.db.exists("WhatsApp Message", {"type": "Outgoing", "to": recent})
		)
		broadcasts = hub_chat.get_whatsapp_broadcasts()
		self.assertTrue(any(row.broadcast_name == "Test Broadcast" for row in broadcasts))

	def test_team_reactions_seenby_and_reply(self):
		frappe.set_user(USER1)
		room = hub_chat.open_direct_chat(USER2)["room"]
		first = hub_chat.send_team_message(room, "React to me")
		hub_chat.send_team_message(room, "Replying to you", reply_to=first["name"])

		frappe.set_user(USER2)
		result = hub_chat.toggle_team_reaction(first["name"], "❤️")
		self.assertFalse(result["removed"])
		self.assertEqual(len(result["reactions"]), 1)
		hub_chat.mark_team_read(room)

		frappe.set_user(USER1)
		conversation = hub_chat.get_team_conversation(room)
		by_content = {message["content"]: message for message in conversation["messages"]}
		seen_msg = by_content["React to me"]
		reply_msg = by_content["Replying to you"]
		self.assertEqual(seen_msg["reactions"][0]["emoji"], "❤️")
		self.assertIn(USER2, seen_msg["seen_by"])
		self.assertEqual(reply_msg["reply_preview"]["text"], "React to me")
		self.assertEqual(reply_msg["reply_preview"]["sender_name"], "Hub One")

		# Toggling the same emoji removes the reaction.
		frappe.set_user(USER2)
		removed = hub_chat.toggle_team_reaction(first["name"], "❤️")
		self.assertTrue(removed["removed"])
		self.assertEqual(removed["reactions"], [])

	def test_whatsapp_reply_preview_and_reaction(self):
		phone = "919876543240"
		frappe.set_user("Administrator")
		incoming = _insert_incoming(phone, "Hello from customer")

		def fake_send_outgoing(doc):
			doc.status = "Success"
			doc.message_id = f"wamid.reply.{frappe.generate_hash(length=4)}"

		with patch.object(WhatsAppMessage, "send_outgoing", fake_send_outgoing):
			sent = hub_chat.send_whatsapp_text(
				phone, "Thanks for your message", reply_to_message_id=incoming.message_id
			)
			reaction = hub_chat.send_whatsapp_reaction(phone, incoming.message_id, "👍")
		self.assertEqual(reaction["content_type"], "reaction")
		self.assertEqual(reaction["message"], "👍")

		conversation = hub_chat.get_whatsapp_conversation(phone)
		outgoing = [m for m in conversation["messages"] if m["outgoing"]]
		self.assertTrue(outgoing)
		self.assertEqual(outgoing[0]["reply_preview"]["text"], "Hello from customer")

	def test_search_messages_is_privacy_aware(self):
		phone = "919876543250"
		frappe.set_user("Administrator")
		incoming = _insert_incoming(phone, "Please resend invoice copy")
		hub_chat.set_chat_state(mode="whatsapp", phone=phone, assigned_to=USER2)

		# Assignee finds it; another hub user does not (assigned = private).
		frappe.set_user(USER2)
		hits = hub_chat.search_messages(q="invoice copy", mode="whatsapp")
		self.assertTrue(any(hit["key"] == phone and hit["message_name"] == incoming.name for hit in hits))

		frappe.set_user(USER1)
		hits = hub_chat.search_messages(q="invoice copy", mode="whatsapp")
		self.assertFalse(any(hit["key"] == phone for hit in hits))

		# Team search only returns rooms the searcher participates in.
		frappe.set_user(USER1)
		room = hub_chat.open_direct_chat(USER2)["room"]
		sent = hub_chat.send_team_message(room, "Searchable team phrase zebra")
		frappe.set_user(USER2)
		team_hits = hub_chat.search_messages(q="zebra", mode="team")
		self.assertTrue(any(hit["message_name"] == sent["name"] for hit in team_hits))
		frappe.set_user(USER3)
		team_hits = hub_chat.search_messages(q="zebra", mode="team")
		self.assertFalse(any(hit["message_name"] == sent["name"] for hit in team_hits))

	def test_search_conversation_messages_full_history(self):
		frappe.set_user(USER1)
		room = hub_chat.open_direct_chat(USER2)["room"]
		hub_chat.send_team_message(room, "Ancient history needle phrase")
		hub_chat.send_team_message(room, "ordinary follow-up")

		frappe.set_user(USER2)
		result = hub_chat.search_conversation_messages(mode="team", key=room, q="needle phrase")
		self.assertEqual(result["total"], 1)
		self.assertEqual(result["matches"][0]["text"], "Ancient history needle phrase")

		# Outsider cannot search this room at all.
		frappe.set_user(USER3)
		with self.assertRaises(frappe.PermissionError):
			hub_chat.search_conversation_messages(mode="team", key=room, q="needle")

		# WhatsApp: full history across the phone conversation.
		phone = "919876543260"
		frappe.set_user("Administrator")
		_insert_incoming(phone, "Old invoice from last year")
		_insert_incoming(phone, "New invoice")
		wa = hub_chat.search_conversation_messages(mode="whatsapp", key=phone, q="invoice")
		self.assertGreaterEqual(wa["total"], 2)
		self.assertEqual(wa["matches"][0]["text"], "Old invoice from last year")

	def test_legacy_whatsapp_contact_fallback(self):
		# Simulates the orphaned tabWhatsApp Contact from removed whatsapp_chat:
		# Hub must read name/assignee from it (read-only) when no ERPNext
		# contact matches, and must respect its email as the assignee.
		phone = "919876543270"
		frappe.db.commit()
		# DDL causes implicit commit in MariaDB — use sql_ddl outside the test txn.
		frappe.db.sql_ddl("DROP TABLE IF EXISTS `tabWhatsApp Contact`")
		frappe.db.sql_ddl(
			"""
			CREATE TABLE `tabWhatsApp Contact` (
				name varchar(140) PRIMARY KEY,
				contact_name varchar(140),
				mobile_no varchar(140),
				email varchar(140),
				last_message longtext
			)
			"""
		)
		frappe.db.sql(
			"INSERT INTO `tabWhatsApp Contact` (name, contact_name, mobile_no, email) VALUES (%s, %s, %s, %s)",
			("legacy-1", "Legacy Person", phone, USER2),
		)
		frappe.db.commit()
		try:
			contact = hub_chat._contact_map([phone]).get(phone[-10:])
			self.assertEqual(contact["label"], "Legacy Person")
			self.assertEqual(hub_chat._assigned_for_phone(phone), USER2)

			frappe.set_user("Administrator")
			_insert_incoming(phone, "Legacy Person")
			frappe.set_user(USER1)
			self.assertFalse(
				any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp"))
			)
			frappe.set_user(USER2)
			self.assertTrue(
				any(c["phone"] == phone for c in hub_chat.get_chats(mode="whatsapp"))
			)
		finally:
			# Clean Hub states created by this test so other tests reusing
			# PHONE/USER2 are not polluted by the legacy assignment.
			frappe.db.sql("DELETE FROM `tabWA Hub Chat State` WHERE phone = %s", (phone,))
			frappe.db.commit()
			frappe.db.sql_ddl("DROP TABLE IF EXISTS `tabWhatsApp Contact`")
			frappe.db.commit()

	def test_templates_listed(self):
		frappe.set_user("Administrator")
		templates = hub_chat.get_templates()
		match = [t for t in templates if t["template_name"] == "wa_hub_hello_test"]
		self.assertTrue(match)
		self.assertEqual(match[0]["param_count"], 1)

	def test_state_write_retries_conflict(self):
		attempts = {"count": 0}

		def flaky():
			attempts["count"] += 1
			if attempts["count"] < 3:
				raise frappe.QueryDeadlockError(
					1020, "Record has changed since last read in table 'tabWA Hub Chat State'"
				)
			return "ok"

		with (
			patch.object(hub_chat.time, "sleep", lambda *_args: None),
			patch.object(frappe.db, "rollback", lambda *_args, **_kwargs: None),
		):
			self.assertEqual(hub_chat._run_state_write(flaky), "ok")
		self.assertEqual(attempts["count"], 3)

	def test_mark_read_swallows_persistent_conflict(self):
		# A concurrent state write must never surface the 409 deadlock toast
		# during mark-read (it used to appear right after sending a template).
		frappe.set_user("Administrator")
		try:
			with (
				patch.object(
					hub_chat,
					"_run_state_write",
					side_effect=frappe.QueryDeadlockError(
						1020, "Record has changed since last read in table 'tabWA Hub Chat State'"
					),
				),
				patch.object(frappe.db, "rollback", lambda *_args, **_kwargs: None),
				patch.object(frappe, "log_error", lambda *_args, **_kwargs: None),
			):
				result = hub_chat.mark_whatsapp_read(PHONE)
			self.assertEqual(result, {"phone": PHONE, "unread_count": 0})
		finally:
			frappe.set_user("Administrator")
