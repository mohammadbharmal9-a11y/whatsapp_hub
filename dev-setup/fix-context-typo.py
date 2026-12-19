path = r"D:\Opencode Projects\Whatsapp Chat app in ERPNext16\context.md"
lines = open(path, encoding="utf-8").read().split("\n")
fixed = 0
for i, line in enumerate(lines):
    if "The VPS installs" in line:
        lines[i] = "  `version-16`, first commit `ec7758a`, 2026-12-19). The VPS installs it with"
        fixed += 1
open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
print("fixed lines:", fixed)
print(lines[28].encode("ascii", "backslashreplace").decode())
