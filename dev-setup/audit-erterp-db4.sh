#!/usr/bin/env bash
set -uo pipefail
echo "===== tabWhatsApp Contact columns ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT column_name, column_type FROM information_schema.columns
WHERE table_schema='erterp_prod' AND table_name='tabWhatsApp Contact'
ORDER BY ordinal_position;
" 2>/dev/null
echo "===== row count ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "SELECT COUNT(*) FROM \`erterp_prod\`.\`tabWhatsApp Contact\`;" 2>/dev/null
echo "===== tabWhatsApp Message columns (real DB) ====="
mariadb -h 127.0.0.1 -u root -proot -N -e "
SELECT column_name, column_type FROM information_schema.columns
WHERE table_schema='erterp_prod' AND table_name='tabWhatsApp Message'
AND column_name IN ('from','to','type','status','message','content_type','attach','message_id','profile_name','whatsapp_account','is_reply','reply_to_message_id','template','body_param','message_type','creation','modified')
ORDER BY ordinal_position;
" 2>/dev/null
