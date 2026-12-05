---
name: rename-tab
description: >-
  Rename the current Antigravity conversation tab to a concise summary of the
  conversation. Use when the user invokes /rename-tab or asks to rename or
  title the current tab or conversation.
---

# Rename Tab

Rename the active Antigravity conversation to a concise summary of what it covers.

## Steps

1. **Draft the title**: Summarize the conversation's main topic or outcome in 3–7 words (under 60 characters, title case, no surrounding quotes or trailing punctuation). If the user supplied an explicit title, use it verbatim instead.
2. **Update the conversation title**: Run the helper script [`scripts/rename_tab.sh`](./scripts/rename_tab.sh) from this skill's directory (for example `.agents/skills/rename-tab/scripts/rename_tab.sh` in a workspace install):
   ```bash
   <skill-dir>/scripts/rename_tab.sh "<title>"
   ```
   Run sandboxed first. If the sandbox blocks connecting to `localhost` (for example `curl: (7) Failed to connect` or HTTP 403), re-run the same command with `BypassSandbox: true`.
3. **Verify and report**: Confirm the command exits `0` and prints the matching `annotations.title`, then report the new title concisely.
