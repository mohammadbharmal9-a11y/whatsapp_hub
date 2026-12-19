#!/usr/bin/env bash
for port in 13000 11000; do
  pid=$(ss -ltnp "sport = :$port" 2>/dev/null | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2)
  if [ -n "$pid" ]; then
    kill "$pid" && echo "killed pid $pid on port $port"
  fi
done
sleep 1
ss -ltn | grep -E ':(13000|11000) ' && echo "ports still in use" || echo "ports 13000/11000 free"
