#!/usr/bin/env bash
set -euo pipefail

API_BASE_URL="${API_BASE_URL:-http://127.0.0.1:8000}"
EVENT_ID="${EVENT_ID:-}"
ITERATIONS="${ITERATIONS:-10}"
REQUEST_TIMEOUT="${REQUEST_TIMEOUT:-15}"
DEMO_WORKSPACE_SLUG="${DEMO_WORKSPACE_SLUG:-ws_demo}"
DEMO_WORKSPACE_ID="${DEMO_WORKSPACE_ID:-00000000-0000-0000-0000-000000000001}"
DEMO_REVIEWER_EMAIL="${DEMO_REVIEWER_EMAIL:-reviewer@example.com}"
DEMO_REVIEWER_ROLES="${DEMO_REVIEWER_ROLES:-risk_manager}"
AUTH_SESSION_SECRET="${AUTH_SESSION_SECRET:-local-session-secret}"

python_bin=""
if command -v python3 >/dev/null 2>&1; then
  python_bin="python3"
elif command -v python >/dev/null 2>&1; then
  python_bin="python"
else
  printf 'workbench-read: python3 or python is required for JSON parsing\n' >&2
  exit 1
fi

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

session_signature=$(SESSION_JSON_PAYLOAD="${session_json}" AUTH_SESSION_SECRET_VALUE="${AUTH_SESSION_SECRET}" "${python_bin}" -c 'import hashlib, hmac, os
payload = os.environ["SESSION_JSON_PAYLOAD"].encode("utf-8")
secret = os.environ["AUTH_SESSION_SECRET_VALUE"].encode("utf-8")
print(hmac.new(secret, payload, hashlib.sha256).hexdigest())')
auth_header=("-H" "X-ZeroFish-Session: ${session_json}" "-H" "X-ZeroFish-Session-Signature: ${session_signature}")

resolve_event_id() {
  local response
  local code
  response=$(curl -sS --connect-timeout "${REQUEST_TIMEOUT}" --max-time "${REQUEST_TIMEOUT}" \
    "${auth_header[@]}" -w $'\n%{http_code}' "${API_BASE_URL}/api/v1/events")
  code="${response##*$'\n'}"
  response="${response%$'\n'*}"

  if [[ ! "${code}" =~ ^2 ]]; then
    printf 'workbench-read: unable to list events, status %s\n%s\n' "${code}" "${response}" >&2
    exit 1
  fi

  printf '%s' "${response}" | "${python_bin}" -c 'import json, sys
payload = json.load(sys.stdin)
items = payload.get("items") or []
if items:
    print(items[0].get("id", ""))'
}

timed_get() {
  local path="$1"
  local started ended status
  started=$(date +%s)
  status=$(curl -sS -o /dev/null --connect-timeout "${REQUEST_TIMEOUT}" --max-time "${REQUEST_TIMEOUT}" \
    -w '%{http_code}' "${auth_header[@]}" "${API_BASE_URL}${path}")
  ended=$(date +%s)
  if [[ ! "${status}" =~ ^2 ]]; then
    printf 'workbench-read: GET %s failed with status %s\n' "${path}" "${status}" >&2
    exit 1
  fi
  printf '%s' "$((ended - started))"
}

if [[ -z "${EVENT_ID}" ]]; then
  EVENT_ID=$(resolve_event_id)
fi

if [[ -z "${EVENT_ID}" ]]; then
  printf 'workbench-read: no event id available. Rerun bootstrap, seed an event, or set EVENT_ID.\n' >&2
  exit 1
fi

if ! [[ "${ITERATIONS}" =~ ^[0-9]+$ ]] || [[ "${ITERATIONS}" -lt 1 ]]; then
  printf 'workbench-read: ITERATIONS must be a positive integer\n' >&2
  exit 1
fi

printf 'workbench-read: event=%s iterations=%s\n' "${EVENT_ID}" "${ITERATIONS}"

dashboard_total=0
workbench_total=0

for ((iteration = 1; iteration <= ITERATIONS; iteration++)); do
  dashboard_seconds=$(timed_get "/api/v1/events/${EVENT_ID}/dashboard")
  workbench_seconds=$(timed_get "/api/v1/events/${EVENT_ID}/workbench")
  dashboard_total=$((dashboard_total + dashboard_seconds))
  workbench_total=$((workbench_total + workbench_seconds))
  printf 'workbench-read: iteration=%s dashboard=%ss workbench=%ss\n' "${iteration}" "${dashboard_seconds}" "${workbench_seconds}"
done

printf 'workbench-read: dashboard_total=%ss workbench_total=%ss\n' "${dashboard_total}" "${workbench_total}"
printf 'workbench-read: dashboard_avg=%ss workbench_avg=%ss\n' \
  "$((dashboard_total / ITERATIONS))" \
  "$((workbench_total / ITERATIONS))"
