#!/usr/bin/env bash
# Roll WhatsApp Hub back to a previous git revision on a production site.
# Usage:  bash deploy/rollback-prod.sh <site> <git-rev>
# Note: code rollback only. If the bad revision migrated the DB schema,
# restore from the pre-update site backup instead (bench --site <site> restore ...).
set -euo pipefail

SITE="${1:-}"
REV="${2:-}"
APP="whatsapp_hub"

if [ -z "$SITE" ] || [ -z "$REV" ]; then
  echo "Usage: $0 <site> <git-rev>" >&2
  echo "Find revisions with: git -C apps/$APP log --oneline -10" >&2
  exit 1
fi

echo "==> Backup $SITE before rollback"
bench --site "$SITE" backup --with-files

echo "==> Checkout $REV"
git -C "apps/$APP" checkout "$REV"

echo "==> Migrate + build"
bench --site "$SITE" migrate
bench build --app "$APP"
bench --site "$SITE" clear-cache
bench restart

echo "Rolled back to $REV. Verify with: bench --site $SITE list-apps"
