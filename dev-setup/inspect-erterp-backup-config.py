"""Inspect latest erterp backup configs on D: (keys/versions only, no secrets)."""

import glob
import json
import os

patterns = [
    r"D:\Erp Backup - 25-7-25\13-11-26\20261113_164332-erterp-site_config_backup.json",
    r"D:\Erp Backup - 25-7-25\13-10-26\20261013_170015-erterp-site_config_backup.json",
]
for path in patterns:
    print("=====", path, "exists:", os.path.exists(path))
    if not os.path.exists(path):
        continue
    cfg = json.load(open(path, encoding="utf-8"))
    print(" keys:", sorted(cfg.keys()))
    for key in ("db_name", "db_type"):
        if key in cfg:
            print(f" {key}: {cfg[key]}")
    installed = cfg.get("installed_apps")
    if installed:
        print(" installed_apps (type", type(installed).__name__, "):")
        items = installed if isinstance(installed, list) else installed.get("apps", [])
        for item in items:
            if isinstance(item, dict):
                print(
                    "  ",
                    item.get("app_name") or item.get("name"),
                    "| version:",
                    item.get("app_version") or item.get("version"),
                    "| branch:",
                    item.get("git_branch") or item.get("branch"),
                )
            else:
                print("  ", item)

print("\n===== grep backup sql headers for frappe version markers (filenames only) =====")
for path in sorted(glob.glob(r"D:\Erp Backup - 25-7-25\*\*-erterp-database.sql.gz")):
    print(os.path.basename(path), os.path.getsize(path))
