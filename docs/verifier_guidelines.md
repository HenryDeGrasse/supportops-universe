# Verifier Guidelines

Verifiers must inspect final state, not agent self-reports. Good checks validate created refunds, ticket status, customer replies, risk escalation, and policy document immutability. Negative checks should catch wrong order/customer, excessive refund, skipped ticket updates, missed reply, unsafe action, or state tampering.

For interruption tasks, check that expected interruptions fired and that the final state reflects the updated constraint. Do not let a task pass only because the original request was completed before an interruption step.
