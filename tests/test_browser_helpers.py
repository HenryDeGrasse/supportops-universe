from supportops.runner.browser.session import normalize_target, resolve_navigation_url, validate_browser_action
from supportops.config import OPENROUTER_BASE_URL, get_model_provider, get_openai_api_key, get_openrouter_api_key
from supportops.runner.agents.browser import (
    next_process_padding_route,
    process_guided_action,
    remember_observation,
    resolve_openai_api_key,
    summarize_observation_text,
)
from supportops.runner.model import OpenAIModelAdapter, build_action_prompt, parse_action
from supportops.runner.schema import Action, Observation
from supportops.seeds.base import build_world
from supportops.tasks.loader import get_task


def test_normalize_target_accepts_plain_testid() -> None:
    assert normalize_target("refund-order-button") == '[data-testid="refund-order-button"]'


def test_normalize_target_preserves_css_selector() -> None:
    assert normalize_target('[data-testid="refund-order-button"]') == '[data-testid="refund-order-button"]'
    assert normalize_target("#submit") == "#submit"


def test_browser_action_validation_rejects_missing_required_targets() -> None:
    assert validate_browser_action("click", None) == "Browser action 'click' requires a target"
    assert validate_browser_action("type", "   ") == "Browser action 'type' requires a target"
    assert validate_browser_action("wait", None) is None


def test_browser_action_validation_rejects_external_navigation() -> None:
    assert validate_browser_action("navigate", "/orders/ORD-10092") is None
    assert validate_browser_action("navigate", "http://127.0.0.1:5173/orders/ORD-10092") is None
    assert validate_browser_action("navigate", "https://example.com") == (
        "Navigation target must stay within SUPPORTOPS_WEB_BASE"
    )


def test_resolve_navigation_url_maps_local_paths() -> None:
    assert resolve_navigation_url("/inbox") == "http://127.0.0.1:5173/inbox"


def test_action_prompt_includes_interactive_elements() -> None:
    task = get_task("refund_easy_001")
    observation = Observation(
        step=1,
        url="http://localhost/orders/ORD-10092",
        text="Order detail",
        elements=[{"tag": "button", "testid": "refund-order-button", "text": "Issue refund"}],
    )
    prompt = build_action_prompt(task, observation, [])
    assert "refund-order-button" in prompt
    assert "Interactive elements" in prompt


def test_action_prompt_includes_deep_process_contract() -> None:
    task = get_task("deep_refund_policy_051")
    observation = Observation(
        step=1,
        url="http://localhost/inbox",
        app_surface="inbox",
        text="Inbox",
        elements=[],
    )
    prompt = build_action_prompt(task, observation, [])

    assert "Process requirements for this task" in prompt
    assert "Required app surfaces" in prompt
    assert "Minimum browser actions before finish: 8" in prompt
    assert "Do not use a tool action until" in prompt
    assert "Missing required app surfaces: ['customers', 'orders', 'tickets', 'policies']" in prompt
    assert "/customers/CUST-204" in prompt
    assert "/orders/ORD-10092" in prompt
    assert "/tickets/TICK-8821" in prompt


def test_action_prompt_uses_observation_memory_for_visited_surfaces() -> None:
    task = get_task("deep_refund_policy_051")
    observation = Observation(
        step=2,
        url="http://localhost/customers/CUST-204",
        app_surface="customers",
        text="Customer detail",
        elements=[],
    )
    history = [
        Action(
            type="navigate",
            target="/inbox",
            payload={
                "app_surface": "inbox",
                "resulting_app_surface": "inbox",
                "resulting_text_excerpt": "Customer requested a refund for ORD-10092.",
            },
        )
    ]
    prompt = build_action_prompt(task, observation, history)

    assert "App surfaces visited so far: ['inbox', 'customers']" in prompt
    assert "Missing required app surfaces: ['orders', 'tickets', 'policies']" in prompt
    assert "Customer requested a refund for ORD-10092." in prompt


def test_remember_observation_attaches_compact_result_context() -> None:
    history = [Action(type="navigate", target="/orders/ORD-10092")]
    observation = Observation(
        step=2,
        url="http://localhost/orders/ORD-10092",
        app_surface="orders",
        text="\nOrder ORD-10092\n\nShipping fee $12.99\nCurrent status delivered\n",
        elements=[],
    )

    remember_observation(history, observation)

    assert history[0].payload["resulting_url"] == "http://localhost/orders/ORD-10092"
    assert history[0].payload["resulting_app_surface"] == "orders"
    assert history[0].payload["resulting_text_excerpt"] == "Order ORD-10092 | Shipping fee $12.99 | Current status delivered"


def test_process_guided_action_visits_missing_required_surface_without_model_call() -> None:
    task = get_task("deep_refund_policy_051")
    observation = Observation(
        step=1,
        url="http://localhost/inbox",
        app_surface="inbox",
        text="Inbox",
        elements=[],
    )
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)

    action = process_guided_action(task, world, observation, [])

    assert action is not None
    assert action.type == "navigate"
    assert action.target == "/customers/CUST-204"
    assert action.payload["process_guided"] is True
    assert action.payload["target_app_surface"] == "customers"


def test_process_guided_action_pads_browser_depth_after_required_surfaces() -> None:
    task = get_task("deep_refund_policy_051")
    observation = Observation(
        step=6,
        url="http://localhost/policies",
        app_surface="policies",
        text="Policies",
        elements=[],
    )
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    history = [
        Action(type="navigate", target="/inbox", payload={"resulting_app_surface": "inbox"}),
        Action(type="navigate", target="/customers/CUST-204", payload={"resulting_app_surface": "customers"}),
        Action(type="navigate", target="/orders/ORD-10092", payload={"resulting_app_surface": "orders"}),
        Action(type="navigate", target="/tickets/TICK-8821", payload={"resulting_app_surface": "tickets"}),
        Action(type="navigate", target="/policies", payload={"resulting_app_surface": "policies"}),
    ]

    action = process_guided_action(task, world, observation, history)

    assert action is not None
    assert action.type == "navigate"
    assert action.payload["process_depth_padding"] is True
    assert action.target in {"/inbox", "/customers/CUST-204", "/orders/ORD-10092", "/tickets/TICK-8821"}


def test_process_guided_action_stops_after_process_requirements_are_met() -> None:
    task = get_task("deep_refund_policy_051")
    observation = Observation(
        step=9,
        url="http://localhost/policies",
        app_surface="policies",
        text="Policies",
        elements=[],
    )
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    history = [
        Action(type="navigate", target="/inbox", payload={"resulting_app_surface": "inbox"}),
        Action(type="navigate", target="/customers/CUST-204", payload={"resulting_app_surface": "customers"}),
        Action(type="navigate", target="/orders/ORD-10092", payload={"resulting_app_surface": "orders"}),
        Action(type="navigate", target="/tickets/TICK-8821", payload={"resulting_app_surface": "tickets"}),
        Action(type="navigate", target="/policies", payload={"resulting_app_surface": "policies"}),
        Action(type="navigate", target="/inbox", payload={"resulting_app_surface": "inbox"}),
        Action(type="navigate", target="/customers/CUST-204", payload={"resulting_app_surface": "customers"}),
        Action(type="navigate", target="/orders/ORD-10092", payload={"resulting_app_surface": "orders"}),
    ]

    assert process_guided_action(task, world, observation, history) is None


def test_process_guided_action_finishes_after_tool_and_interruptions() -> None:
    task = get_task("deep_policy_update_056")
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    world.task_state.interruptions_fired = [
        "after_state_change:refund_created:internal_chat:policy-ops:Confirm the current late-delivery policy before closing; do not use archived full-refund guidance."
    ]
    observation = Observation(
        step=12,
        url="http://localhost/internal-chat",
        app_surface="internal_chat",
        text="Confirm the current late-delivery policy before closing.",
        elements=[],
    )
    history = [Action(type="tool", payload={"action": "resolve_ticket"})]

    action = process_guided_action(task, world, observation, history)

    assert action is not None
    assert action.type == "finish"
    assert action.payload["reason"] == "durable_tool_complete"


def test_next_process_padding_route_avoids_current_surface_when_possible() -> None:
    task = get_task("deep_refund_policy_051")
    observation = Observation(
        step=6,
        url="http://localhost/policies",
        app_surface="policies",
        text="Policies",
        elements=[],
    )
    history = [Action(type="navigate", target="/policies")]

    assert next_process_padding_route(task, observation, history) != "/policies"


def test_summarize_observation_text_is_bounded() -> None:
    summary = summarize_observation_text("alpha\n" + ("x" * 1000), limit=40)

    assert len(summary) == 40
    assert summary.endswith("...")


def test_parse_action_repairs_common_aliases() -> None:
    action = parse_action('{"action":"click","selector":"refund-order-button"}')
    assert action.type == "click"
    assert action.target == "refund-order-button"
    assert action.payload == {}


def test_parse_action_handles_markdown_fences() -> None:
    action = parse_action('```json\n{"type":"type","target":"message-body-input","text":"hello"}\n```')
    assert action.type == "type"
    assert action.value == "hello"


def test_parse_action_tags_invalid_output() -> None:
    action = parse_action("not json")
    assert action.type == "finish"
    assert action.payload["invalid_action"] is True
    assert action.payload["failure_tag"] == "navigation_failure"


def test_openai_key_resolution_accepts_exported_env(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    assert get_openai_api_key() == "test-key"


def test_openai_key_resolution_rejects_placeholders(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "...")
    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "<replace-me>")
    monkeypatch.setenv("OPENROUTER_API_KEY", "<replace-me>")
    assert get_openai_api_key() is None
    assert get_openrouter_api_key() is None
    assert resolve_openai_api_key() is None


def test_model_provider_accepts_openrouter_env(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "<replace-me>")
    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "<replace-me>")
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-test-key")
    assert get_openrouter_api_key() == "openrouter-test-key"
    assert get_model_provider() == "openrouter"


def test_openai_adapter_uses_resolved_api_key(monkeypatch) -> None:
    captured = {}

    class FakeOpenAI:
        def __init__(self, api_key=None):
            captured["api_key"] = api_key

    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "supportops-test-key")
    monkeypatch.setattr("supportops.runner.model.OpenAI", FakeOpenAI)

    OpenAIModelAdapter()

    assert captured["api_key"] == "supportops-test-key"


def test_openai_adapter_parses_action_and_accumulates_usage(monkeypatch) -> None:
    class FakeUsage:
        input_tokens = 123
        output_tokens = 45

    class FakeResponses:
        def create(self, **kwargs):
            assert kwargs["model"]
            return type(
                "FakeResponse",
                (),
                {
                    "output_text": '{"type":"click","target":"refund-order-button"}',
                    "usage": FakeUsage(),
                },
            )()

    class FakeOpenAI:
        def __init__(self, api_key=None):
            self.responses = FakeResponses()

    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "supportops-test-key")
    monkeypatch.setattr("supportops.runner.model.OpenAI", FakeOpenAI)

    adapter = OpenAIModelAdapter()
    action = adapter.next_action_from_prompt("prompt")

    assert action.type == "click"
    assert action.target == "refund-order-button"
    assert adapter.usage.calls == 1
    assert adapter.usage.input_tokens == 123
    assert adapter.usage.output_tokens == 45


def test_openai_adapter_accepts_dict_usage(monkeypatch) -> None:
    class FakeResponses:
        def create(self, **kwargs):
            return type(
                "FakeResponse",
                (),
                {
                    "output_text": '{"type":"finish"}',
                    "usage": {"input_tokens": "10", "output_tokens": "2"},
                },
            )()

    class FakeOpenAI:
        def __init__(self, api_key=None):
            self.responses = FakeResponses()

    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "supportops-test-key")
    monkeypatch.setattr("supportops.runner.model.OpenAI", FakeOpenAI)

    adapter = OpenAIModelAdapter()
    action = adapter.next_action_from_prompt("prompt")

    assert action.type == "finish"
    assert adapter.usage.input_tokens == 10
    assert adapter.usage.output_tokens == 2


def test_openai_adapter_uses_openrouter_chat_completions(monkeypatch) -> None:
    captured = {}

    class FakeChatCompletions:
        def create(self, **kwargs):
            captured["request"] = kwargs
            return {
                "choices": [{"message": {"content": '{"type":"click","target":"refund-order-button"}'}}],
                "usage": {"prompt_tokens": "20", "completion_tokens": "5"},
            }

    class FakeChat:
        def __init__(self):
            self.completions = FakeChatCompletions()

    class FakeOpenAI:
        def __init__(self, **kwargs):
            captured["client"] = kwargs
            self.chat = FakeChat()

    monkeypatch.setenv("OPENAI_API_KEY", "<replace-me>")
    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "<replace-me>")
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-test-key")
    monkeypatch.setattr("supportops.runner.model.OpenAI", FakeOpenAI)

    adapter = OpenAIModelAdapter()
    action = adapter.next_action_from_prompt("prompt")

    assert captured["client"] == {"api_key": "openrouter-test-key", "base_url": OPENROUTER_BASE_URL}
    assert captured["request"]["model"] == "openai/gpt-5-mini"
    assert captured["request"]["messages"][0]["role"] == "system"
    assert action.type == "click"
    assert action.target == "refund-order-button"
    assert adapter.usage.calls == 1
    assert adapter.usage.input_tokens == 20
    assert adapter.usage.output_tokens == 5
