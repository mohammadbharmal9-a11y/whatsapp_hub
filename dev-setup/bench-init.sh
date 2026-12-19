#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"

cd ~
bench init frappe-bench \
  --frappe-branch version-16 \
  --python python3.14 \
  --skip-assets

cd ~/frappe-bench
bench --version
ls apps
