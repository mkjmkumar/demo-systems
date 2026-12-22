#!/usr/bin/env bash
# Start the customer-stack demo. Does not touch Skill Factory on 8090.
set -euo pipefail
cd "$(dirname "$0")"

export DEMO_HOST="${DEMO_HOST:-0.0.0.0}"
export DEMO_PORT="${DEMO_PORT:-8095}"

if command -v lsof >/dev/null 2>&1; then
  if lsof -nP -iTCP:"$DEMO_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $DEMO_PORT is already listening. Stop that process first. Do not stop port 8090." >&2
    exit 1
  fi
fi

PYTHON=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    if "$candidate" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)"; then
      PYTHON="$candidate"
      break
    fi
  fi
done

if [[ -z "$PYTHON" ]]; then
  echo "Python 3.12 or newer is required. No packages to install." >&2
  exit 1
fi

echo "demo-systems starting on ${DEMO_HOST}:${DEMO_PORT}"
echo "Health: http://127.0.0.1:${DEMO_PORT}/health"
echo "Page:   http://127.0.0.1:${DEMO_PORT}/"
exec "$PYTHON" server.py
