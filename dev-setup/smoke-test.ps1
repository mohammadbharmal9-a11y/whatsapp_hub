$ErrorActionPreference = "Continue"
$base = "http://localhost:8000"
$dir = $PSScriptRoot
$jar = Join-Path $dir "smoke-cookies.txt"
$loginJson = Join-Path $dir "smoke-login.json"
Remove-Item -LiteralPath $jar -ErrorAction SilentlyContinue
'{"usr":"Administrator","pwd":"admin"}' | Set-Content -LiteralPath $loginJson -Encoding ascii

function CurlCheck($label, $url, $contains) {
    $raw = curl.exe -s -m 60 -b $jar -c $jar -w "`n__HTTP__:%{http_code}" $url
    $text = ($raw -join "`n")
    $code = "?"
    if ($text -match "__HTTP__:(\d+)") { $code = $Matches[1] }
    $found = "n/a"
    if ($contains) { $found = $text.Contains($contains) }
    Write-Host ("{0} -> HTTP {1}, contains '{2}': {3}, len={4}" -f $label, $code, $contains, $found, $text.Length)
    return $text
}

Write-Host "== login page =="
CurlCheck "GET /login" "$base/login" "login"

Write-Host "== api login (json) =="
$loginRaw = curl.exe -s -m 60 -b $jar -c $jar -H "Content-Type: application/json" --data-binary "@$loginJson" -w "`n__HTTP__:%{http_code}" "$base/api/method/login"
$loginText = ($loginRaw -join "`n")
Write-Host ("login response (first 200): " + $loginText.Substring(0, [Math]::Min(200, $loginText.Length)))

Write-Host "== desk page shell (logged in) =="
$desk = CurlCheck "GET /app/whatsapp-hub" "$base/app/whatsapp-hub" "whatsapp_hub"
Write-Host ("desk shell includes hub bundle js: " + $desk.Contains("whatsapp_hub.bundle") + ", hashed js asset: " + ($desk -match 'whatsapp_hub/dist/js/whatsapp_hub\.bundle\.[^\"]+\.js'))

Write-Host "== assets + getpage =="
CurlCheck "bundled asset js (hashed)" "$base/assets/whatsapp_hub/dist/js/whatsapp_hub.bundle.js" "WAHub"
CurlCheck "getpage whatsapp-hub" "$base/api/method/frappe.desk.desk_page.getpage?name=whatsapp-hub" "WAHub.mountChat"

Write-Host "== api calls (logged in) =="
CurlCheck "get_unread_counts" "$base/api/method/whatsapp_hub.api.chat.get_unread_counts" "whatsapp"
CurlCheck "get_chats whatsapp" "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=whatsapp" "message"
CurlCheck "get_chats team" "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=team" "message"
CurlCheck "get_templates" "$base/api/method/whatsapp_hub.api.chat.get_templates" "template"
