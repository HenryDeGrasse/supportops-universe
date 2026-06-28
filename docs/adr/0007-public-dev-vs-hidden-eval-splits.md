# ADR 0007: Public/Dev Vs Hidden/Eval Splits

## Context

Agent builders need development tasks, but benchmark credibility requires held-out evaluation.

## Decision

Maintain public/dev and hidden/eval suite manifests with stable hashes in run artifacts.

## Alternatives Considered

- One fully public suite.
- Fully private tasks.

## Consequences

The repo can support local development while preserving a path toward held-out evaluation.

## Failure Modes

In a local-only repo, hidden splits are not the same as a hosted private evaluation service.

## Revisit Criteria

Revisit when creating a public leaderboard or externally hosted eval.

