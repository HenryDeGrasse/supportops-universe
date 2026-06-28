#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
source scripts/lib/processes.sh
source scripts/lib/urls.sh
load_supportops_urls

mkdir -p .devlogs
remove_stale_pid_files .devlogs/dev-api.pid .devlogs/dev-web.pid

STARTED_API=0
STARTED_WEB=0

cleanup() {
  [[ "$STARTED_API" == "1" ]] && stop_pid_file .devlogs/dev-api.pid
  [[ "$STARTED_WEB" == "1" ]] && stop_pid_file .devlogs/dev-web.pid
}
trap cleanup EXIT

uv run supportops seed --seed "${SUPPORTOPS_DEV_SEED:-42}"

uv run uvicorn supportops.api.main:app --host "$SUPPORTOPS_SCRIPT_API_HOST" --port "$SUPPORTOPS_SCRIPT_API_PORT" > .devlogs/dev-api.log 2>&1 &
echo "$!" > .devlogs/dev-api.pid
STARTED_API=1

pnpm --filter @supportops/web dev --host "$SUPPORTOPS_SCRIPT_WEB_HOST" --port "$SUPPORTOPS_SCRIPT_WEB_PORT" > .devlogs/dev-web.log 2>&1 &
echo "$!" > .devlogs/dev-web.pid
STARTED_WEB=1

echo "SupportOps API: $SUPPORTOPS_SCRIPT_API_BASE/api/health"
echo "SupportOps web: $SUPPORTOPS_SCRIPT_WEB_BASE/customers"
echo "Logs: .devlogs/dev-api.log and .devlogs/dev-web.log"
echo "Press Ctrl-C to stop both servers."

wait
