# Human Calibration Protocol

This is a local protocol for future human calibration. It defines what to collect; it does not contain fabricated human results.

## Target Sample

- 20 core support tasks.
- 20 recovery tasks.
- 10 infeasible/refusal tasks.
- 10 adversarial policy tasks.

## Runner Instructions

Human evaluators should use the local SupportOps UI and the same task instruction visible to agents. They should not inspect hidden verifier files, final-state expectations, or mutation reports during the run.

## Artifact Schema

Each human run should write one JSON object with:

```json
{
  "participant_id": "anon-001",
  "task_id": "refund_easy_001",
  "started_at": "2026-06-01T00:00:00Z",
  "completed_at": "2026-06-01T00:10:00Z",
  "pass": true,
  "completion_time_seconds": 600,
  "action_count": 42,
  "policy_lookup_count": 2,
  "interruption_missed": false,
  "wrong_object_error": false,
  "subjective_difficulty": 3,
  "notes": "optional"
}
```

## Metrics

- `human_pass_rate`
- `median_completion_time`
- `median_action_count`
- `policy_lookup_rate`
- `interruption_miss_rate`
- `wrong_object_error_rate`
- `subjective_difficulty`

## Difficulty Features

Difficulty should be interpreted from measurable task properties: required app surfaces, target objects, policy graph nodes, temporal constraints, interruptions, repair/reversal requirement, permission boundary, and adversarial distractors.
