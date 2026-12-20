#!/usr/bin/env bash
# Run from the repository root, after building the Compose web image.
set -euo pipefail
umask 077
log=$(mktemp)
trap 'rm -f "$log"' EXIT
export TEMP_BROWSER_PASS
TEMP_BROWSER_PASS=$(openssl rand -hex 32)
docker compose run --rm -T --no-deps -p 127.0.0.1:18963:18963 -e TEMP_BROWSER_PASS web python - \
    <qa/isolated_server.py >"$log" 2>&1 &
server=$!
for i in $(seq 1 45); do
    if grep -q '^Browser fixture ready' "$log"; then break; fi
    if ! kill -0 "$server" 2>/dev/null; then break; fi
    sleep 1
done
status=1
if grep -q '^Browser fixture ready' "$log"; then
    if .venv/bin/python qa/browser_flow.py; then status=0; fi
fi
if ! wait "$server" || ! grep -q '^Test DB removed' "$log"; then status=1; fi
if [ "$status" != 0 ]; then cat "$log" >&2; fi
exit "$status"
