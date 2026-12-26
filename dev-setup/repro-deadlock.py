"""Reproduce concurrent WA Hub Chat State access deadlocks locally.

Usage: python repro-deadlock.py <site> <user> <phone> <worker_id> <iterations> [existing]
Run two processes in parallel against the same phone/user.
"""

import sys
import time

import frappe

site, user, phone, worker_id, iterations = sys.argv[1:6]
iterations = int(iterations)

frappe.init(site=site, sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.flags.in_test = True
frappe.set_user(user)

from whatsapp_hub.api import chat as hub_chat

errors = 0
deadlocks = 0
for i in range(iterations):
    try:
        hub_chat.mark_whatsapp_read(phone)
        frappe.db.commit()
    except frappe.QueryDeadlockError as exc:
        deadlocks += 1
        errors += 1
        frappe.db.rollback()
        print(f"worker {worker_id} iter {i} DEADLOCK: {exc}", flush=True)
    except Exception as exc:
        errors += 1
        frappe.db.rollback()
        print(f"worker {worker_id} iter {i} ERROR {type(exc).__name__}: {exc}", flush=True)
    time.sleep(0.01)

print(f"worker {worker_id} done: errors={errors} deadlocks={deadlocks}", flush=True)
