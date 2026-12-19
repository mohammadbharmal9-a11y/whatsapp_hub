#!/usr/bin/env bash
set -euo pipefail

# uv (manages standalone Python 3.14 + the bench CLI tool)
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.14 --default

# Node.js 24 via nvm
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/master/install.sh | bash
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
nvm install 24
nvm alias default 24
npm install -g yarn

# Frappe bench CLI
uv tool install frappe-bench

echo "--- versions ---"
python3.14 --version
node --version
yarn --version
bench --version
