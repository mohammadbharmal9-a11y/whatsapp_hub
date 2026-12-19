#!/usr/bin/env bash
set -euo pipefail

# MariaDB utf8mb4 config required by Frappe, then enable + start services.
printf '[mysqld]\ncharacter-set-server = utf8mb4\ncollation-server = utf8mb4_unicode_ci\n' \
  > /etc/mysql/mariadb.conf.d/60-frappe.cnf

systemctl enable --now mariadb redis-server
sleep 3
systemctl is-active mariadb redis-server

# Dev-only credentials for the local WSL bench (root/root over TCP).
# Production VPS keeps its own MariaDB root password - never reuse this there.
mysql -u root <<'SQL'
ALTER USER 'root'@'localhost' IDENTIFIED VIA mysql_native_password USING PASSWORD('root');
CREATE USER IF NOT EXISTS 'root'@'127.0.0.1' IDENTIFIED VIA mysql_native_password USING PASSWORD('root');
GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION;
FLUSH PRIVILEGES;
SQL

mysql -h 127.0.0.1 -u root -proot -e "SELECT VERSION() AS version; SHOW VARIABLES LIKE 'character_set_server';"
