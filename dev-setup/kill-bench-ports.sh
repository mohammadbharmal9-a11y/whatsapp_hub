#!/usr/bin/env bash
for port in 8000 9000 13000 11000; do
  pid=$(ss -ltnp "sport = :$port" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
  if [ -n "$pid" ]; then
    kill "$pid" 2>/dev/null && echo "killed pid $pid on port $port"
  fi
done
sleep 2
# sweep any remaining bench-start honcho children
pkill -f "honcho" 2>/dev/null || true
pkill -f "bench start" 2>/dev/null || true
sleep 1
ss -ltn | grep -E ':(8000|9000|13000|11000) ' && echo "some ports still in use" || echo "bench ports free"
