# WhatsApp Hub watchdog — checks the local dev server every run.
# Invoked by the "WhatsApp Hub Watchdog" scheduled task (every 1 minute) and
# once at logon. If the server doesn't answer, it clears stale bench ports
# and nudges the systemd service (which restarts WSL services if needed).
$ErrorActionPreference = "SilentlyContinue"
$log = "D:\Opencode Projects\Whatsapp Chat app in ERPNext16\dev-setup\watchdog.log"

function Log($msg) {
    $line = "{0} {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
    Add-Content -LiteralPath $log -Value $line -Encoding ascii
}

try {
    $resp = Invoke-WebRequest -Uri "http://localhost:8000/login" -UseBasicParsing -TimeoutSec 10
    if ($resp.StatusCode -eq 200) {
        exit 0
    }
    Log "HTTP $($resp.StatusCode) - restarting"
} catch {
    Log "server down ($($_.Exception.Message)) - restarting"
}

# Clear any orphaned bench processes holding the ports, then revive systemd service.
wsl -d Ubuntu-24.04 -u frappe -- bash "/mnt/d/Opencode Projects/Whatsapp Chat app in ERPNext16/dev-setup/kill-bench-ports.sh" | Out-Null
wsl -d Ubuntu-24.04 -u root -- systemctl restart whatsapp-hub-bench.service | Out-Null
Start-Sleep -Seconds 10
try {
    $resp2 = Invoke-WebRequest -Uri "http://localhost:8000/login" -UseBasicParsing -TimeoutSec 15
    Log "after restart HTTP $($resp2.StatusCode)"
} catch {
    Log "still down after restart: $($_.Exception.Message)"
}
