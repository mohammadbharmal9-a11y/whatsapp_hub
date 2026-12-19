# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document


class WAHubBroadcast(Document):
	def validate(self):
		phones = []
		for row in self.members:
			row.phone = re.sub(r"\D", "", row.phone or "")
			if not row.phone:
				frappe.throw(_("Each broadcast member needs a phone number."))
			phones.append(row.phone)
		if len(phones) != len(set(phones)):
			frappe.throw(_("Each phone number can appear only once in a broadcast."))
		if not phones:
			frappe.throw(_("Add at least one member to the broadcast."))
