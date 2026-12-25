#!/usr/bin/env bash
# Clone the standard apps present on the VPS at the exact revisions reported there.
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~/frappe-bench || exit 1

clone_at() {
  local repo="$1" branch="$2" sha="$3" dest="$4"
  if [ -d "apps/$dest" ]; then
    echo "== $dest already present, skipping clone"
    return 0
  fi
  echo "== cloning $repo ($branch @ $sha) -> apps/$dest"
  bench get-app "$repo" --branch "$branch" --skip-assets 2>&1 | tail -4
  if [ -n "$sha" ] && [ -d "apps/$dest/.git" ]; then
    git -C "apps/$dest" checkout "$sha" 2>&1 | tail -2 || echo "WARN: checkout $sha failed for $dest"
  fi
}

clone_at "https://github.com/frappe/payments" "version-16" "9e842a4" "payments"
clone_at "https://github.com/frappe/hrms" "version-16" "ba5371c50" "hrms"
clone_at "https://github.com/resilient-tech/india-compliance" "version-16" "53a39cae" "india_compliance"
clone_at "https://github.com/frappe/crm" "version-16" "2d7e94f8" "crm"

echo "===== apps now ====="
ls apps/
for a in payments hrms india_compliance crm; do
  echo "== $a: $(git -C apps/$a log -1 --oneline 2>/dev/null || echo 'no git')"
done
