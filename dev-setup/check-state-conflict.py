import frappe

frappe.init(site="test.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()

logs = frappe.db.sql(
	"SELECT COUNT(*) FROM `tabError Log` WHERE method LIKE %s",
	("%mark read state update failed%",),
)[0][0]
rows = frappe.get_all(
	"WA Hub Chat State",
	filters={"phone": "919876543299", "user": "Administrator"},
	fields=["name", "state_key", "last_read_at", "modified"],
)
print("mark-read error logs:", logs)
print("state rows:", rows)
