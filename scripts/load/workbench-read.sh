#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
WORKSPACE_ID="${WORKSPACE_ID:-demo-workspace}"
EVENT_ID="${EVENT_ID:-00000000-0000-0000-0000-000000000001}"

echo "[workbench-read] loading event detail"
curl --fail --silent --show-error \
  -H "X-Workspace-Id: ${WORKSPACE_ID}" \
  "${BASE_URL}/api/v1/events/${EVENT_ID}" >/dev/null

echo "[workbench-read] loading workbench projection"
curl --fail --silent --show-error \
  -H "X-Workspace-Id: ${WORKSPACE_ID}" \
  "${BASE_URL}/api/v1/events/${EVENT_ID}/workbench" >/dev/null

echo "[workbench-read] opening event stream handshake"
curl --fail --silent --show-error \
  -H "Accept: text/event-stream" \
  -H "X-Workspace-Id: ${WORKSPACE_ID}" \
  --max-time 5 \
  "${BASE_URL}/api/v1/stream/events/${EVENT_ID}" >/dev/null || true

echo "[workbench-read] PASS"
