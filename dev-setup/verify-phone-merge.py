import frappe

frappe.init(site="erterp.localhost", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect()
frappe.set_user("Administrator")

from whatsapp_hub.api import chat as hub_chat

chats = hub_chat.get_chats(mode="whatsapp")
print("hub chat count:", len(chats))
for last10 in ("7990726622", "8401020200", "7042427403"):
    matches = [chat for chat in chats if chat["phone"][-10:] == last10]
    print("last10", last10, "count", len(matches))
    for chat in matches:
        print("  key:", chat["key"], "name:", chat["name"], "last:", chat["last_message"][:60])
        conv = hub_chat.get_whatsapp_conversation(chat["key"])
        templates = [m for m in conv["messages"] if m["template"]]
        docs = [m for m in conv["messages"] if m["attach"]]
        print(
            "  conversation messages:",
            len(conv["messages"]),
            "templates:",
            len(templates),
            "attachments:",
            len(docs),
        )
        for m in templates[-2:]:
            print(
                "    template:",
                m["template"],
                "->",
                (m["template_name"], m["template_body"]),
            )
        for m in docs[-2:]:
            print("    attach:", m["content_type"], m["attach"])
