# Reproducibility

SupportOps is designed for local deterministic replay.

Important provenance fields:

- `benchmark_version`
- `software_version`
- `git_commit`
- `suite_manifest_hash`
- `task_spec_hash`
- `seed_hash`
- `initial_state_hash`
- `verifier_hash`
- `policy_graph_hash`
- `agent_config_hash`
- `prompt_hash`
- `model_id`
- `temperature`
- `max_steps`
- `tool_browser_mode`
- timestamp fields in trace events

Run:

```bash
uv run supportops replay-determinism --suite smoke_5 --runs 3
uv run supportops run-suite --suite smoke_5 --agent oracle-tool
uv run supportops validate-artifacts runs/latest
```

Determinism replay compares repeated oracle-tool runs for matching task specs, initial states, final durable states, verifier results, and metrics with volatile wall-clock fields removed.

Browser/model runs are not treated as deterministic unless the model, prompt, runtime, and credentials are fixed and separately documented.

