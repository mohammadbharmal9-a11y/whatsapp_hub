# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

import frappe


def after_install():
	"""Create the WhatsApp Hub User role if it does not exist yet.

	Grant this role to staff who should use WhatsApp Hub chat without
	granting them System Manager. System Managers always have access.
	"""
	if not frappe.db.exists("Role", "WhatsApp Hub User"):
		frappe.get_doc(
			{
				"doctype": "Role",
				"role_name": "WhatsApp Hub User",
				"disabled": 0,
			}
		).insert(ignore_permissions=True)
