#!/usr/bin/env bash
set -uo pipefail
F=~/frappe-bench/apps/frappe
echo "===== app_include_js rendering ====="
grep -rn "app_include_js\|app_include_css" "$F/frappe/templates" "$F/frappe/desk" --include='*.html' --include='*.py' 2>/dev/null | head -20
grep -rn "def get_app_include_js_css\|app_include" "$F/frappe/utils/__init__.py" "$F/frappe/__init__.py" 2>/dev/null | head -20
echo "===== static asset cache headers ====="
grep -rn "max-age\|Cache-Control\|cache_timeout\|static.*cache" "$F/frappe/app.py" "$F/frappe/utils/static.py" "$F/frappe/core/page/html.py" 2>/dev/null | head -20
grep -rn "max_age\|max-age" "$F/frappe" --include='*.py' 2>/dev/null | grep -i "asset\|static" | head -15
echo "===== current served asset headers (via running server check done in PS) ====="
ls -la ~/frappe-bench/sites/assets/whatsapp_hub/js/ 2>/dev/null | head
