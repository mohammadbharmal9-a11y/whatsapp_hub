"""Read-only: real WhatsApp data shapes + whatsapp_chat/wa_crm_bridge artefacts in erterp DB."""

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

print("=== WhatsApp Message: type x content_type distribution ===")
for row in frappe.db.sql(
    """
    SELECT type, content_type, COUNT(*) AS n
    FROM `tabWhatsApp Message`
    GROUP BY type, content_type
    ORDER BY type, n DESC
    """,
    as_dict=True,
):
    print(f"  {row.type} / {row.content_type}: {row.n}")

print("\n=== Status values ===")
for row in frappe.db.sql(
    "SELECT IFNULL(status,'') AS status, COUNT(*) AS n FROM `tabWhatsApp Message` GROUP BY status ORDER BY n DESC",
    as_dict=True,
):
    print(f"  {row.status!r}: {row.n}")

print("\n=== Sample phones (masked middle) ===")
def mask(n):
    n = str(n or "")
    return n[:3] + "****" + n[-2:] if len(n) > 5 else n

for row in frappe.db.sql(
    "SELECT `from`, profile_name FROM `tabWhatsApp Message` WHERE type='Incoming' AND `from` != '' ORDER BY creation DESC LIMIT 5",
    as_dict=True,
):
    print(f"  from={mask(row.get('from'))} profile={row.get('profile_name')!r}")

print("\n=== WhatsApp Chat (old whatsapp_chat app) DocTypes present? ===")
for doctype in ["WhatsApp Contact", "WhatsApp Chat", "WhatsApp Message Log"]:
    exists = frappe.db.exists("DocType", doctype)
    print(f"  {doctype}: {bool(exists)}", end="")
    if exists:
        try:
            print(f" count={frappe.db.count(doctype)} fields={[f.fieldname for f in frappe.get_meta(doctype).fields][:14]}")
        except Exception as exc:  # noqa: BLE001
            print(f" (meta error: {exc})")
    else:
        print()

print("\n=== DocTypes containing 'WhatsApp' or 'WA ' (custom/standard) ===")
for row in frappe.get_all(
    "DocType",
    filters={"name": ["like", "%WhatsApp%"]},
    fields=["name", "module", "custom"],
    order_by="name asc",
):
    print(f"  {row.name} (module={row.module}, custom={row.custom})")

print("\n=== DocTypes containing 'WA' / 'Bridge' (wa_crm_bridge suspects) ===")
for row in frappe.get_all(
    "DocType",
    or_filters={"name": ["like", "%Bridge%"], "module": ["like", "%Bridge%"]},
    fields=["name", "module", "custom"],
    order_by="name asc",
):
    print(f"  {row.name} (module={row.module}, custom={row.custom})")
for row in frappe.get_all(
    "Module Def",
    filters={"app_name": ["in", ["wa_crm_bridge", "whatsapp_chat", "workboard"]]},
    fields=["module_name", "app_name"],
):
    print(f"  ModuleDef: {row.module_name} (app={row.app_name})")

print("\n=== Server Scripts / Hooks-ish artefacts mentioning whatsapp (names only) ===")
try:
    for row in frappe.get_all(
        "Server Script",
        or_filters={"name": ["like", "%whatsapp%"], "script": ["like", "%whatsapp_hub%"]},
        fields=["name", "doctype_event", "reference_doctype"],
        limit=20,
    ):
        print(f"  {row.name} event={row.doctype_event} ref={row.reference_doctype}")
except Exception as exc:  # noqa: BLE001
    print("  (Server Script query failed:", exc, ")")

print("\n=== Custom DocFields on WhatsApp Message (site customisations) ===")
try:
    for row in frappe.get_all(
        "Custom Field",
        filters={"dt": "WhatsApp Message"},
        fields=["fieldname", "fieldtype", "label"],
        order_by="idx asc",
    ):
        print(f"  {row.fieldname} ({row.fieldtype}) {row.label or ''}")
except Exception as exc:  # noqa: BLE001
    print("  (failed:", exc, ")")

print("\n=== Property Setters on WhatsApp Message / WhatsApp Account ===")
try:
    for row in frappe.get_all(
        "Property Setter",
        filters={"doc_type": ["in", ["WhatsApp Message", "WhatsApp Account"]]},
        fields=["doc_type", "field_name", "property", "value"],
        limit=30,
    ):
        print(f"  {row.doc_type}.{row.field_name} {row.property} = {str(row.value)[:80]}")
except Exception as exc:  # noqa: BLE001
    print("  (failed:", exc, ")")
