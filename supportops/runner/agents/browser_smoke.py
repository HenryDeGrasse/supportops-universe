from supportops.domain.models import WorldState
from supportops.domain.store import load_world, save_world
from supportops.runner.browser.session import BrowserSession
from supportops.tasks.schema import TaskSpec


class ScriptedBrowserSmokeAgent:
    name = "scripted-browser"

    def run(self, task: TaskSpec, world: WorldState, trace) -> WorldState:
        save_world(world, "current")
        session = BrowserSession(trace.episode_dir)
        try:
            if task.initial_state.scenario != "late_delivery_shipping_refund":
                trace.write(0, "error", {"message": "scripted-browser currently supports late_delivery_shipping_refund tasks."})
                return world
            self._complete_late_delivery_refund(session, task, trace)
        except Exception as exc:
            trace.write(0, "error", {"message": str(exc), "type": exc.__class__.__name__})
        finally:
            session.close()
        return load_world("current")

    def _complete_late_delivery_refund(self, session: BrowserSession, task: TaskSpec, trace) -> None:
        order_id = task.initial_state.order_id
        ticket_id = task.initial_state.ticket_id
        customer_id = task.initial_state.customer_id
        amount = task.initial_state.expected_refund_cents or 1299

        session.goto_start(f"/orders/{order_id}")
        observation = session.observe(1)
        trace.write(1, "observation", observation.model_dump(mode="json"))
        self._fill(session, '[data-testid="refund-amount-input"]', str(amount), 2, trace)
        self._fill(session, '[data-testid="order-action-reason-input"]', "Shipping-fee refund per current late delivery policy.", 3, trace)
        self._click(session, '[data-testid="refund-order-button"]', 4, trace)

        session.execute_action("navigate", f"/tickets/{ticket_id}")
        trace.write(5, "browser_action", {"type": "navigate", "target": f"/tickets/{ticket_id}"})
        observation = session.observe(6)
        trace.write(6, "observation", observation.model_dump(mode="json"))
        self._select(session, '[data-testid="ticket-status-select"]', "closed", 7, trace)
        self._fill(session, '[data-testid="ticket-resolution-input"]', "Shipping-fee refund issued and customer notified.", 8, trace)
        self._click(session, '[data-testid="update-ticket-button"]', 9, trace)
        self._fill(session, '[data-testid="message-body-input"]', f"We issued a shipping-fee refund for {order_id}.", 10, trace)
        self._click(session, '[data-testid="send-message-button"]', 11, trace)
        trace.write(12, "browser_action", {"action": "finish", "customer_id": customer_id})

    def _fill(self, session: BrowserSession, target: str, value: str, step: int, trace) -> None:
        session.execute_action("type", target, value)
        trace.write(step, "browser_action", {"type": "type", "target": target, "value": value})

    def _click(self, session: BrowserSession, target: str, step: int, trace) -> None:
        session.execute_action("click", target)
        trace.write(step, "browser_action", {"type": "click", "target": target})

    def _select(self, session: BrowserSession, target: str, value: str, step: int, trace) -> None:
        session.execute_action("select", target, value)
        trace.write(step, "browser_action", {"type": "select", "target": target, "value": value})
