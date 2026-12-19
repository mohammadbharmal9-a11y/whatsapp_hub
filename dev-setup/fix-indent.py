path = "/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/whatsapp_hub/tests/test_chat_backend.py"
lines = open(path).read().split("\n")
assert "mark_whatsapp_read(PHONE)" in lines[135], lines[135]
lines[135] = "\t\t" + lines[135].strip()
open(path, "w").write("\n".join(lines))
print(repr(lines[135]))
