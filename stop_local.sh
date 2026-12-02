#!/usr/bin/env bash
if [ -d ".pids" ]; then
  for f in .pids/*.pid; do
    [ -e "$f" ] || continue
    pid=$(cat "$f")
    if kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
    fi
    rm -f "$f"
  done
  echo "Stopped all ShopFlow microservices."
else
  echo "No .pids directory found."
fi
