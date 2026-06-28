# Verifier Contracts

Scenario-family verifiers must document their measurement contract.

Each contract should specify:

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

Machine-readable stubs live in `supportops/contracts/verifier_contracts.yaml`.

Verifier success requires:

```text
scenario verifier pass
global invariants pass
allowed mutation scope pass
temporal requirements pass, where declared
```

Verifier contracts are measurement definitions, not agent prompt hints.

