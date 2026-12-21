#!/usr/bin/env bash
set -uo pipefail
B=$(find ~/.local/share/uv/tools/frappe-bench -name "*.py" -path "*bench/commands/*" | xargs grep -ln "remove-app" 2>/dev/null | head -3)
echo "files: $B"
for f in $B; do echo "===== $f ====="; grep -n "remove-app\|remove_app" "$f" | head -10; done
# show the command definition
python3 - <<'PY'
import glob
for path in glob.glob("/home/frappe/.local/share/uv/tools/frappe-bench/lib/python3.14/site-packages/bench/commands/*.py"):
    text = open(path).read()
    if "remove-app" in text:
        print("FOUND in", path)
        idx = text.find("remove-app")
        print(text[max(0, idx-600): idx+1200])
        print("-----")
PY
