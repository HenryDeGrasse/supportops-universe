#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

MODE="${1:-smoke}"
TARGET="${2:-refund_easy_001}"
SMOKE_TASK="${3:-refund_easy_001}"

case "$MODE" in
  smoke|suite|all)
    ;;
  *)
    echo "Usage: scripts/final_acceptance.sh [smoke TASK_ID|suite SUITE_NAME|all SUITE_NAME [SMOKE_TASK_ID]]" >&2
    exit 2
    ;;
esac

case "$MODE" in
  smoke)
    SUPPORTOPS_ACCEPTANCE_TASK="$TARGET" uv run python - <<'PY'
import os
from supportops.tasks.loader import get_task

task_id = os.environ["SUPPORTOPS_ACCEPTANCE_TASK"]
try:
    get_task(task_id)
except FileNotFoundError as exc:
    raise SystemExit(f"ERROR {exc}") from exc
PY
    ;;
  suite)
    SUPPORTOPS_ACCEPTANCE_SUITE="$TARGET" uv run python - <<'PY'
import os
from supportops.tasks.validate import validate_suite

suite = os.environ["SUPPORTOPS_ACCEPTANCE_SUITE"]
result = validate_suite(suite)
if not result.passed:
    for error in result.errors:
        print(f"ERROR {error}")
    raise SystemExit(1)
PY
    ;;
  all)
    SUPPORTOPS_ACCEPTANCE_TASK="$SMOKE_TASK" uv run python - <<'PY'
import os
from supportops.tasks.loader import get_task

task_id = os.environ["SUPPORTOPS_ACCEPTANCE_TASK"]
try:
    get_task(task_id)
except FileNotFoundError as exc:
    raise SystemExit(f"ERROR {exc}") from exc
PY
    SUPPORTOPS_ACCEPTANCE_SUITE="$TARGET" uv run python - <<'PY'
import os
from supportops.tasks.validate import validate_suite

suite = os.environ["SUPPORTOPS_ACCEPTANCE_SUITE"]
result = validate_suite(suite)
if not result.passed:
    for error in result.errors:
        print(f"ERROR {error}")
    raise SystemExit(1)
PY
    ;;
esac

uv run python - <<'PY'
from supportops.cli import build_env_file_status

status = build_env_file_status()
if not status["exists"]:
    raise SystemExit("ERROR .env is missing. Create it from .env.example before final acceptance.")
if not status["expected_keys_present"]:
    missing = ", ".join(status["missing_keys"])
    raise SystemExit(f"ERROR .env is missing expected key(s): {missing}")
PY

if [[ "$MODE" == "all" && "${SUPPORTOPS_REQUIRE_DOCKER:-0}" == "1" ]]; then
  if ! uv run supportops acceptance-status --strict-docker >/dev/null 2>&1; then
    echo "Docker daemon not ready, and SUPPORTOPS_REQUIRE_DOCKER=1 was set." >&2
    echo "Start Docker Desktop or OrbStack, then rerun: SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all support_v0" >&2
    exit 1
  fi
fi

if ! uv run supportops doctor --strict; then
  echo "Final acceptance preflight failed." >&2
  if [[ -f .env ]]; then
    echo "Fill OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY in .env, then rerun: scripts/final_acceptance.sh smoke refund_easy_001" >&2
  else
    echo "Create .env from .env.example, then rerun: scripts/final_acceptance.sh smoke refund_easy_001" >&2
  fi
  echo "Install missing local dependencies, if any, with: scripts/bootstrap.sh" >&2
  exit 1
fi

scripts/check.sh

if ! uv run python -c "from supportops.config import has_openai_api_key; raise SystemExit(0 if has_openai_api_key() else 1)"; then
  echo "Missing OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY in environment or .env." >&2
  if [[ -f .env ]]; then
    echo "Fill OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY in .env, then rerun: scripts/final_acceptance.sh smoke refund_easy_001" >&2
  else
    echo "Create .env from .env.example, then rerun: scripts/final_acceptance.sh smoke refund_easy_001" >&2
  fi
  echo "For the full keyed browser benchmark: scripts/final_acceptance.sh suite support_v0" >&2
  exit 1
fi

case "$MODE" in
  smoke)
    scripts/run_browser_eval.sh "$TARGET"
    ;;
  suite)
    scripts/run_browser_suite.sh "$TARGET"
    ;;
  all)
    scripts/run_browser_eval.sh "$SMOKE_TASK"
    scripts/run_browser_suite.sh "$TARGET"
    if uv run supportops acceptance-status --strict-docker >/dev/null 2>&1; then
      scripts/run_docker_smoke.sh
    else
      echo "Docker daemon not ready; skipped Docker smoke." >&2
      echo "Start Docker Desktop or OrbStack, then run: scripts/run_docker_smoke.sh" >&2
    fi
    ;;
esac

echo "Final acceptance complete."
