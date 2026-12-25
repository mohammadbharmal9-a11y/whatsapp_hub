#!/usr/bin/env bash
set -uo pipefail
echo "===== erterp_prod Installed Application rows ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT app_name, app_version, git_branch, is_setup_complete
FROM \`erterp_prod\`.\`tabInstalled Application\`
ORDER BY idx;
" 2>/dev/null || mysql -h 127.0.0.1 -u root -proot -N -e "SELECT app_name FROM information_schema.schemata;" 2>&1 | head -5
echo "===== distinct DocType modules in erterp_prod (app archaeology) ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT module, COUNT(*) FROM \`erterp_prod\`.\`tabDocType\` GROUP BY module ORDER BY module;
" 2>/dev/null | head -60
echo "===== Module Def app_name mapping ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT module_name, app_name FROM \`erterp_prod\`.\`tabModule Def\` ORDER BY app_name, module_name;
" 2>/dev/null | head -60
