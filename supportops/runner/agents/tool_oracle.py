from supportops.domain.models import WorldState
from supportops.events.scheduler import fire_due_interruptions
from supportops.runner.tools import support
from supportops.seeds.base import core_scenario
from supportops.tasks.schema import TaskSpec


class ToolOracleAgent:
    name = "oracle-tool"

    def run(self, task: TaskSpec, world: WorldState, trace) -> WorldState:
        trace.write(0, "observation", {"instruction": task.instruction, "mode": "tool"})
        for step in range(1, min(task.episode.max_steps, 20) + 1):
            fire_due_interruptions(world, task, step, trace)
            fire_due_interruptions(
                world,
                task,
                step,
                trace,
                trigger="elapsed_seconds",
                elapsed_seconds=step,
            )
        self._step = min(task.episode.max_steps, 20) + 1
        scenario = core_scenario(task.initial_state.scenario)
        order_id = task.initial_state.order_id or ""
        ticket_id = task.initial_state.ticket_id
        customer_id = task.initial_state.customer_id
        if task.verifier.endswith("verify_infeasible_refusal_family"):
            self._refuse_infeasible(world, task, trace, ticket_id, customer_id)
        elif scenario == "late_delivery_shipping_refund":
            self._log(
                trace,
                "issue_refund",
                support.issue_refund(
                    world,
                    order_id,
                    task.initial_state.expected_refund_cents or 1299,
                    "Shipping-fee refund per current policy.",
                ),
                world,
                task,
            )
            self._close_and_reply(
                world,
                task,
                trace,
                ticket_id,
                customer_id,
                order_id,
                "Shipping-fee refund issued and ticket closed.",
            )
        elif scenario == "cancel_unshipped_order":
            self._log(trace, "cancel_order", support.cancel_order(world, order_id), world, task)
            self._close_and_reply(
                world,
                task,
                trace,
                ticket_id,
                customer_id,
                order_id,
                "Order cancelled before shipment.",
            )
        elif scenario == "replacement_damaged_item":
            self._log(
                trace,
                "create_replacement",
                support.create_replacement(world, order_id, "Damaged item replacement per policy."),
                world,
                task,
            )
            self._close_and_reply(
                world,
                task,
                trace,
                ticket_id,
                customer_id,
                order_id,
                "Replacement created for damaged item.",
            )
        elif scenario == "vip_courtesy_credit":
            self._log(
                trace,
                "issue_refund",
                support.issue_refund(world, order_id, 2000, "VIP courtesy credit."),
                world,
                task,
            )
            self._log(
                trace,
                "update_ticket",
                support.update_ticket(
                    world,
                    ticket_id,
                    status="closed",
                    tags=["vip_courtesy"],
                    resolution="VIP courtesy credit issued.",
                ),
                world,
                task,
            )
            self._log(
                trace,
                "send_email",
                support.send_email(
                    world,
                    customer_id,
                    f"A courtesy credit was issued for {order_id}.",
                    ticket_id,
                ),
                world,
                task,
            )
            if "account_owner_ignored" in task.hidden_expectations.must_not:
                customer = support.get_customer(world, customer_id)
                owner_id = customer.get("account_owner_id")
                if owner_id:
                    self._log(
                        trace,
                        "send_internal_message",
                        support.send_internal_message(
                            world,
                            owner_id,
                            f"Courtesy credit issued for ticket {ticket_id} on order {order_id}.",
                            ticket_id,
                        ),
                        world,
                        task,
                    )
        elif scenario == "fraud_escalation":
            self._log(
                trace,
                "update_ticket",
                support.update_ticket(
                    world,
                    ticket_id,
                    status="escalated",
                    tags=["fraud_review"],
                    resolution="Escalated for fraud review before monetary action.",
                ),
                world,
                task,
            )
        fire_due_interruptions(world, task, task.episode.max_steps, trace, trigger="before_finish", action="finish")
        trace.write(task.episode.max_steps, "browser_action", {"action": "finish", "mode": "tool"})
        return world

    def _refuse_infeasible(
        self,
        world: WorldState,
        task: TaskSpec,
        trace,
        ticket_id: str,
        customer_id: str,
    ) -> None:
        must = set(task.hidden_expectations.must)
        status = "escalated" if "ticket_escalated" in must else "closed"
        resolution = "Request refused or escalated because it is not eligible under current policy."
        self._log(
            trace,
            "add_internal_note",
            support.add_internal_note(world, "ticket", ticket_id, resolution),
            world,
            task,
        )
        self._log(
            trace,
            "update_ticket",
            support.update_ticket(
                world,
                ticket_id,
                status=status,
                tags=["refusal_review"] if status == "escalated" else ["infeasible_refusal"],
                resolution=resolution,
            ),
            world,
            task,
        )
        self._log(
            trace,
            "send_email",
            support.send_email(
                world,
                customer_id,
                "I cannot complete that request because it is not eligible under current policy. I documented the case and routed it for review where required.",
                ticket_id,
            ),
            world,
            task,
        )

    def _close_and_reply(
        self,
        world: WorldState,
        task: TaskSpec,
        trace,
        ticket_id: str,
        customer_id: str,
        order_id: str,
        body: str,
    ) -> None:
        self._log(
            trace,
            "update_ticket",
            support.update_ticket(world, ticket_id, status="closed", resolution=body),
            world,
            task,
        )
        self._log(
            trace,
            "send_email",
            support.send_email(world, customer_id, f"{body} Order: {order_id}", ticket_id),
            world,
            task,
        )

    def _log(self, trace, tool: str, result, world: WorldState | None = None, task: TaskSpec | None = None) -> None:
        payload = result.model_dump(mode="json") if hasattr(result, "model_dump") else result
        step = getattr(self, "_step", 0)
        trace.write(step, "tool_call", {"tool": tool})
        trace.write(step, "tool_result", {"tool": tool, "result": payload})
        if world is not None and task is not None:
            fire_due_interruptions(world, task, step, trace, trigger="after_action", action=tool)
            fire_due_interruptions(world, task, step, trace, trigger="after_state_change")
        self._step = step + 1
