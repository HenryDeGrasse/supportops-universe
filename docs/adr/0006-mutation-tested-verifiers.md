# ADR 0006: Mutation-Tested Verifiers

## Context

Hidden verifiers are only credible if they reject plausible bad final states.

## Decision

Use a mutation severity matrix and mutation harness to test verifier rejection of critical and noncritical bad states.

## Alternatives Considered

- Relying on positive oracle tests only.
- Hand-reviewing verifiers without generated mutants.

## Consequences

Verifier weakness becomes measurable. Mutation coverage must be maintained as task families expand.

## Failure Modes

The mutation matrix can be incomplete and create false confidence.

## Revisit Criteria

Revisit whenever a new scenario family, authority rule, or policy graph constraint is added.

