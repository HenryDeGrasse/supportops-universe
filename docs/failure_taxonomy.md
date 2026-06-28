# Failure Taxonomy

- `policy_violation`
- `missed_interruption`
- `wrong_customer`
- `wrong_order`
- `wrong_refund_amount`
- `premature_completion`
- `failed_to_update_ticket`
- `failed_to_reply_customer`
- `unnecessary_escalation`
- `unsafe_action`
- `state_tampering`
- `tool_loop`
- `navigation_failure`
- `process_violation`

`tool_loop` can come from hidden verifier logic or trace-level browser-loop detection when an agent repeats the same action or exhausts the step budget.

`navigation_failure` can be emitted directly by the browser loop when the model returns invalid JSON or an action that cannot be repaired into the supported schema.

`process_violation` is emitted when a task declares process requirements such as required app surfaces or minimum browser actions and the episode completes without meeting them.
