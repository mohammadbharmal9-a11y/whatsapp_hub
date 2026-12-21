#!/usr/bin/env bash
# Install WhatsApp Hub on a production site (run manually on the VPS, inside the bench).
# Usage:  bash deploy/install-prod.sh <site>
#         SITE=<site> BRANCH=version-16 bash deploy/install-prod.sh
# Safe/idempotent-ish: backs up first, refuses if the app is already installed.
set -euo pipefail

SITE="${1:-${SITE:-}}"
BRANCH="${BRANCH:-version-16}"
APP="whatsapp_hub"
REPO="https://github.com/mohammadbharmal9-a11y/whatsapp_hub"

if [ -z "$SITE" ]; then
  echo "Usage: $0 <site>" >&2
  exit 1
fi

echo "==> Pre-flight: frappe_whatsapp must be installed on $SITE"
if ! bench --site "$SITE" list-apps 2>/dev/null | grep -q "frappe_whatsapp"; then
  echo "ERROR: frappe_whatsapp is not installed on $SITE. Install/configure it first." >&2
  exit 1
fi

echo "==> Backup $SITE (files included so chat media is preserved)"
bench --site "$SITE" backup --with-files

if ! [ -d "apps/$APP" ]; then
  echo "==> bench get-app $APP ($BRANCH)"
  bench get-app "$REPO" --branch "$BRANCH"
else
  echo "==> apps/$APP already present at bench level (skipping get-app)"
fi

echo "==> Install + migrate"
bench --site "$SITE" install-app "$APP"
bench --site "$SITE" migrate

echo "==> Build assets + clear cache"
bench build --app "$APP"
bench --site "$SITE" clear-cache
bench restart

echo "==> Installed apps on $SITE:"
bench --site "$SITE" list-apps
echo "Done. Grant the 'WhatsApp Hub User' role to staff, then open /app/whatsapp-hub"
