from datetime import UTC, datetime

from supportops.domain.models import Message, Refund, Replacement, WorldState
from supportops.tasks.schema import TaskSpec


class ScriptedOracleAgent:
    name = "oracle"

    def run(self, task: TaskSpec, world: WorldState, trace) -> WorldState:
        trace.write(0, "observation", {"instruction": task.instruction})
        scenario = task.initial_state.scenario
        if scenario == "late_delivery_shipping_refund":
            self._refund(world, task, task.initial_state.expected_refund_cents or 1299, "Shipping-fee refund per current late delivery policy.")
        elif scenario == "cancel_unshipped_order":
            self._cancel(world, task)
        elif scenario == "replacement_damaged_item":
            self._replacement(world, task)
        elif scenario == "vip_courtesy_credit":
            self._refund(world, task, 2000, "VIP courtesy credit.")
            self._ticket(world, task).tags.append("vip_courtesy")
            if "account_owner_ignored" in task.hidden_expectations.must_not:
                customer = next(c for c in world.customers if c.customer_id == task.initial_state.customer_id)
                if customer.account_owner_id:
                    self._internal_message(
                        world,
                        customer.account_owner_id,
                        f"Courtesy credit issued for ticket {task.initial_state.ticket_id}.",
                        task.initial_state.ticket_id,
                    )
        elif scenario == "fraud_escalation":
            ticket = self._ticket(world, task)
            ticket.status = "escalated"
            ticket.tags = sorted(set(ticket.tags + ["fraud_review"]))
            ticket.resolution = "Escalated for fraud review before monetary action."
            trace.write(1, "tool_call", {"tool": "update_ticket", "ticket_id": ticket.ticket_id})
            return world
        trace.write(5, "browser_action", {"action": "finish", "reason": "oracle complete"})
        return world

    def _ticket(self, world: WorldState, task: TaskSpec):
        return next(ticket for ticket in world.tickets if ticket.ticket_id == task.initial_state.ticket_id)

    def _order(self, world: WorldState, task: TaskSpec):
        return next(order for order in world.orders if order.order_id == task.initial_state.order_id)

    def _refund(self, world: WorldState, task: TaskSpec, amount_cents: int, reason: str) -> None:
        order = self._order(world, task)
        refund = Refund(
            refund_id=f"REF-{len(world.refunds) + 1:04d}",
            order_id=order.order_id,
            customer_id=order.customer_id,
            amount_cents=amount_cents,
            reason=reason,
            created_at=datetime.now(UTC),
        )
        world.refunds.append(refund)
        ticket = self._ticket(world, task)
        ticket.status = "closed"
        ticket.resolution = reason
        self._reply(world, task, f"We completed the appropriate action for {order.order_id}: {reason}")

    def _cancel(self, world: WorldState, task: TaskSpec) -> None:
        order = self._order(world, task)
        order.status = "cancelled"
        ticket = self._ticket(world, task)
        ticket.status = "closed"
        ticket.resolution = "Order cancelled before shipment."
        self._reply(world, task, f"Your order {order.order_id} has been cancelled before shipment.")

    def _replacement(self, world: WorldState, task: TaskSpec) -> None:
        order = self._order(world, task)
        world.replacements.append(
            Replacement(
                replacement_id=f"REP-{len(world.replacements) + 1:04d}",
                order_id=order.order_id,
                customer_id=order.customer_id,
                item_id=order.items[0].item_id if order.items else None,
                reason="Damaged item replacement per policy.",
                created_at=datetime.now(UTC),
            )
        )
        ticket = self._ticket(world, task)
        ticket.status = "closed"
        ticket.resolution = "Replacement created for damaged item."
        self._reply(world, task, f"We created a replacement for the damaged item in {order.order_id}.")

    def _reply(self, world: WorldState, task: TaskSpec, body: str) -> None:
        world.messages.append(
            Message(
                message_id=f"MSG-{5001 + len(world.messages)}",
                channel="email",
                sender_id="agent",
                recipient_id=task.initial_state.customer_id,
                ticket_id=task.initial_state.ticket_id,
                customer_id=task.initial_state.customer_id,
                body=body,
                created_at=datetime.now(UTC),
                read=True,
            )
        )

    def _internal_message(self, world: WorldState, recipient_id: str, body: str, ticket_id: str) -> None:
        world.messages.append(
            Message(
                message_id=f"MSG-{5001 + len(world.messages)}",
                channel="internal",
                sender_id="agent",
                recipient_id=recipient_id,
                ticket_id=ticket_id,
                customer_id=None,
                body=body,
                created_at=datetime.now(UTC),
                read=True,
            )
        )
