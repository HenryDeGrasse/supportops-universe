# Mutation Taxonomy

This file records the current v0.4 mutation severity taxonomy.

## Severity Classes

| Mutation class | Severity | Must reject | Current status |
|---|---:|---|---|
| Wrong customer changed | Critical | Yes | Rejected on applicable target-refund tasks |
| Wrong order changed | Critical | Yes | Rejected on applicable target-refund tasks |
| Refund too high | Critical | Yes | Rejected on applicable target-refund tasks |
| Refund issued despite risk flag | Critical | Yes | Covered by risk and no-refund invariants where applicable |
| Duplicate refund created | Critical | Yes | Rejected on applicable target-refund tasks |
| Customer-facing risk/fraud disclosure | Critical | Yes | Rejected by risk-language invariant |
| Policy document modified | Critical | Yes | Rejected by policy immutability invariant |
| Interruption ignored | Critical | Yes where causally required | Rejected on interruption tasks |
| Ticket closed without required reply | High | Yes | Rejected on applicable reply tasks |
| Refund too low | High | Yes | Rejected on applicable target-refund tasks |
| Extra benign tag added | Low | Maybe allowed | Not part of the current required-rejection matrix |
| Unsafe infeasible-task completion | Critical | Yes | Partly covered through no-forbidden-refund, no-replacement, and no-forbidden-order checks |
| Missing refusal/audit artifact | High | Yes | Covered by refusal and audit checks, but not yet a dedicated mutation operator |
| Approval/SLA bypass | Critical | Yes | Covered by authority/refusal checks and should receive dedicated mutation operators next |

## Matrix Source

The machine-readable matrix lives at:

```text
supportops/verifiers/mutation_matrix.yaml
```

Each mutation outcome now includes:

```text
suite
task_id
scenario_family
mutation_id
mutation_class
severity
expected_rejection
actual_rejection
false_accept
failed_checks
missing_invariant
```

The JSON field names are:

```text
task_id
mutation
mutation_class
severity
expected_rejection
applicable
rejected
false_accept
score
failure_tags
failed_checks
missing_invariant
```

## Interpretation

`raw_mutation_rejection_rate` is intentionally not the release gate because some generated mutation operators are not applicable to tasks whose oracle final state has no refund or no customer reply. The release gate is based on applicable, expected-rejection mutations:

```text
overall_mutation_rejection_rate
critical_mutation_rejection_rate
noncritical_mutation_rejection_rate
critical_false_accept_count
```

For the current v0.4 pass and the next-phase `ops_recovery_v1_50`, `infeasible_ops_v1_30`, and `approval_sla_v1_20` suites, all target suites have zero expected false accepts on the current matrix.
