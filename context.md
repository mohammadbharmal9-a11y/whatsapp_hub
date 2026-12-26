# 01 — Context: WhatsApp-like Chat App for ERPNext 16

_Last updated: 2026-12-19 (planning phase, no code built yet)_

## Goal

Build a completely working custom Frappe app that gives ERPNext 16 a
WhatsApp-like chat experience (like WhatsApp on PC / Phone), installable on
the user's Linux Ubuntu 24.04 VPS via its own GitHub repository using `bench`.

## Environment (known)

- Server: user's own Linux VPS, Ubuntu 24.04.
- ERPNext: version 16, already installed and working on the VPS.
- Already installed on VPS: `frappe_whatsapp` by Shridhar Patil
  (GitHub: `shridarpatil/frappe_whatsapp`) — Meta WhatsApp Cloud API
  integration for Frappe/ERPNext (send/receive, templates, webhooks,
  media, notifications, bulk messaging, multi-account).
  **User states it is working with a live Meta number** (webhook/credentials
  assumed verified — still to be confirmed by a test round-trip in Phase 0).
- Existing UI app by the same author: `whatsapp_chat`
  (GitHub: `shridarpatil/whatsapp_chat`) — a Desk chat-bubble UI on top of
  `frappe_whatsapp`. Known problem (user-reported): it has glitches and is
  not an exact WhatsApp clone.
- Local workspace: `D:\Opencode Projects\Whatsapp Chat app in ERPNext16`
  (currently empty — no code yet, not a git repo yet).
- Deployment route: **done locally** — public GitHub repo
  https://github.com/mohammadbharmal9-a11y/whatsapp_hub (default branch
  `version-16`, first commit `ec7758a`, 2026-12-19). The VPS installs it with
  `bench get-app https://github.com/mohammadbharmal9-a11y/whatsapp_hub --branch version-16`
  + `bench --site <site> install-app whatsapp_hub` (see README.md).
- Local dev server (WSL bench, site `test.localhost`): http://localhost:8000,
  Administrator/admin — **local dev only, never a production credential**.
  KEEP-RUNNING setup (2026-12-25, user request): systemd unit
  `whatsapp-hub-bench.service` (enabled, `Restart=always`, ExecStartPre clears
  stale bench ports) owns `bench start` inside WSL — it survives agent shell
  sessions ending and restarts crashes. Windows scheduled task
  **“WhatsApp Hub Watchdog”** (every 1 min + at logon, `dev-setup/watchdog.ps1`,
  elevated registration) probes http://localhost:8000/login; if down it clears
  ports + `systemctl restart`s the unit (covers WSL VM sleep at logon).
  Manual control: `sudo systemctl status|restart|stop whatsapp-hub-bench.service`;
  logs in `dev-setup/watchdog.log`. Manual `bench-start.sh` is now only a
  fallback — do NOT run it while the service owns the ports (bind clash).
  **STOPPED 2026-12-26 per user request** (watchdog popped PowerShell every
  minute): scheduled task removed, service stopped+disabled, WSL terminated.
  **Restarted same day at user request — service-only (no watchdog task)**:
  `systemctl enable --now whatsapp-hub-bench.service` inside WSL, plus a
  background `wsl ... sleep` holder process to keep the VM awake (short
  one-shot calls let it idle-sleep → HTTP 000 flicker). Verified login
  HTTP 200 from Windows; watchdog task remains absent (no popups). Note:
  after `wsl --terminate`, localhost forwarding can lag a minute.

## Decisions confirmed by user (2026-12-19)

1. **Chat type: BOTH**
   - External: staff ↔ customers on WhatsApp via Meta Cloud API
     (`frappe_whatsapp` backend, WhatsApp Business number).
   - Internal: ERPNext user ↔ ERPNext user chat inside ERPNext.
2. **Build strategy: FRESH app** depending on `frappe_whatsapp`
   (not a fork of `whatsapp_chat`). Reuse `frappe_whatsapp` DocTypes/APIs;
   do not inherit `whatsapp_chat` glitches.
3. **UI placement: BOTH**
   - Full-page two-pane workspace page (desktop: chat list + conversation;
     mobile: one pane at a time) — closest to WhatsApp Web / Phone.
   - Floating Desk chat bubble as quick launcher/compact view.
4. **MVP scope: Core + business extras**
   - Core WhatsApp clone: chat list + search, unread counts/badges,
     conversation view with date separators, text/image/document/audio/video
     send & receive, sent/delivered/read ticks, emoji picker,
     realtime (typing/online/new-message) updates, fully responsive.
   - Business extras: assign contact/conversation to a user, pin/star/archive
     chats, link chat to ERPNext Customer/Lead, send approved template when
     outside the 24-hour window, quick replies.
   - Explicitly NOT in MVP: WhatsApp voice/video calling (Meta Cloud API
     does not support calling) and voice-note recording polish beyond
     audio message playback/send of files (revisit in later phase if wanted).
5. **Dev environment: WSL2 on this Windows PC** — Ubuntu 24.04 in WSL2,
   `bench init --frappe-branch version-16`, develop/test locally, push to
   GitHub, then `bench get-app` on the VPS (staging site first).
6. **App / repo name: `whatsapp_hub`**, GitHub repo **public** (simplest
   `bench get-app https://github.com/<user>/whatsapp_hub --branch version-16`).
7. **Documents — location rule (CORRECTED by user, 2026-12-19)**: on this
   device, keep **everything only inside the project folder**
   `D:\Opencode Projects\Whatsapp Chat app in ERPNext16` — the three living
   docs (`context.md` / `progress.md` / `plan.md`) and all other code/files
   required by this project. The copies currently in
   `C:\Users\MB\.opencode\plan\` exist only because Plan mode restricts
   writes to that folder; as the first build step they will be **moved into
   the project folder and the plan-folder copies removed**, making the
   project folder the sole local location. The same three docs are also
   committed in the GitHub repo root (the repo *is* this project folder
   pushed) so the VPS/git history carry them.

8. **Contacts beyond Customer (added 2026-12-19, user question)**: WhatsApp
   contact search/link/label resolution covers **Customer, Supplier, Lead,
   Employee (cell_number) and Contact** (Contact Phone child table).
   Linking itself is generic: `linked_doctype`/`linked_name` (Dynamic Link)
   can point at *any* DocType; search covers the main contact-like DocTypes.
9. **Privacy / visibility (updated 2026-12-25 per user: “give access to every
   user, chats only which are assigned to you, only System Manager sees every
   chat”)**:
   - **Access:** every logged-in Desk user can open WhatsApp Hub (Page has no
     role restriction; APIs reject only Guest). No per-user Hub role grant needed.
   - Team chats: participants only — enforced in APIs *and* at DocType layer
     (`permission_query_conditions` + `has_permission` hooks), so founders'
     1:1 or founder-only group chats are invisible to non-participants in Desk too.
   - WhatsApp chats: **non-managers see/list/open/send only chats assigned to
     them; System Managers see everything (including unassigned)**.
     Unassigned chats are manager-only until assigned. Any logged-in user may
     assign/unassign (claim/hand-off); state changes (pin/star/mute/link)
     require manager-or-assignee. Assignment is global per phone (latest wins).
10. **Mobile app path**: no separate codebase yet — v1.1 ships an installable
    **PWA** (manifest + icons in `public/images/`, "Add to WhatsApp Hub" on
    Android/desktop home screens, same responsive UI). A native wrapper
    (Capacitor/Flutter) reusing these APIs + FCM/APNS push is a later phase
    only if needed; WhatsApp voice/video calling remains impossible via Meta
    Cloud API regardless of client.
11. **Database (user question — MariaDB)**: the app uses only Frappe ORM plus
    standard SQL (MariaDB window functions, 10.2+). Verified end-to-end on
    MariaDB **11.8.10** (the version ERPNext/Frappe v16 itself requires), so
    it is compatible with the VPS's ERPNext 16 database as-is. It adds only
    its own DocType tables; still take a site backup before installing.

12. **Groups (added 2026-12-19)**: Team tab supports real group chats
    (participants-only, incl. founder-only groups). WhatsApp groups are
    **not possible** through Meta’s Cloud API (1:1 conversations only, no
    group create/read/send), so WhatsApp Hub provides **broadcast groups**
    instead (`WA Hub Broadcast`): one send fans out to each member’s
    individual WhatsApp chat, with per-member Sent/Failed/Skipped
    (24h-expired or assigned-to-other) recorded; replies stay in the
    individual chats.

13. **Daily-use feature set (added 2026-12-19, user-selected “all of the
    above”)**: voice-note recording, reply quoting, emoji reactions
    (team toggle + WhatsApp reaction sends), seen-by list, dark mode,
    browser notifications (hidden-tab, mute-aware), clickable links,
    per-chat drafts, unread divider, mute silencing sounds/notifications,
    ERPNext profile photos for team members. Still impossible via Meta
    Cloud API (not built): voice/video calls, status/stories, stickers/
    catalog commerce, true WhatsApp groups (broadcast instead, decision 12),
    and editing/deleting messages on the customer’s phone.

14. **Production-only deployment (user decision, 2026-12-21)**: the VPS has a
    single production site (no staging). Install must be reversible cleanly:
    backup-first scripts in `deploy/` (install/update/rollback/uninstall),
    git-based updates, and Frappe module-scoped uninstall that drops only Hub
    tables/Page/role after exporting Hub data. Proven locally end-to-end
    (uninstall → reinstall → 14/14 tests) before any VPS touch.

15. **Search (added 2026-12-23)**: two WhatsApp-style searches — (a) sidebar:
    ≥2 chars filters chats *and* shows a highlighted **Messages** section
    (`search_messages`, privacy-aware like the chat list); clicking a result
    opens that chat and scrolls/flashes to the message. (b) in-conversation:
    🔍 header button opens a search bar with live highlights, match counter,
    ↑/↓/Enter navigation. Server-side only over messages the user may read.
    In-conversation search pages through the **full history** (server
    `search_conversation_messages` + client window-loading per match), not
    just the initially loaded 50 messages.

16. **Real site = `erterp` (studied 2026-12-25 from restored `erterp_prod` DB)**:
    Company Earthtech Innovations Pvt Ltd (India/INR); 10 enabled users;
    `frappe_whatsapp` 1.0.12/master, 1 Active default account, 511 messages,
    12 templates — schema fully compatible with Hub. Live customisations to
    respect: **`wa_crm_bridge`** assignment pool (`WA Assignment Settings`,
    currently Anil Miyatra) + CRM-link Server Script (reads stale
    `from_number`, no-op today); orphan **`tabWhatsApp Contact` (183 rows)**
    from removed `whatsapp_chat` — read-only fallback for contact
    names/assignees, never written. Real app set also includes payments,
    hrms, india_compliance, print_designer, crm, workboard (+ indiamart
    module). Hub now: bridge-pool-aware visibility, legacy-contact fallback,
    `CRM Lead` specs + `Lead.whatsapp_no` preference — installed+verified on
    local `erterp.localhost` (206 real chats). Role grant note: use direct
    `Has Role` inserts on this site (`add_roles` no-ops).

## Hard constraints

- Must be compatible with ERPNext/Frappe **version-16** (bench on Ubuntu 24.04:
  Python 3.14+, Node 24+ expected for v16 — to verify on VPS).
- `frappe_whatsapp` is a REQUIRED dependency — our app must declare it in
  `hooks.py` (`required_apps`) and install after it.
- Meta rules still apply and cannot be designed away: free-form messages only
  inside the customer 24-hour window; outside it, an approved template
  message is required.
- Secrets (Meta access token etc.) stay inside `frappe_whatsapp` settings —
  never in our JS or repo.
- No edits to ERPNext/Frappe core; everything lives in the custom app.

## Open questions (remaining Phase 0 items)

- GitHub username: **known** — `mohammadbharmal9-a11y` (gh CLI already
  authenticated on this PC; repo will be that user's public `whatsapp_hub`).
- Local dev bench (WSL2, built 2026-12-19): Ubuntu 24.04, user `frappe`,
  MariaDB 11.8.10 (utf8mb4, dev root/root on 127.0.0.1 — local only),
  Redis, Python 3.14.11, Node 24.24.0, Yarn 1.22.22, bench 5.32.0.
- The same WSL bench also contains a separate `project_plus` app (other
  work, created 2026-12-19, in `sites/apps.txt` but **not installed on this
  site**) — do not modify/remove it; concurrent scaffolding there caused one
  transient scheduler import crash. Prefer a separate bench per project.
- Demo users on the local site: `hub1@example.com` … `hub5@example.com`,
  password `Hub1234!` (**local dev only**), all with WhatsApp Hub User role;
  seeded direct messages hub1→hub2/hub3 and group “Demo Team” (hub1+hub4+hub5)
  via `dev-setup/make-five-users.py`. `Administrator`/`admin` also works locally.
- Local site setup wizard completed 2026-12-19: Company **X** (abbr X,
  FY 2026-04-01–2027-03-31), country India, currency INR, timezone
  Asia/Kolkata, chart `Standard`; `is_setup_complete=True` (fix script
  `dev-setup/fix-setup-wizard.py`, see progress.md error log).
- VPS production bench/site confirmed 2026-12-25: bench `/home/ert/frappe-bench`,
  site `erterp`; `frappe_whatsapp` `master @ 08bc1f6`; Frappe 16.56.0 (49789a1),
  ERPNext 16.55.0 (8e10a34), HRMS 16.53.2 (ba5371c), India Compliance 16.11.0
  (53a39ca), Payments 9e842a4, CRM 16.0.3 local fix 2d7e94f, wa_crm_bridge
  develop 8fd2ea9, whatsapp_chat afed1fa (unused, to remove cleanly later);
  disk 240G free. Production install is user-run copy-paste, phase-gated.
  **Installed 2026-12-25**: `whatsapp_hub 0.0.1 version-16` now appears in
  `bench --site erterp list-apps` with all existing apps unchanged.
  **Updated to 0.1.0 same day** (everyone-access + assigned-only policy;
  user confirmed new version shows on VPS). **0.1.1 (2026-12-26)** fixes the
  “concurrent conflicting request” 409 toast during template send: chat-state
  writes are retried on MariaDB 1020/1213, mark-read APIs swallow persistent
  conflicts, frontend dedupes in-flight mark-read calls and template dialog
  is single-flight. **0.1.2 (2026-12-26)** merges WhatsApp chats that differ
  only by phone country prefix (incoming `91…` vs API/CRM outgoing `…`) using
  last-10-digit grouping and canonical longest variant; UI shows template
  name/body with substituted parameters (not just “Template message”) and
  keeps document attachments visible in the merged chat. Replica verified:
  206→190 chats (16 split pairs merged). **0.1.3 (2026-12-26)** fixes
  quotation/document notifications not appearing in Hub: `frappe_whatsapp`
  `WhatsApp Notification` crashed with `KeyError: 'text'` after a successful
  Meta send when a template had a DOCUMENT/IMAGE header and no body fields,
  so no `WhatsApp Message` row was created and the header attachment URL was
  dropped. `whatsapp_hub` now overrides the `WhatsApp Notification` controller
  (`override_doctype_class`, third-party files untouched) to add an empty body
  component and capture the header attachment URL; the `WhatsApp Message`
  `after_insert` hook stores `attach` and a readable template body, and Hub
  renders the template card + PDF file card. Replica verified with real
  Quotation `SAL-QTN-2026-00299`; tests 22/22.
- Specific glitches seen in `whatsapp_chat` (screenshots/errors) — useful
  for the audit, not blocking since we are building fresh.
