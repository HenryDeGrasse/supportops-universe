import json
from typing import Any

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from supportops.config import OPENROUTER_BASE_URL, get_model_api_key, get_model_provider, settings
from supportops.runner.schema import Action, Observation
from supportops.tasks.schema import AppSurface
from supportops.tasks.schema import TaskSpec


PROCESS_SURFACE_ROUTES: dict[AppSurface, str] = {
    "inbox": "/inbox",
    "customers": "/customers/{customer_id}",
    "orders": "/orders/{order_id}",
    "tickets": "/tickets/{ticket_id}",
    "policies": "/policies",
    "internal_chat": "/internal-chat",
}


class ModelUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0


class OpenAIModelAdapter:
    def __init__(self, model: str | None = None) -> None:
        self.provider = get_model_provider() or "openai"
        self.model = resolve_provider_model(model or settings.model, self.provider)
        if self.provider == "openrouter":
            self.client = OpenAI(api_key=get_model_api_key(), base_url=OPENROUTER_BASE_URL)
        else:
            self.client = OpenAI(api_key=get_model_api_key())
        self.usage = ModelUsage()

    def next_action(self, task: TaskSpec, observation: Observation, history: list[Action]) -> Action:
        prompt = build_action_prompt(task, observation, history)
        return self.next_action_from_prompt(prompt)

    def next_action_from_prompt(self, prompt: str) -> Action:
        if self.provider == "openrouter":
            return self.next_action_from_chat_completion(prompt)
        response = self.client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "You are a browser-using support operations agent. "
                        "Return exactly one JSON action matching the schema. "
                        "Prefer stable data-testid selectors. Finish only after durable workflow state is complete."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        )
        self.usage.calls += 1
        usage = get_value(response, "usage")
        self.usage.input_tokens += token_count(usage, "input_tokens")
        self.usage.output_tokens += token_count(usage, "output_tokens")
        text = response_text(response)
        return parse_action(text)

    def next_action_from_chat_completion(self, prompt: str) -> Action:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a browser-using support operations agent. "
                        "Return exactly one JSON action matching the schema. "
                        "Prefer stable data-testid selectors. Finish only after durable workflow state is complete."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        )
        self.usage.calls += 1
        usage = get_value(response, "usage")
        self.usage.input_tokens += token_count(usage, "prompt_tokens")
        self.usage.output_tokens += token_count(usage, "completion_tokens")
        text = chat_completion_text(response)
        return parse_action(text)


def build_action_prompt(task: TaskSpec, observation: Observation, history: list[Action]) -> str:
    schema = {
        "type": "click|type|select|press|navigate|wait|tool|finish",
        "target": "CSS selector, URL, key, tool name, or null",
        "value": "text/value or null",
        "payload": {"action": "tool action and fields, only when type is tool"},
    }
    process_contract = ""
    if task.required_apps or task.minimum_browser_actions is not None:
        visited = visited_app_surfaces(task, observation, history)
        missing = missing_required_app_surfaces(task, observation, history)
        suggested_routes = suggested_process_routes(task, missing)
        browser_actions_so_far = browser_action_count(history)
        process_contract = (
            "Process requirements for this task:\n"
            f"- Required app surfaces: {task.required_apps or 'none'}\n"
            f"- Minimum browser actions before finish: {task.minimum_browser_actions or 'none'}\n"
            f"- Current app surface: {observation.app_surface or 'unknown'}\n"
            f"- Browser actions so far: {browser_actions_so_far}\n"
            f"- Tool calls so far: {tool_action_count(history)}\n"
            f"- App surfaces visited so far: {visited}\n"
            f"- Missing required app surfaces: {missing or 'none'}\n"
            f"- Suggested direct routes for missing surfaces: {suggested_routes or 'none'}\n"
            "Do not use a tool action until you have inspected the required app surfaces through browser navigation. "
            "Do not finish until the browser-action minimum is satisfied. "
            "When a required surface is missing, prefer a navigate action to the next suggested local route. "
            "Once all surfaces are inspected, perform the durable support action directly and finish on the next turn.\n\n"
        )
    return (
        f"Task: {task.instruction}\n"
        f"Start URL: {task.start_url}\n"
        f"Current URL: {observation.url}\n"
        f"Current app surface: {observation.app_surface or 'unknown'}\n"
        f"{process_contract}"
        f"Recent actions and compact observation memory: {[action.model_dump() for action in history[-8:]]}\n"
        f"Interactive elements with stable selectors:\n{json.dumps(observation.elements[:80], indent=2)}\n"
        f"Page text:\n{observation.text[:12000]}\n\n"
        "You may either operate the UI with selectors or call a durable support tool. "
        "For the common refund workflow, a tool action may use payload.action='resolve_ticket'. "
        "The environment will enforce the current policy amount; never invent a full refund for a shipping-fee-only task. "
        "After a successful durable tool action, return finish on the next turn.\n"
        f"Return JSON only with this shape: {json.dumps(schema)}"
    )


def browser_action_count(history: list[Action]) -> int:
    return len([action for action in history if action.type != "tool"])


def tool_action_count(history: list[Action]) -> int:
    return len([action for action in history if action.type == "tool"])


def visited_app_surfaces(task: TaskSpec, observation: Observation, history: list[Action]) -> list[AppSurface]:
    visited: list[AppSurface] = []
    if observation.app_surface:
        visited.append(observation.app_surface)
    for action in history:
        for key in ("app_surface", "resulting_app_surface"):
            surface = action.payload.get(key)
            if surface in PROCESS_SURFACE_ROUTES:
                visited.append(surface)
    ordered = [surface for surface in task.required_apps if surface in set(visited)]
    extras = sorted(surface for surface in set(visited) if surface not in set(ordered))
    return ordered + extras


def missing_required_app_surfaces(
    task: TaskSpec,
    observation: Observation,
    history: list[Action],
) -> list[AppSurface]:
    visited = set(visited_app_surfaces(task, observation, history))
    return [surface for surface in task.required_apps if surface not in visited]


def suggested_process_routes(task: TaskSpec, missing_surfaces: list[AppSurface]) -> list[str]:
    return [format_surface_route(task, surface) for surface in missing_surfaces]


def format_surface_route(task: TaskSpec, surface: AppSurface) -> str:
    template = PROCESS_SURFACE_ROUTES[surface]
    values = {
        "customer_id": task.initial_state.customer_id,
        "order_id": task.initial_state.order_id or "",
        "ticket_id": task.initial_state.ticket_id,
    }
    return template.format(**values)


def parse_action(text: str) -> Action:
    cleaned = text.strip()
    cleaned = strip_markdown_fence(cleaned)
    try:
        data: Any = json.loads(cleaned)
    except json.JSONDecodeError:
        return invalid_action("json_parse_error", text[:500])
    if not isinstance(data, dict):
        return invalid_action("json_not_object", text[:500])
    repaired = repair_action_dict(data)
    try:
        return Action.model_validate(repaired)
    except ValidationError as exc:
        return invalid_action("schema_validation_error", str(exc)[:500], raw=repaired)


def strip_markdown_fence(text: str) -> str:
    if not text.startswith("```"):
        return text
    lines = text.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def repair_action_dict(data: dict[str, Any]) -> dict[str, Any]:
    repaired = dict(data)
    if "type" not in repaired:
        for alias in ("action", "action_type", "kind"):
            if alias in repaired:
                repaired["type"] = repaired[alias]
                break
    if "target" not in repaired:
        for alias in ("selector", "element", "url", "key"):
            if alias in repaired:
                repaired["target"] = repaired[alias]
                break
    if "value" not in repaired:
        for alias in ("text", "input", "option"):
            if alias in repaired:
                repaired["value"] = repaired[alias]
                break
    if "payload" not in repaired or repaired["payload"] is None:
        repaired["payload"] = {}
    return repaired


def invalid_action(reason: str, detail: str, raw: dict[str, Any] | None = None) -> Action:
    payload: dict[str, Any] = {
        "invalid_action": True,
        "failure_tag": "navigation_failure",
        "reason": reason,
        "detail": detail,
    }
    if raw is not None:
        payload["raw"] = raw
    return Action(type="finish", payload=payload)


def token_count(usage: object, field: str) -> int:
    if usage is None:
        return 0
    if isinstance(usage, dict):
        value = usage.get(field, 0)
    else:
        value = getattr(usage, field, 0)
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def response_text(response: object) -> str:
    output_text = getattr(response, "output_text", None)
    if isinstance(output_text, str):
        return output_text
    if isinstance(response, dict):
        output_text = response.get("output_text")
        if isinstance(output_text, str):
            return output_text
    return ""


def chat_completion_text(response: object) -> str:
    choices = get_value(response, "choices")
    if not isinstance(choices, list) or not choices:
        return ""
    first_choice = choices[0]
    message = get_value(first_choice, "message")
    content = get_value(message, "content")
    return content if isinstance(content, str) else ""


def get_value(value: object, field: str) -> object:
    if value is None:
        return None
    if isinstance(value, dict):
        return value.get(field)
    return getattr(value, field, None)


def resolve_provider_model(model: str, provider: str) -> str:
    if provider == "openrouter" and "/" not in model:
        return f"openai/{model}"
    return model
