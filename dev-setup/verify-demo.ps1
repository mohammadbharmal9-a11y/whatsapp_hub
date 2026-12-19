$ErrorActionPreference = "Continue"
$base = "http://localhost:8000"
$dir = $PSScriptRoot

function Invoke-Curl($jar, $url, $dataFile) {
    if ($dataFile) {
        $raw = curl.exe -s -m 60 -b $jar -c $jar -H "Content-Type: application/json" --data-binary "@$dataFile" -w "`n__HTTP__:%{http_code}" $url
    } else {
        $raw = curl.exe -s -m 60 -b $jar -c $jar -w "`n__HTTP__:%{http_code}" $url
    }
    $text = ($raw -join "`n")
    $code = "?"
    if ($text -match "__HTTP__:(\d+)") { $code = $Matches[1] }
    return @{ Code = $code; Text = $text }
}

function Check($label, $jar, $url, $containsList) {
    $r = Invoke-Curl $jar $url $null
    $msg = "{0} -> HTTP {1}" -f $label, $r.Code
    foreach ($needle in $containsList) {
        $msg += ("; contains '{0}': {1}" -f $needle, $r.Text.Contains($needle))
    }
    Write-Host $msg
}

function Login($email, $tag) {
    $jar = Join-Path $dir "verify-$tag-cookies.txt"
    $json = Join-Path $dir "verify-$tag-login.json"
    Remove-Item -LiteralPath $jar -ErrorAction SilentlyContinue
    ('{"usr":"' + $email + '","pwd":"Hub1234!"}') | Set-Content -LiteralPath $json -Encoding ascii
    $r = Invoke-Curl $jar "$base/api/method/login" $json
    Write-Host ("login {0} -> HTTP {1}" -f $email, $r.Code)
    return $jar
}

$jar1 = Login "hub1@example.com" "hub1"
$jar2 = Login "hub2@example.com" "hub2"

Write-Host "== hub1 (should NOT see Priya chat assigned to hub2; should see pool chat) =="
Check "hub1 chats whatsapp" $jar1 "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=whatsapp" @("919876543299", "919876543210")
Check "hub1 open Priya (assigned)" $jar1 "$base/api/method/whatsapp_hub.api.chat.get_whatsapp_conversation?phone=919876543210" @("assigned")
Check "hub1 open old pool chat" $jar1 "$base/api/method/whatsapp_hub.api.chat.get_whatsapp_conversation?phone=919876543299" @("Window expired")

Write-Host "== hub2 (assignee: sees Priya + unread team) =="
Check "hub2 chats whatsapp" $jar2 "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=whatsapp" @("Priya Sharma", "919876543210")
Check "hub2 open Priya" $jar2 "$base/api/method/whatsapp_hub.api.chat.get_whatsapp_conversation?phone=919876543210" @("invoice")
Check "hub2 chats team" $jar2 "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=team" @("Hub One")
Check "hub2 unread counts" $jar2 "$base/api/method/whatsapp_hub.api.chat.get_unread_counts" @("total")

Remove-Item -LiteralPath (Join-Path $dir "verify-hub1-login.json"), (Join-Path $dir "verify-hub2-login.json") -ErrorAction SilentlyContinue
Write-Host "done (cookie jars verify-*-cookies.txt kept in dev-setup, delete anytime)"
