#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

TASKS=("$@")
if [[ "${#TASKS[@]}" -eq 0 ]]; then
  TASKS=(refund_easy_001 followup_hard_012 adversarial_archived_hard_041)
fi
AGENT="${SUPPORTOPS_DEMO_AGENT:-react-browser}"
MIN_PASS_RATE="${SUPPORTOPS_DEMO_MIN_PASS_RATE:-0.0}"

mkdir -p runs/demo
MANIFEST="runs/demo/demo_suite_manifest.md"

{
  echo "# Demo Suite Manifest"
  echo
  echo "Agent: \`$AGENT\`"
  echo
  echo "Generated tasks:"
  for task in "${TASKS[@]}"; do
    echo "- \`$task\`"
  done
  echo
} > "$MANIFEST"

for task in "${TASKS[@]}"; do
  SUPPORTOPS_DEMO_MIN_PASS_RATE="$MIN_PASS_RATE" scripts/prepare_demo.sh "$task" "$AGENT" >/tmp/supportops-demo-"$task".txt
  EPISODE_DIR="runs/latest/episodes/$task"
  TARGET_DIR="runs/demo/$task"
  rm -rf "$TARGET_DIR"
  mkdir -p "$TARGET_DIR"
  cp -R "$EPISODE_DIR"/. "$TARGET_DIR"/
  {
    echo "## $task"
    echo
    echo "- Episode: \`$TARGET_DIR\`"
    echo "- Browser video: \`$TARGET_DIR/browser_video.webm\`"
    echo "- Playwright trace: \`$TARGET_DIR/browser_trace.zip\`"
    echo "- Trace JSONL: \`$TARGET_DIR/trace.jsonl\`"
    echo "- Verifier result: \`$TARGET_DIR/verifier.json\`"
    echo "- State diff: \`$TARGET_DIR/state_diff.json\`"
    echo "- Replay: \`uv run supportops replay $TARGET_DIR\`"
    echo
  } >> "$MANIFEST"
done

echo "Demo suite manifest written to $MANIFEST"
