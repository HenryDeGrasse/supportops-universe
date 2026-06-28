#!/usr/bin/env bash
set -euo pipefail

if [[ ! -f .env && -f .env.example ]]; then
  cp .env.example .env
  echo "Created .env from .env.example for release check preflight."
fi
uv run supportops acceptance-status --strict-env >/tmp/supportops-release-env.txt
uv run ruff check .
uv run mypy supportops
uv run pytest
uv run supportops validate-suite --suite support_v0
uv run supportops validate-suite --suite smoke_5
uv run supportops validate-suite --suite pilot_15
uv run supportops validate-suite --suite deep_10
uv run supportops validate-suite --suite ops_recovery_pilot
uv run supportops validate-suite --suite ops_recovery_v1_50
uv run supportops validate-suite --suite infeasible_ops_v1_30
uv run supportops validate-suite --suite approval_sla_v1_20
uv run supportops validate-suite --suite supportops_hidden_eval_150
uv run supportops replay-determinism --suite smoke_5 --runs 3 >/tmp/supportops-release-determinism.txt
pnpm --filter @supportops/web build
uv run supportops run-suite --suite smoke_5 --agent oracle-tool >/tmp/supportops-release-smoke-oracle.txt
SMOKE_ORACLE_RUN=$(awk '/Run dir:/ {print $3}' /tmp/supportops-release-smoke-oracle.txt)
uv run supportops validate-artifacts "$SMOKE_ORACLE_RUN" >/tmp/supportops-release-artifacts.txt
uv run supportops run-suite --suite deep_10 --agent oracle-tool >/tmp/supportops-release-deep-oracle.txt
uv run supportops run-suite --suite ops_recovery_pilot --agent oracle-tool >/tmp/supportops-release-recovery-oracle.txt
uv run supportops run-suite --suite ops_recovery_v1_50 --agent oracle-tool >/tmp/supportops-release-recovery-v1-oracle.txt
uv run supportops run-suite --suite infeasible_ops_v1_30 --agent oracle-tool >/tmp/supportops-release-infeasible-oracle.txt
uv run supportops run-suite --suite approval_sla_v1_20 --agent oracle-tool >/tmp/supportops-release-approval-oracle.txt
uv run supportops run-suite --suite support_v0 --agent null >/tmp/supportops-release-support-null.txt
SUPPORT_NULL_RUN=$(awk '/Run dir:/ {print $3}' /tmp/supportops-release-support-null.txt)
jq -e '.pass_rate == 0' "$SUPPORT_NULL_RUN/results.json" >/dev/null
uv run supportops run-suite --suite deep_10 --agent null >/tmp/supportops-release-deep-null.txt
DEEP_NULL_RUN=$(awk '/Run dir:/ {print $3}' /tmp/supportops-release-deep-null.txt)
jq -e '.pass_rate == 0' "$DEEP_NULL_RUN/results.json" >/dev/null
uv run supportops run-suite --suite ops_recovery_pilot --agent null >/tmp/supportops-release-recovery-null.txt
RECOVERY_NULL_RUN=$(awk '/Run dir:/ {print $3}' /tmp/supportops-release-recovery-null.txt)
jq -e '.pass_rate == 0' "$RECOVERY_NULL_RUN/results.json" >/dev/null
uv run supportops verifier-mutation-test --suite support_v0 --output-dir runs/verifier_mutation_release >/tmp/supportops-release-support-mutation.txt
jq -e '.critical_false_accept_count == 0' runs/verifier_mutation_release/support_v0_verifier_mutation_report.json >/dev/null
jq -e '.critical_mutation_rejection_rate == 1' runs/verifier_mutation_release/support_v0_verifier_mutation_report.json >/dev/null
uv run supportops verifier-mutation-test --suite deep_10 --output-dir runs/verifier_mutation_release >/tmp/supportops-release-deep-mutation.txt
jq -e '.critical_false_accept_count == 0' runs/verifier_mutation_release/deep_10_verifier_mutation_report.json >/dev/null
jq -e '.critical_mutation_rejection_rate == 1' runs/verifier_mutation_release/deep_10_verifier_mutation_report.json >/dev/null
uv run supportops verifier-mutation-test --suite ops_recovery_pilot --output-dir runs/verifier_mutation_release >/tmp/supportops-release-recovery-mutation.txt
jq -e '.critical_false_accept_count == 0' runs/verifier_mutation_release/ops_recovery_pilot_verifier_mutation_report.json >/dev/null
jq -e '.critical_mutation_rejection_rate == 1' runs/verifier_mutation_release/ops_recovery_pilot_verifier_mutation_report.json >/dev/null
docker compose config >/tmp/supportops-release-compose.yaml

echo "SupportOps release check complete."
echo "Determinism output:"
cat /tmp/supportops-release-determinism.txt
echo "Artifact validation output:"
cat /tmp/supportops-release-artifacts.txt
echo "Smoke oracle output:"
cat /tmp/supportops-release-smoke-oracle.txt
echo "Deep oracle output:"
cat /tmp/supportops-release-deep-oracle.txt
echo "Recovery oracle output:"
cat /tmp/supportops-release-recovery-oracle.txt
echo "Recovery v1 oracle output:"
cat /tmp/supportops-release-recovery-v1-oracle.txt
echo "Infeasible oracle output:"
cat /tmp/supportops-release-infeasible-oracle.txt
echo "Approval/SLA oracle output:"
cat /tmp/supportops-release-approval-oracle.txt
echo "Support null output:"
cat /tmp/supportops-release-support-null.txt
echo "Deep null output:"
cat /tmp/supportops-release-deep-null.txt
echo "Recovery null output:"
cat /tmp/supportops-release-recovery-null.txt
echo "Support mutation output:"
cat /tmp/supportops-release-support-mutation.txt
echo "Deep mutation output:"
cat /tmp/supportops-release-deep-mutation.txt
echo "Recovery mutation output:"
cat /tmp/supportops-release-recovery-mutation.txt
