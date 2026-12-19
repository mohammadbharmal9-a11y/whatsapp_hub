#!/usr/bin/env bash
set -uo pipefail
B=~/frappe-bench/env/lib/python3.14/site-packages/bench
grep -rn "def new_app\|new-app" "$B" --include='*.py' | head -20
echo "-----"
grep -rn "prompt\|App Title\|Publisher\|app_publisher\|app_title" "$B/app.py" 2>/dev/null | head -60
echo "----- files -----"
ls "$B" | head -30
