import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

for row in frappe.get_all(
    "WA Hub Chat State",
    filters={"chat_mode": "WhatsApp", "assigned_to": ["is", "set"]},
    fields=["name", "user", "phone", "assigned_to", "is_pinned"],
    order_by="modified asc",
):
    print(row)
