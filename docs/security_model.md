# Security Model

Security in SupportOps includes software security and benchmark integrity.

Benchmark-integrity risks:

- Hidden verifier leakage into prompts.
- Hidden/eval task leakage into public scaffolding.
- Process guidance contaminating benchmark definitions.
- Agent access to task YAML, verifier code, or expected final state during evaluation.
- Result artifacts missing provenance.

Software-security risks:

- Accidental credential commits.
- Long-lived model/API tokens in local shell or CI.
- Dependency tampering.
- Unpinned or unverifiable release artifacts.

Local controls:

- Keep evaluation local unless explicitly published.
- Use `.env` for credentials and do not commit secrets.
- Keep hidden verifiers separate from agent prompts.
- Record hashes for suite manifests, task specs, initial state, verifier identity, and policy graph metadata.
- Use release checks, mutation tests, artifact validation, and determinism replay as integrity controls.

Reference frameworks:

- NIST Secure Software Development Framework: useful vocabulary for secure development lifecycle practice.
- SLSA: useful vocabulary for supply-chain provenance and tamper resistance.
- OpenSSF Scorecard / Best Practices: useful public-project posture checks.

This repo does not claim certification against those frameworks.

