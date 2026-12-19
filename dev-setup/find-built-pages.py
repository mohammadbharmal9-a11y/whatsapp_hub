import os

root = "/home/frappe/frappe-bench/sites/assets"
for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
    for name in filenames:
        low = name.lower()
        if "workspace" in low or "whatsapp" in low or "restore" in low:
            print(os.path.join(dirpath, name))
print("--- top level ---")
print(sorted(os.listdir(root))[:40])
