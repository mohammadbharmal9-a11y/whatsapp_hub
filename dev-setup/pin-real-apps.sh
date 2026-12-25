#!/usr/bin/env bash
set -uo pipefail
cd ~/frappe-bench || exit 1

pin() {
  local dest="$1" sha="$2"
  echo "== $dest @ $sha"
  git -C "apps/$dest" fetch --unshallow origin 2>&1 | tail -2 || git -C "apps/$dest" fetch origin 2>&1 | tail -2
  git -C "apps/$dest" checkout "$sha" 2>&1 | tail -2
  git -C "apps/$dest" log -1 --oneline
}

pin payments 9e842a4
pin hrms ba5371c50
pin india_compliance 53a39cae
# crm @2d7e94f8 is a VPS-local commit (not on GitHub) — stay on version-16 head for now,
# the local fix must be ported/applied separately (see PRODUCTION notes).
echo "== crm stays at: $(git -C apps/crm log -1 --oneline)"
echo "NOTE: crm local fix 2d7e94f8 ('notify_agent must not use permission-checked API') is NOT on GitHub."
