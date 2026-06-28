# Architecture

```mermaid
flowchart LR
  Task[Task YAML] --> Seed[Deterministic seed builder]
  Seed --> Store[(SQLite JSON snapshot)]
  Store --> API[FastAPI API]
  API --> Web[React/Vite apps]
  Web --> Browser[Playwright browser agent]
  API --> Tools[Tool/API agents]
  Browser --> Trace[Trace JSONL + screenshots + video]
  Tools --> Trace
  Store --> Verifier[Hidden state verifier]
  Trace --> Report[Markdown/CSV/JSON reports]
  Verifier --> Report
```

An episode starts from a task spec and deterministic seed, writes an initial `WorldState` snapshot, exposes it through local FastAPI routes and the Vite frontend, runs an agent through browser or tool mode, applies scheduled interruptions, then verifies the final state with hidden checks.

The benchmark avoids live external websites. Browser agents use Playwright Chromium against local routes. Tool agents use safe support operations against the same state model, which separates business-rule correctness from browser-navigation reliability.

Primary artifact flow:

- Task contract: `supportops/tasks/specs/*.yaml`
- Suite manifests: `supportops/tasks/suites/*.yaml`
- Seed state: `supportops/seeds/`
- UI/API state changes: `apps/web/` and `supportops/api/`
- Hidden scoring: `supportops/verifiers/`
- Episode artifacts: `runs/<timestamp>/episodes/<task_id>/`
- Reports: `runs/<timestamp>/report.md`, `summary.json`, `metrics.csv`, failure taxonomy files
