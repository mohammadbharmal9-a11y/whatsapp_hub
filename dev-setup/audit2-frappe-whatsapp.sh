#!/usr/bin/env bash
set -uo pipefail
cd ~/frappe-bench/apps/frappe_whatsapp
P=frappe_whatsapp/frappe_whatsapp/doctype
echo "===== WhatsApp Message fields ====="
python3 - <<'PY'
import json
for dt in ["whatsapp_message","whatsapp_account","whatsapp_templates","whatsapp_settings"]:
    d=json.load(open(f"frappe_whatsapp/frappe_whatsapp/doctype/{dt}/{dt}.json"))
    print(f"\n-- {d.get('name')} (issingle={d.get('issingle')}) --")
    for f in d.get("fields",[]):
        print(f"  {f.get('fieldname'):<28} {f.get('fieldtype'):<18} {f.get('options') or ''}")
PY
echo "===== whatsapp_message.py: defs ====="
grep -nE "^\s*def |^class " $P/whatsapp_message/whatsapp_message.py
echo "===== webhook.py: defs + realtime ====="
grep -nE "^\s*def |^class |publish_realtime|WhatsApp Message" frappe_whatsapp/utils/webhook.py | head -80
echo "===== whatsapp_message.py: Meta send/read/media calls ====="
grep -nE "graph\.facebook|/messages|/media|read|api_version|requests\.(post|get)" $P/whatsapp_message/whatsapp_message.py | head -80
