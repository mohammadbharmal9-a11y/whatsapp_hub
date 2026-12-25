#!/usr/bin/env bash
set -uo pipefail
cd ~/frappe-bench || exit 1

for a in payments hrms india_compliance crm erpnext frappe frappe_whatsapp; do
  echo "== $a remotes (before) =="
  git -C "apps/$a" remote -v | head -4
  # Force HTTPS for upstream (no SSH keys in WSL)
  git -C "apps/$a" remote set-url upstream "https://github.com/frappe/$a.git" 2>/dev/null || true
  git -C "apps/$a" remote set-url origin "https://github.com/frappe/$a.git" 2>/dev/null || true
done

# india_compliance lives under resilient-tech on GitHub
git -C apps/india_compliance remote set-url upstream "https://github.com/resilient-tech/india-compliance.git" 2>/dev/null || true
git -C apps/india_compliance remote set-url origin "https://github.com/resilient-tech/india-compliance.git" 2>/dev/null || true

pin() {
  local dest="$1" sha="$2"
  echo "== pin $dest @ $sha"
  git -C "apps/$dest" fetch --unshallow upstream 2>&1 | tail -2 || git -C "apps/$dest" fetch upstream 2>&1 | tail -2
  git -C "apps/$dest" checkout "$sha" 2>&1 | tail -2
  git -C "apps/$dest" log -1 --oneline
}

pin payments 9e842a4
pin hrms ba5371c50
pin india_compliance 53a39cae

echo "== final =="
for a in payments hrms india_compliance crm; do
  echo "$a: $(git -C apps/$a log -1 --oneline 2>/dev/null)"
done
