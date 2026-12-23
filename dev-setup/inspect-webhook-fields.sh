#!/usr/bin/env bash
cd ~/frappe-bench/apps/frappe_whatsapp || exit 1
echo "===== webhook create payloads (from/to) ====="
grep -n '"from"\|"to"\|from=\|to=' frappe_whatsapp/utils/webhook.py | head -30
echo "===== server state ====="
ss -ltnp 2>/dev/null | grep -E ':(8000|9000|13000|11000) ' || echo "no bench ports listening"
