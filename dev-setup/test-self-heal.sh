#!/usr/bin/env bash
set -uo pipefail
pid=$(ss -ltnp 'sport = :8000' 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
echo "web pid before: ${pid:-none}"
if [ -n "$pid" ]; then
  kill "$pid" 2>/dev/null || true
  echo "killed $pid"
fi
sleep 8
echo "service: $(systemctl is-active whatsapp-hub-bench.service)"
ss -ltn | grep ':8000 ' || echo "8000 NOT listening yet"
pid2=$(ss -ltnp 'sport = :8000' 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
echo "web pid after : ${pid2:-none}"
[ "$pid" != "$pid2" ] && [ -n "$pid2" ] && echo "SELF-HEAL OK (new pid)" || echo "CHECK: pid unchanged or missing"
