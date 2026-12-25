// WhatsApp Hub full-page chat (/app/whatsapp-hub).
// The shared chat component lives in whatsapp_hub.bundle.js (WAHub),
// loaded on every Desk page via app_include_js.

// Self-heal a poisoned localStorage page cache: Frappe caches classic page
// docs under "_page:whatsapp-hub"; a transient 403 (e.g. during a restart or
// before the Hub role was granted) would otherwise replay forever as a
// dead-end "Not permitted" page. If our cached doc has no script, drop it.
try {
	const cached = localStorage.getItem("_page:whatsapp-hub");
	if (cached) {
		const parsed = JSON.parse(cached);
		const cachedScript = parsed && parsed.docs && parsed.docs.script;
		if (!cachedScript || !String(cachedScript).includes("whatsapp-hub")) {
			localStorage.removeItem("_page:whatsapp-hub");
			// Reload at most twice, never in a tight loop (e.g. if a rebuild
			// is mid-flight and hashed assets 404): track last attempt time.
			const lastHeal = Number(localStorage.getItem("_wa_hub_heal_at") || 0);
			const healCount = Number(localStorage.getItem("_wa_hub_heal_count") || 0);
			const now = Date.now();
			if (healCount < 2 && now - lastHeal > 60000) {
				localStorage.setItem("_wa_hub_heal_at", String(now));
				localStorage.setItem("_wa_hub_heal_count", String(healCount + 1));
				window.location.reload();
			}
		} else {
			localStorage.removeItem("_wa_hub_heal_count");
		}
	}
} catch (e) {
	/* cache inspection is best-effort */
}

frappe.pages["whatsapp-hub"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("WhatsApp Hub"),
		single_column: true,
	});

	const container = document.createElement("div");
	page.main.get(0).appendChild(container);

	if (window.WAHub && WAHub.mountChat) {
		WAHub.mountChat(container, { compact: false });
	} else {
		container.innerHTML = `<div class="text-muted" style="padding:20px">${__("WhatsApp Hub UI failed to load. Please clear cache (Ctrl+Shift+R) and retry.")}</div>`;
	}
};
