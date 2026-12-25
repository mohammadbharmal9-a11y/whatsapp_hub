#!/usr/bin/env bash
set -uo pipefail
echo "===== erterp_prod: custom DocTypes (name, module, custom) ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT name, module, custom FROM \`erterp_prod\`.\`tabDocType\`
WHERE custom = 1 ORDER BY module, name;
" 2>/dev/null | head -80
echo "===== erterp_prod: tables starting tabWA / tabWhatsApp ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT table_name FROM information_schema.tables
WHERE table_schema='erterp_prod' AND (table_name LIKE 'tabWA %' OR table_name LIKE 'tabWhatsApp%')
ORDER BY table_name;
" 2>/dev/null
echo "===== WhatsApp Message indexes (performance for chat list) ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT DISTINCT index_name FROM information_schema.statistics
WHERE table_schema='erterp_prod' AND table_name='tabWhatsApp Message';
" 2>/dev/null
echo "===== oldest/newest WhatsApp Message ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT MIN(creation), MAX(creation) FROM \`erterp_prod\`.\`tabWhatsApp Message\`;
" 2>/dev/null
