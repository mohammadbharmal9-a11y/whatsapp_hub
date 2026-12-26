// WhatsApp Hub — WhatsApp-like chat UI for ERPNext 16.
// Shared component used by the full-page Desk Page (/app/whatsapp-hub) and
// the floating Desk bubble. Backend: whatsapp_hub.api.chat (whitelisted).

(function () {
	const API = "whatsapp_hub.api.chat.";
	const EMOJIS = (
		"😀 😁 😂 🤣 😊 😍 😘 😎 🤩 🥳 😢 😭 😤 😡 👍 👎 👏 🙏 🔥 ❤️ 💔 💯 🎉 ✅ ❌ ⭐ 💡 📌 📎 📞 ✉️ 🏠 🚗 💰 📦 📋 🕐 ✔️ ☕ 🍔 ⚽ 🎂 🌹"
	).split(" ");

	function esc(value) {
		return String(value ?? "")
			.replace(/&/g, "&amp;")
			.replace(/</g, "&lt;")
			.replace(/>/g, "&gt;")
			.replace(/"/g, "&quot;");
	}

	const REACTION_EMOJIS = ["❤️", "👍", "😂", "😮", "😢", "🙏"];

	function initials(name) {
		const parts = String(name || "?").trim().split(/\s+/).filter(Boolean);
		return (parts[0]?.[0] || "") + (parts[1]?.[0] || "");
	}

	function avatarHtml(name, image) {
		if (image) {
			return `<div class="wah-avatar"><img src="${esc(image)}" alt="" /></div>`;
		}
		return `<div class="wah-avatar">${esc(initials(name))}</div>`;
	}

	function linkify(escapedText) {
		return escapedText.replace(
			/(https?:\/\/[^\s<]+|www\.[^\s<]+)/g,
			(match) => {
				const href = match.startsWith("www.") ? `https://${match}` : match;
				return `<a href="${href}" target="_blank" rel="noopener noreferrer">${match}</a>`;
			}
		);
	}

	function highlightText(escapedText, query) {
		const linked = linkify(escapedText);
		if (!query) return linked;
		const needle = esc(query).toLowerCase();
		if (!needle) return linked;
		// Highlight plain-text runs only; skip inside <a ...> tags.
		return linked.replace(/<[^>]+>|[^<]+/g, (chunk) => {
			if (chunk.startsWith("<")) return chunk;
			const lower = chunk.toLowerCase();
			let out = "";
			let idx = 0;
			while (true) {
				const at = lower.indexOf(needle, idx);
				if (at < 0) {
					out += chunk.slice(idx);
					break;
				}
				out += chunk.slice(idx, at);
				out += `<mark class="wah-search-hl">${chunk.slice(at, at + needle.length)}</mark>`;
				idx = at + needle.length;
			}
			return out;
		});
	}

	function parseDate(value) {
		if (!value) return null;
		const date = new Date(String(value).replace(" ", "T"));
		return Number.isNaN(date.getTime()) ? null : date;
	}

	function fmtTime(value) {
		const date = parseDate(value);
		if (!date) return "";
		return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
	}

	function dayLabel(value) {
		const date = parseDate(value);
		if (!date) return "";
		const today = new Date();
		const yesterday = new Date(today);
		yesterday.setDate(today.getDate() - 1);
		const sameDay = (a, b) =>
			a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
		if (sameDay(date, today)) return __("Today");
		if (sameDay(date, yesterday)) return __("Yesterday");
		return date.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short", year: "numeric" });
	}

	function fileNameFromUrl(url) {
		try {
			const raw = String(url || "");
			const parsed = new URL(raw, window.location.origin);
			if (parsed.pathname.includes("download_pdf")) {
				const name = parsed.searchParams.get("name");
				if (name) return /\.pdf$/i.test(name) ? name : `${name}.pdf`;
			}
			return decodeURIComponent(parsed.pathname.split("/").pop() || "file");
		} catch {
			try {
				return decodeURIComponent(String(url || "").split("/").pop() || "file");
			} catch {
				return "file";
			}
		}
	}

	function apiCall(method, args) {
		return frappe
			.call({ method: API + method, args: args || {} })
			.then((response) => response.message);
	}

	function tickHtml(status) {
		const value = String(status || "").toLowerCase();
		if (value === "failed") return '<span class="wah-tick failed" title="Failed">!</span>';
		if (value === "read") return '<span class="wah-tick read">✓✓</span>';
		if (value === "delivered") return '<span class="wah-tick">✓✓</span>';
		if (value === "success" || value === "sent") return '<span class="wah-tick">✓</span>';
		return '<span class="wah-tick">🕐</span>';
	}

	class WAChat {
		constructor(container, opts) {
			this.container = container;
			this.compact = Boolean(opts && opts.compact);
			this.onUnreadChange = (opts && opts.onUnreadChange) || null;
			this.mode = "whatsapp";
			this.filter = "all";
			this.search = "";
			this.chats = [];
			this.activeKey = null;
			this.conversation = null;
			this.messages = [];
			this._readInFlight = new Set();
			this.templates = null;
			this.pendingMedia = null;
			this.typingTimer = null;
			this.lastTypingSentAt = 0;
			this._chatReloadTimer = null;
			this._loadingOlder = false;
			this._stickBottom = true;
			this._audioCtx = null;
			this._messageResults = [];
			this._messageResultsFor = "";
			this._searchTimer = null;
			this._jumpTarget = null;
			this.inChatSearch = "";
			this._searchMatches = [];
			this._searchIndex = -1;
			this._flashTarget = null;
			this._flashSeq = 0;
		}

		init() {
			this.buildLayout();
			this.bindEvents();
			this.loadChats();
		}

		buildLayout() {
			const root = document.createElement("div");
			const dark = localStorage.getItem("wa_hub_dark") === "1";
			root.className =
				"wah-root " + (this.compact ? "wah-compact" : "wah-full-page") + (dark ? " wah-dark" : "");
			root.innerHTML = `
				<aside class="wah-sidebar">
					<div class="wah-sidebar-head">
						<span class="wah-brand">${this.compact ? "" : esc(__("WhatsApp Hub"))}</span>
						<span>
							<button class="wah-icon-btn wah-dark-toggle" title="${esc(__("Dark mode"))}">🌙</button>
							<button class="wah-icon-btn wah-new-chat" title="${esc(__("New chat"))}">💬+</button>
						</span>
					</div>
					<div class="wah-mode-tabs">
						<button class="wah-mode-tab active" data-mode="whatsapp">${esc(__("WhatsApp"))}<span class="wah-badge" style="display:none"></span></button>
						<button class="wah-mode-tab" data-mode="team">${esc(__("Team"))}<span class="wah-badge" style="display:none"></span></button>
					</div>
					<div class="wah-search"><input type="search" placeholder="${esc(__("Search or start a new chat"))}" /></div>
					<div class="wah-filters">
						<button class="wah-filter-chip active" data-filter="all">${esc(__("All"))}</button>
						<button class="wah-filter-chip" data-filter="unread">${esc(__("Unread"))}</button>
						<button class="wah-filter-chip" data-filter="pinned">${esc(__("Pinned"))}</button>
						<button class="wah-filter-chip" data-filter="starred">${esc(__("Starred"))}</button>
						<button class="wah-filter-chip" data-filter="archived">${esc(__("Archived"))}</button>
					</div>
					<div class="wah-chat-list"><div class="wah-empty">${esc(__("Loading chats…"))}</div></div>
				</aside>
				<section class="wah-main">
					<div class="wah-placeholder">${esc(__("Select a chat to start messaging"))}</div>
				</section>`;
			this.container.appendChild(root);
			this.root = root;
			this.el = {
				list: root.querySelector(".wah-chat-list"),
				main: root.querySelector(".wah-main"),
				search: root.querySelector(".wah-search input"),
				tabs: [...root.querySelectorAll(".wah-mode-tab")],
				filters: [...root.querySelectorAll(".wah-filter-chip")],
			};
		}

		bindEvents() {
			this.el.tabs.forEach((tab) =>
				tab.addEventListener("click", () => {
					if (this.mode === tab.dataset.mode) return;
					this.mode = tab.dataset.mode;
					this.activeKey = null;
					this.conversation = null;
					this.messages = [];
					this.el.tabs.forEach((other) => other.classList.toggle("active", other === tab));
					this.renderPlaceholder();
					this.loadChats();
				})
			);
			this.el.filters.forEach((chip) =>
				chip.addEventListener("click", () => {
					this.filter = chip.dataset.filter;
					this.el.filters.forEach((other) => other.classList.toggle("active", other === chip));
					this.loadChats();
				})
			);
			this.el.search.addEventListener("input", () => {
				clearTimeout(this._searchTimer);
				this._searchTimer = setTimeout(() => this.onSidebarSearch(), 300);
			});
			this.root.querySelector(".wah-new-chat").addEventListener("click", () => this.openNewChatDialog());
			const darkToggle = this.root.querySelector(".wah-dark-toggle");
			if (darkToggle) {
				darkToggle.textContent = localStorage.getItem("wa_hub_dark") === "1" ? "☀️" : "🌙";
				darkToggle.addEventListener("click", () => this.toggleDark());
			}
		}

		toggleDark() {
			const next = localStorage.getItem("wa_hub_dark") !== "1";
			localStorage.setItem("wa_hub_dark", next ? "1" : "0");
			document.querySelectorAll(".wah-root").forEach((root) => root.classList.toggle("wah-dark", next));
			document.querySelectorAll(".wah-dark-toggle").forEach((button) => {
				button.textContent = next ? "☀️" : "🌙";
			});
		}

		renderPlaceholder() {
			this.el.main.innerHTML = `<div class="wah-placeholder">${esc(__("Select a chat to start messaging"))}</div>`;
		}

		async onSidebarSearch() {
			this.search = this.el.search.value.trim();
			await this.loadChats();
			if (this.search.length < 2) {
				this._messageResults = [];
				this._messageResultsFor = "";
				this.renderChats();
				return;
			}
			await this.loadMessageResults();
		}

		async loadMessageResults() {
			const query = this.search;
			try {
				const rows = await apiCall("search_messages", { q: query, mode: this.mode, limit: 30 });
				if (query !== this.search) return; // stale response
				this._messageResults = rows || [];
				this._messageResultsFor = query;
			} catch {
				if (query !== this.search) return;
				this._messageResults = [];
				this._messageResultsFor = query;
			}
			this.renderChats();
		}

		renderMessageResults() {
			// Results header + rows appended after the chat list by renderChats.
			if (!this._messageResultsFor || this._messageResultsFor !== this.search) return "";
			const rows = this._messageResults;
			let html = `<div class="wah-results-head">${esc(__("Messages"))} · ${rows.length}</div>`;
			if (!rows.length) {
				html += `<div class="wah-empty">${esc(__("No messages matching “{0}”", null, [this.search]))}</div>`;
				return html;
			}
			html += rows
				.map((row, index) => {
					const name = row.name || row.title || row.key || "";
					return `
					<div class="wah-chat-item wah-msg-result" data-index="${index}" data-key="${esc(row.key || "")}">
						${avatarHtml(name, row.image)}
						<div class="wah-chat-meta">
							<div class="wah-chat-name">${esc(name)}</div>
							<div class="wah-chat-preview">${highlightText(esc(row.text || ""), this.search)}</div>
						</div>
						<div class="wah-chat-side">
							<div class="wah-chat-time">${esc(fmtTime(row.creation))}</div>
						</div>
					</div>`;
				})
				.join("");
			return html;
		}

		async openMessageResult(row) {
			if (!row || !row.key) return;
			// Team targets are room ids; WhatsApp targets are phone numbers.
			this._jumpTarget = {
				mode: row.mode || this.mode,
				key: row.key,
				messageName: row.message_name || "",
				messageId: row.message_id || "",
			};
			// Ensure the chat is in the (unfiltered) list, then open it.
			this.search = "";
			if (this.el.search) this.el.search.value = "";
			this._messageResults = [];
			this._messageResultsFor = "";
			await this.loadChats();
			await this.openChat(row.key);
		}

		async loadChats() {
			try {
				this.chats = await apiCall("get_chats", {
					mode: this.mode,
					search: this.search,
					filter: this.filter,
				});
			} catch {
				this.chats = [];
			}
			this.renderChats();
			this.updateBadges();
			return this.chats;
		}

		scheduleChatReload() {
			clearTimeout(this._chatReloadTimer);
			this._chatReloadTimer = setTimeout(() => this.loadChats(), 250);
		}

		updateBadges() {
			const totals = { whatsapp: 0, team: 0 };
			// Badges reflect the currently loaded (filtered) list for this mode;
			// the other mode is refreshed by loadUnreadCounts when available.
			if (this.mode === "whatsapp") {
				totals.whatsapp = this.chats.filter((chat) => chat.unread_count > 0).length;
			} else {
				totals.team = this.chats.filter((chat) => chat.unread_count > 0).length;
			}
			this.el.tabs.forEach((tab) => {
				const badge = tab.querySelector(".wah-badge");
				const count = totals[tab.dataset.mode] || 0;
				badge.style.display = count ? "" : "none";
				badge.textContent = count;
			});
			if (this.onUnreadChange) {
				this.loadUnreadCounts();
			}
		}

		async loadUnreadCounts() {
			try {
				const counts = await apiCall("get_unread_counts");
				this.el.tabs.forEach((tab) => {
					const badge = tab.querySelector(".wah-badge");
					const count = counts[tab.dataset.mode] || 0;
					badge.style.display = count ? "" : "none";
					badge.textContent = count;
				});
				if (this.onUnreadChange) this.onUnreadChange(counts.total || 0);
			} catch {
				/* no access — bubble hides itself */
			}
		}

		renderChats() {
			if (!this.chats.length) {
				const resultsOnly = this.renderMessageResults();
				this.el.list.innerHTML = resultsOnly
					? `<div class="wah-empty">${esc(__("No chats found"))}</div>${resultsOnly}`
					: `<div class="wah-empty">${esc(__("No chats found"))}</div>`;
				this.el.list.querySelectorAll(".wah-msg-result").forEach((item) =>
					item.addEventListener("click", () =>
						this.openMessageResult(this._messageResults[Number(item.dataset.index)])
					)
				);
				return;
			}
			const resultsHtml = this.renderMessageResults();
			this.el.list.innerHTML = this.chats
				.map((chat) => {
					const name = chat.name || chat.title || chat.phone || chat.room || "";
					const preview = chat.last_outgoing ? `✓ ${chat.last_message || ""}` : chat.last_message || "";
					const active = chat.key === this.activeKey ? " active" : "";
					let ticks = "";
					if (this.mode === "whatsapp" && chat.last_outgoing) ticks = tickHtml(chat.last_status);
					let assignChip = "";
					if (this.mode === "whatsapp") {
						assignChip = chat.assigned_to
							? ` · 👤 ${esc(chat.assigned_to)}`
							: ` · <span class="wah-unassigned">${esc(__("Unassigned"))}</span>`;
					}
					return `
					<div class="wah-chat-item${active}" data-key="${esc(chat.key)}">
						${avatarHtml(name, chat.image)}
						<div class="wah-chat-meta">
							<div class="wah-chat-name">${chat.is_pinned ? " 📌" : ""}${chat.is_starred ? " ⭐" : ""} ${esc(name)}</div>
							<div class="wah-chat-preview">${ticks} ${esc(preview)}${assignChip}</div>
						</div>
						<div class="wah-chat-side">
							<div class="wah-chat-time ${chat.unread_count ? "unread" : ""}">${esc(fmtTime(chat.last_time))}</div>
							${chat.unread_count ? `<span class="wah-unread-badge">${chat.unread_count}</span>` : ""}
						</div>
					</div>`;
				})
				.join("") + resultsHtml;
			this.el.list.querySelectorAll(".wah-chat-item:not(.wah-msg-result)").forEach((item) =>
				item.addEventListener("click", () => this.openChat(item.dataset.key))
			);
			this.el.list.querySelectorAll(".wah-msg-result").forEach((item) =>
				item.addEventListener("click", () =>
					this.openMessageResult(this._messageResults[Number(item.dataset.index)])
				)
			);
		}

		async openChat(key) {
			this.activeKey = key;
			this.root.classList.add("chat-open");
			this.renderChats();
			if (this.mode === "whatsapp") {
				await this.loadWhatsappConversation(key);
			} else {
				await this.loadTeamConversation(key);
			}
			this.applyJumpTarget();
		}

		applyJumpTarget() {
			const target = this._jumpTarget;
			this._jumpTarget = null;
			if (!target || !target.key || target.key !== this.activeKey) return;
			if (target.messageName) this.scrollToMessage(target.messageName);
			else if (target.messageId) this.scrollToMessage(target.messageId);
		}

		buildConversationShell(headerHtml) {
			this.el.main.innerHTML = `
				<div class="wah-main-head">${headerHtml}</div>
				<div class="wah-search-bar" style="display:none">
					<input type="search" class="wah-search-input" placeholder="${esc(__("Search in conversation…"))}" />
					<span class="wah-search-count"></span>
					<button class="wah-icon-btn wah-search-prev" title="${esc(__("Previous match"))}">↑</button>
					<button class="wah-icon-btn wah-search-next" title="${esc(__("Next match"))}">↓</button>
					<button class="wah-icon-btn wah-search-close" title="${esc(__("Close search"))}">✕</button>
				</div>
				<div class="wah-messages"></div>
				<div class="wah-typing"></div>
				<div class="wah-reply-bar" style="display:none"></div>
				<div class="wah-pending-media" style="display:none"></div>
				<div class="wah-recording" style="display:none"></div>
				<div class="wah-emoji-panel" style="display:none"></div>
				<div class="wah-template-banner" style="display:none"></div>
				<div class="wah-composer">
					<button class="wah-icon-btn wah-emoji-btn" title="${esc(__("Emoji"))}">😀</button>
					<button class="wah-icon-btn wah-attach-btn" title="${esc(__("Attach"))}">📎</button>
					<input type="file" class="wah-file-input" style="display:none" />
					<textarea rows="1" placeholder="${esc(__("Type a message"))}"></textarea>
					<button class="wah-icon-btn wah-mic-btn" title="${esc(__("Record voice note"))}">🎤</button>
					<button class="wah-send-btn" title="${esc(__("Send"))}" disabled>➤</button>
				</div>`;
			this.conv = {
				head: this.el.main.querySelector(".wah-main-head"),
				messages: this.el.main.querySelector(".wah-messages"),
				typing: this.el.main.querySelector(".wah-typing"),
				pending: this.el.main.querySelector(".wah-pending-media"),
				emoji: this.el.main.querySelector(".wah-emoji-panel"),
				banner: this.el.main.querySelector(".wah-template-banner"),
				composer: this.el.main.querySelector(".wah-composer"),
				textarea: this.el.main.querySelector(".wah-composer textarea"),
				sendBtn: this.el.main.querySelector(".wah-send-btn"),
				attachBtn: this.el.main.querySelector(".wah-attach-btn"),
				fileInput: this.el.main.querySelector(".wah-file-input"),
				emojiBtn: this.el.main.querySelector(".wah-emoji-btn"),
				replyBar: this.el.main.querySelector(".wah-reply-bar"),
				recBar: this.el.main.querySelector(".wah-recording"),
				micBtn: this.el.main.querySelector(".wah-mic-btn"),
				searchBar: this.el.main.querySelector(".wah-search-bar"),
				searchInput: this.el.main.querySelector(".wah-search-input"),
				searchCount: this.el.main.querySelector(".wah-search-count"),
			};
			this.conv.emoji.innerHTML = EMOJIS.map((emoji) => `<button data-emoji="${emoji}">${emoji}</button>`).join("");
			this.conv.emoji.querySelectorAll("button").forEach((button) =>
				button.addEventListener("click", () => {
					const start = this.conv.textarea.selectionStart || this.conv.textarea.value.length;
					const value = this.conv.textarea.value;
					this.conv.textarea.value = value.slice(0, start) + button.dataset.emoji + value.slice(start);
					this.conv.textarea.focus();
			this.restoreDraft();
					this.onComposerInput();
				})
			);
			this.conv.emojiBtn.addEventListener("click", () => {
				const panel = this.conv.emoji;
				panel.style.display = panel.style.display === "none" ? "flex" : "none";
			});
			this.conv.attachBtn.addEventListener("click", () => this.conv.fileInput.click());
			this.conv.fileInput.addEventListener("change", () => {
				const file = this.conv.fileInput.files && this.conv.fileInput.files[0];
				this.conv.fileInput.value = "";
				if (file) this.pickFile(file);
			});
			this.conv.textarea.addEventListener("input", () => this.onComposerInput());
			this.conv.textarea.addEventListener("keydown", (event) => {
				if (event.key === "Enter" && !event.shiftKey) {
					event.preventDefault();
					this.sendCurrent();
				}
			});
			this.conv.sendBtn.addEventListener("click", () => this.sendCurrent());
			this.conv.micBtn.addEventListener("click", () => this.startRecording());
			this.conv.messages.addEventListener("click", (event) => this.onMessageClick(event));
			this.conv.messages.addEventListener("scroll", () => {
				const box = this.conv.messages;
				this._stickBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 90;
				if (box.scrollTop < 40) this.loadOlder();
			});
			const back = this.conv.head.querySelector(".wah-back-btn");
			if (back) back.addEventListener("click", () => this.root.classList.remove("chat-open"));
			const menuBtn = this.conv.head.querySelector(".wah-menu-btn");
			if (menuBtn) menuBtn.addEventListener("click", () => this.toggleMenu());
			const searchBtn = this.conv.head.querySelector(".wah-search-btn");
			if (searchBtn) searchBtn.addEventListener("click", () => this.openInChatSearch());
			this.conv.searchInput.addEventListener("input", () => this.applyInChatSearch());
			this.conv.searchInput.addEventListener("keydown", (event) => {
				if (event.key === "Enter") {
					event.preventDefault();
					this.stepInChatSearch(event.shiftKey ? -1 : 1);
				} else if (event.key === "Escape") {
					this.closeInChatSearch();
				}
			});
			this.conv.searchBar.querySelector(".wah-search-next").addEventListener("click", () => this.stepInChatSearch(1));
			this.conv.searchBar.querySelector(".wah-search-prev").addEventListener("click", () => this.stepInChatSearch(-1));
			this.conv.searchBar.querySelector(".wah-search-close").addEventListener("click", () => this.closeInChatSearch());
		}

		draftKey() {
			return this.activeKey ? `wa_hub_draft_${this.mode}_${this.activeKey}` : null;
		}

		saveDraft() {
			const key = this.draftKey();
			if (!key || !this.conv) return;
			const value = this.conv.textarea.value;
			if (value.trim()) localStorage.setItem(key, value);
			else localStorage.removeItem(key);
		}

		clearDraft() {
			const key = this.draftKey();
			if (key) localStorage.removeItem(key);
		}

		restoreDraft() {
			const key = this.draftKey();
			if (!key || !this.conv) return;
			const draft = localStorage.getItem(key);
			if (draft) {
				this.conv.textarea.value = draft;
				this.onComposerInput(false);
			}
		}

		onComposerInput(emitTyping = true) {
			this.conv.sendBtn.disabled = !this.conv.textarea.value.trim();
			this.conv.textarea.style.height = "auto";
			this.conv.textarea.style.height = Math.min(this.conv.textarea.scrollHeight, 110) + "px";
			this.saveDraft();
			if (!emitTyping) return;
			const now = Date.now();
			if (this.activeKey && now - this.lastTypingSentAt > 1800) {
				this.lastTypingSentAt = now;
				apiCall("set_typing", { mode: this.mode, key: this.activeKey }).catch(() => {});
			}
		}

		scrollMessagesToBottom() {
			requestAnimationFrame(() => {
				const box = this.conv && this.conv.messages;
				if (box) box.scrollTop = box.scrollHeight;
			});
		}

		renderMessages() {
			if (!this.conv) return;
			const box = this.conv.messages;
			const wasNearBottom = this._stickBottom;
			let html = "";
			let lastDay = "";
			let unreadDividerInserted = false;
			const lastReadRaw =
				this.mode === "whatsapp"
					? (this.conversation && this.conversation.state && this.conversation.state.last_read_at) || ""
					: (this.conversation && this.conversation.my_last_seen_at) || "";
			const lastReadDate = parseDate(lastReadRaw);
			const seenNames = new Set();
			this.messages.forEach((message) => {
				if (message.name) {
					if (seenNames.has(message.name)) return;
					seenNames.add(message.name);
				}
				const day = dayLabel(message.creation);
				if (day && day !== lastDay) {
					html += `<div class="wah-day-sep">${esc(day)}</div>`;
					lastDay = day;
				}
				if (!unreadDividerInserted && lastReadDate && !this.isOwn(message)) {
					const msgDate = parseDate(message.creation);
					if (msgDate && msgDate > lastReadDate) {
						html += `<div class="wah-unread-divider">${esc(__("Unread"))}</div>`;
						unreadDividerInserted = true;
					}
				}
				html += this.bubbleHtml(message);
			});
			box.innerHTML = html || `<div class="wah-day-sep">${esc(__("No messages yet"))}</div>`;
			box.querySelectorAll("img.wah-media-img").forEach((img) =>
				img.addEventListener("click", () => window.open(img.src, "_blank"))
			);
			if (this._flashTarget) {
				const flashTarget = this._flashTarget;
				const seq = this._flashSeq;
				const escaped = window.CSS && CSS.escape ? CSS.escape(flashTarget) : flashTarget.replace(/"/g, "");
				const row = box.querySelector(`[data-msg-name="${escaped}"],[data-msg-wamid="${escaped}"]`);
				if (row) {
					// Re-scroll on every rebuild while flash is pending, so the
					// target stays reachable even if an earlier jump raced a
					// mark-read re-render that replaced the bubbles.
					row.scrollIntoView({ block: "center" });
					const bubble = row.querySelector(".wah-bubble");
					if (bubble) {
						bubble.classList.add("flash");
						setTimeout(() => {
							if (this._flashSeq === seq) {
								bubble.classList.remove("flash");
								this._flashTarget = null;
							}
						}, 1200);
					}
				}
			}
			if (wasNearBottom) this.scrollMessagesToBottom();
		}

		isOwn(message) {
			return this.mode === "whatsapp"
				? Boolean(message.outgoing)
				: message.sender === frappe.session.user;
		}

		bubbleHtml(message) {
			const isWhatsapp = this.mode === "whatsapp";
			const own = this.isOwn(message);
			const time = fmtTime(message.creation);
			let ticks = "";
			if (own && isWhatsapp) ticks = tickHtml(message.status);
			if (own && !isWhatsapp) {
				const expected = Math.max((message.participant_count || 2) - 1, 1);
				ticks = `<span class="wah-tick wah-tick-clickable ${(message.seen_count || 0) >= expected ? "read" : ""}" data-msg-name="${esc(message.name || "")}" title="${esc(__("Who read this"))}">✓✓</span>`;
			}
			const mediaType = isWhatsapp ? message.content_type : String(message.message_type || "text").toLowerCase();
			const fileUrl = isWhatsapp ? message.attach : message.file;
			let media = "";
			if (mediaType === "reaction") {
				media = `<div class="wah-reaction-bubble">${esc(message.message || message.content || "❤️")}</div>`;
			} else if (fileUrl && mediaType === "image") {
				media = `<img class="wah-media-img" src="${esc(fileUrl)}" alt="" />`;
			} else if (fileUrl && mediaType === "video") {
				media = `<video class="wah-media-video" src="${esc(fileUrl)}" controls preload="metadata"></video>`;
			} else if (fileUrl && mediaType === "audio") {
				media = `<audio src="${esc(fileUrl)}" controls preload="metadata"></audio>`;
			} else if (fileUrl) {
				media = `<a class="wah-file-card" href="${esc(fileUrl)}" target="_blank" rel="noopener"><span>📄</span><span>${esc(fileNameFromUrl(fileUrl))}</span></a>`;
			}
			let text = mediaType === "reaction" ? "" : message.message || message.content || "";
			if (isWhatsapp && fileUrl && text === fileUrl) text = "";
			let templateHtml = "";
			if (isWhatsapp && message.template) {
				const templateLabel = message.template_name || message.template;
				const templateText =
					message.template_body ||
					(text && text !== "Template message" ? text : "");
				if (templateText) {
					templateHtml = `<div class="wah-template-card"><div class="wah-template-label">📋 ${esc(
						templateLabel
					)}</div><div class="wah-template-text">${esc(templateText)}</div></div>`;
					text = "";
				} else if (!text || text === "Template message") {
					templateHtml = `<div class="wah-template-card"><div class="wah-template-label">📋 ${esc(
						templateLabel
					)}</div></div>`;
					text = "";
				}
			}
			const senderLine =
				!isWhatsapp && !own && message.participant_count > 2
					? `<div class="wah-bubble-sender">${esc(message.sender_name || message.sender || "")}</div>`
					: "";
			const quoteHtml = message.reply_preview
				? `<div class="wah-quote" data-quote-target="${esc(
						isWhatsapp ? message.reply_to_message_id || "" : message.reply_to || ""
				  )}"><div class="wah-quote-sender">${esc(
						isWhatsapp
							? message.reply_preview.label || ""
							: message.reply_preview.sender_name || ""
				  )}</div><div class="wah-quote-text">${esc(message.reply_preview.text || "")}</div></div>`
				: "";
			const actionsHtml = `
				<div class="wah-bubble-actions">
					<button data-act="reply" title="${esc(__("Reply"))}">↩</button>
					<button data-act="react" title="${esc(__("React"))}">😀</button>
				</div>
				<div class="wah-reaction-picker">${REACTION_EMOJIS.map((emoji) => `<button data-emoji="${emoji}">${emoji}</button>`).join("")}</div>`;
			let reactionsHtml = "";
			if (!isWhatsapp && Array.isArray(message.reactions) && message.reactions.length) {
				const grouped = {};
				message.reactions.forEach((reaction) => {
					if (!grouped[reaction.emoji]) grouped[reaction.emoji] = { count: 0, mine: false };
					grouped[reaction.emoji].count += 1;
					if (reaction.user === frappe.session.user) grouped[reaction.emoji].mine = true;
				});
				reactionsHtml =
					`<div class="wah-reactions">` +
					Object.entries(grouped)
						.map(
							([emoji, info]) =>
								`<span class="wah-reaction-chip ${info.mine ? "mine" : ""}">${esc(emoji)} ${info.count}</span>`
						)
						.join("") +
					`</div>`;
			}
			return `
				<div class="wah-row ${own ? "own" : "other"}" data-msg-name="${esc(message.name || "")}" data-msg-wamid="${esc(message.message_id || "")}">
					<div class="wah-bubble-wrap">
						${actionsHtml}
						<div class="wah-bubble">
							${senderLine}
							${quoteHtml}
							${media}
							${templateHtml}
							${text ? `<div class="wah-bubble-text">${this.inChatSearch ? highlightText(esc(text), this.inChatSearch) : linkify(esc(text))}</div>` : ""}
							<div class="wah-bubble-meta"><span>${esc(time)}</span>${ticks}</div>
							${reactionsHtml}
						</div>
					</div>
				</div>`;
		}

		headerButtonsHtml() {
			return `
				<button class="wah-icon-btn wah-back-btn" title="${esc(__("Back"))}">←</button>
				<button class="wah-icon-btn wah-search-btn" title="${esc(__("Search in conversation"))}">🔍</button>
				<button class="wah-icon-btn wah-menu-btn" title="${esc(__("Chat actions"))}">⋮</button>`;
		}

		openInChatSearch() {
			if (!this.conv) return;
			this.conv.searchBar.style.display = "flex";
			this.conv.searchInput.focus();
			this.conv.searchInput.select();
		}

		closeInChatSearch() {
			if (!this.conv) return;
			this.conv.searchBar.style.display = "none";
			this.conv.searchInput.value = "";
			this.inChatSearch = "";
			this._searchMatches = [];
			this._searchIndex = -1;
			this.renderMessages();
			this.conv.textarea.focus();
		}

		updateSearchCount() {
			if (!this.conv) return;
			if (!this.inChatSearch) this.conv.searchCount.textContent = "";
			else if (!this._searchMatches.length) this.conv.searchCount.textContent = "0";
			else this.conv.searchCount.textContent = `${this._searchIndex + 1}/${this._searchMatches.length}`;
		}

		markCurrentHighlight() {
			if (!this.conv) return;
			this.conv.messages.querySelectorAll("mark.wah-search-hl.current").forEach((mark) => mark.classList.remove("current"));
			const match = this._searchMatches[this._searchIndex];
			if (!match) return;
			const target = match.name || match.message_id || match.key || "";
			const escaped = window.CSS && CSS.escape ? CSS.escape(target) : target.replace(/"/g, "");
			const row = this.conv.messages.querySelector(
				`[data-msg-name="${escaped}"],[data-msg-wamid="${escaped}"]`
			);
			const mark = row && row.querySelector("mark.wah-search-hl");
			if (mark) mark.classList.add("current");
		}

		markReadSilently(mode, args, key) {
			// Dedupe concurrent mark-read calls for the same chat (open + realtime
			// refresh + post-send refresh racing on the same state row used to
			// surface a deadlock/conflict toast). Errors are non-fatal.
			if (!this._readInFlight) this._readInFlight = new Set();
			const guardKey = `${mode}:${key}`;
			if (this._readInFlight.has(guardKey)) return;
			this._readInFlight.add(guardKey);
			const method = mode === "team" ? "mark_team_read" : "mark_whatsapp_read";
			apiCall(method, args)
				.then(() => this.loadChats())
				.catch(() => {})
				.finally(() => this._readInFlight.delete(guardKey));
		}

		async loadWhatsappConversation(phone) {
			let data;
			try {
				data = await apiCall("get_whatsapp_conversation", { phone });
			} catch (error) {
				frappe.msgprint({ message: esc(error && error.message ? error.message : __("Could not load chat")), indicator: "red" });
				return;
			}
			this.conversation = data;
			this.messages = data.messages || [];
			const chatPhone = data.phone || phone;
			if (this.mode === "whatsapp" && chatPhone !== this.activeKey) {
				this.activeKey = chatPhone;
				this.renderChats();
			}
			const inWindow = Number(data.in_window || 0);
			const expires = data.window_expires_at ? fmtTime(data.window_expires_at) : "";
			const linkedText =
				data.state && data.state.linked_doctype
					? ` · ${data.state.linked_doctype}: ${data.state.linked_name || ""}`
					: data.contact_doctype
						? ` · ${data.contact_doctype}: ${data.contact_name || ""}`
						: "";
			this.buildConversationShell(`
				<div class="wah-avatar">${esc(initials(data.name))}</div>
				<div class="wah-main-title">
					<div class="wah-main-name">${esc(data.name || chatPhone)}</div>
					<div class="wah-main-sub">${esc(chatPhone + linkedText)}</div>
				</div>
				<span class="wah-window-chip ${inWindow ? "" : "expired"}">${inWindow ? esc(__("24h window")) + (expires ? " · " + esc(__("until")) + " " + esc(expires) : "") : esc(__("Window expired"))}</span>
				${this.headerButtonsHtml()}`);
			this.renderMessages();
			this.applyWindowState();
			this.scrollMessagesToBottom();
			this.conv.textarea.focus();
			this.restoreDraft();
			const lastRead = (data.state && data.state.last_read_at) || "";
			const hasUnreadIncoming = (data.messages || []).some(
				(message) => !message.outgoing && (!lastRead || String(message.creation || "") > lastRead)
			);
			if (hasUnreadIncoming) {
				this.markReadSilently("whatsapp", { phone: chatPhone }, chatPhone);
			}
		}

		async loadTeamConversation(room) {
			let data;
			try {
				data = await apiCall("get_team_conversation", { room });
			} catch (error) {
				frappe.msgprint({ message: esc(error && error.message ? error.message : __("Could not load chat")), indicator: "red" });
				return;
			}
			this.conversation = data;
			this.messages = data.messages || [];
			const names = (data.participants || []).map((row) => row.full_name || row.user).join(", ");
			this.buildConversationShell(`
				${avatarHtml(data.title, data.image)}
				<div class="wah-main-title">
					<div class="wah-main-name">${esc(data.title || room)}</div>
					<div class="wah-main-sub">${esc(names)}</div>
				</div>
				${this.headerButtonsHtml()}`);
			this.renderMessages();
			this.scrollMessagesToBottom();
			this.conv.textarea.focus();
			this.restoreDraft();
			const lastSeen = data.my_last_seen_at || "";
			const hasUnreadMessages = (data.messages || []).some(
				(message) =>
					message.sender !== frappe.session.user &&
					(!lastSeen || String(message.creation || "") > lastSeen)
			);
			if (hasUnreadMessages) {
				this.markReadSilently("team", { room }, room);
			}
		}

		applyWindowState() {
			if (!this.conv || this.mode !== "whatsapp" || !this.conversation) return;
			const expired = !Number(this.conversation.in_window || 0);
			this.conv.banner.style.display = expired ? "flex" : "none";
			this.conv.composer.style.display = expired ? "none" : "flex";
			if (expired) {
				this.conv.banner.innerHTML = `
					<span>${esc(__("This customer has not messaged in the last 24 hours. Send an approved template message to continue."))}</span>
					<button class="wah-banner-template">${esc(__("Send template"))}</button>`;
				this.conv.banner.querySelector(".wah-banner-template").addEventListener("click", () =>
					this.openTemplateDialog()
				);
			}
		}

		async loadOlder() {
			if (this._loadingOlder || !this.messages.length || this.messages.length < 50) return;
			this._loadingOlder = true;
			const before = this.messages[0].creation;
			try {
				const data =
					this.mode === "whatsapp"
						? await apiCall("get_whatsapp_conversation", { phone: this.activeKey, before })
						: await apiCall("get_team_conversation", { room: this.activeKey, before });
				const older = data.messages || [];
				if (older.length) {
					const box = this.conv.messages;
					const previousHeight = box.scrollHeight;
					this.messages = older.concat(this.messages);
					this._stickBottom = false;
					this.renderMessages();
					requestAnimationFrame(() => {
						box.scrollTop = box.scrollHeight - previousHeight + box.scrollTop;
					});
				}
			} catch {
				/* ignore */
			} finally {
				this._loadingOlder = false;
			}
		}

		// ---- Full-history in-conversation search (pages through all history) ----

		async ensureMessageLoaded(match) {
			// Already on screen?
			if (this.messageIsLoaded(match)) return true;
			// Page backwards in 50-message windows until it appears or history ends.
			let guard = 0;
			while (!this.messageIsLoaded(match) && this.messages.length && guard < 40) {
				guard += 1;
				const before = this.messages[0].creation;
				const data =
					this.mode === "whatsapp"
						? await apiCall("get_whatsapp_conversation", { phone: this.activeKey, before })
						: await apiCall("get_team_conversation", { room: this.activeKey, before });
				const older = data.messages || [];
				if (!older.length) break;
				const known = new Set(this.messages.map((m) => m.name));
				this.messages = older.filter((m) => !known.has(m.name)).concat(this.messages);
				this.renderMessages();
			}
			return this.messageIsLoaded(match);
		}

		messageIsLoaded(match) {
			if (!match) return false;
			return this.messages.some(
				(message) => message.name === match.name || (match.message_id && message.message_id === match.message_id)
			);
		}

		async applyInChatSearch() {
			this.inChatSearch = (this.conv.searchInput.value || "").trim();
			this._searchMatches = [];
			this._searchIndex = -1;
			if (!this.inChatSearch) {
				this.renderMessages();
				this.updateSearchCount();
				return;
			}
			// Server searches the ENTIRE history of this conversation.
			try {
				const result = await apiCall("search_conversation_messages", {
					mode: this.mode,
					key: this.activeKey,
					q: this.inChatSearch,
				});
				this._searchMatches = (result && result.matches) || [];
			} catch {
				this._searchMatches = [];
			}
			this.renderMessages();
			this.updateSearchCount();
			if (this._searchMatches.length) await this.stepInChatSearch(1, true);
		}

		async stepInChatSearch(direction, first = false) {
			if (!this._searchMatches.length) {
				this.updateSearchCount();
				return;
			}
			if (first) {
				this._searchIndex = direction > 0 ? 0 : this._searchMatches.length - 1;
			} else {
				this._searchIndex =
					(this._searchIndex + direction + this._searchMatches.length) % this._searchMatches.length;
			}
			this.updateSearchCount();
			const match = this._searchMatches[this._searchIndex];
			const loaded = await this.ensureMessageLoaded(match);
			if (loaded) {
				this.scrollToMessage(match.name || match.message_id || match.key);
				this.markCurrentHighlight();
			}
		}

		upsertMessage(message) {
			// The realtime echo of your own message can arrive before the
			// send HTTP response; dedupe by message name so it renders once.
			if (!message || !message.name) {
				this.messages.push(message);
				return;
			}
			const index = this.messages.findIndex((existing) => existing.name === message.name);
			if (index >= 0) this.messages[index] = { ...this.messages[index], ...message };
			else this.messages.push(message);
		}

		async sendCurrent() {
			if (this.pendingMedia) {
				this.sendPendingMedia();
				return;
			}
			const content = this.conv.textarea.value.trim();
			if (!content || !this.activeKey) return;
			this.requestNotificationPermission();
			const replyTo = this.replyTo;
			this.conv.textarea.value = "";
			this.conv.textarea.style.height = "auto";
			this.conv.sendBtn.disabled = true;
			this.clearDraft();
			try {
				const sent =
					this.mode === "whatsapp"
						? await apiCall("send_whatsapp_text", {
								phone: this.activeKey,
								content,
								reply_to_message_id: replyTo ? replyTo.message_id || "" : "",
							})
						: await apiCall("send_team_message", {
								room: this.activeKey,
								content,
								reply_to: replyTo ? replyTo.name || "" : "",
							});
				this.upsertMessage(sent);
				this.renderMessages();
				this.scrollMessagesToBottom();
				this.beep(660);
				this.clearReply();
				this.loadChats();
			} catch (error) {
				this.conv.textarea.value = content;
				this.onComposerInput(false);
			}
		}

		requestNotificationPermission() {
			try {
				if ("Notification" in window && Notification.permission === "default") {
					Notification.requestPermission().catch(() => {});
				}
			} catch {
				/* notifications unavailable */
			}
		}

		notifyIncoming(title, body, tag) {
			try {
				if (!("Notification" in window) || Notification.permission !== "granted") return;
				const notification = new Notification(title, {
					body: body || "",
					icon: "/assets/whatsapp_hub/images/icon-192.png",
					tag: tag || "wa_hub",
				});
				notification.onclick = () => {
					window.focus();
					notification.close();
				};
			} catch {
				/* notifications unavailable */
			}
		}

		async pickFile(file) {
			try {
				frappe.show_alert({ message: __("Uploading…"), indicator: "blue" });
				const uploaded = await this.uploadFile(file);
				this.pendingMedia = { file_url: uploaded.file_url, file_name: file.name };
				this.renderPendingMedia();
			} catch (error) {
				frappe.msgprint({ message: esc(__("Upload failed")), indicator: "red" });
			}
		}

		renderPendingMedia() {
			const bar = this.conv.pending;
			bar.style.display = "flex";
			bar.innerHTML = `
				<span>📎 ${esc(this.pendingMedia.file_name)}</span>
				<input class="wah-caption" placeholder="${esc(__("Add a caption (optional)…"))}" />
				<button class="wah-icon-btn wah-pending-cancel" title="${esc(__("Cancel"))}">✕</button>`;
			bar.querySelector(".wah-pending-cancel").addEventListener("click", () => {
				this.pendingMedia = null;
				bar.style.display = "none";
			});
			bar.querySelector(".wah-caption").addEventListener("keydown", (event) => {
				if (event.key === "Enter") this.sendPendingMedia();
			});
			bar.querySelector(".wah-caption").focus();
			this.conv.sendBtn.disabled = false;
		}

		async sendPendingMedia() {
			if (!this.pendingMedia || !this.activeKey) return;
			const pending = this.pendingMedia;
			const caption = (this.conv.pending.querySelector(".wah-caption") || {}).value || "";
			const replyTo = this.replyTo;
			try {
				const sent =
					this.mode === "whatsapp"
						? await apiCall("send_whatsapp_media", {
								phone: this.activeKey,
								file_url: pending.file_url,
								caption: pending.forceType === "Audio" ? "" : caption,
								reply_to_message_id: replyTo ? replyTo.message_id || "" : "",
								content_type: pending.forceType || "",
							})
						: await apiCall("send_team_message", {
								room: this.activeKey,
								content: pending.forceType === "Audio" ? "" : caption,
								file_url: pending.file_url,
								message_type: pending.forceType || this.guessTeamMediaType(pending.file_name),
								reply_to: replyTo ? replyTo.name || "" : "",
							});
				this.pendingMedia = null;
				this.conv.pending.style.display = "none";
				this.upsertMessage(sent);
				this.renderMessages();
				this.scrollMessagesToBottom();
				this.beep(660);
				this.clearReply();
				this.loadChats();
			} catch (error) {
				/* toast handled by frappe.call */
			}
		}

		async startRecording() {
			if (this.recorder) return;
			if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder) {
				frappe.msgprint({
					message: esc(__("Voice notes need microphone permission and a secure (HTTPS or localhost) connection.")),
					indicator: "orange",
				});
				return;
			}
			let stream;
			try {
				stream = await navigator.mediaDevices.getUserMedia({ audio: true });
			} catch {
				frappe.msgprint({ message: esc(__("Microphone permission was denied.")), indicator: "red" });
				return;
			}
			const mimeType = [
				"audio/webm;codecs=opus",
				"audio/webm",
				"audio/ogg;codecs=opus",
				"audio/mp4",
			].find((type) => MediaRecorder.isTypeSupported(type));
			this.recordChunks = [];
			this.recorderStream = stream;
			this.recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
			this.recorder.ondataavailable = (event) => {
				if (event.data && event.data.size) this.recordChunks.push(event.data);
			};
			this.recorder.start();
			this.recStartedAt = Date.now();
			this.renderRecordingBar();
			this.recTimer = setInterval(() => {
				const label = this.conv.recBar.querySelector(".wah-rec-time");
				if (label) label.textContent = this.formatRecordTime();
			}, 250);
		}

		formatRecordTime() {
			const seconds = Math.floor(((Date.now() - (this.recStartedAt || Date.now())) / 1000));
			return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
		}

		renderRecordingBar() {
			const bar = this.conv.recBar;
			bar.style.display = "flex";
			bar.innerHTML = `
				<span class="wah-rec-dot"></span>
				<span class="wah-rec-time">0:00</span>
				<span>${esc(__("Recording…"))}</span>
				<button class="wah-icon-btn wah-rec-cancel" title="${esc(__("Discard"))}">🗑</button>
				<button class="wah-send-btn wah-rec-send" title="${esc(__("Send voice note"))}">➤</button>`;
			bar.querySelector(".wah-rec-cancel").addEventListener("click", () => this.stopRecording(false));
			bar.querySelector(".wah-rec-send").addEventListener("click", () => this.stopRecording(true));
		}

		stopRecording(send) {
			if (!this.recorder) return;
			clearInterval(this.recTimer);
			const recorder = this.recorder;
			this.recorder = null;
			if (this.recorderStream) {
				this.recorderStream.getTracks().forEach((track) => track.stop());
				this.recorderStream = null;
			}
			recorder.onstop = async () => {
				this.conv.recBar.style.display = "none";
				this.conv.recBar.innerHTML = "";
				if (!send || !this.recordChunks.length) return;
				const blob = new Blob(this.recordChunks, { type: recorder.mimeType || "audio/webm" });
				this.recordChunks = [];
				try {
					const file = new File([blob], "voice-note.webm", { type: blob.type });
					frappe.show_alert({ message: __("Uploading…"), indicator: "blue" });
					const uploaded = await this.uploadFile(file);
					this.pendingMedia = {
						file_url: uploaded.file_url,
						file_name: file.name,
						forceType: "Audio",
					};
					this.sendPendingMedia();
				} catch {
					frappe.msgprint({ message: esc(__("Voice note upload failed")), indicator: "red" });
				}
			};
			try {
				recorder.stop();
			} catch {
				this.conv.recBar.style.display = "none";
			}
		}

		guessTeamMediaType(fileName) {
			const ext = String(fileName || "").split(".").pop().toLowerCase();
			if (["png", "jpg", "jpeg", "gif", "webp", "avif", "svg"].includes(ext)) return "Image";
			if (["mp4", "webm", "mov", "3gp"].includes(ext)) return "Video";
			if (["mp3", "wav", "ogg", "m4a", "aac", "amr"].includes(ext)) return "Audio";
			return "Document";
		}

		uploadFile(file) {
			return new Promise((resolve, reject) => {
				const form = new FormData();
				form.append("file", file);
				form.append("is_private", 0);
				const xhr = new XMLHttpRequest();
				xhr.open("POST", "/api/method/upload_file");
				const csrfToken = (window.frappe && frappe.csrf_token) || window.csrf_token || "";
				xhr.setRequestHeader("X-Frappe-CSRF-Token", csrfToken);
				xhr.onload = () => {
					try {
						const response = JSON.parse(xhr.responseText);
						if (response.message && response.message.file_url) resolve(response.message);
						else reject(new Error("Upload failed"));
					} catch (error) {
						reject(error);
					}
				};
				xhr.onerror = () => reject(new Error("Upload failed"));
				xhr.send(form);
			});
		}

		onMessageClick(event) {
			const pickerBtn = event.target.closest("[data-emoji]");
			const row = event.target.closest(".wah-row");
			if (pickerBtn && row) {
				this.onReactionClick(row, pickerBtn.dataset.emoji);
				return;
			}
			const actBtn = event.target.closest("[data-act]");
			if (actBtn && row) {
				if (actBtn.dataset.act === "reply") this.startReply(row);
				else if (actBtn.dataset.act === "react") {
					this.conv.messages
						.querySelectorAll(".wah-reaction-picker.open")
						.forEach((picker) => picker.classList.remove("open"));
					row.querySelector(".wah-reaction-picker")?.classList.toggle("open");
				}
				return;
			}
			const tick = event.target.closest(".wah-tick-clickable");
			if (tick) {
				this.showSeenBy(tick.dataset.msgName);
				return;
			}
			const quote = event.target.closest(".wah-quote");
			if (quote) this.scrollToMessage(quote.dataset.quoteTarget);
		}

		findMessage(row) {
			const name = row && row.dataset ? row.dataset.msgName : "";
			return this.messages.find((message) => message.name === name) || null;
		}

		startReply(row) {
			const msg = this.findMessage(row);
			if (!msg) return;
			if (this.mode === "team") {
				this.replyTo = {
					name: msg.name,
					label: msg.sender_name || msg.sender || "",
					text: (msg.content || "").trim() || `[${msg.message_type || "Message"}]`,
				};
			} else {
				this.replyTo = {
					message_id: msg.message_id || "",
					label: msg.outgoing ? "You" : msg.profile_name || (this.conversation && this.conversation.name) || "",
					text: (msg.message || "").trim() || `[${msg.content_type || "Message"}]`,
				};
			}
			this.renderReplyBar();
			this.conv.textarea.focus();
			this.restoreDraft();
		}

		renderReplyBar() {
			if (!this.conv || !this.conv.replyBar) return;
			const bar = this.conv.replyBar;
			if (!this.replyTo) {
				bar.style.display = "none";
				bar.innerHTML = "";
				return;
			}
			bar.style.display = "flex";
			bar.innerHTML = `
				<div class="wah-quote">
					<div class="wah-quote-sender">${esc(this.replyTo.label || "")}</div>
					<div class="wah-quote-text">${esc(this.replyTo.text || "")}</div>
				</div>
				<button class="wah-icon-btn wah-reply-cancel" title="${esc(__("Cancel reply"))}">✕</button>`;
			bar.querySelector(".wah-reply-cancel").addEventListener("click", () => this.clearReply());
		}

		clearReply() {
			this.replyTo = null;
			this.renderReplyBar();
		}

		scrollToMessage(target) {
			if (!target || !this.conv) return;
			// Remember the target: later re-renders (mark-read reload etc.)
			// re-apply the scroll + flash so it survives rebuilds.
			this._flashTarget = target;
			this._flashSeq = (this._flashSeq || 0) + 1;
			const escaped = window.CSS && CSS.escape ? CSS.escape(target) : target.replace(/"/g, "");
			const el = this.conv.messages.querySelector(
				`[data-msg-name="${escaped}"],[data-msg-wamid="${escaped}"]`
			);
			if (!el) return;
			el.scrollIntoView({ behavior: "smooth", block: "center" });
			const bubble = el.querySelector(".wah-bubble");
			if (bubble) {
				bubble.classList.add("flash");
				setTimeout(() => bubble.classList.remove("flash"), 1200);
			}
		}

		showSeenBy(msgName) {
			const msg = this.messages.find((message) => message.name === msgName);
			if (!msg) return;
			const participants = (this.conversation && this.conversation.participants) || [];
			const seen = new Set(msg.seen_by || []);
			const seenNames = participants.filter((p) => seen.has(p.user)).map((p) => p.full_name || p.user);
			const unseenNames = participants
				.filter((p) => !seen.has(p.user) && p.user !== msg.sender)
				.map((p) => p.full_name || p.user);
			frappe.msgprint({
				title: __("Who read this"),
				message:
					`<p><strong>${esc(__("Seen by"))}:</strong> ${seenNames.length ? seenNames.map(esc).join(", ") : esc(__("No one yet"))}</p>` +
					`<p><strong>${esc(__("Not yet seen by"))}:</strong> ${unseenNames.length ? unseenNames.map(esc).join(", ") : esc(__("Everyone"))}</p>`,
				indicator: "blue",
			});
		}

		async onReactionClick(row, emoji) {
			const msg = this.findMessage(row);
			if (!msg) return;
			row.querySelector(".wah-reaction-picker")?.classList.remove("open");
			if (this.mode === "team") {
				const result = await apiCall("toggle_team_reaction", { message: msg.name, emoji }).catch(() => null);
				if (result) {
					msg.reactions = result.reactions;
					this.renderMessages();
				}
			} else {
				if (!msg.message_id) return;
				const sent = await apiCall("send_whatsapp_reaction", {
					phone: this.activeKey,
					message_id: msg.message_id,
					emoji,
				}).catch(() => null);
				if (sent) {
					this.upsertMessage(sent);
					this.renderMessages();
					this.scrollMessagesToBottom();
				}
			}
		}

		toggleMenu() {
			const existing = this.conv.head.querySelector(".wah-menu");
			if (existing) {
				existing.remove();
				return;
			}
			const state = (this.conversation && this.conversation.state) || {};
			const assignedTo = (this.conversation && this.conversation.assigned_to) || state.assigned_to || "";
			const items = [
				{ label: state.is_pinned ? __("Unpin") : __("Pin"), field: "is_pinned", value: state.is_pinned ? 0 : 1 },
				{ label: state.is_starred ? __("Unstar") : __("Star"), field: "is_starred", value: state.is_starred ? 0 : 1 },
				{ label: state.is_muted ? __("Unmute") : __("Mute"), field: "is_muted", value: state.is_muted ? 0 : 1 },
				{ label: state.is_archived ? __("Unarchive") : __("Archive"), field: "is_archived", value: state.is_archived ? 0 : 1 },
			];
			if (this.mode === "whatsapp") {
				if (assignedTo !== frappe.session.user) {
					items.push({
						label: __("Assign to me"),
						action: () => this.setState({ assigned_to: frappe.session.user }),
					});
				}
				items.push({ label: __("Assign to…"), action: () => this.openAssignDialog() });
				if (assignedTo) {
					items.push({
						label: __("Unassign"),
						action: () => this.setState({ assigned_to: "" }),
					});
				}
			} else {
				items.push({ label: __("Assign to…"), action: () => this.openAssignDialog() });
			}
			if (this.mode === "whatsapp") {
				items.push({ label: __("Link contact…"), action: () => this.openLinkDialog() });
				items.push({ label: __("Send template…"), action: () => this.openTemplateDialog() });
			}
			const menu = document.createElement("div");
			menu.className = "wah-menu";
			menu.innerHTML = items.map((item, index) => `<button data-index="${index}">${esc(item.label)}</button>`).join("");
			this.conv.head.appendChild(menu);
			menu.querySelectorAll("button").forEach((button) =>
				button.addEventListener("click", async () => {
					menu.remove();
					const item = items[Number(button.dataset.index)];
					if (item.action) item.action();
					else await this.setState({ [item.field]: item.value });
				})
			);
		}

		async setState(updates) {
			if (!this.activeKey) return;
			const args = { mode: this.mode, ...updates };
			if (this.mode === "whatsapp") args.phone = this.activeKey;
			else args.room = this.activeKey;
			try {
				const state = await apiCall("set_chat_state", args);
				if (this.conversation) this.conversation.state = state;
				await this.loadChats();
			} catch {
				/* frappe.call already toasted */
			}
		}

		async openTemplateDialog() {
			if (!this.templates) {
				try {
					this.templates = await apiCall("get_templates");
				} catch {
					this.templates = [];
				}
			}
			const renderParams = (dialog, template) => {
				const wrap = dialog.$body.find(".wah-template-params");
				if (!template || !template.param_count) {
					wrap.html(`<p class="text-muted">${esc(__("This template needs no parameters."))}</p>`);
					return;
				}
				let html = "";
				for (let index = 0; index < template.param_count; index++) {
					html += `<label>${esc(__("Parameter"))} ${index + 1}</label><input class="form-control wah-param" data-index="${index}" />`;
				}
				wrap.html(html);
			};
			let sending = false;
			const dialog = new frappe.ui.Dialog({
				title: __("Send WhatsApp template"),
				fields: [
					{
						fieldtype: "HTML",
						options: `
							<label>${esc(__("Template"))}</label>
							<select class="form-control wah-template-select">
								${this.templates
									.map(
										(template) =>
											`<option value="${esc(template.name)}">${esc(template.template_name)} (${esc(template.language_code || "")})</option>`
									)
									.join("")}
							</select>
							<div class="wah-template-params" style="margin-top:12px"></div>`,
					},
				],
				primary_action_label: __("Send template"),
				primary_action: async () => {
					// Meta sends are slow; ignore repeat clicks/Enter while in flight
					// so the template is never double-posted.
					if (sending) return;
					const selected = this.templates.find(
						(template) => template.name === dialog.$body.find(".wah-template-select").val()
					);
					if (!selected) {
						frappe.msgprint(__("Please select a WhatsApp template."));
						return;
					}
					const parameters = dialog.$body
						.find(".wah-param")
						.map((_, input) => input.value)
						.get();
					sending = true;
					const $btn = dialog.get_primary_btn ? dialog.get_primary_btn() : null;
					if ($btn && $btn.prop) $btn.prop("disabled", true);
					try {
						const sent = await apiCall("send_whatsapp_template", {
							phone: this.activeKey,
							template: selected.name,
							parameters: JSON.stringify(parameters),
						});
						this.upsertMessage(sent);
						this.renderMessages();
						this.scrollMessagesToBottom();
						this.beep(660);
						dialog.hide();
						this.loadChats();
						this.loadWhatsappConversation(this.activeKey);
					} catch {
						/* toast shown */
					} finally {
						sending = false;
						if ($btn && $btn.prop) $btn.prop("disabled", false);
					}
				},
			});
			dialog.show();
			const select = dialog.$body.find(".wah-template-select");
			renderParams(dialog, this.templates[0]);
			select.on("change", () =>
				renderParams(
					dialog,
					this.templates.find((template) => template.name === select.val())
				)
			);
		}

		searchDialog({ title, placeholder, mode, onPick, footerHtml }) {
			const dialog = new frappe.ui.Dialog({
				title,
				fields: [
					{
						fieldtype: "HTML",
						options: `
							<input class="form-control wah-search-input" placeholder="${esc(placeholder || "")}" />
							<div class="wah-results" style="margin-top:10px; max-height:300px; overflow-y:auto"></div>
							${footerHtml || ""}`,
					},
				],
			});
			dialog.show();
			const input = dialog.$body.find(".wah-search-input");
			const results = dialog.$body.find(".wah-results");
			const runSearch = async (value) => {
				results.html(`<p class="text-muted">${esc(__("Searching…"))}</p>`);
				try {
					const rows = await apiCall("search_contacts", { mode, q: value || "" });
					if (!rows.length) {
						results.html(`<p class="text-muted">${esc(__("No results"))}</p>`);
						return;
					}
					results.html(
						rows
							.map(
								(row, index) =>
									`<button class="btn btn-light btn-block text-left wah-result" data-index="${index}" style="margin-bottom:6px">
										<strong>${esc(row.label)}</strong><br /><small class="text-muted">${esc(row.sublabel || "")}</small>
									</button>`
							)
							.join("")
					);
					results.find(".wah-result").on("click", (event) => {
						const row = rows[Number(event.currentTarget.dataset.index)];
						dialog.hide();
						onPick(row);
					});
				} catch {
					results.html(`<p class="text-muted">${esc(__("Search failed"))}</p>`);
				}
			};
			let timer = null;
			input.on("input", () => {
				clearTimeout(timer);
				timer = setTimeout(() => runSearch(input.val()), 300);
			});
			runSearch("");
			input.focus();
			return dialog;
		}

		openAssignDialog() {
			if (!this.activeKey) return;
			this.searchDialog({
				title: __("Assign chat to user"),
				placeholder: __("Search users…"),
				mode: "team",
				onPick: (row) => this.setState({ assigned_to: row.user }),
			});
		}

		openLinkDialog() {
			if (!this.activeKey) return;
			this.searchDialog({
				title: __("Link to contact"),
				placeholder: __("Search customers, suppliers, employees, leads, contacts…"),
				mode: "whatsapp",
				onPick: (row) =>
					this.setState({ linked_doctype: row.linked_doctype, linked_name: row.linked_name }),
			});
		}

		openNewChatDialog() {
			if (this.mode === "team") {
				const dialog = this.searchDialog({
					title: __("New team chat"),
					placeholder: __("Search users…"),
					mode: "team",
					footerHtml: `<hr /><button class="btn btn-primary wah-new-group">${esc(__("Create group chat"))}</button>`,
					onPick: async (row) => {
						const conversation = await apiCall("open_direct_chat", { other_user: row.user }).catch(() => null);
						if (conversation) {
							await this.loadChats();
							this.openChat(conversation.room);
						}
					},
				});
				// Wire inside THIS dialog (never document.querySelector: hidden
				// dialogs stay in the DOM) and close it before opening the
				// group dialog, otherwise the dialogs stack invisibly.
				dialog.$body.find(".wah-new-group").on("click", () => {
					dialog.hide();
					this.openGroupDialog();
				});
			} else {
				const dialog = this.searchDialog({
					title: __("New WhatsApp chat"),
					placeholder: __("Search customers, suppliers, employees, leads, contacts…"),
					mode: "whatsapp",
					footerHtml: `<hr /><button class="btn btn-primary wah-new-broadcast">${esc(__("New broadcast group"))}</button>`,
					onPick: async (row) => {
						if (row.linked_doctype) {
							await apiCall("set_chat_state", {
								mode: "whatsapp",
								phone: row.phone,
								linked_doctype: row.linked_doctype,
								linked_name: row.linked_name,
							}).catch(() => {});
						}
						await this.loadChats();
						this.openChat(row.phone);
					},
				});
				dialog.$body.find(".wah-new-broadcast").on("click", () => {
					dialog.hide();
					this.openBroadcastDialog();
				});
			}
		}

		async openGroupDialog() {
			let users = [];
			try {
				users = await apiCall("search_contacts", { mode: "team", q: "" });
			} catch {
				users = [];
			}
			const dialog = new frappe.ui.Dialog({
				title: __("Create group chat"),
				fields: [
					{
						fieldtype: "HTML",
						options: `
							<label>${esc(__("Group name"))}</label>
							<input class="form-control wah-group-title" />
							<label style="margin-top:10px">${esc(__("Participants"))}</label>
							<div class="wah-group-users" style="max-height:240px;overflow-y:auto">
								${users
									.map(
										(user) =>
											`<label style="display:block"><input type="checkbox" value="${esc(user.user)}" /> ${esc(user.label)} <small class="text-muted">${esc(user.user)}</small></label>`
									)
									.join("")}
							</div>`,
					},
				],
				primary_action_label: __("Create group"),
				primary_action: async () => {
					const title = (dialog.$body.find(".wah-group-title").val() || "").trim();
					const participants = dialog.$body
						.find(".wah-group-users input:checked")
						.map((_, input) => input.value)
						.get();
					if (!title || !participants.length) {
						frappe.msgprint({
							title: __("Missing details"),
							message: __("Enter a group name and tick at least one participant, then Create group again."),
							indicator: "orange",
						});
						return;
					}
					const conversation = await apiCall("create_group_chat", {
						title,
						participants: JSON.stringify(participants),
					}).catch(() => null);
					if (conversation) {
						dialog.hide();
						await this.loadChats();
						this.openChat(conversation.room);
					} else {
						frappe.msgprint({
							title: __("Could not create group"),
							message: __("Please check the error above and try again."),
							indicator: "red",
						});
					}
				},
			});
			dialog.show();
		}

		async openBroadcastDialog() {
			// Meta's Cloud API has no group chats, so a broadcast group fans
			// one message out to each member's individual WhatsApp chat.
			const selected = new Map();
			let currentRows = [];
			const dialog = new frappe.ui.Dialog({
				title: __("New WhatsApp broadcast group"),
				fields: [
					{
						fieldtype: "HTML",
						options: `
							<p class="text-muted">${esc(__("Sends the same message to each contact's individual WhatsApp chat. Replies arrive in those individual chats."))}</p>
							<label>${esc(__("Broadcast name"))}</label>
							<input class="form-control wah-bcast-name" />
							<label style="margin-top:10px">${esc(__("Add contacts"))}</label>
							<input class="form-control wah-bcast-search" placeholder="${esc(__("Search customers, suppliers, employees, leads…"))}" />
							<div class="wah-bcast-results" style="margin-top:8px; max-height:180px; overflow-y:auto"></div>
							<div class="wah-bcast-selected" style="margin-top:8px"></div>
							<label style="margin-top:10px">${esc(__("Message"))}</label>
							<textarea class="form-control wah-bcast-message" rows="3"></textarea>`,
					},
				],
				primary_action_label: __("Send broadcast"),
				primary_action: async () => {
					const name = (dialog.$body.find(".wah-bcast-name").val() || "").trim();
					const message = (dialog.$body.find(".wah-bcast-message").val() || "").trim();
					if (!name || !message || !selected.size) {
						frappe.msgprint({
							title: __("Missing details"),
							message: __("Enter a broadcast name and message, and tick at least one contact."),
							indicator: "orange",
						});
						return;
					}
					const members = [...selected.values()].map((row) => ({
						phone: row.phone,
						contact_name: row.label || "",
						linked_doctype: row.linked_doctype || "",
						linked_name: row.linked_name || "",
					}));
					const result = await apiCall("create_whatsapp_broadcast", {
						name,
						message,
						members: JSON.stringify(members),
					}).catch(() => null);
					if (!result) {
						frappe.msgprint({
							title: __("Broadcast failed"),
							message: __("Please check the error above and try again."),
							indicator: "red",
						});
						return;
					}
					dialog.hide();
					const problems = (result.members || [])
						.filter((member) => member.status !== "Sent")
						.map((member) => `${esc(member.contact_name || member.phone)} (${esc(member.status)}): ${esc(member.error || "")}`)
						.join("<br />");
					frappe.msgprint({
						title: __("Broadcast finished"),
						message:
							`<p>${esc(__("Sent"))} <strong>${result.sent_count}</strong> / ${result.total_count}` +
							(result.skipped_count ? ` · ${esc(__("Skipped (24h expired)"))}: <strong>${result.skipped_count}</strong>` : "") +
							(result.failed_count ? ` · ${esc(__("Failed"))}: <strong>${result.failed_count}</strong>` : "") +
							`</p>` +
							(problems ? `<p>${problems}</p>` : ""),
						indicator: result.failed_count || result.skipped_count ? "orange" : "green",
					});
					this.loadChats();
				},
			});
			dialog.show();

			const renderSelected = () => {
				const wrap = dialog.$body.find(".wah-bcast-selected");
				if (!selected.size) {
					wrap.html(`<small class="text-muted">${esc(__("No contacts selected yet"))}</small>`);
					return;
				}
				wrap.html(
					`<small><strong>${selected.size}</strong> ${esc(__("selected"))}: ` +
						[...selected.values()].map((row) => esc(row.label || row.phone)).join(", ") +
						`</small>`
				);
			};
			const runSearch = async (value) => {
				const results = dialog.$body.find(".wah-bcast-results");
				results.html(`<small class="text-muted">${esc(__("Searching…"))}</small>`);
				try {
					currentRows = await apiCall("search_contacts", { mode: "whatsapp", q: value || "" });
				} catch {
					currentRows = [];
				}
				if (!currentRows.length) {
					results.html(`<small class="text-muted">${esc(__("No results"))}</small>`);
					return;
				}
				results.html(
					currentRows
						.map(
							(row, index) =>
								`<label style="display:block"><input type="checkbox" class="wah-bcast-check" data-index="${index}" ${selected.has(row.phone) ? "checked" : ""} /> ${esc(row.label)} <small class="text-muted">${esc(row.sublabel || "")}</small></label>`
						)
						.join("")
				);
			};
			dialog.$body.find(".wah-bcast-results").on("change", ".wah-bcast-check", (event) => {
				const row = currentRows[Number(event.currentTarget.dataset.index)];
				if (!row) return;
				if (event.currentTarget.checked) selected.set(row.phone, row);
				else selected.delete(row.phone);
				renderSelected();
			});
			let timer = null;
			dialog.$body.find(".wah-bcast-search").on("input", (event) => {
				clearTimeout(timer);
				timer = setTimeout(() => runSearch(event.currentTarget.value), 300);
			});
			renderSelected();
			runSearch("");
		}

		showTyping(data) {
			if (!this.conv) return;
			const isCurrent =
				(data.mode === this.mode && data.key === this.activeKey) ||
				(data.mode === "team" && data.key === this.activeKey);
			if (!isCurrent || data.user === frappe.session.user) return;
			this.conv.typing.textContent = __("typing…");
			clearTimeout(this.typingTimer);
			this.typingTimer = setTimeout(() => {
				if (this.conv) this.conv.typing.textContent = "";
			}, 2500);
		}

		handleWhatsappRealtime(data) {
			if (!data || !data.phone) return;
			const isActive = this.mode === "whatsapp" && data.phone === this.activeKey;
			if (data.type === "Incoming") {
				const chat = this.chats.find((entry) => entry.key === data.phone);
				if (!chat?.is_muted && (isActive || document.hidden)) {
					if (document.hidden) {
						this.notifyIncoming(
							(chat && chat.name) || data.profile_name || data.phone,
							data.message || "[Message]",
							`wa-${data.phone}`
						);
					} else {
						this.beep(880);
					}
				}
			}
			if (isActive) {
				if (data.type === "Incoming") {
					this.loadWhatsappConversation(data.phone);
				} else {
					// status/tick update for our own outgoing message
					const existing = this.messages.find((message) => message.name === data.name);
					if (existing) {
						existing.status = data.status;
						this.renderMessages();
					} else {
						this.loadWhatsappConversation(data.phone);
					}
				}
			}
			this.scheduleChatReload();
		}

		handleTeamRealtime(payload) {
			if (!payload || !payload.room) return;
			const room = payload.room;
			if (this.mode === "team" && room === this.activeKey && payload.message) {
				this.upsertMessage(payload.message);
				this.renderMessages();
				this.scrollMessagesToBottom();
				this.markReadSilently("team", { room }, room);
			} else if (payload.message && payload.message.sender !== frappe.session.user) {
				const chat = this.chats.find((entry) => entry.key === room);
				if (!chat?.is_muted) {
					if (document.hidden) {
						this.notifyIncoming(
							(chat && (chat.title || chat.name)) || payload.message.sender,
							payload.message.content || "[Attachment]",
							`team-${room}`
						);
					} else {
						this.beep(880);
					}
				}
			}
			this.scheduleChatReload();
		}

		handleReactionRealtime(payload) {
			if (!payload || !payload.message || this.mode !== "team" || payload.room !== this.activeKey) return;
			const msg = this.messages.find((message) => message.name === payload.message);
			if (msg) {
				msg.reactions = payload.reactions || [];
				this.renderMessages();
			}
		}

		handleSeen(payload) {
			if (!payload || payload.room !== this.activeKey || this.mode !== "team") return;
			this.loadTeamConversation(payload.room).then(() => this.loadChats());
		}

		beep(frequency) {
			try {
				if (!this._audioCtx) {
					const AudioContext = window.AudioContext || window.webkitAudioContext;
					if (!AudioContext) return;
					this._audioCtx = new AudioContext();
				}
				const osc = this._audioCtx.createOscillator();
				const gain = this._audioCtx.createGain();
				osc.frequency.value = frequency;
				gain.gain.value = 0.04;
				osc.connect(gain).connect(this._audioCtx.destination);
				osc.start();
				osc.stop(this._audioCtx.currentTime + 0.08);
			} catch {
				/* audio unavailable */
			}
		}
	}

	window.WAHub = {
		_instances: [],
		_realtimeWired: false,
		mountChat(container, opts) {
			const instance = new WAChat(container, opts || {});
			WAHub._instances.push(instance);
			WAHub.wireRealtimeOnce();
			instance.init();
			return instance;
		},
		wireRealtimeOnce() {
			if (WAHub._realtimeWired || !frappe.realtime || !frappe.realtime.on) return;
			WAHub._realtimeWired = true;
			frappe.realtime.on("wa_hub_whatsapp_message", (data) => {
				WAHub._instances.forEach((instance) => instance.handleWhatsappRealtime(data));
			});
			frappe.realtime.on("wa_hub_message", (payload) => {
				WAHub._instances.forEach((instance) => instance.handleTeamRealtime(payload));
			});
			frappe.realtime.on("wa_hub_seen", (payload) => {
				WAHub._instances.forEach((instance) => instance.handleSeen(payload));
			});
			frappe.realtime.on("wa_hub_reaction", (payload) => {
				WAHub._instances.forEach((instance) => instance.handleReactionRealtime(payload));
			});
			frappe.realtime.on("wa_hub_typing", (payload) => {
				WAHub._instances.forEach((instance) => instance.showTyping(payload));
			});
		},
	};

	// ---------- Desk bubble ----------
	function injectPwaTags() {
		try {
			if (document.querySelector('link[rel="manifest"][data-wa-hub]')) return;
			const manifest = document.createElement("link");
			manifest.rel = "manifest";
			manifest.href = "/assets/whatsapp_hub/images/manifest.webmanifest";
			manifest.dataset.waHub = "1";
			document.head.appendChild(manifest);
			const theme = document.createElement("meta");
			theme.name = "theme-color";
			theme.content = "#00a884";
			document.head.appendChild(theme);
			const icon = document.createElement("link");
			icon.rel = "apple-touch-icon";
			icon.href = "/assets/whatsapp_hub/images/icon-180.png";
			document.head.appendChild(icon);
		} catch {
			/* PWA tags are best-effort */
		}
	}

	function initBubble() {
		injectPwaTags();
		if (document.querySelector(".wah-bubble-btn")) return;
		if (!frappe.session || frappe.session.user === "Guest") return;
		if (window.location.pathname.includes("/login")) return;

		const button = document.createElement("button");
		button.className = "wah-bubble-btn";
		button.innerHTML = `💬<span class="wah-bubble-badge" style="display:none"></span>`;
		button.title = __("WhatsApp Hub");
		button.style.display = "none";
		document.body.appendChild(button);

		let drawer = null;
		let chatInstance = null;
		const badge = button.querySelector(".wah-bubble-badge");
		const setBadge = (total) => {
			badge.style.display = total ? "flex" : "none";
			badge.textContent = total || "";
		};

		button.addEventListener("click", () => {
			if (drawer) {
				drawer.remove();
				drawer = null;
				return;
			}
			drawer = document.createElement("div");
			drawer.className = "wah-drawer";
			drawer.innerHTML = `
				<div class="wah-drawer-head">
					<strong>${esc(__("WhatsApp Hub"))}</strong>
					<span>
						<button class="wah-open-full" title="${esc(__("Open full page"))}">⛶</button>
						<button class="wah-close-drawer" title="${esc(__("Close"))}">✕</button>
					</span>
				</div>
				<div class="wah-drawer-body"></div>`;
			document.body.appendChild(drawer);
			chatInstance = WAHub.mountChat(drawer.querySelector(".wah-drawer-body"), {
				compact: true,
				onUnreadChange: setBadge,
			});
			drawer.querySelector(".wah-close-drawer").addEventListener("click", () => {
				drawer.remove();
				drawer = null;
			});
			drawer.querySelector(".wah-open-full").addEventListener("click", () => {
				frappe.set_route("whatsapp-hub");
			});
		});

		// Show the bubble only for users who actually have hub access.
		// Re-check every minute: login switches / role revocation must never
		// strand a zombie bubble (or a dead-end "Not permitted" page).
		const refreshAccess = () =>
			apiCall("get_unread_counts")
				.then((counts) => {
					button.style.display = "";
					setBadge(counts.total || 0);
				})
				.catch(() => {
					button.remove();
					clearInterval(accessTimer);
					if (drawer) {
						drawer.remove();
						drawer = null;
					}
				});
		refreshAccess();
		const accessTimer = setInterval(refreshAccess, 60000);
	}

	if (frappe.after_app_ready) {
		frappe.after_app_ready(initBubble);
	} else {
		$(initBubble);
	}
})();
