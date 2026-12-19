#!/usr/bin/env bash
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench
git config --global user.name "mohammadbharmal9-a11y" || true
git config --global init.defaultBranch main || true

echo "===== bench redis configs ====="
ls config/ || true
for name in redis_cache redis_queue redis_socketio; do
  conf="config/$name.conf"
  [ -f "$conf" ] || continue
  port=$(grep -E '^port ' "$conf" | awk '{print $2}' | head -1)
  if [ -n "$port" ] && ! (ss -ltn 2>/dev/null | grep -q ":$port "); then
    echo "starting $name on port $port"
    redis-server "$conf" --daemonize yes || true
  else
    echo "$name port $port already listening"
  fi
done
sleep 2

echo "===== new-site help (flags) ====="
bench new-site --help 2>&1 | sed -n '1,45p' || true

echo "===== creating site test.localhost ====="
bench new-site test.localhost \
  --db-name test_db \
  --db-host 127.0.0.1 \
  --mariadb-root-username root \
  --mariadb-root-password root \
  --admin-password admin \
  --no-mariadb-socket \
  --install-app erpnext \
  --install-app frappe_whatsapp

echo "===== installed apps ====="
bench --site test.localhost list-apps
