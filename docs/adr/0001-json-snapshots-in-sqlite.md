# ADR 0001: JSON Snapshots In SQLite

## Context

SupportOps needs deterministic reset, state export, and inspectable diffs more than production database realism.

## Decision

Store world snapshots as JSON in a simple SQLite key/value store.

## Alternatives Considered

- Fully normalized relational schema.
- In-memory-only state.

## Consequences

Snapshot export and replay are simple. Relational constraints are weaker than a production system.

## Failure Modes

Business invariants can live only in code unless explicitly checked.

## Revisit Criteria

Revisit when concurrent workflows or SQL-style verification become central research claims.

