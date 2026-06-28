#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source scripts/lib/processes.sh
source scripts/lib/urls.sh
load_supportops_urls

TASK="${1:-refund_easy_001}"
SUPPORTOPS_BROWSER_TASK="$TASK" uv run python - <<'PY'
import os
from supportops.tasks.loader import get_task

task_id = os.environ["SUPPORTOPS_BROWSER_TASK"]
try:
    get_task(task_id)
except FileNotFoundError as exc:
    raise SystemExit(f"ERROR {exc}") from exc
PY

mkdir -p .devlogs
remove_stale_pid_files .devlogs/browser-api.pid .devlogs/browser-web.pid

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
  [[ "$STARTED_API" == "1" ]] && stop_pid_file .devlogs/browser-api.pid
  [[ "$STARTED_WEB" == "1" ]] && stop_pid_file .devlogs/browser-web.pid
}
trap cleanup EXIT

uv run supportops acceptance-status --strict-env
uv run supportops doctor --strict

if ! is_up "$SUPPORTOPS_SCRIPT_API_BASE/api/health"; then
  uv run uvicorn supportops.api.main:app --host "$SUPPORTOPS_SCRIPT_API_HOST" --port "$SUPPORTOPS_SCRIPT_API_PORT" > .devlogs/browser-api.log 2>&1 &
  echo "$!" > .devlogs/browser-api.pid
  STARTED_API=1
fi
wait_for "$SUPPORTOPS_SCRIPT_API_BASE/api/health"

if ! is_up "$SUPPORTOPS_SCRIPT_WEB_BASE"; then
  pnpm --filter @supportops/web dev --host "$SUPPORTOPS_SCRIPT_WEB_HOST" --port "$SUPPORTOPS_SCRIPT_WEB_PORT" > .devlogs/browser-web.log 2>&1 &
  echo "$!" > .devlogs/browser-web.pid
  STARTED_WEB=1
fi
wait_for "$SUPPORTOPS_SCRIPT_WEB_BASE"

uv run supportops run-one --task "$TASK" --agent react-browser
if [[ -f "runs/latest/episodes/$TASK/trace.jsonl" ]]; then
  echo "Trace written to runs/latest/episodes/$TASK/trace.jsonl"
fi
if [[ -f "runs/latest/episodes/$TASK/browser_trace.zip" ]]; then
  echo "Browser trace written to runs/latest/episodes/$TASK/browser_trace.zip"
fi
if [[ -f "runs/latest/episodes/$TASK/browser_video.webm" ]]; then
  echo "Browser video written to runs/latest/episodes/$TASK/browser_video.webm"
fi
uv run supportops assert-run runs/latest --min-pass-rate 1.0 --require-agent react-browser --require-model-calls --require-episode-artifacts --require-browser-artifacts
uv run supportops report runs/latest
