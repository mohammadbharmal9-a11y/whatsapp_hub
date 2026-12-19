#!/usr/bin/env bash
cd ~/frappe-bench/apps/frappe || exit 1
echo "===== router/page loader refs ====="
grep -rn "load_page\|pages\[" frappe/public/js/frappe/router.js frappe/public/js/frappe/views/page.js 2>/dev/null | head -30
ls frappe/public/js/frappe/ | head -30
echo "===== search for page asset loading ====="
grep -rln "on_page_load" frappe/public/js --include='*.js' | head
grep -rn "assets/" frappe/public/js/frappe/views/page.js 2>/dev/null | head -20
grep -rn "page_js\|get_page" frappe/desk/page/__init__.py 2>/dev/null | head
find frappe -name "*.py" -path "*desk*" | xargs grep -ln "def get_page" 2>/dev/null | head
