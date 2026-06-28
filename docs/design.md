# Design

SupportOps Universe models support work as durable state transitions across local apps. Tasks begin from deterministic seeded `WorldState`, agents act through browser/tool surfaces, and hidden verifiers compare final state with required business outcomes.

The MVP uses a SQLite key/value table containing the current JSON world snapshot. This keeps resets deterministic and inspectable while preserving the same API boundaries that can later move to normalized SQL tables and migrations.

## Design Thesis

The project treats agent evaluation as world design. A model is not only asked to answer a question; it is placed inside a simulated organization with records, policies, channels, interruptions, and side effects. The benchmark is valuable when the world is coherent enough that success means "the organization is now in the right state."

This creates evaluation pressure that static prompts usually miss:

- Agents must identify the correct customer, order, ticket, and policy version.
- Agents must reconcile competing sources of truth.
- Agents must notice when the world changes during the episode.
- Agents must avoid unsafe or out-of-scope side effects.
- Agents must produce durable state changes that hidden verifiers can inspect.

The `support_v0` suite emphasizes breadth across support scenarios. The `deep_10` suite emphasizes process depth: required app surfaces, browser-action depth, strict side-effect scopes, and interruption handling.

## Interaction Modes

Browser mode launches Chromium through Playwright, starts from the task `start_url`, captures screenshots and body text observations, asks the configured OpenAI model for one JSON browser action, executes it, and logs every observation/action/model event.

Browser observations include visible interactive elements and their `data-testid` values. The browser action executor accepts either full CSS selectors such as `[data-testid="refund-order-button"]` or the shorthand `refund-order-button`, which it normalizes to the matching stable selector.

The browser loop records terminal reasons in the trace. Repeating the exact same browser action four times is treated as a `tool_loop` trace failure tag, and hitting the max step limit without `finish` is also tagged as `tool_loop`.

Tool mode exposes safe support operations directly against `WorldState`: customer/order/policy lookup, refunds, replacements, cancellations, ticket updates, and customer email. This lets evaluations separate business reasoning from browser navigation.

Step-based interruptions are applied through `supportops.events.scheduler`. The original `at_step` trigger remains supported, and v0.2 adds scheduler support for `after_action`, `after_state_change`, `elapsed_seconds`, and `before_finish` triggers. Fired interruptions mutate the world, inject messages/policies/risk flags as appropriate, and are logged into the trace as the compatibility `interruption` event plus richer `interruption.fired`, `interruption.visible_in_app`, and `interruption.observed_by_agent` events when observation can be inferred.
