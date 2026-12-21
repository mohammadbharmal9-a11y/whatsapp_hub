# WhatsApp Hub — production lifecycle (single-site VPS, no staging)

Target: your Ubuntu 24.04 VPS, ERPNext 16, `frappe_whatsapp` already installed.
Scripts are in this folder; run them **inside the bench directory** on the VPS.
Replace `<site>` with your production site name everywhere.

## Safety model (why this can't mess up other apps)

- The app only owns its own DocTypes (`WA Hub *`) and one Page. It never edits
  ERPNext/Frappe/`frappe_whatsapp` code or data.
- Every script takes a **full site backup (with files)** before changing anything.
- Install/update/rollback are **git-based** (branch `version-16`); rollback is one checkout.
- Uninstall is Frappe's module-scoped uninstaller: it drops only Hub tables +
  Page + role. A `before_uninstall` hook first **exports all Hub chat data** to
  `sites/<site>/backups/whatsapp_hub_pre_uninstall_export.json`.
  `frappe_whatsapp` (WhatsApp Message history, templates, accounts) is **not** touched.

## 0. Pre-flight (once, read-only)

```bash
cd <bench-path>
bench --site <site> list-apps                 # confirm frappe_whatsapp present
git -C apps/frappe_whatsapp branch --show-current
bench version                                  # expect Frappe/ERPNext 16.x
bench --site <site> backup --with-files        # manual safety backup
```

## 1. Install

```bash
bash deploy/install-prod.sh <site>
```

Grants: add role **WhatsApp Hub User** to staff users (User → Roles), or use
System Manager accounts. Open `/app/whatsapp-hub`.

## 2. Verify on production (first day)

1. Open `/app/whatsapp-hub` in Desk; bubble appears bottom-right.
2. Team tab: message a colleague; create a group with only 2 people — a third
   user must not see it.
3. WhatsApp tab: open a real customer chat (history from `frappe_whatsapp`),
   send/receive one test message, check ticks; if outside 24h, send a template.
4. `bench --site <site> run-tests --app whatsapp_hub` (optional sanity check).

## 3. Update later

```bash
bash deploy/update-prod.sh <site>            # backup → pull version-16 → migrate → build
```

## 4. Roll back (if an update misbehaves)

```bash
git -C apps/whatsapp_hub log --oneline -10   # find the previous revision
bash deploy/rollback-prod.sh <site> <git-rev>
```

If a bad update also migrated the DB schema, restore the pre-update backup
(`sites/<site>/backups/`) instead — code rollback alone won't undo schema changes.

## 5. Clean uninstall (back to exactly how it was)

```bash
bash deploy/uninstall-prod.sh <site>                     # site only
bash deploy/uninstall-prod.sh <site> --remove-from-bench # + remove app folder
```

Afterwards verify: `bench --site <site> list-apps` (whatsapp_hub gone,
everything else intact), and check the export JSON if you ever need Hub data back.
