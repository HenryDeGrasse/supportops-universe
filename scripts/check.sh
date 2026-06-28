#!/usr/bin/env bash
set -euo pipefail

source scripts/lib/processes.sh
remove_stale_pid_files .devlogs/*.pid

uv sync
pnpm install
if [[ ! -f .env && -f .env.example ]]; then
  cp .env.example .env
  echo "Created .env from .env.example for local check preflight."
fi
find scripts -maxdepth 2 -type f -name '*.sh' -print0 | xargs -0 -n1 bash -n
uv run python - <<'PY'
from pathlib import Path
import yaml

for path in sorted(Path(".github/workflows").glob("*.y*ml")):
    yaml.safe_load(path.read_text())
    print(f"PASS workflow yaml: {path}")
PY
uv run ruff check .
uv run mypy supportops
uv run pytest
TMP_DB="$(mktemp -t supportops-alembic.XXXXXX).db"
trap 'rm -f "$TMP_DB"' EXIT
SUPPORTOPS_DATABASE_URL="sqlite:///$TMP_DB" uv run alembic upgrade head
uv run supportops validate-suite --suite support_v0
uv run supportops validate-suite --suite smoke_5
uv run supportops validate-suite --suite pilot_15
uv run supportops validate-suite --suite deep_10
uv run supportops acceptance-status --include-docker --json >/tmp/supportops-acceptance-status.json
uv run python - <<'PY'
import json
from pathlib import Path

status = json.loads(Path("/tmp/supportops-acceptance-status.json").read_text())
if status.get("ready_for_local_check") is not True:
    raise SystemExit(f"Expected ready_for_local_check=true, got {status!r}")
local_checks = status.get("local_checks", {})
for key in (
    "support_v0_tasks",
    "support_v0_valid",
    "smoke_5_tasks",
    "smoke_5_valid",
    "pilot_15_tasks",
    "pilot_15_valid",
    "deep_10_tasks",
    "deep_10_valid",
):
    if local_checks.get(key) is not True:
        raise SystemExit(f"Expected local check {key}=true, got {local_checks!r}")
return_commands = set(status.get("return_commands", []))
required_commands = {
    "scripts/check.sh",
    "scripts/final_acceptance.sh smoke refund_easy_001",
    "scripts/final_acceptance.sh suite support_v0",
    "scripts/final_acceptance.sh all support_v0",
}
missing = sorted(required_commands - return_commands)
if missing:
    raise SystemExit(f"acceptance-status missing return commands: {missing}")
print("PASS acceptance-status local readiness")
PY
rm -rf dist
uv build --wheel >/tmp/supportops-wheel-build.txt
uv run python - <<'PY'
from pathlib import Path
import zipfile

wheel = next(Path("dist").glob("*.whl"))
required = [
    "supportops/tasks/specs/refund_easy_001.yaml",
    "supportops/tasks/suites/support_v0.yaml",
    "supportops/migrations/versions/0001_create_kv_store.py",
    "supportops/seeds/scenarios/escalation.py",
]
with zipfile.ZipFile(wheel) as zf:
    names = set(zf.namelist())
missing = [name for name in required if name not in names]
if missing:
    raise SystemExit(f"Wheel is missing required package data: {missing}")
task_specs = [name for name in names if name.startswith("supportops/tasks/specs/") and name.endswith(".yaml")]
expected_task_specs = len(list(Path("supportops/tasks/specs").glob("*.yaml")))
if len(task_specs) != expected_task_specs:
    raise SystemExit(
        f"Wheel must include {expected_task_specs} task specs, found {len(task_specs)}"
    )
expected_suites = {path.name for path in Path("supportops/tasks/suites").glob("*.yaml")}
missing_suites = sorted(
    suite for suite in expected_suites if f"supportops/tasks/suites/{suite}" not in names
)
if missing_suites:
    raise SystemExit(f"Wheel is missing suite manifests: {missing_suites}")
print(f"PASS wheel package data: {wheel}")
PY
WHEEL="$(find dist -name '*.whl' -maxdepth 1 -print -quit)"
WHEEL_INSTALL_DIR="$(mktemp -d -t supportops-wheel-install.XXXXXX)"
uv venv "$WHEEL_INSTALL_DIR/venv" >/tmp/supportops-wheel-venv.txt
uv pip install --python "$WHEEL_INSTALL_DIR/venv/bin/python" "$WHEEL" >/tmp/supportops-wheel-install.txt
(
  cd "$WHEEL_INSTALL_DIR"
  "$WHEEL_INSTALL_DIR/venv/bin/supportops" validate-suite --suite smoke_5 >/tmp/supportops-wheel-smoke-suite.txt
  "$WHEEL_INSTALL_DIR/venv/bin/python" - <<'PY'
from supportops.tasks.loader import list_tasks
from supportops.tasks.validate import validate_suite

if len(list_tasks("support_v0")) != 50:
    raise SystemExit("Installed wheel must load 50 support_v0 task specs")
if not validate_suite("support_v0").passed:
    raise SystemExit("Installed wheel support_v0 suite must validate")
if len(list_tasks("deep_10")) != 10:
    raise SystemExit("Installed wheel must load 10 deep_10 task specs")
if not validate_suite("deep_10").passed:
    raise SystemExit("Installed wheel deep_10 suite must validate")
print("PASS installed wheel suite loading")
PY
)
rm -rf "$WHEEL_INSTALL_DIR"
docker compose config >/tmp/supportops-compose-config.yaml
pnpm --filter @supportops/web build
uv run supportops run-suite --suite support_v0 --agent null >/tmp/supportops-null.txt
uv run supportops report runs/latest >/tmp/supportops-null-report.md
uv run supportops run-suite --suite support_v0 --agent oracle-tool >/tmp/supportops-oracle-tool.txt
uv run supportops report runs/latest >/tmp/supportops-oracle-tool-report.md
uv run supportops run-suite --suite deep_10 --agent oracle-tool >/tmp/supportops-deep-oracle-tool.txt
uv run supportops report runs/latest >/tmp/supportops-deep-oracle-tool-report.md
scripts/run_browser_smoke.sh refund_easy_001 >/tmp/supportops-browser-smoke.txt
scripts/prepare_demo.sh refund_easy_001 >/tmp/supportops-demo.txt

echo "SupportOps check complete."
echo "Null baseline:"
cat /tmp/supportops-null-report.md
echo "Oracle-tool baseline:"
cat /tmp/supportops-oracle-tool-report.md
echo "Deep oracle-tool baseline:"
cat /tmp/supportops-deep-oracle-tool-report.md
echo "Browser smoke baseline:"
cat /tmp/supportops-browser-smoke.txt
echo "Demo package:"
cat /tmp/supportops-demo.txt
