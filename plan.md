# 03 — Plan: Fresh WhatsApp-like Chat App for ERPNext 16

_Last updated: 2026-12-26 — production v0.1.3 (quotation/document notification compatibility + Hub display)_

App/repo name: **`whatsapp_hub`** (package `whatsapp_hub`), **public** GitHub
repo. Branch strategy: branch `version-16` (target is ERPNext v16 only).

**Status 2026-12-19:** Phases 0–4 done locally (WSL bench, audit, scaffold,
backend **12/12 tests pass**, UI built + HTTP smoke passed; company setup on
the local site completed). Phase 5 GitHub done:
https://github.com/mohammadbharmal9-a11y/whatsapp_hub (`version-16`).
v1.1 (user review): multi-doctype contacts (Customer/Supplier/Lead/Employee/
Contact), WhatsApp pool→assigned-only privacy, DocType-level team-room
privacy, PWA manifest/icons; demo seed (hub1/hub2) verified over HTTP.
Remaining: user in-browser visual check, then VPS staging install + Meta
test round-trip (Phase 5/6), then production site. Native mobile wrapper +
push notifications remain a later phase (PWA ships now). See `progress.md`.
Dev environment: **WSL2 Ubuntu 24.04** on the user's Windows PC.
**Local file rule (user correction, 2026-12-19):** on this device everything
(docs + code + all required files) lives ONLY in the project folder
`D:\Opencode Projects\Whatsapp Chat app in ERPNext16`.

## Architecture overview

```
ERPNext 16 site
├─ frappe_whatsapp (already installed — backend)
│    WhatsApp Account / WhatsApp Message / templates / webhooks / Meta API
└─ whatsapp_hub (NEW — this project)
     ├─ External chats: read/aggregate WhatsApp Message, delegate sends
     │   to frappe_whatsapp utils (text/media/template/read-receipt)
     ├─ Internal chats: NEW DocTypes (rooms, participants, messages)
     ├─ Per-user chat state: pin/star/archive/assign/read up to
     ├─ APIs (whitelisted): chat list, conversation, send, mark-read,
     │   search customers/contacts, template send, internal send
     ├─ Realtime: frappe.publish_realtime / Socket.IO rooms
     │   (new message, typing, presence, status ticks)
     └─ UI: full-page responsive Page (/app/whatsapp-hub) + Desk bubble
            launcher (app_include_js) reusing the same component
```

## Phase 0 — Confirm & audit (decisions done; audit starts build)

✅ Decided 2026-12-19: WSL2 dev, name `whatsapp_hub`, public repo,
`frappe_whatsapp` on VPS working with live number (to re-verify),
docs mirrored into repo root.

1. Record from VPS: site name(s), `frappe_whatsapp` branch,
   `bench version`, Python/Node versions; confirm webhook reachable +
   one test message round-trip. Record in 02-progress.md.
2. Set up matching WSL2 bench (see 02-progress.md "Next actions").
3. Audit `frappe_whatsapp` API surface: DocType fields (WhatsApp Message,
   WhatsApp Account, WhatsApp Contact/template), send-message utilities,
   read-receipt/mark-read function, media upload/download helpers,
   realtime hooks it already emits. Freeze the exact functions our app calls.
4. Get GitHub username; create public `whatsapp_hub` repo.

## Phase 1 — Scaffold (bench app skeleton)

1. **First, move (not copy) the 3 living docs** from
   `C:\Users\MB\.opencode\plan\` into the project folder root as `context.md`,
   `progress.md`, `plan.md`, and delete the plan-folder copies — the project
   folder is the only local location on this device. Then
   `bench new-app whatsapp_hub` in the v16 bench; init git in the project
   folder; first commit + push to GitHub.
2. `hooks.py`: `required_apps = ["frappe_whatsapp"]`, `app_include_js/css`
   for the Desk bubble, Workspace/Page fixtures, realtime doc events if needed.
3. Install on local site: `bench --site <site> install-app whatsapp_hub`,
   `bench migrate`, `bench build --app whatsapp_hub`, `bench clear-cache`.

## Phase 2 — Backend: internal chat DocTypes

- **WA Hub Chat Room**: type (Direct/Group), title, participants child table.
- **WA Hub Chat Message**: room, sender (User), message type
  (text/image/file/audio/video), content/file, reply-to, seen-by.
- **WA Hub Chat State** (per user × chat): pinned, starred, archived,
  last-read timestamp, mute — shared pattern for internal + external chats.
- Permissions: only participants (or System Manager) can read rooms;
  role profile for "WhatsApp Hub User" so staff access can be granted
  without full System Manager.

## Phase 3 — Backend: APIs

External (WhatsApp) chats — aggregated from `WhatsApp Message` by phone/contact:
- `get_chat_list(mode="whatsapp"|"internal", search, filter)` — last message,
  unread count, time, avatar/name (from WhatsApp Contact / Customer link),
  24h-window indicator, assigned user.
- `get_conversation(phone)` / internal equivalent — paginated messages,
  date-grouped on client, `seen` ids for ticks.
- `send_text`, `send_media` (upload via Frappe File → delegate to
  `frappe_whatsapp` send utils), `send_template` (when 24h window expired —
  UI blocks free text and offers template picker instead).
- `mark_read` — updates local read state + Meta read receipt via
  `frappe_whatsapp` (respecting per-account auto-read setting).
- `set_chat_state` (pin/star/archive/mute), `assign_chat`, `link_contact`
  (Customer/Lead), `search_customers` (start new chat from ERPNext contacts
  — still subject to 24h/template rule).
Internal chats: create room (direct/group), add participants, send message,
mark seen — all realtime.

## Phase 4 — UI: WhatsApp-Web clone (full page + bubble)

- Single JS/Vue component set bundled with the app (`bench build`):
  - Left pane: search bar, mode switch (WhatsApp / Team), chat list with
    avatar initials, last-message preview, time, unread badge, ticks,
    pin/star/archive icons, assigned-user chip.
  - Right pane: header (name, online/last-seen, assign/link actions,
    24h-window countdown chip), date separators, bubbles (own = green
    tint right, other = white left), ticks ✓/✓✓/blue ✓✓, media renderers
    (image lightbox, doc card, audio player, video player), emoji picker,
    attachment menu, typing indicator, scroll-to-bottom/unread divider.
  - Mobile: list → conversation slide-over, bottom-safe composer.
- Bubble: `app_include_js` injects launcher; opens the same component in a
  compact popover (list only + quick open full page). Badge = total unread.
- Sounds for incoming/outgoing (reuse pattern from `whatsapp_chat`).
- Realtime client: subscribe to Frappe Socket.IO rooms for new messages,
  status updates, typing, presence.

## Phase 5 — GitHub + VPS deployment

1. Push repo (public) — README with install steps.
2. On VPS (staging site first, then production):
   ```
   bench get-app https://github.com/<user>/whatsapp_hub --branch version-16
   bench --site <site> install-app whatsapp_hub
   bench --site <site> migrate
   bench build --app whatsapp_hub
   bench clear-cache && bench restart
   ```
3. Grant role/access to staff users; verify Socket.IO/realtime in production
   (`bench doctor`, nginx proxy for `/socket.io`).

## Phase 6 — Testing

- Unit/whitelisted-API tests (`bench --site <site> run-tests --app whatsapp_hub`).
- Manual QA matrix: desktop + mobile widths; text/media both directions;
  ticks sent→delivered→read; 24h expiry → template path; assignment and
  per-user pin/star/archive isolation; internal direct + group chat;
  realtime with two browser sessions; bubble vs full page sync.
- Meta test number first (local/staging); live number path on VPS production
  only after staging passes.
- Every bug found: log in 02-progress.md (error → cause → fix) and update
  01-context.md if the design changes.

## Later phases (post-MVP, only if requested)

- Voice-note recording in browser; message replies/quotes polishing,
  reactions, per-chat message search, export chat transcript to DocType
  (e.g. attach to Customer/Issue), chatbot handoff from
  `frappe_whatsapp_chatbot`. Voice/video *calling* is NOT possible via Meta
  Cloud API — would need a separate calling provider; treat as out of scope.

## Document-keeping rule

After every work session: update `progress.md` (done/next/errors),
`context.md` (any new fact/decision), `plan.md` (phase changes).
Once building starts, the three files live ONLY in the project folder
`D:\Opencode Projects\Whatsapp Chat app in ERPNext16` on this device
(repo root = that folder, committed with the code); the temporary
`C:\Users\MB\.opencode\plan\` copies are moved there and deleted.
