#!/usr/bin/env bash
set -uo pipefail
F=~/frappe-bench/apps/frappe/frappe/installer.py
echo "===== frappe uninstall_app ====="
grep -n "def uninstall_app\|def remove_app\|before_uninstall\|after_uninstall" "$F" | head -30
sed -n "$(grep -n 'def uninstall_app' "$F" | head -1 | cut -d: -f1),+90p" "$F"
echo "===== bench remove_app ====="
B=$(find ~/.local/share/uv/tools -name app.py -path '*bench/bench/*' 2>/dev/null | head -1)
grep -n "def remove_app" -A 60 "$B" | head -80
