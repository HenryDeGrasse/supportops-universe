#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

TASK="${1:-refund_easy_001}"
AGENT="${2:-${SUPPORTOPS_DEMO_AGENT:-scripted-browser}}"
if [[ -n "${SUPPORTOPS_DEMO_MIN_PASS_RATE:-}" ]]; then
  MIN_PASS_RATE="$SUPPORTOPS_DEMO_MIN_PASS_RATE"
elif [[ "$AGENT" == "scripted-browser" ]]; then
  MIN_PASS_RATE="1.0"
else
  MIN_PASS_RATE="0.0"
fi
EPISODE_DIR="runs/latest/episodes/$TASK"
NEEDS_REFRESH=0

if [[ "${SUPPORTOPS_DEMO_REFRESH:-0}" == "1" || ! -s "$EPISODE_DIR/browser_video.webm" || ! -s "$EPISODE_DIR/browser_trace.zip" ]]; then
  NEEDS_REFRESH=1
elif ! SUPPORTOPS_DEMO_TASK="$TASK" SUPPORTOPS_DEMO_AGENT_EXPECTED="$AGENT" uv run python - <<'PY'
import json
import os
from pathlib import Path

task = os.environ["SUPPORTOPS_DEMO_TASK"]
expected_agent = os.environ["SUPPORTOPS_DEMO_AGENT_EXPECTED"]
metrics_path = Path("runs/latest/episodes") / task / "metrics.json"
if not metrics_path.exists():
    raise SystemExit(1)
metrics = json.loads(metrics_path.read_text())
if metrics.get("agent_name") != expected_agent:
    raise SystemExit(1)
PY
then
  NEEDS_REFRESH=1
fi

if [[ "$NEEDS_REFRESH" == "1" ]]; then
  scripts/run_browser_task.sh "$TASK" "$AGENT" "$MIN_PASS_RATE" >/tmp/supportops-demo-"$TASK".txt
fi

EPISODE_DIR="runs/latest/episodes/$TASK"
uv run supportops report runs/latest >/tmp/supportops-demo-report.md

required_artifacts=(
  "trace.jsonl"
  "verifier.json"
  "metrics.json"
  "state_diff.json"
  "browser_trace.zip"
  "browser_video.webm"
)

for artifact in "${required_artifacts[@]}"; do
  if [[ ! -s "$EPISODE_DIR/$artifact" ]]; then
    echo "Missing or empty demo artifact: $EPISODE_DIR/$artifact" >&2
    exit 1
  fi
done

if ! find "$EPISODE_DIR/screenshots" -maxdepth 1 -type f -name '*.png' -size +0c | grep -q .; then
  echo "Missing non-empty screenshots in $EPISODE_DIR/screenshots" >&2
  exit 1
fi

MANIFEST="$EPISODE_DIR/demo_manifest.md"
cat > "$MANIFEST" <<EOF
# Demo Manifest

Task: \`$TASK\`
Agent: \`$AGENT\`

Use these artifacts for the short browser demo and launch review:

- Markdown report: \`runs/latest/report.md\`
- Episode trace: \`$EPISODE_DIR/trace.jsonl\`
- Verifier result: \`$EPISODE_DIR/verifier.json\`
- State diff: \`$EPISODE_DIR/state_diff.json\`
- Browser video: \`$EPISODE_DIR/browser_video.webm\`
- Playwright trace: \`$EPISODE_DIR/browser_trace.zip\`
- Screenshots: \`$EPISODE_DIR/screenshots/\`

Inspect the trace:

\`\`\`bash
uv run supportops replay $EPISODE_DIR
\`\`\`

Open the Playwright trace:

\`\`\`bash
uv run playwright show-trace $EPISODE_DIR/browser_trace.zip
\`\`\`
EOF

echo "Demo manifest written to $MANIFEST"
echo "Browser video: $EPISODE_DIR/browser_video.webm"
echo "Playwright trace: $EPISODE_DIR/browser_trace.zip"
