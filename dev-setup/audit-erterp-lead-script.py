"""Read-only: 'Automatic Lead Creation' Server Script structure (names/logic echoes only)."""

import re

import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

script = frappe.db.get_value(
    "Server Script",
    {"name": "Automatic Lead Creation"},
    ["doctype_event", "reference_doctype", "script_type", "script"],
    as_dict=True,
)
if not script:
    print("(not found)")
    raise SystemExit
for key in ("doctype_event", "reference_doctype", "script_type"):
    print(f"{key}: {script.get(key)}")
body = (script.get("script") or "").strip()
print(f"lines: {len(body.splitlines())}, chars: {len(body)}")
for line in body.splitlines():
    if re.search(r"(token|secret|password|api[_-]?key|Bearer)", line, flags=re.I):
        line = re.sub(r"\S*(token|secret|password|key)\S*", "[REDACTED]", line, flags=re.I)
    print(line)
