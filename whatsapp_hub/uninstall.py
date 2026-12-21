# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

"""Clean-removal helpers for WhatsApp Hub.

Frappe's uninstaller already drops this app's DocTypes/tables (module-scoped)
and refuses to uninstall while dependent apps are installed. This hook adds
the two app-owned leftovers Frappe does not infer from the module:

1. Export a JSON backup of Hub chat data into the site's backup folder
   *before* tables drop, so uninstall is reversible by hand.
2. Remove the `WhatsApp Hub User` role created at install time.
"""

import json
import os

import frappe

EXPORT_DOCTYPES = [
	"WA Hub Chat Room",
	"WA Hub Chat Participant",
	"WA Hub Chat Message",
	"WA Hub Message Reaction",
	"WA Hub Chat State",
	"WA Hub Broadcast",
	"WA Hub Broadcast Member",
]


def before_uninstall():
	"""Export Hub data + remove the Hub role (runs before tables drop)."""
	export_data = {}
	for doctype in EXPORT_DOCTYPES:
		if frappe.db.exists("DocType", doctype):
			export_data[doctype] = frappe.get_all(doctype, fields=["*"], ignore_permissions=True)

	backup_dir = os.path.join(frappe.utils.get_site_path(), "backups")
	os.makedirs(backup_dir, exist_ok=True)
	path = os.path.join(backup_dir, "whatsapp_hub_pre_uninstall_export.json")
	with open(path, "w", encoding="utf-8") as handle:
		json.dump(export_data, handle, default=str, indent=2)
	frappe.logger().info(f"WhatsApp Hub: pre-uninstall export written to {path}")

	# Roles assigned to users cannot be deleted (LinkExistsError) — remove
	# the assignments first, then disable the role instead of deleting it.
	if frappe.db.exists("Role", "WhatsApp Hub User"):
		users = frappe.get_all(
			"Has Role",
			filters={"role": "WhatsApp Hub User", "parenttype": "User"},
			pluck="parent",
		)
		for user in users:
			if frappe.db.exists("User", user):
				frappe.get_doc("User", user).remove_roles("WhatsApp Hub User")
		role = frappe.get_doc("Role", "WhatsApp Hub User")
		role.disabled = 1
		role.save(ignore_permissions=True)
