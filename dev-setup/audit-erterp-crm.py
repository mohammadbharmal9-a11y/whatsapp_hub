"""Read-only: CRM Lead/Deal schema in erterp DB (for Hub contact search/link compatibility)."""

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

for doctype in ["CRM Lead", "CRM Deal", "Lead", "Deal"]:
    exists = frappe.db.exists("DocType", doctype)
    print(f"=== {doctype}: exists={bool(exists)} ===")
    if not exists:
        continue
    meta = frappe.get_meta(doctype)
    print(" module:", meta.module)
    phone_fields = []
    for f in meta.fields:
        name = (f.fieldname or "").lower()
        label = (f.label or "").lower()
        if "phone" in name or "mobile" in name or "phone" in label or "mobile" in label:
            phone_fields.append(f"{f.fieldname} ({f.fieldtype}, opts={f.options or ''})")
    print(" phone-ish fields:", phone_fields)
    print(" all fields:", [f.fieldname for f in meta.fields][:60])
    try:
        print(" count:", frappe.db.count(doctype))
    except Exception as exc:  # noqa: BLE001
        print(" count error:", exc)
