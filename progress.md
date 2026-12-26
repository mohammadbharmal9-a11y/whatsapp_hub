# 02 — Progress Log

Rule (user): **everything — builds, errors, solutions, decisions — is recorded
in these three documents and kept updated at all times.**

_Last updated: 2026-12-26_

## Status: v1 BUILT + TESTED LOCALLY + PUSHED TO GITHUB — awaiting VPS details for staging install; user browser visual check of UI pending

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
- [x] 2026-12-19 — **HTTP smoke test passed** (dev server on
      http://localhost:8000, site `test.localhost`, Administrator login):
      Desk shell 200 includes hub JS+CSS; `getpage?name=whatsapp-hub` 200
      returns page script/style/roles; `get_unread_counts`, `get_chats`
      (both modes), `get_templates` all 200. Script:
      `dev-setup/smoke-test.ps1`. Not yet verified: actual in-browser
      rendering/interaction (needs user's eyes on the page) and live Meta send.
- [x] 2026-12-19 — **GitHub repo created + pushed**:
      https://github.com/mohammadbharmal9-a11y/whatsapp_hub (public, default
      branch `version-16`, commit `ec7758a`). README rewritten with VPS
      install steps. Local dev server runs via `dev-setup/bench-start.sh`
      (see context.md for start/stop commands).

- [x] 2026-12-19 — **Local site company setup completed.** Browser wizard submit
      crashed (`AttributeError: 'NoneType' object has no attribute 'replace'`
      in ERPNext `stage_fixtures`) because no `country` was submitted and the
      frappe stage was already marked complete, so `set_missing_values()`
      overwrote ERPNext task args with the empty System Settings country.
      Fixed by pre-seeding System Settings (India/INR/Asia/Kolkata), resetting
      per-app setup flags, and re-running `setup_complete` with the user's
      company data (Company **X**, FY 2026-04-01…2027-03-31, chart
      `Standard`). Result: company created,
      `is_setup_complete=True`. Script: `dev-setup/fix-setup-wizard.py`.

- [x] 2026-12-19 — **v1.1 hardening from user review**: (a) WhatsApp contact
      search/link/labels extended beyond Customer to Supplier, Lead, Employee
      and Contact; (b) WhatsApp assignment privacy — unassigned chats are a
      shared pool, assigned chats visible only to assignee + System Managers
      (list/open/send/mark-read/state/typing enforced); (c) team rooms/messages
      restricted at DocType layer via `permission_query_conditions` +
      `has_permission` (founders' chats invisible to other staff in Desk
      lists too); (d) PWA manifest + icons (192/512/180,
      `dev-setup/make-pwa-icons.py`), injected by the bubble script.
      **Tests now 9/9 pass** (added visibility pool/manager, Lead search,
      outsider room-list tests).
- [x] 2026-12-19 — **Demo seed + HTTP verification**: `dev-setup/seed-demo.py`
      created hub1@example.com / hub2@example.com (password `Hub1234!`,
      LOCAL ONLY), Priya Sharma WhatsApp chat assigned to hub2, an expired-
      window pool chat, and a private hub1→hub2 team message.
      `dev-setup/verify-demo.ps1` confirmed: hub1 cannot see/open Priya's
      chat (absent from list, HTTP 403 `assigned`) but sees the pool chat;
      hub2 sees Priya's chat + team chat + unread counts (all HTTP 200).

- [x] 2026-12-19 — **Fixed user-found `State Key must be unique` error**:
      `get_or_create_state` looked up existing rows by document name, but
      names are hashes (autoname changed from `field:state_key`), so the
      second action on a chat tried to insert a duplicate `state_key`.
      Now lookup is by the `state_key` field (`_find_state_name`), the field
      is no longer `reqd` (computed in `validate()`), and a regression test
      (pin → mark-read → star, WhatsApp + Team) proves reuse. **Tests 10/10.**

- [x] 2026-12-19 — **Five demo users + interaction & file-flow verification**:
      `dev-setup/make-five-users.py` created hub1–hub5@example.com (password
      `Hub1234!`, LOCAL ONLY, WhatsApp Hub User role) and seeded hub1→hub2 and
      hub1→hub3 direct messages plus group **Demo Team** (hub1+hub4+hub5).
      `dev-setup/verify-five-users.ps1` confirmed over HTTP: all 5 logins 200;
      direct messages visible to recipients; hub3 (outsider) cannot see/open
      the group (403); hub4/hub5 see both group messages; hub1 uploads a file
      (`POST upload_file` 200 → `/files/demo-file.txt`), sends it as a team
      Document message, hub2 sees it and downloads the content (200).
      Caveat: uploads use `is_private=0` (Meta must fetch WhatsApp media by
      public URL), so team file URLs are unguessable-but-public — private
      team-file downloads with participant checks are a future hardening.
      Also fixed in passing: JS upload CSRF token source (see error log).

- [x] 2026-12-19 — **Group creation fixed + WhatsApp broadcast groups**:
      team group dialog was wired via `document.querySelector` with a timeout
      and opened a second dialog over the still-open first (invisible) — now
      wired scoped to its own dialog body and hides it first; group dialog
      validates name/participants with a warning instead of silently failing.
      WhatsApp: Meta Cloud API has **no group chats**, so v1.2 adds **broadcast
      groups** (`WA Hub Broadcast` + Member DocTypes): pick contacts → one
      send fans out to each member’s individual WhatsApp chat; per-member
      Sent/Failed/Skipped (24h-expired or assigned-to-other) recorded with
      errors; replies stay in individual chats. **Tests 12/12 pass.**

- [x] 2026-12-19 — **Browser-verified group + broadcast GUI flows** (real
      browser, hub1 login): Team → New chat → Create group chat now opens the
      group form (first dialog hidden, participants listed); creating
      “Browser Test Group” (hub4 ticked) succeeds and opens the group.
      WhatsApp → New broadcast group button visible; contact picker initially
      returned “No results” for existing WhatsApp-only contacts (Priya/Old
      Enquiry have no ERPNext doc) — fixed by also searching WhatsApp Message
      history (profile name/phone) in `search_contacts`. Broadcast send then
      completed with correct summary: Sent 0/2, Skipped 1 (24h expired),
      Failed 1 (assigned to hub2) with per-member reasons. Tests still 12/12.

- [x] 2026-12-19 — **Fixed duplicate group messages (user report)**:
      realtime echo of your own message could arrive before the send HTTP
      response, and both paths appended it. All insert paths now use
      `upsertMessage()` (dedupe/merge by message name) and `renderMessages()`
      dedupes by name as a safety net. Browser-verified: sent
      “Duplicate check A1B2” in Browser Test Group → exactly 1 bubble.
      (Same window: scheduler crashed once with `No module named
      'project_plus'` while a separate `project_plus` app was being scaffolded
      in the same bench by other work — transient, imports fine afterwards;
      prefer one bench per project. See context.md.)

- [x] 2026-12-19 — **Daily-use clone round (all user-selected features)**:
      voice notes (mic recording → upload → Audio message, team + WhatsApp
      with explicit `content_type=audio` override), reply quoting (team +
      WhatsApp, quote preview in bubbles, click-to-scroll), reactions
      (team toggle API + chips; WhatsApp reaction sends via frappe_whatsapp),
      seen-by list (tap ✓✓), dark mode (persisted toggle), browser
      notifications (hidden-tab only, mute-aware, permission on first send),
      clickable links, per-chat drafts, unread divider, ERPNext profile
      photos in team lists/headers. **Tests 14/14.** Browser-verified:
      dark toggle on/off, reply sent once with quote visible immediately
      (after fixing send-response reply_preview), ❤️ reaction chip rendered,
      mic button reaches the browser permission prompt (pending in
      automated tab; grant in real browser to record).

- [x] 2026-12-21 — **Asset cache fix (the “still same bugs as Administrator”
      root cause)**: our JS/CSS were served unversioned with
      `Cache-Control: max-age=43200, public` (12h), so long-open tabs kept
      pre-fix code indefinitely. Renamed to Frappe bundle convention
      (`whatsapp_hub.bundle.js/css`) so the bundler emits hashed URLs
      (`whatsapp_hub.bundle.DGA22Z64.js` verified in Desk HTML) — browsers
      now fetch updates automatically. Re-verified **as Administrator** in a
      visible browser tab: Team → Create group chat opens, group created
      (“Admin Test Group”), sent message renders exactly once. Note: earlier
      “clicks do nothing” confusion was an occluded/hidden tab swallowing
      real mouse input while programmatic clicks worked.

- [x] 2026-12-21 — **User accepted local build** (“seems ok to me right now”)
      after using the daily-use feature set. Next step agreed: **VPS staging
      install** (not production), then Meta test round-trip, then production.

- [x] 2026-12-21 — **Production-only lifecycle built + proven locally**
      (user requires easy clean removal/modification without disturbing other
      apps or the DB): `before_uninstall` hook exports all Hub data to
      `backups/whatsapp_hub_pre_uninstall_export.json` and removes Hub role
      assignments (disables role — deletion throws `LinkExistsError`);
      `deploy/` scripts for install/update/rollback/uninstall (all backup-first)
      + `deploy/PRODUCTION.md`. **Lifecycle test passed**: snapshot → uninstall
      (only Hub DocTypes/tables/Page dropped; Company X, WhatsApp Messages and
      templates intact; export = 75 records) → reinstall fresh → 14/14 tests.
      Caught+fixed locally: role-delete LinkExistsError aborting uninstall,
      and empty export from a wrong table_exists check.

- [x] 2026-12-23 — **WhatsApp-style search added**: (a) sidebar/message search —
      typing ≥2 chars keeps chat filtering and adds a **Messages** result
      section (`search_messages` API, privacy-aware: WhatsApp assignments +
      team participants enforced) with highlighted snippets; clicking a result
      opens the chat and flashes/scrolls to that exact message (survives
      mark-read re-renders via pending-flash re-scroll). (b) **In-conversation
      search** — 🔍 in chat header opens a search bar: live highlights,
      `1/2` counter, ↑/↓ + Enter/Shift+Enter navigation, Esc/✕ closes.
      **Tests 15/15.** Browser-verified (Administrator): “Demo” → 4 results,
      click jumps with flash, in-chat search shows 2 marks with current one
      navigable. (Note: hard-reload raced a dev-watch rebuild once — hashed
      bundles 404 until rebuild finishes; production `bench build` avoids this.)

- [x] 2026-12-23 — **Full-history paging for in-chat search + sidebar jump**:
      `search_conversation_messages` searches the *entire* conversation on the
      server (privacy-checked like opening it); the client pages back in
      50-message windows (`ensureMessageLoaded`, deduped) until the match is
      loaded, then scrolls/flashes/highlights it; ↑/↓ steps page likewise.
      Sidebar result clicks benefit too (pending-flash re-scrolls on rebuild).
      **Tests 16/16.** Browser-verified with a 67-message seeded history:
      opened with 50 bubbles (needle absent) → search found it, paged to 67,
      counter 1/1, needle highlighted as current.

- [x] 2026-12-25 — **Keep-running watchdog installed (user request)**:
      systemd `whatsapp-hub-bench.service` (enabled + Restart=always; unit
      clears stale listeners on 8000/9000/11000/13000 before `bench start`)
      inside WSL + Windows scheduled task “WhatsApp Hub Watchdog”
      (1-min probe of /login → port-clear + service restart; logs to
      `dev-setup/watchdog.log`). Self-heal proven twice: killed web listener →
      detected (“server down”) → cleared/restarted → HTTP 200. Background
      `bench-start.sh` sessions are now fallback-only (would clash on ports).

- [x] 2026-12-25 — **Real `erterp` DB studied locally** (site `erterp.localhost`,
      DB `erterp_prod`, restored in this bench): Frappe 16.67.1 + ERPNext
      16.64.0 + frappe_whatsapp 1.0.12 (master) schema matches our code exactly
      (all WhatsApp Message columns present; 511 messages Apr–Nov 2026,
      text/image/document/flow/location; statuses incl. read/delivered/failed;
      1 Active default account v18.0; 386 Customers/360 Suppliers/952 Leads/
      16 Employees; company Earthtech Innovations Pvt Ltd, India/INR).
      Findings requiring app changes: (1) **`wa_crm_bridge` is live** —
      `WA Assignment Settings` (custom single, pool = [Anil Miyatra]) + Server
      Script “Whatsapp message link to Frappe CRM” (reads nonexistent
      `from_number`, currently no-op) — Hub must interoperate, not replace.
      (2) **Orphan `tabWhatsApp Contact` table with 183 contacts** (old
      whatsapp_chat: contact_name/mobile_no/email-assignee/last_message) —
      read-only fallback source for names/assignments; never write/delete.
      (3) This bench lacks 8 real apps (payments, hrms, india_compliance,
      print_designer, crm, whatsapp_chat, workboard, wa_crm_bridge) — faithful
      local install test needs their exact repos/branches from the VPS.

- [x] 2026-12-25 — **Erterp adaptation + local production replica**: cloned
      payments/hrms/india_compliance/crm at exact VPS commits (crm local fix
      `2d7e94f8` is NOT on GitHub — port separately); registered apps in
      erterp site_config + `installed_apps` global; migrated `erterp_prod`;
      **installed whatsapp_hub on erterp.localhost cleanly**. Hub changes for
      real sites: bridge-pool-aware visibility, legacy `tabWhatsApp Contact`
      read-only fallback (name + email assignee), `CRM Lead` in contact
      specs, `Lead.whatsapp_no` preferred. Verified on real data:
      206 chats resolved (CRM Lead names), Anil (bridge pool) sees all 206
      pool chats / 143 unread after role grant. Note: `User.add_roles`
      silently no-ops on this site — insert `Has Role` rows directly and
      clear user cache. **Tests 17/17.**

- [x] 2026-12-25 — **Fixed “Not permitted…continuously on refresh, no way home”
      trap**: reproduced in browser as a no-role user → Frappe 403 dialog.
      Root causes: (1) classic JS-only Pages are cached in localStorage
      (`_page:whatsapp-hub`) including transient 403s → dead-end replay;
      (2) bubble access check ran once (zombie bubble after login switches).
      Fixes: page JS self-heals poisoned cache (drops `_page:whatsapp-hub`
      when cached script is missing/foreign, reloads once); bubble re-checks
      access every 60s and removes itself + drawer on any failure.
      Verified: no-role user → no bubble; hub1 → page loads; poisoned cache
      → auto-recovery to working page. **Tests 17/17.**

- [x] 2026-12-25 — **VPS pre-flight confirmed by user**: bench
      `/home/ert/frappe-bench`, site `erterp`; frappe_whatsapp `master`
      `08bc1f6`; Frappe 16.56.0 `49789a1`, ERPNext 16.55.0 `8e10a34`,
      HRMS 16.53.2 `ba5371c`, India Compliance 16.11.0 `53a39ca`,
      Payments `9e842a4`, CRM 16.0.3 local `2d7e94f`, wa_crm_bridge
      `develop 8fd2ea9`, whatsapp_chat `afed1fa` (unused); 240G free.
      Install will be user-run copy-paste, phase-gated (backup → get-app →
      install → migrate/build/restart → role grants → Meta test).
- [x] 2026-12-25 — **Production backup completed by user** on the VPS
      (`bench --site erterp backup --with-files` in `/home/ert/frappe-bench`);
      user confirmed “its done lets move ahead”. Proceeding to get-app/install
      phase; `whatsapp_chat` untouched for now.
- [x] 2026-12-25 — **WhatsApp Hub installed on production `erterp`**: user ran
      get-app/install/migrate/build/restart; `bench --site erterp list-apps`
      now shows `whatsapp_hub 0.0.1 version-16` alongside unchanged
      frappe/payments/erpnext/hrms/india_compliance/frappe_whatsapp/crm/
      whatsapp_chat/wa_crm_bridge. No existing app was removed or altered.
      Later same day bumped to **0.1.0** (everyone-access policy) — user
      confirmed VPS `list-apps` now shows the new version.

- [x] 2026-12-25 — **Access policy changed per user request**: every logged-in
      Desk user can now open WhatsApp Hub (Page roles emptied; `ensure_hub_access`
      only rejects Guest). WhatsApp visibility is now **assigned-only for
      non-managers** (unassigned = System-Manager-only; managers see all).
      Assignment itself is open to any logged-in user (claim/hand-off),
      state changes still require manager-or-assignee. Chat list shows
      👤 assignee / “Unassigned” chips; menu gains Assign-to-me/Unassign.
      Also hardened page-cache self-heal (max 2 reloads, 60s apart — a dev
      rebuild race 404-looped once). **Tests 18/18.** Verified: role-less user
      opens Hub with 0 chats; hub1 sees no WhatsApp chats (none assigned) but
      team chats normally; erterp migrated.

- [x] 2026-12-26 — **Fixed VPS “concurrent conflicting request” error on
      template send** (reported by user; error text appears twice). Root
      cause: not the template insert itself — `loadWhatsappConversation` +
      realtime refresh + post-send refresh fire overlapping
      `mark_whatsapp_read` calls; concurrent saves of the same
      `WA Hub Chat State` row hit MariaDB 1020/1213 (`QueryDeadlockError`,
      HTTP 409) which Desk displays as “Server failed to process this request
      because of a concurrent conflicting request.” Reproduced locally with
      two workers (18 deadlocks each), fixed: `_run_state_write` retries
      idempotent state writes on 1020/1062/1213 (rollback + backoff);
      `mark_whatsapp_read` / `mark_team_read` swallow persistent conflicts
      (never toast for best-effort read marking); `set_chat_state` retried;
      frontend dedupes in-flight mark-read calls and only marks when unread
      exists; template dialog single-flight disables Send while Meta request
      is in flight. Re-ran two-worker repro: 0 errors/0 deadlocks, 0 error
      logs logged, state updated. **Tests 20/20**; version bumped **0.1.1**;
      local test.localhost + erterp.localhost migrated (show 0.1.1).
- [x] 2026-12-26 — **Merged split WhatsApp chats across phone variants + show
      template body/attachments** (user reported not seeing templates/documents
      sent to a number from the API number). Root cause: webhooks store incoming
      `from` with country prefix (`917990726622`) while API/CRM sends store
      outgoing `to` without it (`7990726622`), so Hub listed/opened them as two
      separate chats; template bubbles also only showed the generic
      `"Template message"` placeholder. Fixed: group all WhatsApp chats,
      conversations, search, state/assignment lookups, send/reply/preview and
      realtime payloads by last-10-digit phone with canonical longest variant
      (old state rows reused across variants); fetch `WhatsApp Templates` body
      and substitute `body_param` for sidebar preview + template bubble card;
      suppress duplicate file URL text under document cards; canonical phone
      returned by conversation updates active chat key. Replica `erterp.localhost`
      verified: 206 chats → 190 (16 split pairs merged); `917990726622` now
      contains 13 templates + 11 attachments, `918401020200` contains 5
      documents. **Tests 21/21**; version bumped **0.1.2**; migrated local
      test.localhost + erterp.localhost.
- [x] 2026-12-26 — **Local server restarted at user request (service-only, no
      watchdog task)**: `systemctl enable --now whatsapp-hub-bench.service`
      + background WSL sleep-holder (short calls let the VM idle-sleep →
      HTTP 000 flicker; a parallel `bench-start.sh` attempt correctly failed
      on Redis bind clash with the service-owned bench). Verified login
      HTTP 200 from Windows, watchdog task absent.
- [x] 2026-12-26 — **Local server stopped per user request** (watchdog kept
      opening PowerShell): killed running watchdog process, elevated removal
      of scheduled task “WhatsApp Hub Watchdog”, `systemctl stop+disable
      whatsapp-hub-bench.service`, cleared bench ports, `wsl --terminate`.
      Verified: login HTTP 000, task gone. Restart path documented in context.md.
- [x] 2026-12-26 — **Quotation-submit template/PDF now saved and visible in
      Hub** (user: after sending a template / submitting a quotation PDF they
      could not see the message or file in the chat window). Root cause traced
      to `frappe_whatsapp` `WhatsApp Notification` “Quotation Sending on
      Submit” (After Submit → `Quotationwithfile-`, `attach_document_print=1`,
      `header_type=DOCUMENT`): the Meta POST succeeds, then `notify()` reads
      `components[0]["parameters"][i]["text"]` while component 0 is the
      document header — `KeyError: 'text'` is logged in `WhatsApp
      Notification Log` and the `WhatsApp Message` is never inserted, so Hub
      has nothing to show; even when saved, `attach` was never populated.
      Fixed with a non-invasive compatibility override in `whatsapp_hub`
      (`override_doctype_class` for `WhatsApp Notification`,
      `whatsapp_hub/overrides.py`): inserts an empty body component when a
      template has no body fields, extracts the header document/image URL from
      the outbound payload, and Hub’s `WhatsApp Message` `after_insert` hook
      enriches the row with `attach` and readable rendered template body;
      raw template-payload strings are also recognized for previews/bubbles;
      PDF download URLs show a friendly `<name>.pdf` file card. Replica
      `erterp.localhost` verified with real Quotation `SAL-QTN-2026-00299` +
      mocked Meta success: notification log has success meta, `WhatsApp
      Message` saved with `reference_doctype=Quotation`,
      `reference_name=...00299`, template name/body and share-key PDF URL,
      `get_whatsapp_conversation`/`get_chats` return template card + PDF file
      card; test rows cleaned up. **Tests 22/22** (new header-document
      notification regression test); version bumped **0.1.3**; local
      test.localhost + erterp.localhost migrated.

### In progress

- [ ] VPS **production** verification — Phase 2 install done; next: grant
      `WhatsApp Hub User` (direct Has Role method), open `/app/whatsapp-hub`,
      Meta send/receive test, then clean `whatsapp_chat` removal.

### Errors encountered

- PowerShell quoting (see error log — several entries). All WSL work now
  runs through script files in `dev-setup/`; never inline complex quoting.

### Next actions

1. ~~VPS Phase 1 backup~~ — done 2026-12-25 (user-confirmed).
2. ~~VPS Phase 2 get-app/install/migrate/build/restart~~ — done 2026-12-25;
   `list-apps` shows whatsapp_hub installed, others unchanged.
3. ~~VPS Phase 3 role grants~~ — superseded 2026-12-25: access is now open to
   every logged-in Desk user (no grant needed); verify in browser instead.
4. VPS Phase 4 (now): open `/app/whatsapp-hub` as manager + one staff user;
   Meta send/receive + template test; then clean `whatsapp_chat` removal.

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
| 2026-12-19 | Smoke test: all site routes 404 (`/login`, APIs) while static assets worked | Server started before `bench use test.localhost`; site config cached at worker start, `localhost` host matched no site | `bench use test.localhost` (serve_default_site) + restart `bench start`; use script files for WSL shell (PowerShell expands `$HOME`) | dev-setup/set-default-site.sh, bench-start.sh |
| 2026-12-19 | Smoke test: PowerShell `Invoke-RestMethod` login POST timed out, never reached access log | .NET HTTP client hangs against Werkzeug dev server in this setup | Rewrote smoke test with `curl.exe` + cookie jar + JSON login body; login and all APIs then returned 200 | dev-setup/smoke-test.ps1 |
| 2026-12-19 | `getpage?name=whatsapp-hub` HTTP 500 FileNotFoundError `page/whatsapp_hub` | Page folder/files used hyphenated name `whatsapp-hub`, but Frappe `load_assets()` uses `scrub(name)` = `whatsapp_hub` (underscores) | Renamed page folder + files to `whatsapp_hub.*` (Page doc/route stays `whatsapp-hub`); also removed stale hyphen folder from bench copy | whatsapp_hub/whatsapp_hub/page/whatsapp_hub/* |
| 2026-12-19 | ERPNext setup wizard: `AttributeError: 'NoneType' object has no attribute 'replace'` at `stage_fixtures` (`country.replace`) while setting up company on local site | Browser submit had no `country` (region step values missing); first attempt marked frappe stage complete with System Settings.country empty, so retries skip the frappe stage and `set_missing_values()` overwrites ERPNext task args with empty country | Pre-seed System Settings (India/INR/Asia/Kolkata), reset Installed Application setup flags, re-run `setup_complete` with full args via bench-env python from site dir; company X created, setup complete | dev-setup/fix-setup-wizard.py |
| 2026-12-19 | Design gap (user review): every WhatsApp Hub user could read every WhatsApp conversation; contact search/link only knew Customer; team rooms readable via generic Desk DocType APIs by non-participants | v1 visibility was per-user presentation state only, with no conversation-level privacy | Pool→assigned-only visibility for WhatsApp chats (global assignment, assignee-state sync, enforced in list/open/send/read/state/typing); multi-doctype contact search/labels (Customer/Supplier/Lead/Employee/Contact); DocType permission_query_conditions + has_permission for rooms/messages/states. Verified by 3 new tests + HTTP seed/verify script | whatsapp_hub/api/chat.py, hooks.py, tests/test_chat_backend.py, dev-setup/seed-demo.py, verify-demo.ps1 |
| 2026-12-19 | File upload from browser/curl failed `CSRFTokenError: Invalid Request` (HTTP 400) | JS used `window.csrf_token`, which only exists on website/generator pages; Desk exposes `frappe.csrf_token` in page HTML (no csrf cookie in v16) | JS now reads `(frappe.csrf_token || window.csrf_token)`; verify script extracts token from Desk HTML; upload then 200 and file flow verified end-to-end | whatsapp_hub/public/js/whatsapp_hub.js, dev-setup/verify-five-users.ps1 |
| 2026-12-19 | Team “Create group chat” appeared to do nothing (user report) | Group button wired with `document.querySelector`+`setTimeout` (hidden dialogs persist in DOM, first match wins) and opened a second dialog over the still-open first — stacked/invisible | Wire scoped via `dialog.$body.find(...)` like other dialogs, hide first dialog before opening the group dialog; same pattern for new broadcast button; add name/participant validation. Backend group creation was always fine (seeded Demo Team group) | whatsapp_hub/public/js/whatsapp_hub.js |
| 2026-12-19 | Broadcast/new-chat picker: “No results” for existing WhatsApp contacts with no ERPNext document (browser-verified) | `search_contacts` (WhatsApp mode) only searched Customer/Supplier/Lead/Employee/Contact DocTypes | Also search WhatsApp Message history by profile name/phone and return those chats (labelled `WhatsApp · <phone>`, no linked doc); dedupe by phone. Re-verified in browser: Priya/Old Enquiry found, broadcast sent with correct per-member summary | whatsapp_hub/api/chat.py |
| 2026-12-19 | Same team-group message appeared twice (user report) | Realtime `wa_hub_message` is published to all participants incl. sender; when the socket echo beat the send HTTP response, the UI appended it from both paths | `upsertMessage()` (merge by message name) on all send/realtime paths + name-dedupe safety net in `renderMessages()`. Browser-verified count = 1 | whatsapp_hub/public/js/whatsapp_hub.js |
| 2026-12-19 | Scheduler/test import crash `No module named 'project_plus'` (transient) | A separate `project_plus` app was being scaffolded in the same bench by parallel work; imports failed mid-scaffold | Verified `import project_plus` OK after scaffolding finished; restarted server, tests 12/12 again. Do not modify that app; prefer separate benches per project | (external app in same bench — untouched) |
| 2026-12-19 | Freshly sent reply bubble missing its quote (browser-verified) | `reply_preview` was only built in `get_team_conversation` (reply_map); the send-response serializer and realtime payload had none | Serializer falls back to a direct replied-message lookup when reply_map is absent; re-verified in browser (quote renders immediately on the just-sent reply) | whatsapp_hub/api/chat.py |
| 2026-12-21 | “Administrator still has old bugs” (groups/duplicate) despite fixes | Unversioned `/assets/whatsapp_hub/...` URLs served with 12h public cache; long-open tabs never re-fetched fixed JS | Ship `*.bundle.js/css` (hooks use bundle names) → hashed dist URLs auto-invalidate; verified as Administrator (group created, single bubble). One-time Ctrl+Shift+R still needed for already-cached tabs | whatsapp_hub/public/js/whatsapp_hub.bundle.js, css/whatsapp_hub.bundle.css, hooks.py |
| 2026-12-21 | First lifecycle uninstall aborted: `LinkExistsError: You can disable this Role instead of deleting it`; export file was `{}` | Roles held by users can't be deleted; export guard used `table_exists(scrub(doctype))` which never matches `tabwa_hub_*` names | before_uninstall: remove Has Role rows, disable (not delete) the role, re-enable on reinstall path via after_install only-if-missing; export gated on DocType existence. Lifecycle re-test passed (75 records exported, clean drop, 14/14 after reinstall) | whatsapp_hub/uninstall.py, dev-setup/lifecycle-test.sh |
| 2026-12-23 | Test `test_team_direct_chat_flow` failed after adding search test (unread 2 ≠ 1) | New search test ran first (alphabetical) and left an unread message in the shared USER1↔USER2 room | Flow test now baselines with mark-read first and asserts by message name instead of absolute counts | whatsapp_hub/tests/test_chat_backend.py |
| 2026-12-25 | “Resource not available/not permitted” continuously on refresh, no navigation out (user report) | Frappe caches classic Page docs in localStorage (`_page:whatsapp-hub`); a transient 403 (restart/role-not-yet-granted) poisons it and replays forever; bubble access was checked only once | Page JS drops poisoned cache (missing/foreign script) + single reload; bubble re-checks access every 60s and self-removes (+closes drawer) on failure. Browser-verified both paths | whatsapp_hub/whatsapp_hub/page/whatsapp_hub/whatsapp_hub.js, public/js/whatsapp_hub.bundle.js |
| 2026-12-26 | After submitting a quotation / sending a template with a document header, the sent template and PDF do not appear in the Hub chat window | `frappe_whatsapp` `WhatsAppNotification.notify()` succeeds at the Meta POST but parses `components[0]` as body-parameter dicts; for DOCUMENT/IMAGE header templates component 0 is the header → `KeyError: 'text'` logged, `WhatsApp Message` never saved; header attachment URL was also never written to `attach` | Added `whatsapp_hub/overrides.py` + `override_doctype_class` for `WhatsApp Notification`: inject an empty body component for header-only templates and stash the header document/image URL; `on_whatsapp_message_insert` enriches notification rows with `attach` + rendered template body; detect raw template payloads in previews/bubbles; friendly PDF filename in file cards. Verified on replica with real Quotation + mocked Meta success; tests 22/22; bump 0.1.3 | whatsapp_hub/overrides.py, whatsapp_hub/hooks.py, whatsapp_hub/api/chat.py, whatsapp_hub/public/js/whatsapp_hub.bundle.js, whatsapp_hub/tests/test_chat_backend.py, whatsapp_hub/__init__.py |
| 2026-12-26 | User cannot see template messages/documents sent to a number from the API number | API/CRM sends store `to` as 10-digit local number (`7990726622`) while webhook replies store `from` with country code (`917990726622`); Hub partitioned/queried by exact phone so old outgoing templates/docs formed a separate chat. Template bubbles showed only “Template message” | Group chats/conversation/search/state/assignment/realtime by last-10 digits with canonical longest variant (reusing legacy variant state rows); load template name+body with parameters for preview/bubbles; hide duplicate URL text for file cards; canonicalize send targets and active key. Replica: 206→190 chats, 16 split pairs merged; tests 21/21; bump 0.1.2 | whatsapp_hub/api/chat.py, public/js/whatsapp_hub.bundle.js, public/css/whatsapp_hub.bundle.css, tests/test_chat_backend.py, __init__.py |
| 2026-12-26 | VPS template send shows “Server failed to process this request because of a concurrent conflicting request. Please try again.” (twice) | Overlapping `mark_whatsapp_read`/`mark_team_read` requests race on the same `WA Hub Chat State` row (MariaDB 1020 ER_CHECKREAD → QueryDeadlockError → Desk 409 toast); template dialog also had no in-flight guard | Retry idempotent state writes (`_run_state_write`, rollback+backoff on 1020/1062/1213); mark-read APIs swallow persistent conflicts + log; frontend dedupes in-flight mark-read and skips when no unread; template dialog disables Send while request is in flight; bump 0.1.1; tests 20/20 (incl. retry + swallow tests); local two-worker repro went 36 deadlocks → 0 | whatsapp_hub/api/chat.py, whatsapp_hub/public/js/whatsapp_hub.bundle.js, whatsapp_hub/tests/test_chat_backend.py, whatsapp_hub/__init__.py |
| 2026-12-25 | Blank-page reload loop after asset rebuild (dev only) | Desk HTML referenced mid-rebuild hashed bundles (`*.bundle.<hash>.js/css` 404) while watcher rewrote files; page self-heal reload amplified it | Self-heal capped (max 2 reloads, ≥60s apart, counter reset on healthy load); production `bench build` has no watcher race. Verified recovery | whatsapp_hub/whatsapp_hub/page/whatsapp_hub/whatsapp_hub.js |
| 2026-12-19 | UI error `State Key must be unique` on the second state action for a chat (e.g. open/mark-read then Pin) | `get_or_create_state` used `db.exists(doctype, key)` treating the key as doc *name*; after autoname changed to `hash` names no longer equal keys, so existing rows were missed and re-inserted | Look up by `state_key` field via `_find_state_name()` (also in assignee-clearing path); drop `reqd` on state_key (computed in validate); regression test | whatsapp_hub/api/chat.py, wa_hub_chat_state.json, tests/test_chat_backend.py |
