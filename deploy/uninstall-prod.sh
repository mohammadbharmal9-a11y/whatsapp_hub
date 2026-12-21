#!/usr/bin/env bash
# Cleanly uninstall WhatsApp Hub from a production site (run on the VPS, inside the bench).
# Usage:  bash deploy/uninstall-prod.sh <site> [--remove-from-bench]
#
# What happens:
#  - Frappe backs up the site, then drops ONLY WhatsApp Hub module DocTypes/tables
#    (WA Hub Chat Room/Participant/Message/Reaction/State, WA Hub Broadcast/Member)
#    and the Page/role. Other apps and their data are untouched.
#  - Our before_uninstall hook first exports all Hub chat data to
#    <site>/backups/whatsapp_hub_pre_uninstall_export.json
#  - frappe_whatsapp data (WhatsApp Message etc.) is NOT touched or deleted.
#  - With --remove-from-bench, the app folder is also removed from the bench.
set -euo pipefail

SITE="${1:-${SITE:-}}"
MODE="${2:-}"
APP="whatsapp_hub"

if [ -z "$SITE" ]; then
  echo "Usage: $0 <site> [--remove-from-bench]" >&2
  exit 1
fi

echo "==> Pre-uninstall export + clean uninstall from $SITE"
# Non-interactive: 'yes' auto-confirms; Frappe still takes a backup first.
bench --site "$SITE" uninstall-app "$APP" --yes

echo "==> Verify other apps still installed:"
bench --site "$SITE" list-apps

if [ "$MODE" = "--remove-from-bench" ]; then
  echo "==> Removing $APP from the bench entirely"
  bench remove-app "$APP" --force || true
  bench build --app frappe 2>/dev/null || true
  bench restart || true
fi

echo "Done. Hub tables/page/role removed; frappe_whatsapp and ERPNext data untouched."
echo "Chat-data export (if any): sites/$SITE/backups/whatsapp_hub_pre_uninstall_export.json"
