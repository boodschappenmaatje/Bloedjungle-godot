#!/bin/bash
# PreToolUse-bewaker: geen push naar main/updates, geen wijziging aan ota.yml,
# geen merge/OTA zonder Dennis' aparte go (zie CLAUDE.md).
# Mislukt-veilig: bij een leesfout van de invoer laten we de actie door.
input="$(cat)"
tool="$(printf '%s' "$input" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("tool_name",""))' 2>/dev/null || true)"
cmd="$(printf '%s' "$input" | python3 -c 'import sys,json;d=json.load(sys.stdin).get("tool_input",{});print(d.get("command",""),d.get("file_path",""))' 2>/dev/null || true)"

deny() {
  python3 -c 'import json,sys;print(json.dumps({"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":sys.argv[1]}}))' "$1"
  exit 0
}

case "$tool" in
  mcp__Github__merge_pull_request)
    deny "Mergen mag alleen na Dennis' expliciete go (CLAUDE.md). Vraag eerst toestemming." ;;
  Edit|Write)
    case "$cmd" in *".github/workflows/ota.yml"*) deny "ota.yml wijzigen/publiceren alleen met Dennis' expliciete toestemming (CLAUDE.md)." ;; esac ;;
  Bash)
    if printf '%s' "$cmd" | grep -qE 'git +push[^;&|]*(origin|[[:space:]])(HEAD:)?(refs/heads/)?(main|updates)([[:space:]]|$)'; then
      deny "Push naar main of updates is geblokkeerd: eerst Dennis' expliciete go (CLAUDE.md)."
    fi
    if printf '%s' "$cmd" | grep -qE 'gh +(pr +merge|workflow +run[^;&|]*ota)|gh +api[^;&|]*(/merge|workflows/ota[^;&|]*dispatches)'; then
      deny "Merge of OTA-publicatie is geblokkeerd: eerst Dennis' expliciete go (CLAUDE.md)."
    fi ;;
esac
exit 0
