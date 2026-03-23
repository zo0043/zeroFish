#!/usr/bin/env bash
set -euo pipefail

API_BASE_URL="${API_BASE_URL:-http://127.0.0.1:8000}"
EVENT_ID="${EVENT_ID:-}"
ALLOW_EVENT_CREATE="${ALLOW_EVENT_CREATE:-0}"
REQUEST_TIMEOUT="${REQUEST_TIMEOUT:-15}"
DEMO_WORKSPACE_SLUG="${DEMO_WORKSPACE_SLUG:-ws_demo}"
DEMO_WORKSPACE_ID="${DEMO_WORKSPACE_ID:-00000000-0000-0000-0000-000000000001}"
DEMO_REVIEWER_EMAIL="${DEMO_REVIEWER_EMAIL:-reviewer@example.com}"
DEMO_REVIEWER_ROLES="${DEMO_REVIEWER_ROLES:-risk_manager}"
AUTH_SESSION_SECRET="${AUTH_SESSION_SECRET:-local-session-secret}"

session_json="${SESSION_JSON:-}"
if [[ -z "${session_json}" ]]; then
  IFS=',' read -r -a raw_roles <<<"${DEMO_REVIEWER_ROLES}"
  role_json=""
  for role in "${raw_roles[@]}"; do
    trimmed="${role// /}"
    [[ -n "${trimmed}" ]] || continue
    if [[ -n "${role_json}" ]]; then
      role_json+=", "
    fi
    role_json+="\"${trimmed}\""
  done
  session_json=$(printf '{"user_id":"%s","workspace_id":"%s","roles":[%s],"attributes":{}}' \
    "${DEMO_REVIEWER_EMAIL}" \
    "${DEMO_WORKSPACE_ID}" \
    "${role_json}")
fi

idempotency_key="api-smoke-$(date +%s)"

python_bin=""
if command -v python3 >/dev/null 2>&1; then
  python_bin="python3"
elif command -v python >/dev/null 2>&1; then
  python_bin="python"
else
  printf 'api-smoke: python3 or python is required for JSON parsing\n' >&2
  exit 1
fi

session_signature=$(SESSION_JSON_PAYLOAD="${session_json}" AUTH_SESSION_SECRET_VALUE="${AUTH_SESSION_SECRET}" "${python_bin}" -c 'import hashlib, hmac, os
payload = os.environ["SESSION_JSON_PAYLOAD"].encode("utf-8")
secret = os.environ["AUTH_SESSION_SECRET_VALUE"].encode("utf-8")
print(hmac.new(secret, payload, hashlib.sha256).hexdigest())')
auth_header=("-H" "X-ZeroFish-Session: ${session_json}" "-H" "X-ZeroFish-Session-Signature: ${session_signature}")

fetch_json() {
  local method="$1"
  local path="$2"
  local body="${3:-}"
  local response
  local code

  if [[ -n "${body}" ]]; then
    response=$(curl -sS -X "${method}" \
      --connect-timeout "${REQUEST_TIMEOUT}" \
      --max-time "${REQUEST_TIMEOUT}" \
      -H 'Content-Type: application/json' \
      "${auth_header[@]}" \
      -H "Idempotency-Key: ${idempotency_key}" \
      -w $'\n%{http_code}' \
      --data "${body}" \
      "${API_BASE_URL}${path}")
  else
    response=$(curl -sS -X "${method}" \
      --connect-timeout "${REQUEST_TIMEOUT}" \
      --max-time "${REQUEST_TIMEOUT}" \
      "${auth_header[@]}" \
      -w $'\n%{http_code}' \
      "${API_BASE_URL}${path}")
  fi

  code="${response##*$'\n'}"
  body="${response%$'\n'*}"

  if [[ ! "${code}" =~ ^2 ]]; then
    printf 'api-smoke: %s %s failed with status %s\n%s\n' "${method}" "${path}" "${code}" "${body}" >&2
    exit 1
  fi

  printf '%s' "${body}"
}

extract_event_id() {
  "${python_bin}" -c 'import json, sys
payload = json.load(sys.stdin)
items = payload.get("items") or []
if items:
    event_id = items[0].get("id")
    if event_id:
        print(event_id)
' 
}

extract_operation_id() {
  "${python_bin}" -c 'import json, sys
payload = json.load(sys.stdin)
value = payload.get("operation_id")
if value:
    print(value)
'
}

printf 'api-smoke: checking %s/healthz\n' "${API_BASE_URL}"
healthz_payload=$(curl -sS --connect-timeout "${REQUEST_TIMEOUT}" --max-time "${REQUEST_TIMEOUT}" "${API_BASE_URL}/healthz")
printf 'api-smoke: healthz response %s\n' "${healthz_payload}"

printf 'api-smoke: listing events\n'
events_payload=$(fetch_json GET "/api/v1/events")

if [[ -z "${EVENT_ID}" ]]; then
  EVENT_ID=$(printf '%s' "${events_payload}" | extract_event_id)
fi

if [[ -z "${EVENT_ID}" && "${ALLOW_EVENT_CREATE}" == "1" ]]; then
  printf 'api-smoke: no seeded event found. bootstrap should normally seed a demo event before this smoke runs.\n' >&2
  printf 'api-smoke: set EVENT_ID or create an event manually before rerunning.\n' >&2
  exit 1
fi

if [[ -z "${EVENT_ID}" ]]; then
  printf 'api-smoke: no event id available. Rerun bootstrap, set EVENT_ID, or create an event manually.\n' >&2
  exit 1
fi

printf 'api-smoke: reading event %s dashboard and workbench\n' "${EVENT_ID}"
dashboard_payload=$(fetch_json GET "/api/v1/events/${EVENT_ID}/dashboard")
workbench_payload=$(fetch_json GET "/api/v1/events/${EVENT_ID}/workbench")

dashboard_title=$(printf '%s' "${dashboard_payload}" | "${python_bin}" -c 'import json, sys
payload = json.load(sys.stdin)
print(payload.get("event", {}).get("title", "unknown"))')
workbench_version=$(printf '%s' "${workbench_payload}" | "${python_bin}" -c 'import json, sys
payload = json.load(sys.stdin)
print(payload.get("version_id", "unknown"))')

printf 'api-smoke: dashboard title %s\n' "${dashboard_title}"
printf 'api-smoke: workbench version %s\n' "${workbench_version}"
printf 'api-smoke: completed successfully for event %s\n' "${EVENT_ID}"
