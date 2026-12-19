#!/usr/bin/env bash
export PATH="$HOME/.local/bin:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
cd ~/frappe-bench || exit 1
bench use test.localhost
cat sites/common_site_config.json
