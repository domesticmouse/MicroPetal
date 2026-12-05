#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <title>" >&2
  exit 2
fi

title="$*"
if [ -z "${title// }" ]; then
  echo "Error: title must not be empty" >&2
  exit 2
fi

: "${ANTIGRAVITY_LS_ADDRESS:?ANTIGRAVITY_LS_ADDRESS is not set}"
: "${ANTIGRAVITY_CSRF_TOKEN:?ANTIGRAVITY_CSRF_TOKEN is not set}"
: "${ANTIGRAVITY_CONVERSATION_ID:?ANTIGRAVITY_CONVERSATION_ID is not set}"

payload="$(python3 -c 'import json, sys; print(json.dumps({"conversationId": sys.argv[1], "annotations": {"title": sys.argv[2]}}))' "$ANTIGRAVITY_CONVERSATION_ID" "$title")"

response="$(curl -sS -X POST \
  "http://${ANTIGRAVITY_LS_ADDRESS}/product.v1.ConversationService/UpdateConversation" \
  -H "Content-Type: application/json" \
  -H "Connect-Protocol-Version: 1" \
  -H "x-antigravity-csrf-token: ${ANTIGRAVITY_CSRF_TOKEN}" \
  -d "$payload")"

python3 -c '
import json, sys
expected_id, expected_title, raw = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    data = json.loads(raw)
except json.JSONDecodeError as exc:
    print(f"Error: invalid JSON response: {exc}\n{raw}", file=sys.stderr)
    sys.exit(1)
actual_title = data.get("annotations", {}).get("title")
if actual_title != expected_title:
    print(f"Error: title mismatch (expected {expected_title!r}, got {actual_title!r})\n{raw}", file=sys.stderr)
    sys.exit(1)
print(f"Renamed {expected_id} -> {actual_title}")
' "$ANTIGRAVITY_CONVERSATION_ID" "$title" "$response"
