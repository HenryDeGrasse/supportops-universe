# Supply Chain

Current local posture:

- Python dependencies are managed by `uv.lock`.
- Frontend dependencies are managed by `pnpm-lock.yaml`.
- The project has local release checks rather than a hosted release pipeline.
- No external publication is part of the current benchmark workflow.

Desired future posture:

- Dependency update automation.
- Secret scanning.
- CodeQL or equivalent static analysis.
- OpenSSF Scorecard where the repo is public.
- Signed release artifacts if releases are published.
- SBOM and SLSA provenance for any public artifact.

Benchmark-specific supply-chain concern:

Evaluation assets must remain comparable across runs. Changes to task specs, seed generation, verifiers, scoring rules, interruption timing, allowed mutation scopes, or suite membership should change benchmark provenance and be documented as benchmark-affecting changes.

