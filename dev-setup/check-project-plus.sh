#!/usr/bin/env bash
set -uo pipefail
echo "===== sites/apps.txt ====="
cat ~/frappe-bench/sites/apps.txt 2>/dev/null
echo "===== erpnext modules.txt (project lines) ====="
grep -in "project" ~/frappe-bench/apps/erpnext/erpnext/modules.txt 2>/dev/null
echo "===== find project_plus in bench apps ====="
find ~/frappe-bench/apps -maxdepth 3 -name "*project_plus*" 2>/dev/null | head -20
echo "===== Installed Application rows (via site config db name) ====="
grep -o '"db_name": "[^"]*"' ~/frappe-bench/sites/test.localhost/site_config.json 2>/dev/null
mariadb -h 127.0.0.1 -u root -proot -N -e "SELECT app_name, app_version, is_setup_complete FROM \`test_db\`.\`tabInstalled Application\` ORDER BY app_name;" 2>/dev/null || mysql -h 127.0.0.1 -u root -proot -N -e "SELECT app_name FROM information_schema.tables LIMIT 1" 2>&1 | tail -2
