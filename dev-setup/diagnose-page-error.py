import frappe

for site in ("test.localhost", "erterp.localhost"):
    print(f"\n===== {site} =====")
    frappe.init(site=site, sites_path="/home/frappe/frappe-bench/sites")
    frappe.connect()
    frappe.set_user("Administrator")
    print("installed:", frappe.get_installed_apps())
    page = frappe.db.get_value(
        "Page",
        {"name": "whatsapp-hub"},
        ["name", "title", "page_name", "module", "standard", "system_page", "idx"],
        as_dict=True,
    )
    print("page:", page)
    if page:
        roles = frappe.get_all(
            "Has Role",
            filters={"parent": "whatsapp-hub", "parenttype": "Page", "parentfield": "roles"},
            pluck="role",
        )
        print("page roles:", roles)
        doc = frappe.get_doc("Page", "whatsapp-hub")
        try:
            doc.load_assets()
            print("load_assets: OK, script chars:", len(doc.script or ""), "style chars:", len(doc.style or ""))
        except Exception as exc:
            print("load_assets ERROR:", type(exc).__name__, str(exc)[:300])
    for user in ("Administrator", "miyatraanil7@gmail.com", "mohammadbharmal9@gmail.com", "hub1@example.com"):
        if frappe.db.exists("User", user):
            try:
                permitted = frappe.has_permission("Page", "read", doc="whatsapp-hub", user=user)
            except Exception as exc:
                permitted = f"ERROR {type(exc).__name__}: {str(exc)[:120]}"
            print(user, "page permitted:", permitted, "roles:", frappe.get_roles(user))
    frappe.destroy()
