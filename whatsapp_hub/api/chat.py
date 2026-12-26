# Copyright (c) 2026, mohammadbharmal9-a11y and contributors
# For license information, please see license.txt

"""WhatsApp Hub chat APIs.

External (WhatsApp) chats read/aggregate the ``WhatsApp Message`` documents
created by the ``frappe_whatsapp`` app and send by inserting new
``WhatsApp Message`` documents (its controller posts to Meta before_insert).
Internal (team) chats use this app's own WA Hub Chat Room/Message DocTypes.
Per-user presentation state (pin/star/archive/mute/assign/link/read) lives in
``WA Hub Chat State``.
"""

import html
import json
import re
import time

import frappe
from frappe import _
from frappe.utils import add_to_date, get_datetime, now_datetime

HUB_ROLES = {"System Manager", "WhatsApp Hub User"}
MEDIA_LABELS = {
	"image": "[Image]",
	"document": "[Document]",
	"audio": "[Audio]",
	"video": "[Video]",
	"location": "[Location]",
	"contact": "[Contact]",
	"flow": "[Form]",
	"order": "[Order]",
	"reaction": "[Reaction]",
}

PREVIEW_LABELS = {
	"Image": "[Image]",
	"Document": "[Document]",
	"Audio": "[Audio]",
	"Video": "[Video]",
}

# SQL expression: digits-only phone from a WhatsApp Message row expression.
def _clean_phone_sql(expr):
	return (
		f"REPLACE(REPLACE(REPLACE(REPLACE(REPLACE({expr}, ' ', ''), '-', ''), '+', ''), '(', ''), ')', '')"
	)


_PHONE_KEY = _clean_phone_sql("COALESCE(NULLIF(m.`to`, ''), m.`from`)")
_PHONE10_KEY = f"RIGHT({_PHONE_KEY}, 10)"


def normalize_phone(value):
	return re.sub(r"\D", "", value or "")


def _phone10(value):
	return normalize_phone(value)[-10:]


def _canonical_phone_map(phone10s):
	"""Map last-10 -> preferred phone key across stored message variants.

	WhatsApp webhooks store ``from`` with a country prefix (e.g.
	``917990726622``) while messages sent by the API/CRM often store ``to``
	without it (``7990726622``). Group by last 10 digits and prefer the
	longest stored variant so old outgoing templates/documents and incoming
	replies land in one conversation.
	"""
	keys = sorted({_phone10(value) for value in phone10s if _phone10(value)})
	if not keys:
		return {}
	placeholders = ", ".join(["%s"] * len(keys))
	rows = frappe.db.sql(
		f"""
		SELECT phone10, phone_norm FROM (
			SELECT {_PHONE10_KEY} AS phone10, {_PHONE_KEY} AS phone_norm,
				ROW_NUMBER() OVER (
					PARTITION BY {_PHONE10_KEY}
					ORDER BY CHAR_LENGTH({_PHONE_KEY}) DESC, m.creation DESC
				) AS rn
			FROM `tabWhatsApp Message` m
			WHERE {_PHONE_KEY} != '' AND {_PHONE10_KEY} IN ({placeholders})
		) v
		WHERE v.rn = 1
		""",
		tuple(keys),
		as_dict=True,
	)
	return {row.phone10: row.phone_norm for row in rows}


def _resolve_phone_key(phone):
	digits = normalize_phone(phone)
	if not digits:
		return digits
	return _canonical_phone_map([digits[-10:]]).get(digits[-10:], digits)


def _template_info_map(template_names):
	names = sorted({name for name in template_names if name})
	if not names:
		return {}
	rows = frappe.get_all(
		"WhatsApp Templates",
		filters={"name": ["in", names]},
		fields=["name", "template_name", "template"],
		limit=500,
	)
	return {row.name: row for row in rows}


def _template_params(row):
	for field in ("body_param", "template_parameters"):
		raw = row.get(field)
		if not raw:
			continue
		try:
			parsed = json.loads(raw) if isinstance(raw, str) else raw
		except Exception:
			continue
		if isinstance(parsed, dict):
			return [str(value) for value in parsed.values()]
		if isinstance(parsed, list):
			return [str(value) for value in parsed]
	return []


def _render_template_body(body, row):
	text = strip_tags(body or "")
	if not text:
		return ""
	params = _template_params(row)

	def _replace(match):
		index = int(match.group(1)) - 1
		if 0 <= index < len(params):
			return params[index]
		return match.group(0)

	return re.sub(r"\{\{\s*(\d+)\s*\}\}", _replace, text)


def strip_tags(value):
	text = re.sub(r"<[^>]+>", " ", value or "")
	return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _ts(value):
	if not value:
		return ""
	return value.isoformat() if hasattr(value, "isoformat") else str(value)


def ensure_hub_access():
	"""Hub is open to every logged-in Desk user.

	Visibility is enforced per-chat instead (see _can_access_whatsapp):
	non-managers only see WhatsApp chats assigned to them; System Managers
	see everything. Guests are still rejected. HUB_ROLES are retained for
	backwards compatibility (existing grants keep working).
	"""
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("You do not have access to WhatsApp Hub."), frappe.PermissionError)


# ---------------------------------------------------------------------------
# WA Hub Chat State helpers
# ---------------------------------------------------------------------------

def state_key(chat_mode, user, phone=None, room=None):
	phone = normalize_phone(phone) if phone else None
	return "|".join(part for part in [chat_mode, user, phone or room] if part)


def _is_state_write_conflict(exc):
	"""True for MariaDB deadlock / snapshot-conflict / duplicate-key errors.

	Frappe maps MariaDB 1020 ("Record has changed since last read") and 1213
	(deadlock) to QueryDeadlockError, which the Desk shows as
	"Server failed to process this request because of a concurrent
	conflicting request. Please try again."
	"""
	if isinstance(exc, (frappe.QueryDeadlockError, frappe.UniqueValidationError, frappe.DuplicateEntryError)):
		return True
	args = getattr(exc, "args", None)
	return bool(args) and args[0] in (1020, 1062, 1213)


def _run_state_write(fn, attempts=4):
	"""Run an idempotent chat-state write, retrying transient conflicts.

	Concurrent mark-read calls (e.g. realtime refresh + open conversation)
	or parallel assignments on the same WA Hub Chat State row trigger
	MariaDB 1020/1213. Roll back and retry the whole unit of work.
	"""
	for attempt in range(attempts):
		try:
			return fn()
		except Exception as exc:
			if not _is_state_write_conflict(exc) or attempt == attempts - 1:
				raise
			frappe.db.rollback()
			time.sleep(0.05 * (attempt + 1))


def _find_state_name(key):
	"""Doc name for a state_key (names are hashes; never look up by name)."""
	return frappe.db.get_value("WA Hub Chat State", {"state_key": key}, "name")


def _find_phone_state_name(user, phone):
	"""Find a WhatsApp state row for this user even if stored under another
	phone variant (e.g. legacy 10-digit while the chat key now has 91 prefix)."""
	last10 = _phone10(phone)
	if not user or not last10:
		return None
	rows = frappe.db.sql(
		"""
		SELECT name FROM `tabWA Hub Chat State`
		WHERE user = %s AND chat_mode = 'WhatsApp'
			AND RIGHT(IFNULL(phone, ''), 10) = %s
		ORDER BY modified DESC LIMIT 1
		""",
		(user, last10),
	)
	return rows[0][0] if rows else None


def get_or_create_state(user, chat_mode, phone=None, room=None):
	ensure_hub_access()
	key = state_key(chat_mode, user, phone=phone, room=room)
	existing_name = _find_state_name(key)
	if not existing_name and chat_mode == "WhatsApp" and phone:
		existing_name = _find_phone_state_name(user, phone)
	if existing_name:
		return frappe.get_doc("WA Hub Chat State", existing_name)

	doc = frappe.get_doc(
		{
			"doctype": "WA Hub Chat State",
			"user": user,
			"chat_mode": chat_mode,
			"phone": normalize_phone(phone) if phone else None,
			"room": room or None,
		}
	)
	doc.insert(ignore_permissions=True)
	return doc


def _get_state_map(chat_mode):
	states = frappe.get_all(
		"WA Hub Chat State",
		filters={"user": frappe.session.user, "chat_mode": chat_mode},
		fields=[
			"name", "phone", "room", "is_pinned", "is_starred", "is_archived", "is_muted",
			"assigned_to", "linked_doctype", "linked_name", "last_read_at", "modified",
		],
	)
	key_field = "phone" if chat_mode == "WhatsApp" else "room"
	return {row.get(key_field): row for row in states if row.get(key_field)}


def _state_for_phone(state_map, phone):
	"""Resolve a state row by exact phone, falling back to last-10 match."""
	if not phone:
		return None
	state = state_map.get(phone)
	if state:
		return state
	last10 = _phone10(phone)
	matches = [
		row
		for row in state_map.values()
		if row.get("phone") and _phone10(row.get("phone")) == last10
	]
	if not matches:
		return None
	return max(matches, key=lambda row: str(row.get("modified") or ""))


def _state_payload(state):
	if not state:
		return {
			"is_pinned": 0, "is_starred": 0, "is_archived": 0, "is_muted": 0,
			"assigned_to": None, "linked_doctype": None, "linked_name": None,
			"last_read_at": "",
		}
	return {
		"is_pinned": int(state.get("is_pinned") or 0),
		"is_starred": int(state.get("is_starred") or 0),
		"is_archived": int(state.get("is_archived") or 0),
		"is_muted": int(state.get("is_muted") or 0),
		"assigned_to": state.get("assigned_to"),
		"linked_doctype": state.get("linked_doctype"),
		"linked_name": state.get("linked_name"),
		"last_read_at": _ts(state.get("last_read_at")),
	}


# ---------------------------------------------------------------------------
# WhatsApp (external) chats
# ---------------------------------------------------------------------------

def _table_exists(table):
	return bool(
		frappe.db.sql(
			"SELECT 1 FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = %s",
			(table,),
		)
	)


def _bridge_pool_users():
	"""wa_crm_bridge shared-inbox pool (WA Assignment Settings), read-only.

	On sites without that app/DocType this is simply empty.
	"""
	try:
		if not frappe.db.exists("DocType", "WA Assignment Settings"):
			return []
		doc = frappe.get_single("WA Assignment Settings")
		return [row.user for row in (doc.users or []) if getattr(row, "user", None)]
	except Exception:
		return []


def _legacy_whatsapp_contact_map():
	"""Orphaned tabWhatsApp Contact (removed whatsapp_chat app), read-only.

	Returns last10 -> {label, email} for name/assignee fallback only.
	Never writes to or deletes this table.
	"""
	result = {}
	if not _table_exists("tabWhatsApp Contact"):
		return result
	rows = frappe.db.sql(
		"SELECT contact_name, mobile_no, email FROM `tabWhatsApp Contact` LIMIT 2000",
		as_dict=True,
	)
	for row in rows:
		digits = normalize_phone(row.get("mobile_no"))
		if digits and digits[-10:] not in result:
			result[digits[-10:]] = {
				"label": (row.get("contact_name") or "").strip() or digits,
				"email": (row.get("email") or "").strip() or None,
			}
	return result


def _wa_assignment_map():
	"""Global assignment per phone: latest Hub assignment wins.

	Fallbacks (read-only, sites upgraded from whatsapp_chat/wa_crm_bridge):
	legacy WhatsApp Contact `email`. Visibility policy: every logged-in
	Desk user can open WhatsApp Hub, but non-managers only see chats
	assigned to them; System Managers see all chats (including
	unassigned). Unassigned chats are manager-only until assigned.
	"""
	result = {}
	rows = frappe.get_all(
		"WA Hub Chat State",
		filters={"chat_mode": "WhatsApp", "assigned_to": ["is", "set"]},
		fields=["phone", "assigned_to", "modified"],
		order_by="modified desc",
	)
	for row in rows:
		if not row.phone:
			continue
		phone = normalize_phone(row.phone)
		result.setdefault(phone, row.assigned_to)
		result.setdefault(f"last10:{phone[-10:]}", row.assigned_to)

	legacy = _legacy_whatsapp_contact_map()
	for last10, info in legacy.items():
		if info.get("email"):
			# Keyed by full normalized phone in Hub rows; legacy table only
			# stores mobile_no, so match by last-10 at lookup time instead.
			result.setdefault(f"legacy:{last10}", info["email"])
	return result


def _assigned_for_phone(phone):
	phone = normalize_phone(phone)
	if not phone:
		return None
	assignments = _wa_assignment_map()
	if phone in assignments:
		return assignments[phone]
	last10 = phone[-10:]
	if f"last10:{last10}" in assignments:
		return assignments[f"last10:{last10}"]
	return assignments.get(f"legacy:{last10}")


def _is_system_manager(user=None):
	return "System Manager" in frappe.get_roles(user or frappe.session.user)


def _can_access_whatsapp(phone):
	"""Strict assigned-only visibility for non-managers.

	System Managers see every WhatsApp chat (assigned or not).
	Everyone else only sees chats explicitly assigned to them
	(including legacy WhatsApp Contact email assignments).
	Unassigned chats are manager-only until assigned.
	"""
	if _is_system_manager():
		return True
	assigned = _assigned_for_phone(phone)
	return bool(assigned) and assigned == frappe.session.user


def _ensure_whatsapp_access(phone):
	ensure_hub_access()
	if not _can_access_whatsapp(phone):
		assigned = _assigned_for_phone(phone)
		if assigned:
			frappe.throw(
				_("This chat is assigned to {0}. Only the assignee can access it.").format(assigned),
				frappe.PermissionError,
			)
		frappe.throw(
			_("This chat is not assigned yet. Only a System Manager can access unassigned chats."),
			frappe.PermissionError,
		)

# Contact-like DocTypes searchable by phone, in priority order:
# (doctype, label field, mobile field). Employee's mobile field is cell_number.
# CRM Lead (frappe/crm, used by the site's CRM-link scripts) is matched when
# that app/DocType exists; Lead prefers its custom whatsapp_no when present.
CONTACT_SPECS = [
	("Customer", "customer_name", "mobile_no"),
	("Supplier", "supplier_name", "mobile_no"),
	("CRM Lead", "lead_name", "mobile_no"),
	("Lead", "lead_name", "mobile_no"),
	("Employee", "employee_name", "cell_number"),
]


def _contact_map(phones):
	"""Map last-10-digits -> {label, doctype, name} for the given phones.

	Checks Customer, Supplier, Lead and Employee mobile fields, then the
	Contact Phone child table. First match in CONTACT_SPECS order wins.
	"""
	result = {}
	last10s = sorted({phone[-10:] for phone in phones if phone and len(phone) >= 10})
	if not last10s:
		return result

	for doctype, label_field, mobile_field in CONTACT_SPECS:
		if not frappe.db.exists("DocType", doctype):
			continue
		# Lead.whatsapp_no (site custom field) wins over mobile_no when present.
		fields_to_check = [mobile_field]
		if doctype == "Lead" and frappe.db.has_column("Lead", "whatsapp_no"):
			fields_to_check = ["whatsapp_no", "mobile_no"]
		rows = []
		for check_field in fields_to_check:
			conditions = " OR ".join([f"`{check_field}` LIKE %s"] * len(last10s))
			rows.extend(
				frappe.db.sql(
					f"SELECT name, `{label_field}` AS label, `{check_field}` AS mobile "
					f"FROM `tab{doctype}` WHERE ({conditions}) LIMIT 500",
					tuple(f"%{digits}" for digits in last10s),
					as_dict=True,
				)
			)
		for row in rows:
			digits = normalize_phone(row.mobile)
			if digits and digits[-10:] not in result:
				result[digits[-10:]] = {
					"label": row.label or row.name,
					"doctype": doctype,
					"name": row.name,
				}

	conditions = " OR ".join(["p.phone LIKE %s"] * len(last10s))
	contact_rows = frappe.db.sql(
		f"""
		SELECT c.name AS name, CONCAT(IFNULL(c.first_name, ''), ' ', IFNULL(c.last_name, '')) AS label,
			p.phone AS mobile
		FROM `tabContact Phone` p
		JOIN `tabContact` c ON c.name = p.parent
		WHERE p.parenttype = 'Contact' AND ({conditions})
		LIMIT 500
		""",
		tuple(f"%{digits}" for digits in last10s),
		as_dict=True,
	)
	for row in contact_rows:
		digits = normalize_phone(row.mobile)
		label = (row.label or "").strip() or row.name
		if digits and digits[-10:] not in result:
			result[digits[-10:]] = {"label": label, "doctype": "Contact", "name": row.name}

	# Last fallback: orphaned WhatsApp Contact rows (removed whatsapp_chat).
	for last10, info in _legacy_whatsapp_contact_map().items():
		if last10 not in result:
			result[last10] = {
				"label": info["label"],
				"doctype": "WhatsApp Contact (legacy)",
				"name": last10,
			}
	return result


def _linked_label(state):
	"""Display label for a state's linked document, if any."""
	if not state or not state.get("linked_doctype") or not state.get("linked_name"):
		return None
	doctype, name = state["linked_doctype"], state["linked_name"]
	for spec_doctype, label_field, _mobile_field in CONTACT_SPECS:
		if spec_doctype == doctype:
			return frappe.db.get_value(doctype, name, label_field) or name
	if doctype == "Contact":
		row = frappe.db.get_value("Contact", name, ["first_name", "last_name"], as_dict=True)
		if row:
			return (f"{row.first_name or ''} {row.last_name or ''}").strip() or name
	return name


def _whatsapp_chats(search="", filter_name="all"):
	user = frappe.session.user
	latest_sql = f"""
		WITH normalized AS (
			SELECT m.name, m.type, m.status, m.`to`, m.`from`, m.message, m.content_type,
				m.attach, m.message_id, m.profile_name, m.whatsapp_account, m.creation,
				m.template, m.body_param, m.template_parameters,
				{_PHONE_KEY} AS phone_norm,
				{_PHONE10_KEY} AS phone10
			FROM `tabWhatsApp Message` m
			WHERE {_PHONE_KEY} != ''
		),
		latest AS (
			SELECT n.*, ROW_NUMBER() OVER (
				PARTITION BY n.phone10 ORDER BY n.creation DESC, n.name DESC
			) AS rn
			FROM normalized n
		),
		phone_keys AS (
			SELECT n.phone10, n.phone_norm AS phone_key, ROW_NUMBER() OVER (
				PARTITION BY n.phone10
				ORDER BY CHAR_LENGTH(n.phone_norm) DESC, n.creation DESC
			) AS krn
			FROM normalized n
		),
		user_states AS (
			SELECT s.phone10, s.last_read_at FROM (
				SELECT s.last_read_at, RIGHT(IFNULL(s.phone, ''), 10) AS phone10,
					ROW_NUMBER() OVER (
						PARTITION BY RIGHT(IFNULL(s.phone, ''), 10)
						ORDER BY s.modified DESC
					) AS srn
				FROM `tabWA Hub Chat State` s
				WHERE s.user = %s AND s.chat_mode = 'WhatsApp'
			) s WHERE s.srn = 1
		),
		profile_names AS (
			SELECT n.phone10, n.profile_name FROM (
				SELECT n.phone10, n.profile_name, ROW_NUMBER() OVER (
					PARTITION BY n.phone10 ORDER BY n.creation DESC
				) AS pn
				FROM normalized n
				WHERE IFNULL(n.profile_name, '') != ''
			) n WHERE n.pn = 1
		)
		SELECT
			t.name, t.type, t.status, t.`to`, t.`from`, t.message, t.content_type,
			t.attach, t.message_id, t.profile_name, t.whatsapp_account, t.creation,
			t.template, t.body_param, t.template_parameters,
			t.phone_norm, t.phone10, k.phone_key, pn.profile_name AS display_profile,
			(SELECT COUNT(*) FROM `tabWhatsApp Message` u
				WHERE u.type = 'Incoming'
				AND RIGHT({_clean_phone_sql("COALESCE(NULLIF(u.`from`, ''), u.`to`)")}, 10) = t.phone10
				AND (us.last_read_at IS NULL OR u.creation > us.last_read_at)
				AND IFNULL(u.status, '') != 'marked as read') AS unread_count
		FROM latest t
		JOIN phone_keys k ON k.phone10 = t.phone10 AND k.krn = 1
		LEFT JOIN user_states us ON us.phone10 = t.phone10
		LEFT JOIN profile_names pn ON pn.phone10 = t.phone10
		WHERE t.rn = 1
		ORDER BY t.creation DESC
	"""
	rows = frappe.db.sql(latest_sql, (user,), as_dict=True)

	last_incoming = {}
	incoming_rows = frappe.db.sql(
		f"""
		SELECT RIGHT({_clean_phone_sql("COALESCE(NULLIF(m.`from`, ''), m.`to`)")}, 10) AS phone10,
			MAX(m.creation) AS last_incoming_at
		FROM `tabWhatsApp Message` m
		WHERE m.type = 'Incoming'
		GROUP BY phone10
		""",
		as_dict=True,
	)
	for row in incoming_rows:
		last_incoming[row.phone10] = row.last_incoming_at

	states = _get_state_map("WhatsApp")
	contacts = _contact_map([row.phone_key for row in rows])
	template_map = _template_info_map([row.template for row in rows])
	assignments = _wa_assignment_map()
	is_manager = _is_system_manager()

	def _assigned(phone_value):
		if not phone_value:
			return None
		if phone_value in assignments:
			return assignments[phone_value]
		last10 = phone_value[-10:]
		if f"last10:{last10}" in assignments:
			return assignments[f"last10:{last10}"]
		return assignments.get(f"legacy:{last10}")
	now = now_datetime()
	search_text = (search or "").strip().lower()
	chats = []

	for row in rows:
		phone = row.phone_key
		# Non-managers only see chats assigned to them; managers see all.
		if not is_manager and _assigned(phone) != user:
			continue
		state = _state_for_phone(states, phone) or {}
		preview = _row_preview(row, template_map)

		contact = contacts.get(phone[-10:]) if phone else None
		name = (
			row.get("display_profile")
			or row.profile_name
			or _linked_label(state)
			or (contact["label"] if contact else None)
			or phone
		)

		last_incoming_at = last_incoming.get(phone[-10:])
		window_expires_at = add_to_date(last_incoming_at, hours=24) if last_incoming_at else None

		chat = {
			"mode": "whatsapp",
			"key": phone,
			"phone": phone,
			"name": name,
			"customer": contact["name"] if contact and contact["doctype"] == "Customer" else None,
			"contact_doctype": contact["doctype"] if contact else None,
			"contact_name": contact["name"] if contact else None,
			"last_message": preview,
			"last_time": _ts(row.creation),
			"last_outgoing": 1 if row.type == "Outgoing" else 0,
			"last_status": row.status or "",
			"last_content_type": row.content_type or "text",
			"unread_count": int(row.unread_count or 0),
			"in_window": 1 if window_expires_at and window_expires_at > now else 0,
			"window_expires_at": _ts(window_expires_at),
			**_state_payload(state if state else None),
			"assigned_to": _assigned(phone) or (state.get("assigned_to") if state else None),
		}

		if search_text and search_text not in (chat["name"] or "").lower() and search_text not in phone:
			continue
		if filter_name == "unread" and not chat["unread_count"]:
			continue
		if filter_name == "pinned" and not chat["is_pinned"]:
			continue
		if filter_name == "starred" and not chat["is_starred"]:
			continue
		if filter_name == "archived" and not chat["is_archived"]:
			continue
		if filter_name != "archived" and chat["is_archived"]:
			continue
		chats.append(chat)

	chats.sort(key=lambda c: (c["is_pinned"], c["is_archived"], c["last_time"]), reverse=True)
	return chats


def _is_raw_template_payload(text):
	"""True for frappe_whatsapp notification rows storing ``str(data['template'])``."""
	value = (text or "").strip().lower()
	if not value.startswith("{"):
		return False
	if "messaging_product" in value and "template" in value:
		return True
	return "components" in value and "language" in value and ("parameters" in value or "header" in value or "body" in value)


def _wa_message_dict(row, reply_map=None, template_map=None):
	reply_preview = None
	if reply_map and row.reply_to_message_id and row.reply_to_message_id in reply_map:
		reply_preview = reply_map[row.reply_to_message_id]
	template_name = ""
	template_body = ""
	if row.template:
		template = (template_map or {}).get(row.template)
		if template:
			template_name = template.template_name or row.template
			template_body = _render_template_body(template.template, row)
		else:
			template_name = row.template
	message = strip_tags(row.message)
	if template_body and (
		not message or message.lower() == "template message" or _is_raw_template_payload(message)
	):
		message = template_body
	return {
		"name": row.name,
		"outgoing": 1 if row.type == "Outgoing" else 0,
		"content_type": row.content_type or "text",
		"message": message,
		"attach": row.attach or "",
		"status": row.status or "",
		"creation": _ts(row.creation),
		"message_id": row.message_id or "",
		"profile_name": row.profile_name or "",
		"template": row.template or "",
		"template_name": template_name,
		"template_body": template_body,
		"is_reply": int(row.is_reply or 0),
		"reply_to_message_id": row.reply_to_message_id or "",
		"reply_preview": reply_preview,
	}


def _window_info(phone):
	row = frappe.db.sql(
		f"""
		SELECT MAX(m.creation) AS last_incoming_at
		FROM `tabWhatsApp Message` m
		WHERE m.type = 'Incoming'
			AND RIGHT({_clean_phone_sql("COALESCE(NULLIF(m.`from`, ''), m.`to`)")}, 10) = %s
		""",
		(_phone10(phone),),
		as_dict=True,
	)
	last_incoming_at = row[0].last_incoming_at if row else None
	window_expires_at = add_to_date(last_incoming_at, hours=24) if last_incoming_at else None
	return {
		"in_window": 1 if window_expires_at and window_expires_at > now_datetime() else 0,
		"window_expires_at": _ts(window_expires_at),
		"last_incoming_at": _ts(last_incoming_at),
	}


def _check_window(phone):
	info = _window_info(phone)
	if not info["in_window"]:
		frappe.throw(
			_(
				"This customer has not messaged you in the last 24 hours, so a free-form message cannot be sent. "
				"Send an approved template message instead."
			)
		)
	return info


def _row_preview(row, template_map=None):
	text = strip_tags(row.get("message"))
	if row.get("template"):
		template = (template_map or {}).get(row.get("template"))
		if template:
			rendered = _render_template_body(template.template, row)
			if rendered:
				return rendered
			if not text or text.lower() == "template message" or _is_raw_template_payload(text):
				return f"[Template] {template.template_name or row.get('template')}"
		elif not text or text.lower() == "template message" or _is_raw_template_payload(text):
			return f"[Template] {row.get('template')}"
	elif _is_raw_template_payload(text):
		text = ""
	return text or MEDIA_LABELS.get(row.get("content_type") or "", "[Message]")


@frappe.whitelist()
def get_whatsapp_conversation(phone, limit=50, before=None):
	requested = normalize_phone(phone)
	_ensure_whatsapp_access(requested)
	phone = _resolve_phone_key(requested)
	limit = max(1, min(int(limit or 50), 200))

	params = [_phone10(phone)]
	before_sql = ""
	if before:
		before_sql = " AND m.creation < %s"
		params.append(get_datetime(before))
	params.append(limit)

	rows = frappe.db.sql(
		f"""
		SELECT m.name, m.type, m.`to`, m.`from`, m.message, m.content_type, m.attach,
			m.status, m.creation, m.message_id, m.profile_name, m.template,
			m.body_param, m.template_parameters,
			m.is_reply, m.reply_to_message_id
		FROM `tabWhatsApp Message` m
		WHERE {_PHONE10_KEY} = %s{before_sql}
		ORDER BY m.creation DESC
		LIMIT %s
		""",
		tuple(params),
		as_dict=True,
	)
	rows.reverse()

	state = _state_for_phone(_get_state_map("WhatsApp"), phone)
	template_map = _template_info_map([row.template for row in rows])
	profile = next(
		(row.profile_name for row in reversed(rows) if row.get("profile_name")),
		None,
	)
	contact = _contact_map([phone]).get(phone[-10:]) if phone else None
	reply_map = {
		row.message_id: {
			"label": "You" if row.type == "Outgoing" else (row.profile_name or phone),
			"text": _row_preview(row, template_map),
		}
		for row in rows
		if row.message_id
	}

	return {
		"phone": phone,
		"name": profile or _linked_label(state) or (contact["label"] if contact else None) or phone,
		"customer": contact["name"] if contact and contact["doctype"] == "Customer" else None,
		"contact_doctype": contact["doctype"] if contact else None,
		"contact_name": contact["name"] if contact else None,
		"messages": [_wa_message_dict(row, reply_map, template_map) for row in rows],
		"state": _state_payload(state),
		**_window_info(phone),
	}


def _insert_whatsapp_message(values):
	doc = frappe.get_doc({"doctype": "WhatsApp Message", **values})
	doc.insert(ignore_permissions=True)
	return doc


@frappe.whitelist()
def send_whatsapp_text(phone, content, reply_to_message_id=None):
	phone = _resolve_phone_key(phone)
	_ensure_whatsapp_access(phone)
	content = (content or "").strip()
	if not content:
		frappe.throw(_("Message text is required."))
	_check_window(phone)

	doc = _insert_whatsapp_message(
		{
			"type": "Outgoing",
			"to": phone,
			"message": content,
			"message_type": "Manual",
			"content_type": "text",
			"reply_to_message_id": reply_to_message_id or None,
			"is_reply": 1 if reply_to_message_id else 0,
		}
	)
	return _wa_message_dict(doc)


@frappe.whitelist()
def send_whatsapp_media(phone, file_url, caption="", reply_to_message_id=None, content_type=None):
	phone = _resolve_phone_key(phone)
	_ensure_whatsapp_access(phone)
	if not file_url:
		frappe.throw(_("Attachment is required."))
	_check_window(phone)

	detected_content_type = "document"
	file_row = frappe.db.get_value("File", {"file_url": file_url}, ["file_name", "mime_type"], as_dict=True)
	if file_row and file_row.mime_type:
		mime = file_row.mime_type.split(";")[0].strip().lower()
		if mime.startswith("image/"):
			detected_content_type = "image"
		elif mime.startswith("video/"):
			detected_content_type = "video"
		elif mime.startswith("audio/"):
			detected_content_type = "audio"
	# Explicit override wins (e.g. voice notes recorded as .webm must go as audio).
	if content_type not in ("image", "document", "video", "audio"):
		content_type = detected_content_type

	doc = _insert_whatsapp_message(
		{
			"type": "Outgoing",
			"to": phone,
			"message": caption or "",
			"message_type": "Manual",
			"content_type": content_type,
			"attach": file_url,
			"reply_to_message_id": reply_to_message_id or None,
			"is_reply": 1 if reply_to_message_id else 0,
		}
	)
	return _wa_message_dict(doc)


@frappe.whitelist()
def send_whatsapp_template(phone, template, parameters=None):
	phone = _resolve_phone_key(phone)
	_ensure_whatsapp_access(phone)
	if not template or not frappe.db.exists("WhatsApp Templates", template):
		frappe.throw(_("Please select a valid WhatsApp template."))

	if isinstance(parameters, str):
		parameters = json.loads(parameters or "[]")
	parameters = [str(value) for value in (parameters or [])]
	body_param = json.dumps({str(index + 1): value for index, value in enumerate(parameters)})

	doc = _insert_whatsapp_message(
		{
			"type": "Outgoing",
			"to": phone,
			"message_type": "Template",
			"content_type": "text",
			"template": template,
			"body_param": body_param,
		}
	)
	result = _wa_message_dict(doc, template_map=_template_info_map([template]))
	if not result.get("template_body") and result.get("template_name"):
		result["template_body"] = result["template_name"]
	return result


REACTION_EMOJIS = ("❤️", "👍", "😂", "😮", "😢", "🙏")


@frappe.whitelist()
def send_whatsapp_reaction(phone, message_id, emoji):
	phone = _resolve_phone_key(phone)
	_ensure_whatsapp_access(phone)
	if emoji not in REACTION_EMOJIS:
		frappe.throw(_("Emoji must be one of {0}.").format(", ".join(REACTION_EMOJIS)))
	if not message_id:
		frappe.throw(_("Message to react to is required."))
	doc = _insert_whatsapp_message(
		{
			"type": "Outgoing",
			"to": phone,
			"message": emoji,
			"message_type": "Manual",
			"content_type": "reaction",
			"reply_to_message_id": message_id,
			"is_reply": 1,
		}
	)
	return _wa_message_dict(doc)


@frappe.whitelist()
def mark_whatsapp_read(phone):
	phone = normalize_phone(phone)
	_ensure_whatsapp_access(phone)

	def _mark():
		state = get_or_create_state(frappe.session.user, "WhatsApp", phone=phone)
		state.last_read_at = now_datetime()
		state.save(ignore_permissions=True)

	try:
		_run_state_write(_mark)
	except Exception as exc:
		if not _is_state_write_conflict(exc):
			raise
		# Marking read is best-effort; never show a 409 deadlock toast for it.
		frappe.db.rollback()
		frappe.log_error("WhatsApp Hub: mark read state update failed", frappe.get_traceback())
		return {"phone": phone, "unread_count": 0}

	latest = frappe.db.sql(
		f"""
		SELECT m.name FROM `tabWhatsApp Message` m
		WHERE m.type = 'Incoming' AND RIGHT({_clean_phone_sql("COALESCE(NULLIF(m.`from`, ''), m.`to`)")}, 10) = %s
		ORDER BY m.creation DESC LIMIT 1
		""",
		(_phone10(phone),),
	)
	if latest:
		doc = frappe.get_doc("WhatsApp Message", latest[0][0])
		account = frappe.db.get_value(
			"WhatsApp Account", doc.whatsapp_account, "allow_auto_read_receipt"
		)
		if account and doc.status != "marked as read" and doc.message_id:
			try:
				doc.send_read_receipt()
			except Exception:
				frappe.log_error("WhatsApp Hub: read receipt failed", frappe.get_traceback())

	return {"phone": phone, "unread_count": 0}


@frappe.whitelist()
def get_templates():
	ensure_hub_access()
	rows = frappe.get_all(
		"WhatsApp Templates",
		fields=[
			"name", "template_name", "actual_name", "language_code",
			"category", "status", "header_type", "sample_values", "template",
		],
		order_by="template_name asc",
	)
	templates = []
	for row in rows:
		body = strip_tags(row.template)
		placeholders = [int(n) for n in re.findall(r"\{\{(\d+)\}\}", body or "")]
		if placeholders:
			param_count = max(placeholders)
		elif row.sample_values:
			param_count = len([v for v in row.sample_values.split(",") if v.strip()])
		else:
			param_count = 0
		templates.append(
			{
				"name": row.name,
				"template_name": row.template_name,
				"actual_name": row.actual_name or row.template_name,
				"language_code": row.language_code or "",
				"category": row.category or "",
				"status": row.status or "",
				"header_type": row.header_type or "",
				"param_count": param_count,
				"body": body,
			}
		)
	return templates


# ---------------------------------------------------------------------------
# WhatsApp broadcast groups
# Meta's Cloud API has no group chats (1:1 only), so a "broadcast group" is a
# Hub-side list: one send fans out to each member's individual WhatsApp chat.
# Replies therefore arrive in the individual chats, not in a shared thread.
# ---------------------------------------------------------------------------

@frappe.whitelist()
def create_whatsapp_broadcast(name, message, members):
	ensure_hub_access()
	if isinstance(members, str):
		members = json.loads(members or "[]")
	name = (name or "").strip()
	message = (message or "").strip()
	if not name:
		frappe.throw(_("Broadcast name is required."))
	if not message:
		frappe.throw(_("Broadcast message is required."))
	if not members:
		frappe.throw(_("Select at least one contact for the broadcast."))

	member_rows = []
	seen_phones = set()
	for member in members:
		phone = _resolve_phone_key(member.get("phone"))
		if not phone or phone in seen_phones:
			continue
		seen_phones.add(phone)
		member_rows.append(
			{
				"phone": phone,
				"contact_name": member.get("contact_name") or member.get("label") or "",
				"linked_doctype": member.get("linked_doctype") or None,
				"linked_name": member.get("linked_name") or None,
				"status": "Pending",
			}
		)
	if not member_rows:
		frappe.throw(_("Select at least one contact with a phone number."))

	broadcast = frappe.get_doc(
		{
			"doctype": "WA Hub Broadcast",
			"broadcast_name": name,
			"message": message,
			"status": "Sending",
			"total_count": len(member_rows),
			"members": member_rows,
		}
	)
	broadcast.insert(ignore_permissions=True)

	sent = failed = skipped = 0
	for member in broadcast.members:
		phone = member.phone
		try:
			_ensure_whatsapp_access(phone)
		except Exception as exc:
			member.status = "Failed"
			member.error = strip_tags(str(exc))[:300]
			failed += 1
			broadcast.save(ignore_permissions=True)
			continue

		if not _window_info(phone)["in_window"]:
			member.status = "Skipped"
			member.error = _("Customer has not messaged in the last 24 hours (template needed).")
			skipped += 1
			broadcast.save(ignore_permissions=True)
			continue

		try:
			doc = _insert_whatsapp_message(
				{
					"type": "Outgoing",
					"to": phone,
					"message": message,
					"message_type": "Manual",
					"content_type": "text",
				}
			)
			member.status = "Sent"
			member.whatsapp_message = doc.name
			sent += 1
		except Exception as exc:
			member.status = "Failed"
			member.error = strip_tags(str(exc))[:300]
			failed += 1
		broadcast.save(ignore_permissions=True)

	broadcast.sent_count = sent
	broadcast.failed_count = failed
	broadcast.skipped_count = skipped
	broadcast.status = "Failed" if sent == 0 else "Sent" if failed + skipped == 0 else "Partially Failed"
	broadcast.save(ignore_permissions=True)

	return {
		"name": broadcast.name,
		"broadcast_name": broadcast.broadcast_name,
		"status": broadcast.status,
		"total_count": broadcast.total_count,
		"sent_count": sent,
		"failed_count": failed,
		"skipped_count": skipped,
		"members": [
			{
				"phone": row.phone,
				"contact_name": row.contact_name,
				"status": row.status,
				"error": row.error or "",
				"whatsapp_message": row.whatsapp_message or "",
			}
			for row in broadcast.members
		],
	}


@frappe.whitelist()
def get_whatsapp_broadcasts(limit=20):
	ensure_hub_access()
	rows = frappe.get_all(
		"WA Hub Broadcast",
		fields=[
			"name", "broadcast_name", "message", "status", "total_count",
			"sent_count", "failed_count", "skipped_count", "creation",
		],
		order_by="creation desc",
		limit=max(1, min(int(limit or 20), 100)),
	)
	for row in rows:
		row.message = strip_tags(row.message)[:120]
		row.creation = _ts(row.creation)
	return rows


# ---------------------------------------------------------------------------
# Team (internal) chats
# ---------------------------------------------------------------------------

def _team_participants(room):
	return frappe.get_all(
		"WA Hub Chat Participant",
		filters={"parent": room, "parenttype": "WA Hub Chat Room"},
		fields=["name", "user", "last_seen_at", "is_admin"],
	)


def _ensure_room_access(room):
	ensure_hub_access()
	if not frappe.db.exists("WA Hub Chat Room", room):
		frappe.throw(_("Chat room not found."), frappe.DoesNotExistError)
	participants = _team_participants(room)
	if frappe.session.user not in [row.user for row in participants] and "System Manager" not in frappe.get_roles():
		frappe.throw(_("You are not a participant of this chat."), frappe.PermissionError)
	return participants


def _escape_user(user):
	return (user or "").replace("\\", "\\\\").replace("'", "\\'")


def room_permission_query(user):
	"""Desk list restriction: non-managers only see rooms they participate in."""
	if _is_system_manager(user):
		return ""
	return (
		f"(`tabWA Hub Chat Room`.name in "
		f"(select parent from `tabWA Hub Chat Participant` where user = '{_escape_user(user)}'))"
	)


def message_permission_query(user):
	if _is_system_manager(user):
		return ""
	return (
		f"(`tabWA Hub Chat Message`.room in "
		f"(select parent from `tabWA Hub Chat Participant` where user = '{_escape_user(user)}'))"
	)


def state_permission_query(user):
	if _is_system_manager(user):
		return ""
	return f"(`tabWA Hub Chat State`.user = '{_escape_user(user)}')"


def room_has_permission(doc, user=None, raise_exception=False, **kwargs):
	user = user or frappe.session.user
	if _is_system_manager(user):
		return True
	participants = [row.user for row in getattr(doc, "participants", []) or []]
	if not participants and doc.get("name"):
		participants = frappe.get_all(
			"WA Hub Chat Participant",
			filters={"parent": doc.name, "parenttype": "WA Hub Chat Room"},
			pluck="user",
		)
	return user in participants


def message_has_permission(doc, user=None, raise_exception=False, **kwargs):
	user = user or frappe.session.user
	if _is_system_manager(user):
		return True
	room = doc.get("room") if hasattr(doc, "get") else None
	if not room:
		return False
	participants = frappe.get_all(
		"WA Hub Chat Participant",
		filters={"parent": room, "parenttype": "WA Hub Chat Room"},
		pluck="user",
	)
	return user in participants


def reaction_permission_query(user):
	if _is_system_manager(user):
		return ""
	return (
		f"(`tabWA Hub Message Reaction`.message in "
		f"(select name from `tabWA Hub Chat Message` where room in "
		f"(select parent from `tabWA Hub Chat Participant` where user = '{_escape_user(user)}')))"
	)


def reaction_has_permission(doc, user=None, raise_exception=False, **kwargs):
	user = user or frappe.session.user
	if _is_system_manager(user):
		return True
	room = frappe.db.get_value("WA Hub Chat Message", doc.get("message"), "room")
	if not room:
		return False
	participants = frappe.get_all(
		"WA Hub Chat Participant",
		filters={"parent": room, "parenttype": "WA Hub Chat Room"},
		pluck="user",
	)
	return user in participants


def state_has_permission(doc, user=None, raise_exception=False, **kwargs):
	user = user or frappe.session.user
	if _is_system_manager(user):
		return True
	return doc.get("user") == user


def _team_room_title(room_doc, participants):
	if room_doc.room_type == "Group":
		return room_doc.title or _("Group chat")
	others = [row.user for row in participants if row.user != frappe.session.user]
	if not others:
		return room_doc.title or frappe.session.user
	other = others[0]
	return frappe.db.get_value("User", other, "full_name") or other


def _serialize_team_message(row, participants, reactions_map=None, reply_map=None):
	seen_by = []
	if participants:
		seen_by = [
			participant.user
			for participant in participants
			if participant.last_seen_at and get_datetime(participant.last_seen_at) >= get_datetime(row.creation)
		]
	reply_preview = (reply_map or {}).get(row.reply_to) if row.reply_to else None
	if row.reply_to and reply_preview is None:
		# Send/realtime responses bypass get_team_conversation's reply_map.
		replied = frappe.db.get_value(
			"WA Hub Chat Message", row.reply_to, ["sender", "content", "message_type"], as_dict=True
		)
		if replied:
			reply_preview = {
				"sender_name": frappe.db.get_value("User", replied.sender, "full_name") or replied.sender,
				"text": (replied.content or "").strip()
				or PREVIEW_LABELS.get(replied.message_type, "[Message]"),
			}
	return {
		"name": row.name,
		"room": row.room,
		"sender": row.sender,
		"sender_name": frappe.db.get_value("User", row.sender, "full_name") or row.sender,
		"sender_image": frappe.db.get_value("User", row.sender, "user_image") or "",
		"message_type": row.message_type,
		"content": row.content or "",
		"file": row.file or "",
		"file_name": frappe.db.get_value("File", {"file_url": row.file}, "file_name") if row.file else "",
		"reply_to": row.reply_to or "",
		"reply_preview": reply_preview,
		"creation": _ts(row.creation),
		"seen_count": len(seen_by),
		"seen_by": seen_by,
		"reactions": (reactions_map or {}).get(row.name, []),
		"participant_count": len(participants or []),
	}


def _team_chats(search="", filter_name="all"):
	user = frappe.session.user
	room_names = frappe.get_all(
		"WA Hub Chat Participant", filters={"user": user}, fields=["parent"], pluck="parent"
	)
	rooms = (
		frappe.get_all(
			"WA Hub Chat Room",
			filters={"name": ["in", room_names]},
			fields=[
				"name", "room_type", "title", "last_message_at",
				"last_message_preview", "last_message_sender",
			],
		)
		if room_names
		else []
	)
	states = _get_state_map("Team")
	search_text = (search or "").strip().lower()
	chats = []

	for room in rooms:
		participants = _team_participants(room.name)
		me = next((row for row in participants if row.user == user), None)
		unread = 0
		if me:
			unread = frappe.db.count(
				"WA Hub Chat Message",
				filters={
					"room": room.name,
					"sender": ["!=", user],
					"creation": [">", me.last_seen_at] if me.last_seen_at else [">", "1900-01-01 00:00:00"],
				},
			)
		state = states.get(room.name) or {}
		title = _team_room_title(room, participants)
		image = ""
		if room.room_type == "Direct":
			others = [row.user for row in participants if row.user != user]
			if others:
				image = frappe.db.get_value("User", others[0], "user_image") or ""
		chat = {
			"mode": "team",
			"key": room.name,
			"room": room.name,
			"room_type": room.room_type,
			"title": title,
			"name": title,
			"participants": [row.user for row in participants],
			"image": image,
			"last_message": room.last_message_preview or "",
			"last_time": _ts(room.last_message_at),
			"last_sender": room.last_message_sender or "",
			"unread_count": int(unread or 0),
			**_state_payload(state if state else None),
		}
		if search_text and search_text not in title.lower():
			continue
		if filter_name == "unread" and not chat["unread_count"]:
			continue
		if filter_name == "pinned" and not chat["is_pinned"]:
			continue
		if filter_name == "starred" and not chat["is_starred"]:
			continue
		if filter_name == "archived" and not chat["is_archived"]:
			continue
		if filter_name != "archived" and chat["is_archived"]:
			continue
		chats.append(chat)

	chats.sort(key=lambda c: (c["is_pinned"], c["is_archived"], c["last_time"]), reverse=True)
	return chats


@frappe.whitelist()
def get_chats(mode="whatsapp", search="", filter="all"):
	ensure_hub_access()
	if mode == "team":
		return _team_chats(search=search, filter_name=filter or "all")
	return _whatsapp_chats(search=search, filter_name=filter or "all")


@frappe.whitelist()
def search_messages(q="", mode="whatsapp", limit=30):
	"""WhatsApp-style global message search (chat list search box).

	Respects the same privacy as the chat list: assigned WhatsApp chats are
	only visible to assignee + managers; team rooms only to participants.
	"""
	ensure_hub_access()
	q = (q or "").strip()
	if len(q) < 2:
		return []
	limit = max(1, min(int(limit or 30), 100))
	like = f"%{q}%"

	if mode == "team":
		room_names = frappe.get_all(
			"WA Hub Chat Participant",
			filters={"user": frappe.session.user},
			pluck="parent",
		)
		if not room_names and not _is_system_manager():
			return []
		filters = {"content": ["like", like]}
		if not _is_system_manager():
			filters["room"] = ["in", room_names]
		rows = frappe.get_all(
			"WA Hub Chat Message",
			filters=filters,
			fields=["name", "room", "sender", "content", "message_type", "creation"],
			order_by="creation desc",
			limit=limit,
		)
		rooms = {}
		if rows:
			for room_doc in frappe.get_all(
				"WA Hub Chat Room",
				filters={"name": ["in", sorted({row.room for row in rows})]},
				fields=["name", "room_type", "title"],
			):
				participants = _team_participants(room_doc.name)
				rooms[room_doc.name] = {
					"title": _team_room_title(room_doc, participants),
					"image": "",
					"participants": [row.user for row in participants],
				}
				if room_doc.room_type == "Direct":
					others = [p["user"] for p in participants if p.user != frappe.session.user]
					if others:
						rooms[room_doc.name]["image"] = (
							frappe.db.get_value("User", others[0], "user_image") or ""
						)
		results = []
		for row in rows:
			info = rooms.get(row.room) or {}
			results.append(
				{
					"mode": "team",
					"key": row.room,
					"room": row.room,
					"name": info.get("title") or row.room,
					"title": info.get("title") or row.room,
					"image": info.get("image") or "",
					"message_name": row.name,
					"message_id": "",
					"sender": row.sender,
					"sender_name": frappe.db.get_value("User", row.sender, "full_name") or row.sender,
					"text": strip_tags(row.content),
					"creation": _ts(row.creation),
					"type": "Incoming" if row.sender != frappe.session.user else "Outgoing",
				}
			)
		return results

	# WhatsApp mode: search message bodies, then drop chats the user can't access.
	rows = frappe.db.sql(
		f"""
		SELECT m.name, m.type, m.`to`, m.`from`, m.message, m.content_type,
			m.creation, m.message_id, m.profile_name,
			{_PHONE_KEY} AS phone_norm
		FROM `tabWhatsApp Message` m
		WHERE m.message LIKE %s
		ORDER BY m.creation DESC
		LIMIT %s
		""",
		(like, limit * 3),
		as_dict=True,
	)
	assignments = _wa_assignment_map()
	is_manager = _is_system_manager()
	canonical_map = _canonical_phone_map([row.phone_norm for row in rows])

	def _assigned(phone_value):
		if not phone_value:
			return None
		if phone_value in assignments:
			return assignments[phone_value]
		last10 = phone_value[-10:]
		if f"last10:{last10}" in assignments:
			return assignments[f"last10:{last10}"]
		return assignments.get(f"legacy:{last10}")
	contacts = _contact_map([row.phone_norm for row in rows])
	results = []
	for row in rows:
		last10 = _phone10(row.phone_norm)
		phone = canonical_map.get(last10, row.phone_norm)
		if not is_manager and _assigned(phone) != frappe.session.user:
			continue
		contact = contacts.get(last10) if phone else None
		name = row.profile_name or (contact["label"] if contact else None) or phone
		results.append(
			{
				"mode": "whatsapp",
				"key": phone,
				"phone": phone,
				"name": name,
				"title": name,
				"image": "",
				"message_name": row.name,
				"message_id": row.message_id or "",
				"text": strip_tags(row.message) or MEDIA_LABELS.get(row.content_type or "", "[Message]"),
				"creation": _ts(row.creation),
				"type": row.type,
				"outgoing": 1 if row.type == "Outgoing" else 0,
			}
		)
		if len(results) >= limit:
			break
	return results


@frappe.whitelist()
def search_conversation_messages(mode="team", key="", q="", limit=500):
	"""Search the *entire* history of one conversation (not just loaded messages).

	Returns matches oldest-first: [{key, creation, text}]. The client uses
	creation + key to page in the window around a match when it is not yet
	loaded (see wa_hub JS ensureSearchMatchLoaded). Privacy is identical to
	opening the conversation (participants / WhatsApp assignee rules).
	"""
	ensure_hub_access()
	q = (q or "").strip()
	if not q or not key:
		return {"matches": [], "total": 0}
	limit = max(1, min(int(limit or 500), 500))
	like = f"%{q}%"

	if mode == "team":
		_ensure_room_access(key)
		rows = frappe.get_all(
			"WA Hub Chat Message",
			filters={"room": key, "content": ["like", like]},
			fields=["name", "content", "creation"],
			order_by="creation asc",
			limit=limit,
		)
		matches = [
			{
				"key": row.name,
				"name": row.name,
				"message_id": "",
				"creation": _ts(row.creation),
				"text": strip_tags(row.content)[:200],
			}
			for row in rows
		]
		return {"matches": matches, "total": len(matches)}

	# WhatsApp: one phone conversation across all history.
	phone = normalize_phone(key)
	_ensure_whatsapp_access(phone)
	rows = frappe.db.sql(
		f"""
		SELECT m.name, m.message, m.creation, m.message_id
		FROM `tabWhatsApp Message` m
		WHERE {_PHONE10_KEY} = %s AND m.message LIKE %s
		ORDER BY m.creation ASC
		LIMIT %s
		""",
		(_phone10(phone), like, limit),
		as_dict=True,
	)
	matches = [
		{
			"key": row.message_id or row.name,
			"name": row.name,
			"message_id": row.message_id or "",
			"creation": _ts(row.creation),
			"text": strip_tags(row.message)[:200],
		}
		for row in rows
	]
	return {"matches": matches, "total": len(matches)}


@frappe.whitelist()
def open_direct_chat(other_user):
	ensure_hub_access()
	if not other_user or other_user == frappe.session.user:
		frappe.throw(_("Please select another user to chat with."))
	if not frappe.db.exists("User", other_user):
		frappe.throw(_("User {0} does not exist.").format(other_user), frappe.DoesNotExistError)

	room_name = None
	candidates = frappe.db.sql(
		"""
		SELECT parent FROM `tabWA Hub Chat Participant`
		WHERE parenttype = 'WA Hub Chat Room' AND user IN (%s, %s)
		GROUP BY parent HAVING COUNT(DISTINCT user) = 2
		""",
		(frappe.session.user, other_user),
	)
	for (candidate,) in candidates:
		if frappe.db.get_value("WA Hub Chat Room", candidate, "room_type") == "Direct":
			room_name = candidate
			break

	if not room_name:
		room = frappe.get_doc(
			{
				"doctype": "WA Hub Chat Room",
				"room_type": "Direct",
				"participants": [
					{"user": frappe.session.user},
					{"user": other_user, "is_admin": 1},
				],
			}
		)
		room.insert(ignore_permissions=True)
		room_name = room.name

	return get_team_conversation(room_name)


@frappe.whitelist()
def create_group_chat(title, participants):
	ensure_hub_access()
	if isinstance(participants, str):
		participants = json.loads(participants or "[]")
	users = []
	for user in [frappe.session.user] + list(participants or []):
		if user and user not in users:
			users.append(user)
	if len(users) < 2:
		frappe.throw(_("A group chat needs at least one other participant."))

	room = frappe.get_doc(
		{
			"doctype": "WA Hub Chat Room",
			"room_type": "Group",
			"title": (title or "").strip() or _("Group chat"),
			"participants": [
				{"user": user, "is_admin": 1 if index == 0 else 0} for index, user in enumerate(users)
			],
		}
	)
	room.insert(ignore_permissions=True)
	return get_team_conversation(room.name)


@frappe.whitelist()
def get_team_conversation(room, limit=50, before=None):
	participants = _ensure_room_access(room)
	limit = max(1, min(int(limit or 50), 200))
	filters = {"room": room}
	if before:
		filters["creation"] = ["<", get_datetime(before)]
	rows = frappe.get_all(
		"WA Hub Chat Message",
		filters=filters,
		fields=["name", "room", "sender", "message_type", "content", "file", "reply_to", "creation"],
		order_by="creation desc",
		limit=limit,
	)
	rows.reverse()
	room_doc = frappe.get_doc("WA Hub Chat Room", room)
	state = _get_state_map("Team").get(room)

	reactions_map = {}
	reaction_rows = frappe.get_all(
		"WA Hub Message Reaction",
		filters={"message": ["in", [row.name for row in rows]]} if rows else {"name": "__none__"},
		fields=["name", "message", "user", "emoji"],
		order_by="creation asc",
	)
	for reaction in reaction_rows:
		reactions_map.setdefault(reaction.message, []).append(
			{"name": reaction.name, "user": reaction.user, "emoji": reaction.emoji}
		)

	reply_map = {}
	reply_ids = {row.reply_to for row in rows if row.reply_to}
	if reply_ids:
		for replied in frappe.get_all(
			"WA Hub Chat Message",
			filters={"name": ["in", list(reply_ids)]},
			fields=["name", "sender", "content", "message_type"],
		):
			reply_map[replied.name] = {
				"sender_name": frappe.db.get_value("User", replied.sender, "full_name") or replied.sender,
				"text": (replied.content or "").strip()
				or PREVIEW_LABELS.get(replied.message_type, "[Message]"),
			}

	participant_details = []
	for row in participants:
		user_row = frappe.db.get_value(
			"User", row.user, ["full_name", "user_image"], as_dict=True
		) or {}
		participant_details.append(
			{
				"user": row.user,
				"full_name": user_row.get("full_name") or row.user,
				"image": user_row.get("user_image") or "",
				"is_admin": int(row.is_admin or 0),
			}
		)

	others = [row for row in participant_details if row["user"] != frappe.session.user]
	header_image = ""
	if room_doc.room_type == "Direct" and others:
		header_image = others[0].get("image") or ""
	me = next((row for row in participants if row.user == frappe.session.user), None)

	return {
		"room": room,
		"room_type": room_doc.room_type,
		"title": _team_room_title(room_doc, participants),
		"image": header_image,
		"my_last_seen_at": _ts(me.last_seen_at) if me else "",
		"participants": participant_details,
		"messages": [
			_serialize_team_message(row, participants, reactions_map, reply_map) for row in rows
		],
		"state": _state_payload(state),
	}


@frappe.whitelist()
def send_team_message(room, content="", file_url=None, message_type="Text", reply_to=None):
	_ensure_room_access(room)
	doc = frappe.get_doc(
		{
			"doctype": "WA Hub Chat Message",
			"room": room,
			"sender": frappe.session.user,
			"message_type": message_type or "Text",
			"content": content or "",
			"file": file_url or None,
			"reply_to": reply_to or None,
		}
	)
	doc.insert(ignore_permissions=True)
	participants = _team_participants(room)
	return _serialize_team_message(doc, participants)


@frappe.whitelist()
def toggle_team_reaction(message, emoji):
	if emoji not in REACTION_EMOJIS:
		frappe.throw(_("Emoji must be one of {0}.").format(", ".join(REACTION_EMOJIS)))
	room = frappe.db.get_value("WA Hub Chat Message", message, "room")
	if not room:
		frappe.throw(_("Message not found."), frappe.DoesNotExistError)
	participants = _ensure_room_access(room)

	existing = frappe.db.get_value(
		"WA Hub Message Reaction",
		{"message": message, "user": frappe.session.user, "emoji": emoji},
		"name",
	)
	removed = False
	if existing:
		frappe.delete_doc("WA Hub Message Reaction", existing, ignore_permissions=True)
		removed = True
	else:
		frappe.get_doc(
			{
				"doctype": "WA Hub Message Reaction",
				"message": message,
				"user": frappe.session.user,
				"emoji": emoji,
			}
		).insert(ignore_permissions=True)

	reactions = [
		{"name": row.name, "user": row.user, "emoji": row.emoji}
		for row in frappe.get_all(
			"WA Hub Message Reaction",
			filters={"message": message},
			fields=["name", "user", "emoji"],
			order_by="creation asc",
		)
	]
	payload = {"room": room, "message": message, "reactions": reactions}
	for participant in participants:
		frappe.publish_realtime("wa_hub_reaction", payload, user=participant.user)
	return {"message": message, "emoji": emoji, "removed": removed, "reactions": reactions}


@frappe.whitelist()
def mark_team_read(room):
	participants = _ensure_room_access(room)
	me = next((row for row in participants if row.user == frappe.session.user), None)

	def _mark():
		if me:
			frappe.db.set_value("WA Hub Chat Participant", me.name, "last_seen_at", now_datetime())
		state = get_or_create_state(frappe.session.user, "Team", room=room)
		state.last_read_at = now_datetime()
		state.save(ignore_permissions=True)

	try:
		_run_state_write(_mark)
	except Exception as exc:
		if not _is_state_write_conflict(exc):
			raise
		frappe.db.rollback()
		frappe.log_error("WhatsApp Hub: team mark read state update failed", frappe.get_traceback())
		return {"room": room, "unread_count": 0}

	if me:
		for participant in participants:
			if participant.user != frappe.session.user:
				frappe.publish_realtime(
					"wa_hub_seen", {"room": room, "user": frappe.session.user}, user=participant.user
				)
	return {"room": room, "unread_count": 0}


# ---------------------------------------------------------------------------
# Shared: state, search, counts, typing
# ---------------------------------------------------------------------------

@frappe.whitelist()
def set_chat_state(
	mode,
	phone=None,
	room=None,
	is_pinned=None,
	is_starred=None,
	is_archived=None,
	is_muted=None,
	assigned_to=None,
	linked_doctype=None,
	linked_name=None,
):
	ensure_hub_access()
	previous_assigned = None
	if mode == "team":
		_ensure_room_access(room)
	else:
		phone = _resolve_phone_key(phone)
		previous_assigned = _assigned_for_phone(phone)
		# State changes (pin/star/mute/link) require chat access: manager, or
		# the current assignee. Assignment itself is allowed for any logged-in
		# user (so managers/staff can claim or hand off chats cleanly):
		# assigning to self, unassigning, or manager reassign are all fine.
		# Prevents pinning/linking someone else's private chat.
		changing_assignment = assigned_to is not None
		if not changing_assignment:
			if previous_assigned and previous_assigned != frappe.session.user and not _is_system_manager():
				frappe.throw(
					_("This chat is assigned to {0}. Only the assignee can change it.").format(
						previous_assigned
					),
					frappe.PermissionError,
				)
		elif (
			previous_assigned
			and previous_assigned != frappe.session.user
			and assigned_to
			and assigned_to != frappe.session.user
			and not _is_system_manager()
		):
			# Taking someone else's chat by assigning it to a third person.
			frappe.throw(
				_("This chat is assigned to {0}. Only the assignee or a System Manager can reassign it.").format(
					previous_assigned
				),
				frappe.PermissionError,
			)

	def _to_int(value):
		return 1 if str(value).lower() in ("1", "true", "yes") else 0

	updates = {}
	for field, value in [
		("is_pinned", is_pinned),
		("is_starred", is_starred),
		("is_archived", is_archived),
		("is_muted", is_muted),
	]:
		if value is not None:
			updates[field] = _to_int(value)
	if assigned_to is not None:
		updates["assigned_to"] = assigned_to or None
	if linked_doctype is not None:
		updates["linked_doctype"] = linked_doctype or None
	if linked_name is not None:
		updates["linked_name"] = linked_name or None
	if (
		updates.get("linked_doctype")
		and updates.get("linked_name")
		and not frappe.db.exists(updates["linked_doctype"], updates["linked_name"])
	):
		frappe.throw(_("Linked document {0} / {1} does not exist.").format(
			updates["linked_doctype"], updates["linked_name"]
		))

	def _apply():
		if mode == "team":
			state = get_or_create_state(frappe.session.user, "Team", room=room)
		else:
			state = get_or_create_state(frappe.session.user, "WhatsApp", phone=phone)
		for field, value in updates.items():
			setattr(state, field, value)
		state.save(ignore_permissions=True)

		# Keep the assignee's own state in sync so visibility checks and lists
		# (which read the global assignment map / own state) stay consistent.
		if mode != "team" and "assigned_to" in updates:
			new_assignee = updates.get("assigned_to")
			if previous_assigned and previous_assigned != new_assignee:
				prev_name = _find_phone_state_name(previous_assigned, phone) or _find_state_name(
					state_key("WhatsApp", previous_assigned, phone=phone)
				)
				if prev_name:
					prev_state = frappe.get_doc("WA Hub Chat State", prev_name)
					prev_state.assigned_to = None
					prev_state.save(ignore_permissions=True)
			if new_assignee and new_assignee != frappe.session.user:
				assignee_state = get_or_create_state(new_assignee, "WhatsApp", phone=phone)
				assignee_state.assigned_to = new_assignee
				assignee_state.save(ignore_permissions=True)
		return state

	state = _run_state_write(_apply)
	payload = _state_payload(state)
	if mode != "team" and "assigned_to" in updates:
		payload["assigned_to"] = updates.get("assigned_to")
	return payload


@frappe.whitelist()
def search_contacts(mode="whatsapp", q=""):
	ensure_hub_access()
	q = (q or "").strip()
	if mode == "team":
		filters = {"enabled": 1, "name": ["not in", [frappe.session.user, "Guest"]]}
		or_filters = {}
		if q:
			or_filters = {"full_name": ["like", f"%{q}%"], "name": ["like", f"%{q}%"]}
		rows = frappe.get_all(
			"User",
			filters=filters,
			or_filters=or_filters,
			fields=["name", "full_name"],
			order_by="full_name asc",
			limit=20,
		)
		return [
			{"label": row.full_name or row.name, "sublabel": row.name, "user": row.name} for row in rows
		]

	results = []
	seen = set()

	def _add(label, sublabel, phone_raw, doctype, name):
		phone = normalize_phone(phone_raw)
		key = (doctype, name)
		if phone and key not in seen:
			seen.add(key)
			results.append(
				{
					"label": label or name,
					"sublabel": f"{doctype} · {sublabel or phone}",
					"phone": phone,
					"linked_doctype": doctype,
					"linked_name": name,
					"contact_doctype": doctype,
				}
			)

	for doctype, label_field, mobile_field in CONTACT_SPECS:
		if not frappe.db.exists("DocType", doctype):
			continue
		check_fields = [mobile_field]
		if doctype == "Lead" and frappe.db.has_column("Lead", "whatsapp_no"):
			check_fields = ["whatsapp_no", "mobile_no"]
		for check_field in check_fields:
			filters = {check_field: ["is", "set"]}
			or_filters = {}
			if q:
				or_filters = {
					label_field: ["like", f"%{q}%"],
					check_field: ["like", f"%{q}%"],
				}
			for row in frappe.get_all(
				doctype,
				filters=filters,
				or_filters=or_filters,
				fields=["name", label_field, check_field],
				order_by=f"{label_field} asc",
				limit=10,
			):
				_add(row.get(label_field) or row.name, row.get(check_field), row.get(check_field), doctype, row.name)

	# Contact phone numbers live in the Contact Phone child table.
	if q:
		contact_rows = frappe.db.sql(
			"""
			SELECT c.name AS name,
				CONCAT(IFNULL(c.first_name, ''), ' ', IFNULL(c.last_name, '')) AS label,
				p.phone AS mobile
			FROM `tabContact Phone` p
			JOIN `tabContact` c ON c.name = p.parent
			WHERE p.parenttype = 'Contact'
				AND (p.phone LIKE %s OR c.first_name LIKE %s OR c.last_name LIKE %s)
			LIMIT 10
			""",
			(f"%{q}%", f"%{q}%", f"%{q}%"),
			as_dict=True,
		)
		for row in contact_rows:
			_add((row.label or "").strip() or row.name, row.mobile, row.mobile, "Contact", row.name)

	# Existing WhatsApp chats (by profile name / phone in message history),
	# including people who have no ERPNext contact document yet.
	if q:
		wa_rows = frappe.get_all(
			"WhatsApp Message",
			or_filters=[
				["profile_name", "like", f"%{q}%"],
				["from", "like", f"%{q}%"],
				["to", "like", f"%{q}%"],
			],
			fields=["from", "to", "profile_name"],
			order_by="creation desc",
			limit=100,
		)
		seen_phones = {_phone10(row["phone"]) for row in results}
		wa_canonical = _canonical_phone_map(
			[row.get("from") or row.get("to") for row in wa_rows]
		)
		for row in wa_rows:
			raw_phone = normalize_phone(row.get("from") or row.get("to"))
			if not raw_phone:
				continue
			last10 = _phone10(raw_phone)
			if last10 in seen_phones:
				continue
			seen_phones.add(last10)
			phone = wa_canonical.get(last10, raw_phone)
			label = (row.get("profile_name") or "").strip() or phone
			results.append(
				{
					"label": label,
					"sublabel": f"WhatsApp · {phone}",
					"phone": phone,
					"linked_doctype": "",
					"linked_name": "",
					"contact_doctype": "WhatsApp Chat",
				}
			)

	canonical_map = _canonical_phone_map([item["phone"] for item in results])
	for item in results:
		canonical = canonical_map.get(_phone10(item["phone"]))
		if canonical:
			item["phone"] = canonical

	results.sort(key=lambda item: item["label"].lower())
	return results[:30]


@frappe.whitelist()
def get_unread_counts():
	ensure_hub_access()
	whatsapp = sum(1 for chat in _whatsapp_chats() if chat["unread_count"] > 0)
	team = sum(1 for chat in _team_chats() if chat["unread_count"] > 0)
	return {"whatsapp": whatsapp, "team": team, "total": whatsapp + team}


@frappe.whitelist(methods=["POST"])
def set_typing(mode="whatsapp", key=None):
	ensure_hub_access()
	payload = {"mode": mode, "key": key, "user": frappe.session.user}
	if mode == "team" and key:
		participants = _team_participants(key)
		for participant in participants:
			if participant.user != frappe.session.user:
				frappe.publish_realtime("wa_hub_typing", payload, user=participant.user)
	elif key and not _can_access_whatsapp(key):
		return {"ok": 0}
	else:
		frappe.publish_realtime("wa_hub_typing", payload)
	return {"ok": 1}


# ---------------------------------------------------------------------------
# Realtime forwarding for frappe_whatsapp messages (hooked in hooks.py)
# ---------------------------------------------------------------------------

def _enrich_notification_message(doc):
	"""Complete WhatsApp Notification rows with attachment URL and readable template body.

	frappe_whatsapp stores the raw Meta template payload in ``message`` and, for
	document/image header templates, does not copy the header attachment URL into
	``attach``. Without these fixes the Hub cannot render the sent quotation PDF
	or a readable template preview.
	"""
	updates = {}
	attachment = getattr(frappe.flags, "wa_hub_notification_attachment", None)
	if isinstance(attachment, dict):
		url = attachment.get("url")
		if url and not doc.get("attach"):
			updates["attach"] = url
			doc.attach = url
	template_id = doc.get("template")
	if template_id:
		template = _template_info_map([template_id]).get(template_id)
		if template:
			rendered = _render_template_body(template.template, doc)
			current = strip_tags(doc.get("message"))
			if rendered and (
				not current or current.lower() == "template message" or _is_raw_template_payload(current)
			):
				updates["message"] = rendered
				doc.message = rendered
	if updates:
		frappe.db.set_value("WhatsApp Message", doc.name, updates, update_modified=False)


def _publish_whatsapp_event(doc):
	raw_phone = normalize_phone(
		doc.get("from") if doc.get("type") == "Incoming" else doc.get("to")
	)
	phone = _canonical_phone_map([raw_phone]).get(_phone10(raw_phone), raw_phone)
	template_id = doc.get("template") or ""
	template_display_name = template_id
	template_body = ""
	message = strip_tags(doc.get("message"))
	if template_id:
		template = _template_info_map([template_id]).get(template_id)
		if template:
			template_display_name = template.template_name or template_id
			template_body = _render_template_body(template.template, doc)
			if template_body and (
				not message or message.lower() == "template message" or _is_raw_template_payload(message)
			):
				message = template_body
	payload = {
		"name": doc.name,
		"phone": phone,
		"type": doc.get("type"),
		"status": doc.get("status") or "",
		"content_type": doc.get("content_type") or "text",
		"message": message,
		"attach": doc.get("attach") or "",
		"creation": _ts(doc.get("creation")),
		"message_id": doc.get("message_id") or "",
		"profile_name": doc.get("profile_name") or "",
		"template": template_id,
		"template_name": template_display_name if template_id else "",
		"template_body": template_body,
	}
	try:
		frappe.publish_realtime("wa_hub_whatsapp_message", payload)
	except Exception:
		frappe.log_error("WhatsApp Hub realtime publish failed", frappe.get_traceback())


def on_whatsapp_message_insert(doc, method=None):
	_enrich_notification_message(doc)
	_publish_whatsapp_event(doc)


def on_whatsapp_message_update(doc, method=None):
	_publish_whatsapp_event(doc)
