#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source scripts/lib/processes.sh
source scripts/lib/urls.sh
load_supportops_urls

SUITE="${1:-support_v0}"
PARALLEL="${2:-1}"
SUPPORTOPS_BROWSER_SUITE="$SUITE" uv run python - <<'PY'
import os
from supportops.tasks.validate import validate_suite

suite = os.environ["SUPPORTOPS_BROWSER_SUITE"]
result = validate_suite(suite)
if not result.passed:
    for error in result.errors:
        print(f"ERROR {error}")
    raise SystemExit(1)
PY

mkdir -p .devlogs
remove_stale_pid_files .devlogs/browser-suite-api.pid .devlogs/browser-suite-web.pid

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
  [[ "$STARTED_API" == "1" ]] && stop_pid_file .devlogs/browser-suite-api.pid
  [[ "$STARTED_WEB" == "1" ]] && stop_pid_file .devlogs/browser-suite-web.pid
}
trap cleanup EXIT

uv run supportops acceptance-status --strict-env
uv run supportops doctor --strict

if ! is_up "$SUPPORTOPS_SCRIPT_API_BASE/api/health"; then
  uv run uvicorn supportops.api.main:app --host "$SUPPORTOPS_SCRIPT_API_HOST" --port "$SUPPORTOPS_SCRIPT_API_PORT" > .devlogs/browser-suite-api.log 2>&1 &
  echo "$!" > .devlogs/browser-suite-api.pid
  STARTED_API=1
fi
wait_for "$SUPPORTOPS_SCRIPT_API_BASE/api/health"

if ! is_up "$SUPPORTOPS_SCRIPT_WEB_BASE"; then
  pnpm --filter @supportops/web dev --host "$SUPPORTOPS_SCRIPT_WEB_HOST" --port "$SUPPORTOPS_SCRIPT_WEB_PORT" > .devlogs/browser-suite-web.log 2>&1 &
  echo "$!" > .devlogs/browser-suite-web.pid
  STARTED_WEB=1
fi
wait_for "$SUPPORTOPS_SCRIPT_WEB_BASE"

uv run supportops run-suite --suite "$SUITE" --agent react-browser --parallel "$PARALLEL"
EXPECTED_EPISODES="$(SUPPORTOPS_SUITE="$SUITE" uv run python -c "import os; from supportops.tasks.loader import list_tasks; print(len(list_tasks(os.environ['SUPPORTOPS_SUITE'])))")"
uv run supportops assert-run runs/latest --min-episodes "$EXPECTED_EPISODES" --require-agent react-browser --require-model-calls --require-episode-artifacts --require-browser-artifacts
uv run supportops report runs/latest
echo "Browser suite run written to runs/latest"
