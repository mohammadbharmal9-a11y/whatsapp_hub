# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

"""Compatibility overrides for third-party apps used by WhatsApp Hub."""

import frappe
from frappe_whatsapp.frappe_whatsapp.doctype.whatsapp_notification.whatsapp_notification import (
	WhatsAppNotification as ERPWhatsAppNotification,
)

NOTIFICATION_ATTACHMENT_FLAG = "wa_hub_notification_attachment"


def _header_attachment(components):
	"""Extract the PDF/image URL sent in a template header component."""
	for component in components or []:
		if not isinstance(component, dict) or component.get("type") != "header":
			continue
		for parameter in component.get("parameters") or []:
			if not isinstance(parameter, dict):
				continue
			for kind in ("document", "image"):
				payload = parameter.get(kind)
				if isinstance(payload, dict) and payload.get("link"):
					return {
						"url": payload["link"],
						"file_name": payload.get("filename") or "",
						"kind": kind,
					}
	return None


class WhatsAppNotification(ERPWhatsAppNotification):
	"""Fix template sends with document/image headers that have no body fields.

	frappe_whatsapp posts these templates to Meta successfully and then crashes
	while reading the first component as a body-parameter list
	(``components[0]["parameters"][i]["text"]``). The KeyError "'text'" is
	logged in WhatsApp Notification Log and the outgoing ``WhatsApp Message`` is
	never saved, so Hub/CRM cannot show the quotation PDF or template that the
	customer received.

	Adding an empty body component before calling the parent keeps the parent's
	parameter bookkeeping intact. The header attachment URL is stashed on
	frappe.flags so Hub's ``WhatsApp Message`` after_insert hook can save it on
	the created message (the parent drops it) without touching frappe_whatsapp.
	"""

	def notify(self, data, doc_data=None):
		template = data.get("template") if isinstance(data, dict) else None
		components = template.get("components") if isinstance(template, dict) else None
		if isinstance(components, list):
			if not any(isinstance(c, dict) and c.get("type") == "body" for c in components):
				components.insert(0, {"type": "body", "parameters": []})
			attachment = _header_attachment(components)
			if attachment:
				setattr(frappe.flags, NOTIFICATION_ATTACHMENT_FLAG, attachment)
		try:
			return super().notify(data, doc_data)
		finally:
			if hasattr(frappe.flags, NOTIFICATION_ATTACHMENT_FLAG):
				setattr(frappe.flags, NOTIFICATION_ATTACHMENT_FLAG, None)
