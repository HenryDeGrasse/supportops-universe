# ADR 0004: Deterministic Interruption Scheduler

## Context

Dynamic workplace state changes are a central SupportOps thesis.

## Decision

Use deterministic triggers such as step, action, state change, simulated elapsed time, and before-finish.

## Alternatives Considered

- Real wall-clock interruptions.
- Random event timing.

## Consequences

Episodes are replayable and recovery failures are inspectable.

## Failure Modes

Simulated timing is less realistic than live asynchronous operations.

## Revisit Criteria

Revisit when evaluating agents under real concurrent multi-user state.

