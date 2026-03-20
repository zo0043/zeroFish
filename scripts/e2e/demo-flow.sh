#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
WORKSPACE_ID="${WORKSPACE_ID:-demo-workspace}"
EVENT_ID="${EVENT_ID:-}"

echo "[demo-flow] starting API smoke"
bash scripts/load/api-smoke.sh

if [[ -n "${EVENT_ID}" ]]; then
  echo "[demo-flow] reading workbench for EVENT_ID=${EVENT_ID}"
  EVENT_ID="${EVENT_ID}" WORKSPACE_ID="${WORKSPACE_ID}" BASE_URL="${BASE_URL}" \
    bash scripts/load/workbench-read.sh
else
  echo "[demo-flow] EVENT_ID not set; skipping workbench-read scenario"
fi

echo "[demo-flow] opening dashboard payload"
curl --fail --silent --show-error \
  -H "X-Workspace-Id: ${WORKSPACE_ID}" \
  "${BASE_URL}/api/v1/events" >/dev/null

echo "[demo-flow] PASS"
