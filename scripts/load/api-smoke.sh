#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
WORKSPACE_ID="${WORKSPACE_ID:-demo-workspace}"

echo "[api-smoke] checking health at ${BASE_URL}/healthz"
curl --fail --silent --show-error "${BASE_URL}/healthz" >/dev/null

echo "[api-smoke] checking dashboard list"
curl --fail --silent --show-error \
  -H "X-Workspace-Id: ${WORKSPACE_ID}" \
  "${BASE_URL}/api/v1/events" >/dev/null

echo "[api-smoke] checking metrics endpoint"
curl --fail --silent --show-error "${BASE_URL}/metrics" >/dev/null

echo "[api-smoke] PASS"
