# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class WAHubChatRoom(Document):
	def validate(self):
		users = [row.user for row in self.participants if row.user]
		if len(users) != len(set(users)):
			frappe.throw(_("Each user can be a participant only once."))

		if self.room_type == "Direct" and len(users) != 2:
			frappe.throw(_("A direct chat needs exactly 2 participants."))

		if self.room_type == "Group":
			if not self.title:
				frappe.throw(_("Group title is required."))
			if len(users) < 1:
				frappe.throw(_("A group chat needs at least 1 participant."))

			admins = [row for row in self.participants if row.is_admin]
			if not admins and self.participants:
				self.participants[0].is_admin = 1
