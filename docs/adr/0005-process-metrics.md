# ADR 0005: Process Metrics

## Context

Some tasks require evidence that agents inspected the right systems before acting.

## Decision

Measure required app coverage, browser action depth, interruption observation, recovery metrics, and policy graph coverage separately from final state.

## Alternatives Considered

- Final-state-only scoring.
- Prompting agents with full process checklists.

## Consequences

Process failures are visible. Process guidance must be separated from hidden scoring.

## Failure Modes

Overly prescriptive process metrics can reward scripted navigation over autonomy.

## Revisit Criteria

Revisit when adding human calibration or externally submitted agents.

