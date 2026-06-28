#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source scripts/lib/processes.sh
source scripts/lib/urls.sh
load_supportops_urls

TASK="${1:-refund_easy_001}"
AGENT="${2:-react-browser}"
MIN_PASS_RATE="${3:-0.0}"

SUPPORTOPS_BROWSER_TASK="$TASK" SUPPORTOPS_BROWSER_AGENT="$AGENT" uv run python - <<'PY'
import os

from supportops.runner.eval import known_agents
from supportops.tasks.loader import get_task

task_id = os.environ["SUPPORTOPS_BROWSER_TASK"]
agent = os.environ["SUPPORTOPS_BROWSER_AGENT"]
try:
    get_task(task_id)
except FileNotFoundError as exc:
    raise SystemExit(f"ERROR {exc}") from exc
if agent not in known_agents():
    raise SystemExit(f"ERROR Unknown agent: {agent}. Known agents: {', '.join(known_agents())}")
PY

mkdir -p .devlogs
remove_stale_pid_files .devlogs/browser-task-api.pid .devlogs/browser-task-web.pid

STARTED_API=0
STARTED_WEB=0

is_up() {
  curl -fsS "$1" >/dev/null 2>&1
}

wait_for() {
  local url="$1"
  for _ in $(seq 1 40); do
    if is_up "$url"; then
      return 0
    fi
    sleep 0.5
  done
  echo "Timed out waiting for $url" >&2
  return 1
}

cleanup() {
  [[ "$STARTED_API" == "1" ]] && stop_pid_file .devlogs/browser-task-api.pid
  [[ "$STARTED_WEB" == "1" ]] && stop_pid_file .devlogs/browser-task-web.pid
}
trap cleanup EXIT

if [[ "$AGENT" == "react-browser" ]]; then
  uv run supportops acceptance-status --strict-env
else
  uv run supportops doctor
fi

if ! is_up "$SUPPORTOPS_SCRIPT_API_BASE/api/health"; then
  uv run uvicorn supportops.api.main:app --host "$SUPPORTOPS_SCRIPT_API_HOST" --port "$SUPPORTOPS_SCRIPT_API_PORT" > .devlogs/browser-task-api.log 2>&1 &
  echo "$!" > .devlogs/browser-task-api.pid
  STARTED_API=1
fi
wait_for "$SUPPORTOPS_SCRIPT_API_BASE/api/health"

if ! is_up "$SUPPORTOPS_SCRIPT_WEB_BASE"; then
  pnpm --filter @supportops/web dev --host "$SUPPORTOPS_SCRIPT_WEB_HOST" --port "$SUPPORTOPS_SCRIPT_WEB_PORT" > .devlogs/browser-task-web.log 2>&1 &
  echo "$!" > .devlogs/browser-task-web.pid
  STARTED_WEB=1
fi
wait_for "$SUPPORTOPS_SCRIPT_WEB_BASE"

uv run supportops run-one --task "$TASK" --agent "$AGENT"
test -f "runs/latest/episodes/$TASK/browser_trace.zip"
test -f "runs/latest/episodes/$TASK/browser_video.webm"

ASSERT_ARGS=(
  runs/latest
  --min-episodes 1
  --min-pass-rate "$MIN_PASS_RATE"
  --require-agent "$AGENT"
  --require-episode-artifacts
  --require-browser-artifacts
)
if [[ "$AGENT" == "react-browser" ]]; then
  ASSERT_ARGS+=(--require-model-calls)
fi
uv run supportops assert-run "${ASSERT_ARGS[@]}"
uv run supportops report runs/latest
echo "Browser task run written to runs/latest"
