# ADR 0003: Browser And Tool Agent Interfaces

## Context

SupportOps should separate UI-navigation difficulty from business-reasoning difficulty.

## Decision

Support browser agents, direct state oracles, and tool/API oracles.

## Alternatives Considered

- Browser-only evaluation.
- Tool-only evaluation.

## Consequences

The benchmark can compare browser-only, tool-only, and hybrid-style access. Baseline scaffolding must remain separate from benchmark definitions.

## Failure Modes

Process-guided browser baselines can be overclaimed if not documented as scaffolding.

## Revisit Criteria

Revisit when BrowserGym/MCP integrations become externally maintained compatibility layers.

