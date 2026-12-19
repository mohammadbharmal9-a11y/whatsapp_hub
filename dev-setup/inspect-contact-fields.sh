#!/usr/bin/env bash
set -uo pipefail
cd ~/frappe-bench/apps/erpnext/erpnext || exit 1
for dt in setup/doctype/supplier/supplier setup/doctype/employee/employee crm/doctype/lead/lead; do
  f=$(find . -path "*/${dt}.json" | head -1)
  echo "== $f =="
  python3 - "$f" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
for f in d.get("fields", []):
    name = (f.get("fieldname") or "").lower()
    label = (f.get("label") or "").lower()
    if "mobile" in name or "phone" in name or "cell" in name or "mobile" in label or "phone" in label:
        print(f"  {f.get('fieldname'):<28} {f.get('label'):<30} {f.get('fieldtype')} opts={f.get('options') or ''}")
PY
done
echo "== Contact (frappe contacts) =="
python3 - <<'PY'
import json, glob
for path in glob.glob("/home/frappe/frappe-bench/apps/erpnext/erpnext/contacts/doctype/contact/contact.json") + glob.glob("/home/frappe/frappe-bench/apps/frappe/frappe/contacts/doctype/contact/contact.json"):
    d = json.load(open(path))
    print(path)
    for f in d.get("fields", []):
        print(f"  {f.get('fieldname'):<28} {f.get('label'):<30} {f.get('fieldtype')} opts={f.get('options') or ''}")
PY
echo "== Contact Phone child =="
find ~/frappe-bench/apps -path "*contact_phone/contact_phone.json" | head -2 | while read f; do echo "$f"; python3 -c "
import json,sys
d=json.load(open(sys.argv[1]))
for x in d.get('fields',[]): print(' ', x.get('fieldname'), x.get('fieldtype'))
" "$f"; done
