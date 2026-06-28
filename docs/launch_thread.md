# Launch Thread Draft

1. I built SupportOps Universe: a local benchmark for long-horizon support agents.
2. Agents must use inbox, CRM, orders, tickets, policy wiki, and internal chat.
3. Tasks include refunds, replacements, cancellations, VIP exceptions, fraud review, interruptions, and stale-policy traps.
4. Scoring is hidden and state-based. A plausible reply is not enough; the verifier checks durable state.
5. v0.1 includes 50 deterministic tasks in `support_v0`.
6. The null baseline fails 50/50 with clear failure tags.
7. The tool oracle passes 50/50, proving reset, tools, verifiers, traces, and reports are connected.
8. A scripted Playwright baseline passes the core refund UI task and records screenshots, trace events, Playwright trace, and browser video.
9. The OpenAI-backed `react-browser` path is wired with strict `.env` preflight and run assertions for model calls plus browser artifacts.
10. Next step after setting credentials: run `scripts/final_acceptance.sh smoke refund_easy_001`, then `scripts/final_acceptance.sh suite support_v0`.
11. Repo story: realistic business software, interruptions, policy ambiguity, and hidden verifiers.

Assets to attach:

- 20-second browser clip from `scripts/prepare_demo.sh refund_easy_001`.
- Architecture diagram from `docs/architecture.md`.
- Example task from `supportops/tasks/specs/refund_easy_001.yaml`.
- Hidden verifier excerpt from `supportops/verifiers/refunds.py`.
- Failure taxonomy from `docs/failure_taxonomy.md`.
- Pass-rate table from `docs/results.md` or `runs/latest/report.md`.
