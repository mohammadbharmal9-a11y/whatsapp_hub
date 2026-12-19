#!/usr/bin/env bash
set -uo pipefail
cd ~/frappe-bench/apps/frappe_whatsapp
M=frappe_whatsapp/frappe_whatsapp/doctype/whatsapp_message/whatsapp_message.py
echo "===== whatsapp_message.py 1-70 ====="
sed -n '1,70p' "$M"
echo "===== whatsapp_message.py 341-430 (notify/read/module fn) ====="
sed -n '341,430p' "$M"
echo "===== webhook.py 160-200 (realtime) ====="
sed -n '160,200p' frappe_whatsapp/utils/webhook.py
echo "===== hooks doc_events ====="
sed -n '200,240p' frappe_whatsapp/hooks.py
