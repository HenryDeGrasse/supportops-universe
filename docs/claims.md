# Claims Ledger

This file records what SupportOps Universe currently claims, what evidence supports each claim, and what would limit or falsify it. Claims here are local research-preview claims, not public leaderboard claims.

## Claim: SupportOps Evaluates Durable State-Changing Support Operations

Evidence:

- Hidden verifiers inspect final `WorldState`, not final answer text.
- `oracle-tool` passes stable suites while `null` fails them.
- Run artifacts include initial state, final state, state diff, verifier output, metrics, traces, and reports.
- `docs/benchmark_card.md` and `docs/technical_report.md` describe state-based evaluation and side-effect checks.

Counterevidence / limitations:

- The world is compact and commerce-support focused.
- Local validation is not external benchmark validation.
- Verifiers are strong against the current mutation matrix but not exhaustive against all possible bad states.

Required artifacts:

- `runs/<id>/initial_state.json`
- `runs/<id>/final_state.json`
- `runs/<id>/state_diff.json`
- `runs/<id>/verifier.json`
- `runs/<id>/metrics.json`
- `runs/<id>/report.md`

Commands to reproduce:

```bash
uv run supportops run-suite --suite smoke_5 --agent oracle-tool
uv run supportops validate-artifacts runs/latest
```

## Claim: Verifier Credibility Is Actively Tested

Evidence:

- Mutation severity matrix: `supportops/verifiers/mutation_matrix.yaml`.
- Global invariants: `supportops/verifiers/invariants.py`.
- Allowed mutation scopes: `supportops/verifiers/allowed_scope.py`.
- Mutation reports split raw rejection, expected rejection, critical rejection, and false accepts.
- Current reports show zero critical false accepts on target suites.

Counterevidence / limitations:

- Mutation operators are not exhaustive.
- Approval, policy-graph, and identity-ambiguity operators should continue expanding.

Required artifacts:

- `runs/verifier_mutation_next/*_verifier_mutation_report.json`
- `reports/verifier_coverage.md`
- `reports/mutation_taxonomy.md`

Commands to reproduce:

```bash
uv run supportops verifier-mutation-test --suite support_v0 --output-dir runs/verifier_mutation_next
```

## Claim: SupportOps Is Reproducible Locally

Evidence:

- Suite manifests and task specs are local YAML files.
- Run config and episode hash artifacts include manifest, task, seed, state, verifier, policy-graph, benchmark, software, and git metadata.
- Determinism replay compares repeated oracle-tool runs.

Counterevidence / limitations:

- Browser/model runs may vary by model, credentials, and runtime.
- Wall-clock timestamps and latency are intentionally treated as volatile fields.

Required artifacts:

- `runs/<id>/config.json`
- `runs/<id>/episodes/<task_id>/hashes.json`
- `runs/determinism/*_determinism.json`

Commands to reproduce:

```bash
uv run supportops replay-determinism --suite smoke_5 --runs 3
```

## Claim: SupportOps Is SOTA-Grade Only In A Narrow Category

Evidence:

- The project combines deterministic state, hidden verifiers, global invariants, mutation testing, interruption/recovery metrics, policy graph metrics, refusal/approval suites, BrowserGym/MCP adapter surfaces, and inspectable artifacts.

Counterevidence / limitations:

- It is not the largest benchmark.
- It is not a hosted public leaderboard.
- It is not a complete enterprise simulator.
- Human calibration protocol exists, but real human results have not been collected.

Required artifacts:

- `docs/limitations.md`
- `docs/benchmark_card.md`
- `docs/results.md`

Commands to reproduce:

```bash
scripts/release_check.sh
```

