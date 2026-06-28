# ADR 0002: Hidden Final-State Verifiers

## Context

Support work requires durable state changes, not just plausible final text.

## Decision

Evaluate tasks with hidden verifiers over final `WorldState`, global invariants, allowed mutation scopes, and temporal checks where declared.

## Alternatives Considered

- Text-only grading.
- Public expected-state fixtures.

## Consequences

Pass rates are tied to durable outcomes. Verifier quality becomes central measurement risk.

## Failure Modes

Weak verifiers can accept unsafe states. Hidden verifier leakage can contaminate agent behavior.

## Revisit Criteria

Revisit when adding external benchmark hosting or third-party submissions.

