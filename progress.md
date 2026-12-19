# 02 — Progress Log

Rule (user): **everything — builds, errors, solutions, decisions — is recorded
in these three documents and kept updated at all times.**

_Last updated: 2026-12-19_

## Status: BUILDING — Phase 0 in progress (WSL2 bench setup); app scaffold next

### Done

- [x] 2026-12-19 — User brief received: custom ERPNext 16 app for Ubuntu 24.04
      VPS, WhatsApp-like features, based on the already-installed
      `frappe_whatsapp`; publish to user's GitHub and install via `bench`.
- [x] 2026-12-19 — Local workspace checked: empty, not a git repo.
- [x] 2026-12-19 — Upstream research (verified from GitHub READMEs):
  - `shridarpatil/frappe_whatsapp` — Meta Cloud API backend: two-way
    messaging, templates, flows, interactive/bulk messages, webhooks
    (`/api/method/frappe_whatsapp.utils.webhook.webhook`), incoming messages
    stored as **WhatsApp Message** documents, multi WhatsApp Account support.
  - `shridarpatil/whatsapp_chat` — Desk bubble chat UI: Socket.IO realtime,
    media, auto read-receipts, sounds, contact assignment via
    **WhatsApp Contact** DocType; requires `frappe_whatsapp`.
  - ERPNext 16 bench facts: branch `version-16`, Python 3.14 / Node 24.
- [x] 2026-12-19 — Decisions round 1 (see 01-context.md): both chat types,
      fresh app, full-page + bubble, core + business extras.
- [x] 2026-12-19 — Decisions round 2 (Phase 0): develop in **WSL2 Ubuntu**
      on this PC; app/repo name **`whatsapp_hub`**, GitHub **public**;
      `frappe_whatsapp` on VPS reported **working with live number**
      (verify in Phase 0); three docs also kept in repo root once building.
- [x] 2026-12-19 — Three living documents created in
      `C:\Users\MB\.opencode\plan\` (01-context.md, 02-progress.md, 03-plan.md).
- [x] 2026-12-19 — User correction recorded: **on this device everything
      lives ONLY in the project folder**
      `D:\Opencode Projects\Whatsapp Chat app in ERPNext16` (docs + all
      future code/files). Plan-folder copies are temporary (Plan mode can
      only write there); first build step = move the 3 docs into the project
      folder and delete the plan-folder copies.
- [x] 2026-12-19 — **Build started.** Docs moved into the project folder as
      `context.md` / `progress.md` / `plan.md`; plan-folder copies deleted
      (verified). GitHub CLI already authenticated as
      `mohammadbharmal9-a11y` (repo owner for `whatsapp_hub`).
- [x] 2026-12-19 — WSL2: installed **Ubuntu 24.04** (`--no-launch`), created
      non-root user `frappe` (sudo, default WSL user, systemd on).
- [x] 2026-12-19 — Base packages installed (git, build-essential, Redis,
      libffi/ssl/xml/xslt/jpeg/png dev, cron, fonts).
- [x] 2026-12-19 — **MariaDB 11.8.10** installed from the official MariaDB
      repo (v16 requirement; Ubuntu ships only 10.11), configured
      `utf8mb4` / `utf8mb4_unicode_ci`, services `mariadb` + `redis-server`
      active. Dev root access `root@127.0.0.1` password `root` (LOCAL WSL
      ONLY — never reuse on VPS). Script: `dev-setup/setup-mariadb.sh`.
- [x] 2026-12-19 — Toolchain as `frappe` user: uv 0.14, **Python 3.14.11**,
      **Node v24.24.0** (nvm), Yarn 1.22.22, **bench 5.32.0**
      (`uv tool install frappe-bench`). Script: `dev-setup/setup-tools.sh`.

- [x] 2026-12-19 — `bench init frappe-bench --frappe-branch version-16
      --python python3.14 --skip-assets` succeeded (bench tooling in WSL home;
      canonical source stays in the D:\ project folder, synced into the bench
      via `dev-setup/sync-project-to-bench.sh`).
- [x] 2026-12-19 — `bench get-app erpnext --branch version-16` (16.64.0) and
      `bench get-app frappe_whatsapp` (master, app 1.0.12) installed.
- [x] 2026-12-19 — Local site `test.localhost` created with ERPNext +
      frappe_whatsapp installed (frappe_whatsapp installs cleanly on v16).
- [x] 2026-12-19 — **Phase 0 audit of frappe_whatsapp complete.** Key findings:
      unified `WhatsApp Message` store (`type` In/Out, `content_type`,
      `status`, `attach`, `message_id`, `profile_name`, `whatsapp_account`);
      sending = insert a WhatsApp Message doc (controller posts to Meta in
      `before_insert`); templates via `template` + `body_param` JSON;
      `send_read_receipt()` on the doc; webhook creates incoming docs +
      downloads media + updates statuses; **no realtime for normal incoming
      messages** (only flow responses) → our app adds `doc_events` forwarding.
      Scripts: `dev-setup/audit*.sh`.
- [x] 2026-12-19 — Scaffolded `whatsapp_hub` with `bench new-app` (branch
      `version-16`), synced canonical source into the project folder.
- [x] 2026-12-19 — **Backend built**: DocTypes `WA Hub Chat Room`,
      `WA Hub Chat Participant`, `WA Hub Chat Message`, `WA Hub Chat State`;
      `whatsapp_hub.api.chat` (WhatsApp chats aggregated from WhatsApp
      Message, send text/media/template delegating to frappe_whatsapp,
      mark-read + Meta read receipt, 24h window guard, team direct/group
      chat, pin/star/archive/mute, assign, link customer, contact/user
      search, unread counts, typing, realtime publish); role
      `WhatsApp Hub User` created in `after_install`.
- [x] 2026-12-19 — App installed + migrated on `test.localhost`;
      **6/6 backend tests pass** (`bench run-tests --app whatsapp_hub`).
- [x] 2026-12-19 — **UI built**: shared vanilla-JS component
      (`public/js/whatsapp_hub.js`), CSS (`public/css/whatsapp_hub.css`),
      full Page `/app/whatsapp-hub`, Desk bubble with unread badge;
      `bench build --app whatsapp_hub` succeeds, Page doc created by migrate.
      Live browser smoke test in progress (bench start on localhost:8000).

### In progress

- [ ] Live smoke test of UI (login, page load, bubble, API calls) via bench server.
- [ ] `git init` in project folder, create public GitHub repo
      `mohammadbharmal9-a11y/whatsapp_hub`, first push.
- [ ] Phase 0 items still needed from VPS: site name, `frappe_whatsapp` branch.

### Errors encountered

- PowerShell quoting (see error log — several entries). All WSL work now
  runs through script files in `dev-setup/`; never inline complex quoting.

### Next actions

1. Finish live UI smoke test; fix any page-asset/classic-page loading issues in v16.
2. `git init` in the project folder, commit, create public GitHub repo
   `mohammadbharmal9-a11y/whatsapp_hub` (branch `version-16`), first push.
3. README with VPS install steps (`bench get-app ... --branch version-16`).
4. On VPS: staging site first → `bench get-app` + `install-app whatsapp_hub`
   → Meta test round-trip → production site.

## Error & solution log

_(Append every error here with: date, symptom, root cause, fix, file changed.)_

| Date | Error / symptom | Root cause | Solution | Files |
|------|-----------------|------------|----------|-------|
| 2026-12-19 | PowerShell `ParserError: UnexpectedCharactersAfterHereStringHeader` when passing inline MariaDB SQL through `wsl -lc "..."` | Nested double/single quotes interpreted by PowerShell before reaching bash | Put DB setup in a script file (`dev-setup/setup-mariadb.sh`) and run it with `bash <script>` inside WSL | dev-setup/setup-mariadb.sh |
| 2026-12-19 | `bench new-app` rejected `--app-title` etc. | Bench 5.32/v16 `new-app` only accepts app name + `--no-git`; prompts come from Frappe boilerplate | Fed prompt answers via stdin in prompt order (Title, Description, Publisher, Email, License, Workflow=n, Branch) | dev-setup/scaffold-app2.sh |
| 2026-12-19 | Tests: `MandatoryError: WhatsApp Templates.language` | Template DocType requires Link Language | Test setup ensures Language `en` exists and sets `language="en"` | whatsapp_hub/tests/test_chat_backend.py |
| 2026-12-19 | Tests: template creation called real Meta API (`Invalid OAuth access token`) | `WhatsAppTemplates.after_insert` posts template to Meta | Mock `after_insert` during test template creation | whatsapp_hub/tests/test_chat_backend.py |
| 2026-12-19 | Tests: `Unknown column 'm.to'` in chat-list SQL | `to`/`from` are reserved words — need backticks; also outer SELECT/JOIN referenced subquery alias/expression out of scope | Backtick-quote `to`/`from`; compute `phone_norm` inside derived table so JOIN can use it | whatsapp_hub/api/chat.py |
| 2026-12-19 | Tests: `ImportError: WA Hub Chat Room` (controller not found) | Frappe classname = DocType name with spaces removed, case preserved (`WAHubChatRoom`), we used `WAHUBChatRoom` | Renamed all 4 controller classes to `WAHub*` | whatsapp_hub/whatsapp_hub/doctype/*/wa_hub_*.py |
| 2026-12-19 | Tests: `State Key is required` on WA Hub Chat State insert | `autoname: field:state_key` runs before `validate()` computes the key | Autoname `hash`; `state_key` stays a unique field computed in `validate()` | wa_hub_chat_state.json/.py |
| 2026-12-19 | Tests: `limit_page_length` deprecation warning (v16) | Parameter deprecated in v16 QB layer | Replaced with `limit=` | whatsapp_hub/api/chat.py |
| 2026-12-19 | `bench start` exited immediately: redis_cache/queue `bind: Address already in use` | Redis instances started manually during site creation still held bench ports 13000/11000; Honcho kills all processes when its Redis exits | Kill manual Redis on 13000/11000 (`dev-setup/kill-manual-redis.sh`), let `bench start` spawn its own | dev-setup/kill-manual-redis.sh |
