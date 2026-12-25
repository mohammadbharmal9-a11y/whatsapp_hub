"""Read-only: how wa_crm_bridge assignments manifest in erterp DB (_assign, scripts, rules)."""

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

print("=== WhatsApp Message _assign usage ===")
rows = frappe.db.sql(
    """
    SELECT
      SUM(CASE WHEN _assign IS NOT NULL AND _assign != '' AND _assign != '[]' THEN 1 ELSE 0 END) AS with_assign,
      COUNT(*) AS total
    FROM `tabWhatsApp Message`
    """,
    as_dict=True,
)
print(" ", rows)
for row in frappe.db.sql(
    """
    SELECT name, type, _assign FROM `tabWhatsApp Message`
    WHERE _assign IS NOT NULL AND _assign != '' AND _assign != '[]'
    ORDER BY creation DESC LIMIT 5
    """,
    as_dict=True,
):
    print("  sample:", row.get("name"), row.get("type"), str(row.get("_assign"))[:160])

print("\n=== All Server Scripts (name, event, ref) ===")
try:
    for row in frappe.get_all(
        "Server Script",
        fields=["name", "doctype_event", "reference_doctype", "script_type"],
        order_by="name asc",
        limit=50,
    ):
        print(f"  {row.name} | event={row.doctype_event} | ref={row.reference_doctype} | type={row.script_type}")
except Exception as exc:  # noqa: BLE001
    print("  failed:", exc)

print("\n=== Assignment Rules mentioning WhatsApp ===")
try:
    for row in frappe.get_all(
        "Assignment Rule",
        or_filters={"name": ["like", "%WhatsApp%"], "document_type": ["like", "%WhatsApp%"]},
        fields=["name", "document_type", "assign_to", "rule"],
        limit=20,
    ):
        print(" ", row)
except Exception as exc:  # noqa: BLE001
    print("  failed:", exc)

print("\n=== WA Assignment Settings users (again, with roles) ===")
settings_users = []
try:
    doc = frappe.get_single("WA Assignment Settings")
    settings_users = [r.user for r in (doc.users or []) if getattr(r, "user", None)]
except Exception as exc:  # noqa: BLE001
    print("  settings read failed:", exc)
print("  pool users:", settings_users)
for user in settings_users:
    print(f"  {user}: roles={frappe.get_roles(user)}")

print("\n=== WhatsApp Message reference_* usage (CRM link script effect?) ===")
for row in frappe.db.sql(
    """
    SELECT reference_doctype, COUNT(*) AS n FROM `tabWhatsApp Message`
    GROUP BY reference_doctype ORDER BY n DESC LIMIT 10
    """,
    as_dict=True,
):
    print(f"  {row.reference_doctype!r}: {row.n}")
