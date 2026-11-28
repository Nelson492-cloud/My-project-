#!/usr/bin/env bash
# OpenSpeaker helper: create a task and poll it until done.
# Usage:
#   openspeaker.sh form <path> key=value ... [key=@file ...]
#   openspeaker.sh json <path> '<json body>'
#   openspeaker.sh poll <task_id> [v1|v3]
#   openspeaker.sh get  <path>
set -euo pipefail

BASE="${OPENSPEAKER_BASE_URL:-https://api.ai33.pro}"
KEY="${OPENSPEAKER_API_KEY:-proxy-injected}"
INTERVAL="${OPENSPEAKER_POLL_INTERVAL:-4}"
AUTH=(-H "xi-api-key: $KEY")

need() { command -v "$1" >/dev/null || { echo "missing dependency: $1" >&2; exit 1; }; }
need curl; need jq

# curl wrapper that honours 429 Retry-After and retries 503
req() {
  local attempt=0 out code hdr
  hdr=$(mktemp); out=$(mktemp)
  while :; do
    code=$(curl -sS -D "$hdr" -o "$out" -w '%{http_code}' "$@")
    if [[ "$code" == 429 || "$code" == 503 ]] && (( attempt < 6 )); then
      local wait; wait=$(grep -i '^retry-after:' "$hdr" | tr -dc '0-9' || true)
      wait=${wait:-$(( 2 ** attempt ))}
      echo "HTTP $code, retrying in ${wait}s" >&2
      sleep "$(( wait + RANDOM % 2 ))"; attempt=$((attempt + 1)); continue
    fi
    cat "$out"; rm -f "$hdr" "$out"
    [[ "$code" =~ ^2 ]] || { echo "HTTP $code" >&2; return 1; }
    return 0
  done
}

poll() {
  local id="$1" ver="${2:-v1}" body status
  while :; do
    body=$(req "${AUTH[@]}" "$BASE/$ver/task/$id")
    status=$(jq -r '.status // .data.status // empty' <<<"$body")
    progress=$(jq -r '.progress // .data.progress // empty' <<<"$body")
    echo "task $id: ${status:-?} ${progress:+($progress%)}" >&2
    case "$status" in
      done)  jq . <<<"$body"; return 0 ;;
      error) jq . <<<"$body"; return 1 ;;
    esac
    sleep "$INTERVAL"
  done
}

create_then_poll() {
  local resp id ver=v1
  resp=$(req "$@")
  jq . <<<"$resp" >&2
  id=$(jq -r '.task_id // empty' <<<"$resp")
  [[ -n "$id" ]] || { echo "$resp"; return 0; }
  [[ "$PATH_ARG" == /v3/image* ]] && ver=v3
  poll "$id" "$ver"
}

cmd="${1:-}"; shift || true
case "$cmd" in
  form)
    PATH_ARG="$1"; shift
    args=()
    for kv in "$@"; do
      k="${kv%%=*}"; v="${kv#*=}"
      if [[ "$v" == @* ]]; then args+=(-F "$k=$v"); else args+=(--form-string "$k=$v"); fi
    done
    create_then_poll "${AUTH[@]}" -X POST "${args[@]}" "$BASE$PATH_ARG" ;;
  json)
    PATH_ARG="$1"
    create_then_poll "${AUTH[@]}" -H 'Content-Type: application/json' -X POST --data-raw "$2" "$BASE$PATH_ARG" ;;
  poll) poll "$1" "${2:-v1}" ;;
  get)  req "${AUTH[@]}" "$BASE$1" | jq . ;;
  *) sed -n '2,8p' "$0"; exit 1 ;;
esac
