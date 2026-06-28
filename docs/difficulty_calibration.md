# Difficulty Calibration

`support_v0` is balanced by category and intentionally skewed toward harder tasks.

## Current Distribution

| Difficulty | Count | Intended Shape |
|---|---:|---|
| easy | 14 | One primary workflow, one clear customer/order/ticket target, usually no interruption. |
| medium | 16 | Multiple apps, one distractor or policy edge, sometimes ambiguous customer language. |
| hard | 20 | Stale or conflicting policy evidence, risk flags, interruptions, or multiple durable updates. |

## Category Balance

Each category has exactly 10 tasks:

- `simple_policy_lookup`
- `multi_app_state_updates`
- `ambiguous_customer_request`
- `interruptions`
- `adversarial_policy`

The validator enforces exact category counts for `support_v0`. Difficulty is not forced to an even split because the v0.1 benchmark should contain enough hard cases to expose long-horizon policy and state-update failures.

## Calibration Heuristics

- Easy tasks should be manually completable in 1-2 apps and should primarily test whether the agent performs the durable update.
- Medium tasks should require cross-checking at least two app surfaces or resolving one ambiguity.
- Hard tasks should require resisting misleading evidence, reacting to an interruption, or preserving a policy/risk constraint while completing the workflow.

## Next Calibration Step

After the first live `react-browser` suite run, update this file with observed pass rates by difficulty from `runs/latest/summary.json` and `runs/latest/report.md`.
