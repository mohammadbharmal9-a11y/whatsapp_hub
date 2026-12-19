#!/usr/bin/env bash
set -uo pipefail
ls ~/.local/share/uv/tools/ 2>/dev/null
head -5 ~/.local/bin/bench
B=$(find ~/.local/share/uv/tools -type d -name bench -path '*site-packages*' 2>/dev/null | head -1)
echo "pkg=$B"
grep -rn "def new_app" "$B" --include='*.py' | head
grep -rn "click.prompt\|prompt(" "$B/app.py" 2>/dev/null | head -60
