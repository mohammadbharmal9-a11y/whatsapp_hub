# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

import re

from frappe.model.document import Document


class WAHubBroadcastMember(Document):
	def validate(self):
		self.phone = re.sub(r"\D", "", self.phone or "")
