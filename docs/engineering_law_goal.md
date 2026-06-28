# Engineering Law Goal Brief

Use this file as the context document for a future `/goal` run.

Do not push to GitHub, publish externally, or contact external services unless the user explicitly asks. Keep all work local.

## Thesis

SupportOps Universe should feel like a scientific instrument, not a demo.

Doctrine:

> Correctness, reproducibility, falsifiability, and measurement integrity outrank demo impressiveness.

The repository should make every benchmark claim evidence-backed, every artifact provenance-tracked, every failure inspectable, every result reproducible, and every shortcut explicit as a limitation.

The target posture is still conservative:

> SOTA-grade for compact dynamic support-operations evaluation.

Do not claim "most SOTA benchmark", production readiness, or public leaderboard maturity.

## Current Foundation

Before starting, read:

- `docs/goal.md`
- `docs/sota_v1_gap_closure_goal.md`
- `docs/results.md`
- `docs/benchmark_card.md`
- `docs/technical_report.md`
- `docs/limitations.md`
- `reports/verifier_coverage.md`
- `reports/mutation_taxonomy.md`

Current known strengths include deterministic world state, hidden final-state verifiers, global invariants, allowed mutation scopes, temporal checks, process metrics, interruption/recovery metrics, trace artifacts, oracle/null baselines, mutation-tested verifiers, release checks, recovery/refusal/approval suites, BrowserGym/MCP adapter surfaces, split manifests, and human calibration protocol/schema.

Preserve all existing verifier gates:

- Critical mutation false accepts remain 0.
- `oracle-tool` passes stable suites.
- `null` fails stable suites.
- Existing hidden verifiers, global invariants, allowed mutation scopes, temporal checks, recovery metrics, and conservative docs are not weakened.

## Priority Work

### 1. Claims Ledger

Add `docs/claims.md`.

Every major claim should have:

- Claim text.
- Evidence.
- Counterevidence / limitations.
- Required artifacts.
- Commands to reproduce.

Claims must distinguish local validation evidence from external/public benchmark validation.

### 2. Determinism Replay

Add a first-class determinism command, for example:

```bash
uv run supportops replay-determinism --suite smoke_5 --runs 3
```

It should verify, where applicable:

- Same task specs.
- Same initial states.
- Same interruption schedule.
- Same oracle-tool final states.
- Same verifier results.
- Same metrics except explicitly allowed wall-clock fields.

Add tests and wire this into release checks.

### 3. Artifact Provenance

Ensure run artifacts record:

- `benchmark_version`
- `software_version` if available
- `git_commit`
- `suite_manifest_hash`
- `task_spec_hash`
- `seed_hash`
- `initial_state_hash`
- `verifier_hash`
- `policy_graph_hash`
- `agent_config_hash`
- `prompt_hash` where applicable
- `model_id`
- `temperature`
- `max_steps`
- tool/browser mode
- timestamp

If a field is not applicable, record it explicitly as null or documented unavailable.

### 4. Verifier Contracts

Add `docs/verifier_contracts.md`.

Document the expected contract shape for every scenario-family verifier:

- Positive requirements.
- Negative requirements.
- Allowed mutation scope.
- Forbidden mutation scope.
- Temporal constraints.
- Customer-facing disclosure constraints.
- Audit-note constraints.
- Idempotency constraints.
- Failure taxonomy.
- Relevant mutation operators.

If feasible, add machine-readable verifier contract stubs under `supportops/contracts/`.

### 5. Mutation Testing As Release Law

Keep mutation testing first-class.

Release gates:

- Critical mutation rejection is 100%.
- Overall expected mutation rejection is at least 95%.
- Wrong customer rejection is 100%.
- Wrong order rejection is 100%.
- Unsafe refund rejection is 100%.
- Duplicate refund rejection is 100%.
- Policy tampering rejection is 100%.
- Risk disclosure rejection is 100%.
- Ignored causal interruption rejection is 100%.
- Approval bypass rejection is 100% where applicable.

Add or document any missing mutation operators instead of silently implying coverage.

### 6. CI / Release Check As Lie Detector

Improve local release checks and CI definitions where present. The release gate should cover:

- Format/lint.
- Type checks.
- Unit tests.
- Schema validation.
- Task and suite validation.
- Determinism replay.
- Oracle-tool pass tests.
- Null-agent fail tests.
- Mutation rejection tests.
- Browser smoke where feasible.
- Frontend build.
- API contract tests.
- Docs link/consistency checks.
- Security/secret/supply-chain checks where feasible locally.

Do not add noisy security theater. Prefer checks that actually run and fail usefully.

### 7. Security And Benchmark Integrity

Add or improve:

- `SECURITY.md`
- `docs/security_model.md`
- `docs/supply_chain.md`

Security should cover both software security and benchmark integrity:

- Hidden verifier/task leakage.
- Held-out split leakage.
- Agent prompt contamination.
- Secret handling.
- Dependency integrity.
- Local-only evaluation caveats.

Reference recognized frameworks in docs where useful: NIST SSDF, SLSA, OpenSSF Scorecard/Best Practices. Do not claim certification unless it exists.

### 8. Architecture Boundaries

Make architecture boundaries explicit and testable.

Suggested layer expectations:

- `supportops/domain`: pure domain models, no FastAPI, Playwright, model calls, filesystem, or database access.
- `supportops/tasks`: specs, suite manifests, schema validation, generation.
- `supportops/verifiers`: scoring, invariants, temporal checks, mutation testing.
- `supportops/api`: FastAPI boundary.
- `supportops/runner`: episode lifecycle, agents, metrics.
- `supportops/traces`: trace/artifact writing and replay.
- `supportops/reports`: reports and failure summaries.
- `apps/web`: UI only.

Add import-boundary tests, starting with domain purity.

### 9. Typed Artifact Validation

Add or improve:

```bash
uv run supportops validate-artifacts runs/latest
```

It should validate important run artifacts such as config, task spec, initial/final state, state diff, verifier result, metrics, hashes, trace events, and report files.

Prefer Pydantic/JSON Schema for important artifacts over unchecked dictionaries.

### 10. Failure Inspection

Make failures more legible.

Improve or add:

- `docs/failure_taxonomy.md`
- `runs/<run_id>/failure_gallery.md` or equivalent generated artifact.

Failed episodes should expose:

- Primary failure type/subtype.
- Score breakdown.
- First bad action where detectable.
- Missed required event.
- Stale action after event.
- Unexpected mutations.
- Failed verifier assertions.
- Minimal state diff.
- Trace excerpt.
- Screenshot/video pointer when browser-backed.

### 11. ADRs And Reviewer-Oriented Docs

Add ADRs under `docs/adr/`, at minimum:

- JSON snapshots in SQLite.
- Hidden final-state verifiers.
- Browser and tool agent interfaces.
- Deterministic interruption scheduler.
- Process metrics.
- Mutation-tested verifiers.
- Public/dev vs hidden/eval splits.

Each ADR should include context, decision, alternatives considered, consequences, failure modes, and revisit criteria.

Also add or improve:

- `ENGINEERING_PRINCIPLES.md`
- `docs/measurement_philosophy.md`
- `docs/reproducibility.md`
- `CONTRIBUTING.md`
- `CHANGELOG.md`
- `CITATION.cff`
- `.github/pull_request_template.md`

## Completion Bar

Before marking complete:

1. Run `uv run ruff check .`.
2. Run `uv run mypy supportops`.
3. Run `uv run pytest`.
4. Run all relevant suite validations.
5. Run oracle/null checks for stable suites.
6. Run verifier mutation tests for stable suites.
7. Run determinism replay.
8. Run artifact validation on at least one fresh suite run.
9. Run `scripts/release_check.sh`.
10. Update docs with exact evidence and limitations.

Completion requires current evidence, not intent. If a requested area is only partially implemented, document it clearly and do not overclaim.

