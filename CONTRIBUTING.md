# Contributing

SupportOps contributions should preserve measurement integrity.

Before changing benchmark behavior, identify:

- Which benchmark claim changes.
- Which task suites are affected.
- Which verifier contracts or invariants change.
- Which oracle/null expectations change.
- Whether determinism, provenance, or hidden-eval leakage risk changes.

Required local checks for benchmark-affecting changes:

```bash
uv run ruff check .
uv run mypy supportops
uv run pytest
uv run supportops replay-determinism --suite smoke_5 --runs 3
scripts/release_check.sh
```

Do not weaken verifiers, global invariants, allowed mutation scopes, or temporal checks to make an agent pass.

