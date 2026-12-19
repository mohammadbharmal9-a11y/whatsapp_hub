// WhatsApp Hub full-page chat (/app/whatsapp-hub).
// The shared chat component lives in public/js/whatsapp_hub.js (WAHub),
// loaded on every Desk page via app_include_js.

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
