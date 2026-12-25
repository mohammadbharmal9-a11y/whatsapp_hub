"""Read-only audit of the restored erterp site DB (erterp_prod).

Run from ~/frappe-bench/sites/erterp.localhost with the bench env python.
Prints versions, key DocTypes/columns our app depends on, counts.
Never prints secrets or message bodies.
"""

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

print("=== Installed Applications (DB) ===")
for row in frappe.get_all(
    "Installed Application",
    fields=["app_name", "app_version", "git_branch", "is_setup_complete"],
    order_by="idx asc",
):
    print(row)

print("\n=== whatsapp_hub present? ===")
print("whatsapp_hub installed:", "whatsapp_hub" in frappe.get_installed_apps())

for doctype in [
    "WhatsApp Message",
    "WhatsApp Account",
    "WhatsApp Templates",
    "WhatsApp Profiles",
    "WA Hub Chat Room",
]:
    exists = frappe.db.exists("DocType", doctype)
    print(f"DocType {doctype}: exists={bool(exists)}")
    if exists:
        meta = frappe.get_meta(doctype)
        print("  fields:", [f.fieldname for f in meta.fields])

print("\n=== WhatsApp Message columns our code uses ===")
for col in [
    "type", "status", "to", "from", "message", "message_type", "message_id",
    "content_type", "attach", "template", "body_param", "profile_name",
    "whatsapp_account", "is_reply", "reply_to_message_id", "creation",
]:
    has = frappe.db.has_column("WhatsApp Message", col)
    print(f"  {col}: {has}")

print("\n=== Counts ===")
for doctype in ["WhatsApp Message", "WhatsApp Account", "WhatsApp Templates", "Customer", "Supplier", "Lead", "Employee", "User"]:
    try:
        print(f"  {doctype}: {frappe.db.count(doctype)}")
    except Exception as exc:  # noqa: BLE001
        print(f"  {doctype}: ERROR {exc}")

print("\n=== WhatsApp Account summary (no secrets) ===")
for row in frappe.get_all(
    "WhatsApp Account",
    fields=["name", "account_name", "status", "is_default_incoming", "is_default_outgoing", "version"],
):
    print(" ", row)

print("\n=== Contact-like mobile fields present? ===")
for doctype, field in [
    ("Customer", "mobile_no"),
    ("Supplier", "mobile_no"),
    ("Lead", "mobile_no"),
    ("Lead", "lead_name"),
    ("Employee", "cell_number"),
    ("Employee", "employee_name"),
]:
    print(f"  {doctype}.{field}: {frappe.db.has_column(doctype, field)}")

print("\n=== Human users (enabled, non-Guest) ===")
users = frappe.get_all(
    "User",
    filters={"enabled": 1, "name": ["!=", "Guest"]},
    fields=["name", "full_name"],
    order_by="full_name asc",
    limit=30,
)
for user in users:
    print(f"  {user.name} ({user.full_name or ''})")
print(f"  total enabled users shown: {len(users)}")

print("\n=== Roles of interest ===")
for role in ["WhatsApp Hub User", "System Manager"]:
    print(f"  {role}: exists={bool(frappe.db.exists('Role', role))}")

print("\n=== Affected-by-upgrade checks ===")
print("  Companies:", frappe.get_all("Company", pluck="name"))
print("  System country:", frappe.db.get_single_value("System Settings", "country"))
print("  System currency:", frappe.db.get_single_value("System Settings", "currency"))
print("  is_setup_complete:", frappe.is_setup_complete())
