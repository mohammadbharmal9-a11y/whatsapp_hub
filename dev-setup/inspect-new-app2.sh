#!/usr/bin/env bash
set -uo pipefail
find ~/.local/share/uv/tools -maxdepth 4 -name "app.py" -path "*bench*" 2>/dev/null | head
B=$(dirname "$(find ~/.local/share/uv/tools -name "app.py" -path "*bench/bench/*" 2>/dev/null | head -1)")/..
echo "bench pkg dir: $B"
grep -rn "def new_app" "$B" --include='*.py' | head
grep -rn "prompt" "$B/app.py" 2>/dev/null | head -80
grep -rn "Title\|Publisher\|E-MAIL\|License\|Description" "$B" --include='*.py' | grep -i prompt | head -40
