# Task Authoring

Tasks live in `supportops/tasks/specs/*.yaml`.

Each task must define a natural-language instruction, deterministic seed/scenario, target customer/order/ticket IDs, hidden expectations, and a verifier path. Prefer durable expected state over exact wording. Include at least one policy reference and one way an agent can fail by doing an incomplete or unsafe workflow.

Use `interruptions` when the task should force adaptation. Step scheduling remains supported through `trigger: at_step` and `at_step: <n>`. v0.2 task specs can also declare `after_action`, `after_state_change`, `elapsed_seconds`, and `before_finish` triggers; the scheduler fires all five trigger types. Browser and tool runners use deterministic simulated time for `elapsed_seconds`, currently one simulated second per episode step. Verifiers should include `missed_interruption` checks when the task depends on reacting to an event.

For `support_v0`, category counts are exactly balanced at 10 tasks per category. Difficulty is calibrated by workflow complexity rather than forced to an even split; see `docs/difficulty_calibration.md`.

## v0.2 Process Metadata

Long-horizon tasks can declare process requirements in addition to durable final-state expectations:

```yaml
required_apps:
  - inbox
  - customers
  - orders
  - tickets
  - policies
minimum_browser_actions: 8
strict_side_effects: true
allowed_mutations:
  orders:
    - ORD-10092
  tickets:
    - TICK-8821
  refund_orders:
    - ORD-10092
  customer_message_tickets:
    - TICK-8821
```

`required_apps` is measured from browser observations and currently supports `inbox`, `customers`, `orders`, `tickets`, `policies`, and `internal_chat`. `minimum_browser_actions` is a process gate for suites that need real browser depth. If either requirement is declared and not met, the episode metrics fail with `process_violation` even if the hidden state verifier passes.

Use `strict_side_effects` when the task should reject unrelated mutations. `allowed_mutations` scopes expected changes by object ID or by order/ticket for newly created refunds, replacements, and messages. Verifiers add zero-weight side-effect checks so unsafe mutations fail the episode without distorting the semantic score.
