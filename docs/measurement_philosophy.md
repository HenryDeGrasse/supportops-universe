# Measurement Philosophy

SupportOps treats the repository as a scientific instrument. The benchmark is useful only when the measurement layer is harder to fool than the agent task is to solve.

Core rules:

- State beats prose. A customer-facing reply is not enough unless durable state is correct.
- Side effects are outcomes. Wrong-object mutations are benchmark failures, not incidental details.
- Verifiers are product code. They deserve contracts, invariants, mutation tests, and failure taxonomy.
- Process metrics are measured separately from final-state correctness.
- Prompt scaffolding and hidden verification must remain separate.
- Local results are evidence about this environment, not broad claims about production support work.

The repo should make it easier to discover that the benchmark is wrong than to accidentally believe that it is right.

