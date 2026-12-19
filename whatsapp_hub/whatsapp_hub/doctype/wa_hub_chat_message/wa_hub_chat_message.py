# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now

PREVIEW_BY_TYPE = {
	"Image": "[Image]",
	"Document": "[Document]",
	"Audio": "[Audio]",
	"Video": "[Video]",
}


class WAHubChatMessage(Document):
	def validate(self):
		if not self.sender:
			self.sender = frappe.session.user

		participants = frappe.get_all(
			"WA Hub Chat Participant",
			filters={"parent": self.room, "parenttype": "WA Hub Chat Room"},
			fields=["user"],
			pluck="user",
		)
		if participants and self.sender not in participants and "System Manager" not in frappe.get_roles(self.sender):
			frappe.throw(_("You are not a participant of this chat."), frappe.PermissionError)

		if self.message_type == "Text" and not (self.content or "").strip():
			frappe.throw(_("Message text is required."))
		if self.message_type != "Text" and not self.file:
			frappe.throw(_("Attachment is required for media messages."))

	def after_insert(self):
		preview = (self.content or "").strip() or PREVIEW_BY_TYPE.get(self.message_type, "")
		frappe.db.set_value(
			"WA Hub Chat Room",
			self.room,
			{
				"last_message_at": self.creation or now(),
				"last_message_preview": preview[:250],
				"last_message_sender": self.sender,
			},
			update_modified=False,
		)
		self.publish_to_participants()

	def publish_to_participants(self):
		payload = {
			"room": self.room,
			"message": {
				"name": self.name,
				"room": self.room,
				"sender": self.sender,
				"message_type": self.message_type,
				"content": self.content,
				"file": self.file,
				"reply_to": self.reply_to,
				"creation": str(self.creation),
			},
		}
		participants = frappe.get_all(
			"WA Hub Chat Participant",
			filters={"parent": self.room, "parenttype": "WA Hub Chat Room"},
			fields=["user"],
			pluck="user",
		)
		for user in participants:
			frappe.publish_realtime("wa_hub_message", payload, user=user)
