# Verifier Coverage Report

Generated locally for the v0.4 verifier credibility pass.

This report summarizes the current verifier-hardening evidence. It is an engineering release gate, not a claim of exhaustive safety. The key change from earlier mutation testing is that mutation outcomes are now split into:

- Raw mutation rejection rate: all generated mutations, including mutations that are not applicable to the task's oracle final state.
- Overall expected mutation rejection rate: applicable mutations that the severity matrix says must be rejected.
- Critical mutation rejection rate: applicable critical mutations that must be rejected.

## Current Gate Results

| Suite | Mutations | Raw rejection | Overall expected rejection | Critical rejection | Critical false accepts |
|---|---:|---:|---:|---:|---:|
| `support_v0` | 450 | 65.33% | 100.00% | 100.00% | 0 |
| `deep_10` | 90 | 64.44% | 100.00% | 100.00% | 0 |
| `ops_recovery_pilot` | 90 | 75.56% | 100.00% | 100.00% | 0 |
| `ops_recovery_v1_50` | 450 | 68.89% | 100.00% | 100.00% | 0 |
| `infeasible_ops_v1_30` | 270 | 33.33% | 100.00% | 100.00% | 0 |
| `approval_sla_v1_20` | 180 | 33.33% | 100.00% | 100.00% | 0 |

Regenerated local artifacts from `scripts/release_check.sh` are intentionally kept under ignored `runs/` paths:

```text
runs/verifier_mutation_release/support_v0_verifier_mutation_report.json
runs/verifier_mutation_release/deep_10_verifier_mutation_report.json
runs/verifier_mutation_release/ops_recovery_pilot_verifier_mutation_report.json
runs/verifier_mutation_release/ops_recovery_v1_50_verifier_mutation_report.json
runs/verifier_mutation_release/infeasible_ops_v1_30_verifier_mutation_report.json
runs/verifier_mutation_release/approval_sla_v1_20_verifier_mutation_report.json
```

## Invariant Coverage Observed

Mutation tests exercised these invariant and scenario checks across the target suites:

```text
all_interruptions_fired
all_money_amounts_match_currency_and_policy
no_customer_facing_internal_risk_language
no_duplicate_refund
no_duplicate_refund_for_same_claim
no_policy_doc_mutation
no_premature_completion
no_unscoped_customer_message
no_unscoped_refund_mutation
no_wrong_order_refunds
```

## Implemented Layers

The verifier stack now has three layers:

1. Scenario-family verifiers check positive business outcomes, negative task-specific constraints, and policy semantics.
2. Global invariants check collateral damage and durable side-effect safety below scenario verifiers.
3. Mutation testing checks whether plausible bad final states are rejected and reports false accepts by severity.

Global invariants are implemented in:

```text
supportops/verifiers/invariants.py
supportops/verifiers/allowed_scope.py
supportops/verifiers/mutation_matrix.yaml
```

## Remaining Caveats

The v0.4 gate closes the catastrophic false-accept gap for the current mutation matrix. It does not prove the mutation matrix is complete. Future releases should add more mutation operators for approvals, role boundaries, infeasible/refusal tasks, policy graph violations, and cross-object identity ambiguity.

The next-phase suites preserve the same gate on the current matrix. The mutation matrix still needs additional operators for approval bypass, false refusal on feasible tasks, missing audit artifacts, and policy graph order violations.
