# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document


def normalize_phone(value):
	return re.sub(r"\D", "", value or "")


class WAHubChatState(Document):
	def validate(self):
		if self.chat_mode == "WhatsApp":
			self.phone = normalize_phone(self.phone)
			if not self.phone:
				frappe.throw(_("Phone is required for a WhatsApp chat state."))
			self.room = None
		else:
			self.phone = None
			if not self.room:
				frappe.throw(_("Room is required for a team chat state."))

		self.state_key = "|".join(
			[clean for clean in [self.chat_mode, self.user, self.phone or self.room] if clean]
		)
		if not self.state_key:
			frappe.throw(_("Chat state key could not be built."))
