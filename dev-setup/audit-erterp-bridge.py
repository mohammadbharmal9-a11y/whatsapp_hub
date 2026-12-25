"""Read-only: wa_crm_bridge schema + CRM-link Server Script structure in erterp DB."""

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

for doctype in ["WA Assignment Settings", "WA Assignment User"]:
    meta = frappe.get_meta(doctype)
    print(f"=== {doctype} (issingle={meta.issingle}) ===")
    for field in meta.fields:
        print(
            f"  {field.fieldname:<28} {field.fieldtype:<16} opts={field.options or ''} "
            f"default={field.default or ''} reqd={field.reqd}"
        )
    if meta.issingle:
        doc = frappe.get_single(doctype)
        for field in meta.fields:
            if field.fieldtype == "Password":
                continue
            value = doc.get(field.fieldname)
            if field.fieldtype == "Table":
                rows = value or []
                print(f"  rows ({field.fieldname}): {len(rows)}")
                for row in rows[:15]:
                    print("   ", {k: row.get(k) for k in row.as_dict() if k not in ("idx", "doctype", "name", "parent", "parentfield", "parenttype")})
            elif value not in (None, "", 0):
                print(f"  SET {field.fieldname} = {str(value)[:160]!r}")
    else:
        rows = frappe.get_all(doctype, fields=["*"], limit=15)
        print(f"  rows: {len(rows)}")
        for row in rows:
            print("  ", {k: v for k, v in row.items() if k not in ("idx", "doctype", "name", "parent", "parentfield", "parenttype")})

print("\n=== Server Script: Whatsapp message link to Frappe CRM ===")
script = frappe.db.get_value(
    "Server Script",
    {"name": "Whatsapp message link to Frappe CRM"},
    ["doctype_event", "reference_doctype", "script_type", "script"],
    as_dict=True,
)
if script:
    for key in ("doctype_event", "reference_doctype", "script_type"):
        print(f"  {key}: {script.get(key)}")
    body = (script.get("script") or "").strip()
    print(f"  script lines: {len(body.splitlines())}, chars: {len(body)}")
    # Print only structure/identifiers — redact anything that looks like a token/secret.
    import re

    safe_lines = []
    for line in body.splitlines():
        if re.search(r"(token|secret|password|api[_-]?key|Bearer)", line, flags=re.I):
            line = re.sub(r"(https?://|token|secret|password|key)\S*", r"\1[REDACTED]", line, flags=re.I)
        safe_lines.append(line)
    print("\n".join(safe_lines[:120]))
else:
    print("  (not found)")
