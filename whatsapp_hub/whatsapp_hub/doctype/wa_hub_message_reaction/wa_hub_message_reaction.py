# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

ALLOWED_EMOJIS = ("❤️", "👍", "😂", "😮", "😢", "🙏")


class WAHubMessageReaction(Document):
	def validate(self):
		if self.emoji not in ALLOWED_EMOJIS:
			frappe.throw(_("Emoji must be one of {0}.").format(", ".join(ALLOWED_EMOJIS)))
		existing = frappe.db.get_value(
			"WA Hub Message Reaction",
			{"message": self.message, "user": self.user, "emoji": self.emoji, "name": ["!=", self.name] if self.name else ["is", "set"]},
			"name",
		)
		if existing:
			frappe.throw(_("You have already reacted with this emoji to this message."))

		room = frappe.db.get_value("WA Hub Chat Message", self.message, "room")
		if room:
			participants = frappe.get_all(
				"WA Hub Chat Participant",
				filters={"parent": room, "parenttype": "WA Hub Chat Room"},
				pluck="user",
			)
			if self.user not in participants and "System Manager" not in frappe.get_roles(self.user):
				frappe.throw(_("You are not a participant of this chat."), frappe.PermissionError)
