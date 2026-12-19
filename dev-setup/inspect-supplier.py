import json

d = json.load(open("/home/frappe/frappe-bench/apps/erpnext/erpnext/buying/doctype/supplier/supplier.json"))
for f in d.get("fields", []):
    name = (f.get("fieldname") or "").lower()
    if "mobile" in name or "phone" in name:
        print(f.get("fieldname"), "|", f.get("label"), "|", f.get("fieldtype"))
print("name field candidates:", [f.get("fieldname") for f in d.get("fields", [])][:8])
