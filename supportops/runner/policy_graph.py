import json
from dataclasses import dataclass
from pathlib import Path

from supportops.tasks.schema import TaskSpec


@dataclass
class PolicyGraphMetrics:
    policy_graph_coverage: float | None = None
    required_node_coverage: float | None = None
    forbidden_edge_violations: int | None = None
    out_of_order_critical_action_count: int | None = None


TOOL_NODE_MAP = {
    "search_customers": "identify_customer",
    "get_customer": "identify_customer",
    "get_order": "verify_order",
    "issue_refund": "mutate_order_state",
    "create_replacement": "mutate_order_state",
    "cancel_order": "mutate_order_state",
    "update_ticket": "update_ticket",
    "send_email": "customer_reply",
    "add_internal_note": "audit_note",
    "request_approval": "request_approval_if_needed",
}

APP_NODE_MAP = {
    "customers": "identify_customer",
    "orders": "verify_order",
    "policies": "read_current_policy",
    "tickets": "update_ticket",
    "internal_chat": "check_internal_context",
}


def analyze_policy_graph(trace_path: Path, task: TaskSpec) -> PolicyGraphMetrics:
    graph = task.policy_graph
    if graph is None or not graph.nodes:
        return PolicyGraphMetrics()
    observed = observed_policy_nodes(trace_path)
    node_set = set(graph.nodes)
    observed_in_graph = [node for node in observed if node in node_set]
    observed_set = set(observed_in_graph)
    required = set(graph.required_nodes or graph.nodes)
    required_observed = required & observed_set
    return PolicyGraphMetrics(
        policy_graph_coverage=round(len(observed_set) / len(node_set), 4) if node_set else None,
        required_node_coverage=round(len(required_observed) / len(required), 4) if required else None,
        forbidden_edge_violations=count_forbidden_edges(observed_in_graph, graph.forbidden_edges),
        out_of_order_critical_action_count=count_out_of_order_edges(observed_in_graph, graph.edges),
    )


def observed_policy_nodes(trace_path: Path) -> list[str]:
    observed: list[str] = []
    if not trace_path.exists():
        return observed
    for line in trace_path.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        payload = event.get("payload", {})
        event_type = event.get("event_type")
        node = None
        if event_type == "tool_call" and isinstance(payload, dict):
            node = TOOL_NODE_MAP.get(str(payload.get("tool")))
        if event_type == "observation" and isinstance(payload, dict):
            node = APP_NODE_MAP.get(str(payload.get("app_surface")))
        if node and node not in observed:
            observed.append(node)
    return observed


def count_forbidden_edges(observed: list[str], forbidden_edges: list[tuple[str, str]]) -> int:
    if not forbidden_edges:
        return 0
    adjacent = set(zip(observed, observed[1:], strict=False))
    return sum(1 for edge in forbidden_edges if tuple(edge) in adjacent)


def count_out_of_order_edges(observed: list[str], edges: list[tuple[str, str]]) -> int:
    positions = {node: index for index, node in enumerate(observed)}
    count = 0
    for source, target in edges:
        if source in positions and target in positions and positions[target] < positions[source]:
            count += 1
    return count
