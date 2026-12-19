# WhatsApp Hub

WhatsApp-like chat inside ERPNext 16 (Frappe Desk), for Ubuntu 24.04 VPS installs:

- **WhatsApp chats** — staff talk to customers on WhatsApp through the
  [frappe_whatsapp](https://github.com/shridarpatil/frappe_whatsapp) app
  (Meta WhatsApp Cloud API backend): chat list with search/unread badges,
  text + image/document/audio/video, sent/delivered/read ticks, emoji picker,
  realtime updates, and approved-template sending when the customer’s
  24-hour window has expired.
- **Team chats** — ERPNext users chat each other directly or in groups.
- **Business extras** — assign a conversation to a user, pin/star/archive/mute,
  link a WhatsApp chat to an ERPNext Customer.
- **Two ways in** — a full-page two-pane UI at `/app/whatsapp-hub`
  (WhatsApp Web/phone style, responsive) and a floating Desk chat bubble.

`frappe_whatsapp` is a **required dependency** (`required_apps` in hooks.py):
install it first and configure your Meta WhatsApp Business number there
(WhatsApp Account, webhook, approved templates). Secrets stay in
`frappe_whatsapp` settings — this app never stores Meta tokens.

> Meta rules apply: free-form messages can only be sent within 24 hours of
> the customer’s last message. Outside that window WhatsApp Hub offers the
> template picker instead.

## Installation (on your VPS bench, ERPNext 16)

```bash
cd $PATH_TO_YOUR_BENCH

# frappe_whatsapp first (once), with your Meta credentials configured in Desk
bench get-app https://github.com/shridarpatil/frappe_whatsapp
bench --site <your-site> install-app frappe_whatsapp

# WhatsApp Hub
bench get-app https://github.com/mohammadbharmal9-a11y/whatsapp_hub --branch version-16
bench --site <your-site> install-app whatsapp_hub
bench --site <your-site> migrate
bench build --app whatsapp_hub
bench clear-cache
bench restart
```

Then, in Desk: **User → your staff users → add role `WhatsApp Hub User`**
(or use System Manager accounts). Open the 💬 bubble (bottom-right) or go to
`/app/whatsapp-hub`.

## Usage notes

- WhatsApp tab: conversations are aggregated from `WhatsApp Message`
  documents by phone number. Opening a chat marks it read locally and sends
  the Meta read receipt when the WhatsApp Account has
  *Allow Auto Read Receipt* enabled.
- Team tab: search a user to start a direct chat, or create a group chat.
- The ⋮ menu in a conversation: pin / star / mute / archive, assign to a
  user, link to a Customer (WhatsApp chats), send a template.

## Local development (WSL2, Windows)

Bench cannot run natively on Windows; develop in Ubuntu 24.04 under WSL2
(Python 3.14, Node 24, MariaDB 11.8, bench 5.x). The exact steps used to
build this app — Ubuntu/WSL install, MariaDB 11.8 repo setup, uv/Python,
nvm/Node, `bench init --frappe-branch version-16`, site creation, syncing
this repo into the bench, migration, tests, and HTTP smoke tests — are
scripted in [`dev-setup/`](dev-setup/). Project decisions, progress, and the
full plan are kept in `context.md`, `progress.md`, and `plan.md`.

```bash
# inside the WSL bench, after syncing this repo to apps/whatsapp_hub:
bench --site test.localhost migrate
bench --site test.localhost run-tests --app whatsapp_hub
bench build --app whatsapp_hub
bench start   # http://localhost:8000  (Administrator / your site admin password)
```

## License

MIT
