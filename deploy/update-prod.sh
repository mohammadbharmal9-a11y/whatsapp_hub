#!/usr/bin/env bash
# Update WhatsApp Hub in place on a production site (run on the VPS, inside the bench).
# Usage:  bash deploy/update-prod.sh <site> [branch]
# Pulls the branch, migrates, rebuilds. Roll back with rollback-prod.sh <site> <git-rev>.
set -euo pipefail

SITE="${1:-${SITE:-}}"
BRANCH="${2:-${BRANCH:-version-16}}"
APP="whatsapp_hub"

if [ -z "$SITE" ]; then
  echo "Usage: $0 <site> [branch]" >&2
  exit 1
fi

echo "==> Current revision: $(git -C "apps/$APP" rev-parse --short HEAD 2>/dev/null || echo unknown)"
echo "==> Backup $SITE"
bench --site "$SITE" backup --with-files

echo "==> Pull $BRANCH"
git -C "apps/$APP" fetch origin "$BRANCH"
git -C "apps/$APP" checkout "$BRANCH"
git -C "apps/$APP" pull --ff-only origin "$BRANCH"
echo "==> New revision: $(git -C "apps/$APP" rev-parse --short HEAD)"

echo "==> Migrate + build"
bench --site "$SITE" migrate
bench build --app "$APP"
bench --site "$SITE" clear-cache
bench restart

echo "Updated. Rollback (if needed): bash deploy/rollback-prod.sh $SITE <previous-rev>"
