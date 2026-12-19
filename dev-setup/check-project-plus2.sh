#!/usr/bin/env bash
set -uo pipefail
ls -la ~/frappe-bench/apps/project_plus/ 2>/dev/null | head -20
echo "===== pyproject ====="
sed -n '1,40p' ~/frappe-bench/apps/project_plus/pyproject.toml 2>/dev/null
echo "===== modules.txt ====="
cat ~/frappe-bench/apps/project_plus/project_plus/modules.txt 2>/dev/null
echo "===== env pip list (project) ====="
~/frappe-bench/env/bin/pip list 2>/dev/null | grep -i project || ~/frappe-bench/env/bin/python -m pip list 2>/dev/null | grep -i project || echo "pip list unavailable/filter empty"
echo "===== git info ====="
git -C ~/frappe-bench/apps/project_plus log -1 --oneline 2>/dev/null || echo "no git"
git -C ~/frappe-bench/apps/project_plus remote -v 2>/dev/null | head -2
echo "===== apps.txt timestamps ====="
ls -la ~/frappe-bench/sites/apps.txt ~/frappe-bench/apps/
