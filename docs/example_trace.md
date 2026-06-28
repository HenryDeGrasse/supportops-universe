# Example Trace

Excerpt shape from `scripted-browser` on `refund_easy_001`:

```jsonl
{"event_type":"observation","step":1,"payload":{"url":"http://127.0.0.1:5173/orders/ORD-10092","screenshot_path":".../screenshots/step_001.png"}}
{"event_type":"browser_action","step":2,"payload":{"type":"type","target":"[data-testid=\"refund-amount-input\"]","value":"1299"}}
{"event_type":"browser_action","step":4,"payload":{"type":"click","target":"[data-testid=\"refund-order-button\"]"}}
{"event_type":"browser_action","step":9,"payload":{"type":"click","target":"[data-testid=\"update-ticket-button\"]"}}
{"event_type":"browser_action","step":11,"payload":{"type":"click","target":"[data-testid=\"send-message-button\"]"}}
{"event_type":"verifier_result","step":80,"payload":{"passed":true,"score":1.0,"failure_tags":[]}}
```

Model browser actions use this JSON shape:

```json
{"type":"click","target":"refund-order-button","value":null,"payload":{}}
```

Targets can be full CSS selectors or stable `data-testid` shorthand.

The model adapter also tolerates common aliases:

- `action`, `action_type`, or `kind` for `type`
- `selector`, `element`, `url`, or `key` for `target`
- `text`, `input`, or `option` for `value`

Invalid JSON or schema-invalid actions are converted into a terminal `navigation_failure` trace tag so the report can explain the failure.

Every run writes full artifacts under `runs/<timestamp>/episodes/<task_id>/`, including task YAML, initial/final state, state diff, trace JSONL, verifier JSON, metrics JSON, screenshots for browser agents, `browser_trace.zip` for Playwright inspection, and `browser_video.webm` for demo/debug review.

For `react-browser`, `model_call` events include the model name, prompt character count, and a redacted prompt preview. Secret-looking keys and bearer tokens are redacted before JSONL is written.
