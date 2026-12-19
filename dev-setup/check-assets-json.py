import json

data = json.load(open("/home/frappe/frappe-bench/sites/assets/assets.json"))
keys = list(data.keys()) if isinstance(data, dict) else []
print("total keys:", len(keys))
for needle in ("whatsapp", "workspace_restore", "workspace-restore"):
    hits = [k for k in keys if needle in k]
    print(needle, "->", hits[:10])
# show a couple of page-ish keys for comparison
page_keys = [k for k in keys if "page" in k.lower()][:10]
print("page-ish keys:", page_keys)
