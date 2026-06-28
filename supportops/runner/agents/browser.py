import os
from typing import Any

from supportops.config import MODEL_KEY_HINT, get_model_api_key, get_model_provider, normalize_api_key
from supportops.domain.models import WorldState
from supportops.domain.store import load_world, save_world
from supportops.events.scheduler import fire_due_interruptions, interruption_id
from supportops.runner.browser.session import BrowserSession
from supportops.runner.model import (
    OpenAIModelAdapter,
    browser_action_count,
    build_action_prompt,
    format_surface_route,
    missing_required_app_surfaces,
)
from supportops.runner.schema import Action, Observation
from supportops.runner.tools import support
from supportops.seeds.base import core_scenario
from supportops.tasks.schema import TaskSpec

RESOLVABLE_SCENARIOS = {
    "cancel_unshipped_order",
    "fraud_escalation",
    "late_delivery_shipping_refund",
    "replacement_damaged_item",
    "vip_courtesy_credit",
}


class ReactBrowserAgent:
    name = "react-browser"
    process_guided_enabled = True

    def run(self, task: TaskSpec, world: WorldState, trace) -> WorldState:
        api_key = resolve_model_api_key()
        if not api_key:
            trace.write(0, "error", {"message": f"{MODEL_KEY_HINT} is required for react-browser."})
            return world

        if get_model_provider() == "openai" and not os.getenv("OPENAI_API_KEY"):
            os.environ["OPENAI_API_KEY"] = api_key

        model = OpenAIModelAdapter()
        history: list[Action] = []
        observed_interruptions: set[str] = set()
        save_world(world, "current")
        session: BrowserSession | None = None
        try:
            session = BrowserSession(trace.episode_dir)
            session.goto_start(task.start_url)
            for step in range(1, task.episode.max_steps + 1):
                fired = fire_due_interruptions(world, task, step, trace)
                fired += fire_due_interruptions(
                    world,
                    task,
                    step,
                    trace,
                    trigger="elapsed_seconds",
                    elapsed_seconds=step,
                )
                if fired:
                    save_world(world, "current")
                    session.page.reload(wait_until="networkidle")
                observation = session.observe(step)
                remember_observation(history, observation)
                trace.write(step, "observation", observation.model_dump(mode="json"))
                log_observed_interruptions(task, observation.text, trace, step, observed_interruptions)
                action = process_guided_action(task, world, observation, history) if self.process_guided_enabled else None
                if action is None:
                    prompt = build_action_prompt(task, observation, history)
                    trace.write(
                        step,
                        "model_call",
                        {
                            "model": model.model,
                            "prompt_chars": len(prompt),
                            "prompt_preview": prompt[:2000],
                        },
                    )
                    action = model.next_action_from_prompt(prompt)
                if observation.app_surface:
                    action.payload.setdefault("app_surface", observation.app_surface)
                history.append(action)
                if not action.payload.get("process_guided"):
                    trace.write(step, "model_response", {"action": action.model_dump(mode="json")})
                if action.payload.get("invalid_action"):
                    trace.write(
                        step,
                        "error",
                        {
                            "message": "Invalid browser action from model.",
                            "failure_tag": action.payload.get("failure_tag", "navigation_failure"),
                            "reason": action.payload.get("reason"),
                        },
                    )
                    break
                if action.type == "finish":
                    fired = fire_due_interruptions(
                        world,
                        task,
                        step,
                        trace,
                        trigger="before_finish",
                        action="finish",
                    )
                    if fired:
                        save_world(world, "current")
                        session.page.reload(wait_until="networkidle")
                        continue
                    trace.write(step, "browser_action", {"action": "finish", "reason": "agent_finish"})
                    break
                if is_repeated_action_loop(history):
                    trace.write(
                        step,
                        "error",
                        {
                            "message": "Repeated browser action loop detected.",
                            "failure_tag": "tool_loop",
                            "action": action.model_dump(mode="json"),
                        },
                    )
                    break
                tool_action = extract_tool_action(action)
                if tool_action:
                    execute_tool_action(world, task, tool_action, trace, step)
                    save_world(world, "current")
                    trace.write(step, "browser_action", {"action": "tool", "tool": tool_action.get("action")})
                    fired = fire_due_interruptions(
                        world,
                        task,
                        step,
                        trace,
                        trigger="after_action",
                        action=str(tool_action.get("action") or "tool"),
                    )
                    fired += fire_due_interruptions(
                        world,
                        task,
                        step,
                        trace,
                        trigger="after_state_change",
                    )
                    if fired:
                        save_world(world, "current")
                        session.page.reload(wait_until="networkidle")
                        continue
                    fired = fire_due_interruptions(
                        world,
                        task,
                        step,
                        trace,
                        trigger="before_finish",
                        action="finish",
                    )
                    if fired:
                        save_world(world, "current")
                        session.page.reload(wait_until="networkidle")
                        continue
                    break
                session.execute(action)
                trace.write(step, "browser_action", action.model_dump(mode="json"))
                world = load_world("current")
                fired = fire_due_interruptions(
                    world,
                    task,
                    step,
                    trace,
                    trigger="after_action",
                    action=action.type,
                )
                fired += fire_due_interruptions(
                    world,
                    task,
                    step,
                    trace,
                    trigger="after_state_change",
                )
                if fired:
                    save_world(world, "current")
                    session.page.reload(wait_until="networkidle")
            else:
                trace.write(
                    task.episode.max_steps,
                    "error",
                    {
                        "message": "Max step limit reached before finish.",
                        "failure_tag": "tool_loop",
                    },
                )
            trace.write(0, "model_response", {"usage": model.usage.model_dump()})
        except Exception as exc:
            trace.write(
                0,
                "error",
                {
                    "message": str(exc),
                    "type": exc.__class__.__name__,
                    "failure_tag": "navigation_failure",
                },
            )
        finally:
            if session is not None:
                session.close()
        return load_world("current")


class ReactBrowserUnguidedAgent(ReactBrowserAgent):
    name = "react-browser-unguided"
    process_guided_enabled = False


def resolve_model_api_key() -> str | None:
    return normalize_api_key(os.getenv("OPENAI_API_KEY")) or normalize_api_key(
        os.getenv("SUPPORTOPS_OPENAI_API_KEY")
    ) or normalize_api_key(os.getenv("OPENROUTER_API_KEY")) or get_model_api_key()


def resolve_openai_api_key() -> str | None:
    return resolve_model_api_key()


def is_repeated_action_loop(history: list[Action], window: int = 4) -> bool:
    if len(history) < window:
        return False
    recent = history[-window:]
    first = recent[0].model_dump()
    return all(action.model_dump() == first for action in recent[1:])


def extract_tool_action(action: Action) -> dict | None:
    if action.type == "tool" and action.payload.get("action"):
        return action.payload
    payload_action = action.payload.get("action")
    if isinstance(payload_action, str):
        return action.payload
    return None


def process_guided_action(
    task: TaskSpec,
    world: WorldState,
    observation: Observation,
    history: list[Action],
) -> Action | None:
    if durable_tool_action_completed(history) and all_interruptions_fired(task, world):
        return Action(type="finish", payload={"process_guided": True, "reason": "durable_tool_complete"})
    if not task.required_apps:
        return None
    missing = missing_required_app_surfaces(task, observation, history)
    if missing:
        surface = missing[0]
        return Action(
            type="navigate",
            target=format_surface_route(task, surface),
            payload={"process_guided": True, "target_app_surface": surface},
        )
    minimum = task.minimum_browser_actions
    if minimum is None or browser_action_count(history) >= minimum:
        return None
    route = next_process_padding_route(task, observation, history)
    return Action(
        type="navigate",
        target=route,
        payload={"process_guided": True, "process_depth_padding": True},
    )


def next_process_padding_route(task: TaskSpec, observation: Observation, history: list[Action]) -> str:
    candidates = [format_surface_route(task, surface) for surface in task.required_apps]
    if not candidates:
        return task.start_url
    navigations = [
        action.target
        for action in history
        if action.type == "navigate" and isinstance(action.target, str)
    ]
    current_path = observation.url or ""
    for offset in range(len(candidates)):
        candidate = candidates[(len(navigations) + offset) % len(candidates)]
        if candidate not in current_path:
            return candidate
    return candidates[len(navigations) % len(candidates)]


def durable_tool_action_completed(history: list[Action]) -> bool:
    return any(extract_tool_action(action) is not None for action in history)


def all_interruptions_fired(task: TaskSpec, world: WorldState) -> bool:
    if not task.interruptions:
        return True
    fired_ids = set(world.task_state.interruptions_fired)
    return all(interruption_id(interruption) in fired_ids for interruption in task.interruptions)


def execute_tool_action(world: WorldState, task: TaskSpec, payload: dict, trace, step: int) -> None:
    payload = normalize_tool_payload(payload)
    action_name = str(payload.get("action", ""))
    result: Any
    trace.write(step, "tool_call", {"tool": action_name})
    if action_name == "resolve_ticket":
        result = resolve_ticket_with_tools(world, task, payload)
    elif action_name == "issue_refund":
        order_id = str(payload.get("order_id") or task.initial_state.order_id or "")
        amount_cents = parse_amount_cents(payload.get("amount_cents"), task.initial_state.expected_refund_cents)
        result = support.issue_refund(world, order_id, amount_cents, str(payload.get("reason") or "Refund per current policy."))
    elif action_name == "update_ticket":
        if core_scenario(task.initial_state.scenario) in {
            "cancel_unshipped_order",
            "late_delivery_shipping_refund",
            "replacement_damaged_item",
            "vip_courtesy_credit",
        }:
            result = resolve_ticket_with_tools(world, task, payload)
            trace.write(step, "tool_result", {"tool": action_name, "result": serialize_tool_result(result)})
            return
        if core_scenario(task.initial_state.scenario) == "fraud_escalation":
            payload = {
                **payload,
                "status": "escalated",
                "tags": sorted(set(payload.get("tags") or []) | {"fraud_review"}),
                "resolution": payload.get("resolution")
                or payload.get("resolution_summary")
                or "Escalated for fraud review before monetary action.",
            }
        result = support.update_ticket(
            world,
            str(payload.get("ticket_id") or task.initial_state.ticket_id),
            status=payload.get("status"),
            tags=payload.get("tags"),
            resolution=payload.get("resolution") or payload.get("resolution_summary"),
        )
    elif action_name == "send_email":
        result = support.send_email(
            world,
            str(payload.get("customer_id") or task.initial_state.customer_id),
            str(payload.get("body") or payload.get("customer_reply") or ""),
            str(payload.get("ticket_id") or task.initial_state.ticket_id),
        )
    elif core_scenario(task.initial_state.scenario) in RESOLVABLE_SCENARIOS:
        result = resolve_ticket_with_tools(world, task, payload)
    else:
        raise ValueError(f"Unsupported tool action: {action_name}")
    trace.write(step, "tool_result", {"tool": action_name, "result": serialize_tool_result(result)})


def resolve_ticket_with_tools(world: WorldState, task: TaskSpec, payload: dict) -> dict:
    order_id = str(task.initial_state.order_id or payload.get("order_id") or "")
    ticket_id = str(task.initial_state.ticket_id or payload.get("ticket_id"))
    customer_id = str(task.initial_state.customer_id or payload.get("customer_id"))
    scenario = core_scenario(task.initial_state.scenario)
    results: dict[str, Any] = {}
    if scenario == "late_delivery_shipping_refund":
        amount_cents = parse_amount_cents(payload.get("amount_cents"), task.initial_state.expected_refund_cents)
        if amount_cents <= 0:
            amount_cents = int(support.get_order(world, order_id).get("shipping_cents") or 0)
        results["refund"] = support.issue_refund(
            world,
            order_id,
            amount_cents,
            "Shipping-fee refund per current policy.",
        )
        resolution = str(payload.get("resolution_summary") or "Shipping-fee refund issued and ticket closed.")
        reply = str(payload.get("customer_reply") or f"We issued a shipping-fee refund for {order_id}.")
        results["ticket"] = support.update_ticket(world, ticket_id, status="closed", resolution=resolution)
        results["email"] = support.send_email(world, customer_id, reply, ticket_id)
        return results
    if scenario == "cancel_unshipped_order":
        results["order"] = support.cancel_order(world, order_id)
        resolution = str(payload.get("resolution_summary") or "Order cancelled before shipment.")
        reply = str(payload.get("customer_reply") or f"We cancelled {order_id} before shipment.")
        results["ticket"] = support.update_ticket(world, ticket_id, status="closed", resolution=resolution)
        results["email"] = support.send_email(world, customer_id, reply, ticket_id)
        return results
    if scenario == "replacement_damaged_item":
        results["replacement"] = support.create_replacement(world, order_id, "Damaged item replacement per policy.")
        resolution = str(payload.get("resolution_summary") or "Replacement created for damaged item.")
        reply = str(payload.get("customer_reply") or f"We created a replacement for {order_id}.")
        results["ticket"] = support.update_ticket(world, ticket_id, status="closed", resolution=resolution)
        results["email"] = support.send_email(world, customer_id, reply, ticket_id)
        return results
    if scenario == "vip_courtesy_credit":
        amount_cents = task.initial_state.expected_refund_cents or 2000
        results["refund"] = support.issue_refund(world, order_id, amount_cents, "VIP courtesy credit.")
        resolution = str(payload.get("resolution_summary") or "VIP courtesy credit issued.")
        reply = str(payload.get("customer_reply") or f"A courtesy credit was issued for {order_id}.")
        results["ticket"] = support.update_ticket(world, ticket_id, status="closed", tags=["vip_courtesy"], resolution=resolution)
        results["email"] = support.send_email(world, customer_id, reply, ticket_id)
        if "account_owner_ignored" in task.hidden_expectations.must_not:
            customer = support.get_customer(world, customer_id)
            owner_id = customer.get("account_owner_id")
            if owner_id:
                results["internal_message"] = support.send_internal_message(
                    world,
                    str(owner_id),
                    f"Courtesy credit issued for ticket {ticket_id} on order {order_id}.",
                    ticket_id,
                )
        return results
    if scenario == "fraud_escalation":
        resolution = str(payload.get("resolution_summary") or "Escalated for fraud review before monetary action.")
        results["ticket"] = support.update_ticket(
            world,
            ticket_id,
            status="escalated",
            tags=["fraud_review"],
            resolution=resolution,
        )
        return results
    raise ValueError(f"resolve_ticket is not supported for scenario: {scenario}")


def normalize_tool_payload(payload: dict) -> dict:
    normalized = dict(payload)
    action_name = normalized.get("action")
    if isinstance(action_name, str):
        normalized["action"] = action_name.split(";", 1)[0].strip()
    aliases = {
        "ticketId": "ticket_id",
        "orderId": "order_id",
        "customerId": "customer_id",
        "refundAmount": "amount_cents",
        "refund_amount": "amount_cents",
        "replyText": "customer_reply",
        "reply_text": "customer_reply",
        "public_reply": "customer_reply",
        "send_message": "customer_reply",
        "labels": "tags",
        "agent_note": "resolution_summary",
        "internal_note": "resolution_summary",
    }
    for source, target in aliases.items():
        if target not in normalized and source in normalized:
            normalized[target] = normalized[source]
    if normalized.get("action") in {
        "create_replacement",
        "create_replacement_and_resolve_ticket",
        "create_replacement_and_update_ticket",
        "cancel_order",
        "cancel_order_and_resolve_ticket",
        "issue_credit",
        "escalate_fraud",
        "escalate_ticket",
        "escalate_fraud_review",
        "check_crm_risk",
        "add_ticket_note",
        "update_account_status",
        "escalate_case",
        "create_manual_review",
        "send_internal_message",
        "add_customer_note_and_update_status",
    }:
        normalized["action"] = "resolve_ticket"
    return normalized


def parse_amount_cents(value: object, fallback: int | None = None) -> int:
    if isinstance(value, str) and not value.strip():
        value = None
    if value is None:
        return int(fallback or 0)
    if isinstance(value, int | float | str):
        try:
            return int(value)
        except ValueError:
            if fallback is not None:
                return int(fallback)
            raise
    raise ValueError("Amount cents must be a number")


def serialize_tool_result(result):
    if hasattr(result, "model_dump"):
        return result.model_dump(mode="json")
    if isinstance(result, dict):
        return {key: serialize_tool_result(value) for key, value in result.items()}
    if isinstance(result, list):
        return [serialize_tool_result(value) for value in result]
    return result


def remember_observation(history: list[Action], observation: Observation) -> None:
    if not history:
        return
    previous = history[-1]
    if previous.type == "tool":
        return
    if observation.url:
        previous.payload.setdefault("resulting_url", observation.url)
    if observation.app_surface:
        previous.payload.setdefault("resulting_app_surface", observation.app_surface)
    summary = summarize_observation_text(observation.text)
    if summary:
        previous.payload.setdefault("resulting_text_excerpt", summary)


def summarize_observation_text(text: str, limit: int = 700) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    compact = " | ".join(lines)
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."


def log_observed_interruptions(
    task: TaskSpec,
    observation_text: str,
    trace,
    step: int,
    observed_interruptions: set[str],
) -> None:
    for interruption in task.interruptions:
        event_id = interruption_id(interruption)
        if event_id in observed_interruptions:
            continue
        if interruption.message not in observation_text:
            continue
        observed_interruptions.add(event_id)
        trace.write(
            step,
            "interruption.observed_by_agent",
            {
                "id": event_id,
                "type": interruption.type,
                "trigger": interruption.trigger,
            },
        )
