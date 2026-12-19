$ErrorActionPreference = "Continue"
$base = "http://localhost:8000"
$dir = $PSScriptRoot

function Invoke-Curl($jar, $url, $dataFile, $csrf) {
    $argsList = @("-s", "-m", "60", "-b", $jar, "-c", $jar)
    if ($csrf) { $argsList += @("-H", "X-Frappe-CSRF-Token: $csrf") }
    if ($dataFile) {
        $argsList += @("-H", "Content-Type: application/json", "--data-binary", "@$dataFile")
    }
    $argsList += @("-w", "`n__HTTP__:%{http_code}", $url)
    $raw = curl.exe @argsList
    $text = ($raw -join "`n")
    $code = "?"
    if ($text -match "__HTTP__:(\d+)") { $code = $Matches[1] }
    $body = $text -replace "`n__HTTP__:\d+$", ""
    return @{ Code = $code; Text = $text; Body = $body }
}

function Get-Csrf($jar) {
    $csrf = ""
    if (Test-Path -LiteralPath $jar) {
        Get-Content -LiteralPath $jar | ForEach-Object {
            $parts = $_.Split("`t")
            if ($parts.Count -ge 7 -and $parts[5] -eq "csrf_token") { $csrf = $parts[6] }
        }
    }
    return $csrf
}

function Login($email, $tag) {
    $jar = Join-Path $dir "verify5-$tag-cookies.txt"
    $json = Join-Path $dir "verify5-$tag-login.json"
    Remove-Item -LiteralPath $jar -ErrorAction SilentlyContinue
    Invoke-Curl $jar "$base/login" $null $null | Out-Null
    ('{"usr":"' + $email + '","pwd":"Hub1234!"}') | Set-Content -LiteralPath $json -Encoding ascii
    $r = Invoke-Curl $jar "$base/api/method/login" $json $null
    Write-Host ("login {0} -> HTTP {1}" -f $email, $r.Code)
    # v16 Desk hands the CSRF token in HTML as frappe.csrf_token (not a cookie)
    $deskHtml = Join-Path $dir "verify5-$tag-desk.html"
    curl.exe -s -L -m 60 -b $jar -c $jar "$base/app/whatsapp-hub" -o $deskHtml | Out-Null
    $csrf = ""
    $htmlText = Get-Content -LiteralPath $deskHtml -Raw
    $match = [regex]::Match($htmlText, 'frappe\.csrf_token = "([^"]+)"')
    if ($match.Success) { $csrf = $match.Groups[1].Value }
    Remove-Item -LiteralPath $deskHtml -ErrorAction SilentlyContinue
    return @{ Jar = $jar; Csrf = $csrf }
}

function ApiGet($session, $url) {
    return Invoke-Curl $session.Jar $url $null $null
}

function ApiPost($session, $method, $payload, $tag) {
    $json = Join-Path $dir "verify5-$tag.json"
    ($payload | ConvertTo-Json -Compress) | Set-Content -LiteralPath $json -Encoding ascii
    $r = Invoke-Curl $session.Jar "$base/api/method/$method" $json $session.Csrf
    Remove-Item -LiteralPath $json -ErrorAction SilentlyContinue
    return $r
}

function CheckText($label, $resp, $needles, $forbidden) {
    $msg = "{0} -> HTTP {1}" -f $label, $resp.Code
    foreach ($n in $needles) { $msg += ("; has '{0}': {1}" -f $n, $resp.Text.Contains($n)) }
    foreach ($n in $forbidden) { $msg += ("; lacks '{0}': {1}" -f $n, (-not $resp.Text.Contains($n))) }
    Write-Host $msg
}

$s1 = Login "hub1@example.com" "hub1"
$s2 = Login "hub2@example.com" "hub2"
$s3 = Login "hub3@example.com" "hub3"
$s4 = Login "hub4@example.com" "hub4"
$s5 = Login "hub5@example.com" "hub5"

Write-Host "== direct chats =="
CheckText "hub2 team list (expect Hub One demo)" (ApiGet $s2 "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=team") @("Demo: Hub One to Hub Two") @()
CheckText "hub3 team list (expect Hub One demo, NO Demo Team group)" (ApiGet $s3 "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=team") @("Demo: Hub One to Hub Three") @("Demo Team")
CheckText "hub5 team list (expect Demo Team group)" (ApiGet $s5 "$base/api/method/whatsapp_hub.api.chat.get_chats?mode=team") @("Demo Team") @()

Write-Host "== group conversation (hub4) =="
$groupRoom = "afhkqflaud"
CheckText "hub4 group conversation" (ApiGet $s4 "$base/api/method/whatsapp_hub.api.chat.get_team_conversation?room=$groupRoom") @("Demo group: Hub One here", "Demo group: Hub Five replying") @()
CheckText "hub3 tries group conversation (expect 403)" (ApiGet $s3 "$base/api/method/whatsapp_hub.api.chat.get_team_conversation?room=$groupRoom") @() @("Demo group")

Write-Host "== file upload + team send + download =="
$demoFile = Join-Path $dir "demo-file.txt"
"WhatsApp Hub demo file content 12345" | Set-Content -LiteralPath $demoFile -Encoding ascii
$jar1 = $s1.Jar
$upRaw = curl.exe -s -m 60 -b $jar1 -c $jar1 -H ("X-Frappe-CSRF-Token: " + $s1.Csrf) -F "file=@$demoFile" -F "is_private=0" -w "`n__HTTP__:%{http_code}" "$base/api/method/upload_file"
$upText = ($upRaw -join "`n")
$upCode = "?"
if ($upText -match "__HTTP__:(\d+)") { $upCode = $Matches[1] }
$fileUrl = ""
if ($upText -match '"file_url":\s*"([^"]+)"') { $fileUrl = $Matches[1] }
Write-Host ("upload as hub1 -> HTTP {0}, file_url={1}" -f $upCode, $fileUrl)

if ($fileUrl) {
    $send = ApiPost $s1 "whatsapp_hub.api.chat.send_team_message" @{ room = "2qlgivsdne"; content = "Demo file from Hub One"; file_url = $fileUrl; message_type = "Document" } "sendfile"
    Write-Host ("hub1 send_team_message(file) -> HTTP {0}; has file: {1}" -f $send.Code, $send.Text.Contains("demo-file.txt"))
    CheckText "hub2 conversation has file" (ApiGet $s2 "$base/api/method/whatsapp_hub.api.chat.get_team_conversation?room=2qlgivsdne") @("Demo file from Hub One", "demo-file") @()
    $dl = curl.exe -s -m 60 -b $s2.Jar -w "`n__HTTP__:%{http_code}" "$base$fileUrl"
    $dlText = ($dl -join "`n")
    Write-Host ("hub2 downloads file -> contains demo content: {0}" -f $dlText.Contains("WhatsApp Hub demo file content"))
} else {
    Write-Host "UPLOAD FAILED - see raw:"; Write-Host $upText.Substring(0, [Math]::Min(400, $upText.Length))
}

Remove-Item -LiteralPath $demoFile -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath $dir -Filter "verify5-*" | Remove-Item -ErrorAction SilentlyContinue
Write-Host "done (verify5 session files cleaned)"
