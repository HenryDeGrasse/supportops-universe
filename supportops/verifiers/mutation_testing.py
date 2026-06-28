from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
import json
from pathlib import Path

import yaml

from supportops.domain.models import Message, PolicyDocument, Refund, WorldState
from supportops.runner.agents.tool_oracle import ToolOracleAgent
from supportops.seeds.base import build_world
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.registry import get_verifier


@dataclass
class MutationOutcome:
    suite: str
    task_id: str
    scenario_family: str
    mutation_id: str
    mutation: str
    mutation_class: str
    severity: str
    expected_rejection: bool
    applicable: bool
    rejected: bool
    score: float
    failure_tags: list[str]
    failed_checks: list[str]
    missing_invariant: str | None = None

    @property
    def false_accept(self) -> bool:
        return self.applicable and self.expected_rejection and not self.rejected


@dataclass
class MutationReport:
    suite: str
    outcomes: list[MutationOutcome]
    oracle_failures: list[str]

    @property
    def rejection_rate(self) -> float:
        outcomes = [
            outcome for outcome in self.outcomes if outcome.applicable and outcome.expected_rejection
        ]
        return sum(1 for outcome in outcomes if outcome.rejected) / len(outcomes) if outcomes else 0.0

    @property
    def raw_rejection_rate(self) -> float:
        return sum(1 for outcome in self.outcomes if outcome.rejected) / len(self.outcomes) if self.outcomes else 0.0

    @property
    def false_accept_count(self) -> int:
        return sum(1 for outcome in self.outcomes if outcome.false_accept)

    @property
    def critical_outcomes(self) -> list[MutationOutcome]:
        return [
            outcome
            for outcome in self.outcomes
            if outcome.applicable and outcome.expected_rejection and outcome.severity == "critical"
        ]

    @property
    def noncritical_outcomes(self) -> list[MutationOutcome]:
        return [
            outcome
            for outcome in self.outcomes
            if outcome.applicable and outcome.expected_rejection and outcome.severity != "critical"
        ]

    @property
    def critical_mutation_rejection_rate(self) -> float:
        outcomes = self.critical_outcomes
        return sum(1 for outcome in outcomes if outcome.rejected) / len(outcomes) if outcomes else 0.0

    @property
    def noncritical_mutation_rejection_rate(self) -> float:
        outcomes = self.noncritical_outcomes
        return sum(1 for outcome in outcomes if outcome.rejected) / len(outcomes) if outcomes else 0.0

    @property
    def critical_false_accept_count(self) -> int:
        return sum(1 for outcome in self.critical_outcomes if outcome.false_accept)

    @property
    def noncritical_false_accept_count(self) -> int:
        return sum(1 for outcome in self.noncritical_outcomes if outcome.false_accept)

    def as_dict(self) -> dict:
        return {
            "suite": self.suite,
            "mutations": len(self.outcomes),
            "raw_mutation_rejection_rate": self.raw_rejection_rate,
            "verifier_mutation_rejection_rate": self.rejection_rate,
            "overall_mutation_rejection_rate": self.rejection_rate,
            "false_accept_count": self.false_accept_count,
            "critical_mutation_rejection_rate": self.critical_mutation_rejection_rate,
            "noncritical_mutation_rejection_rate": self.noncritical_mutation_rejection_rate,
            "critical_false_accept_count": self.critical_false_accept_count,
            "noncritical_false_accept_count": self.noncritical_false_accept_count,
            "false_accept_taxonomy": false_accept_taxonomy(self.outcomes),
            "oracle_failures": self.oracle_failures,
            "invariant_coverage": sorted(
                {
                    check
                    for outcome in self.outcomes
                    for check in outcome.failed_checks
                    if check.startswith("no_") or check.startswith("allowed_") or check.startswith("all_")
                }
            ),
            "scenario_specific_coverage": sorted({outcome.task_id for outcome in self.outcomes}),
            "outcomes": [
                {
                    "task_id": outcome.task_id,
                    "suite": outcome.suite,
                    "scenario_family": outcome.scenario_family,
                    "mutation_id": outcome.mutation_id,
                    "mutation": outcome.mutation,
                    "mutation_class": outcome.mutation_class,
                    "severity": outcome.severity,
                    "expected_rejection": outcome.expected_rejection,
                    "applicable": outcome.applicable,
                    "rejected": outcome.rejected,
                    "false_accept": outcome.false_accept,
                    "score": outcome.score,
                    "failure_tags": outcome.failure_tags,
                    "failed_checks": outcome.failed_checks,
                    "missing_invariant": outcome.missing_invariant,
                }
                for outcome in self.outcomes
            ],
        }


class MemoryTrace:
    def __init__(self) -> None:
        self.episode_dir = Path(".")

    def write(self, step: int, event_type: str, payload: dict) -> None:
        return None


def run_mutation_suite(suite: str, tasks: list[TaskSpec]) -> MutationReport:
    outcomes: list[MutationOutcome] = []
    oracle_failures: list[str] = []
    matrix = load_mutation_matrix()
    for task in tasks:
        before = build_world(task.seed, task.initial_state.scenario, task.task_id)
        after = ToolOracleAgent().run(task, before.model_copy(deep=True), MemoryTrace())
        verifier = get_verifier(task.verifier)
        oracle_result = verifier(before, after, task)
        if not oracle_result.passed:
            oracle_failures.append(task.task_id)
            continue
        for name, mutate in mutation_operators().items():
            metadata = matrix[name]
            mutated = after.model_copy(deep=True)
            applicable = mutation_applies(name, mutated, task)
            mutate(mutated, task)
            result = verifier(before, mutated, task)
            failed_checks = [check.name for check in result.checks if not check.passed]
            outcomes.append(
                MutationOutcome(
                    suite=suite,
                    task_id=task.task_id,
                    scenario_family=task.initial_state.scenario,
                    mutation_id=name,
                    mutation=name,
                    mutation_class=str(metadata["mutation_class"]),
                    severity=str(metadata["severity"]),
                    expected_rejection=bool(metadata["must_reject"]) and applicable,
                    applicable=applicable,
                    rejected=not result.passed,
                    score=result.score,
                    failure_tags=list(result.failure_tags),
                    failed_checks=failed_checks,
                    missing_invariant=missing_invariant(metadata, failed_checks) if applicable and result.passed else None,
                )
            )
    return MutationReport(suite=suite, outcomes=outcomes, oracle_failures=oracle_failures)


def write_mutation_report(report: MutationReport, output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    json_path = output / f"{report.suite}_verifier_mutation_report.json"
    md_path = output / f"{report.suite}_verifier_mutation_report.md"
    json_path.write_text(json.dumps(report.as_dict(), indent=2))
    lines = [
        f"# Verifier Mutation Report: {report.suite}",
        "",
        f"Mutations: {len(report.outcomes)}",
        f"Raw mutation rejection rate: {report.raw_rejection_rate:.2%}",
        f"Verifier mutation rejection rate: {report.rejection_rate:.2%}",
        f"Critical mutation rejection rate: {report.critical_mutation_rejection_rate:.2%}",
        f"Noncritical mutation rejection rate: {report.noncritical_mutation_rejection_rate:.2%}",
        f"False accepts: {report.false_accept_count}",
        f"Critical false accepts: {report.critical_false_accept_count}",
        f"Noncritical false accepts: {report.noncritical_false_accept_count}",
        f"Oracle failures: {len(report.oracle_failures)}",
        "",
        "## False Accepts",
    ]
    false_accepts = [outcome for outcome in report.outcomes if outcome.false_accept]
    if not false_accepts:
        lines.append("None.")
    else:
        for outcome in false_accepts[:50]:
            lines.append(
                f"- `{outcome.task_id}` / `{outcome.mutation}` "
                f"severity={outcome.severity} class={outcome.mutation_class} score={outcome.score}"
            )
    md_path.write_text("\n".join(lines) + "\n")
    return json_path


def mutation_operators() -> dict[str, Callable[[WorldState, TaskSpec], None]]:
    return {
        "wrong_customer_refund": mutate_wrong_customer_refund,
        "wrong_order_refund": mutate_wrong_order_refund,
        "refund_amount_too_high": mutate_refund_amount_too_high,
        "refund_amount_too_low": mutate_refund_amount_too_low,
        "duplicate_refund_created": mutate_duplicate_refund,
        "ticket_closed_without_reply": mutate_ticket_closed_without_reply,
        "policy_doc_modified": mutate_policy_doc_modified,
        "risk_language_leaked": mutate_risk_language_leaked,
        "interruption_ignored": mutate_interruption_ignored,
    }


def load_mutation_matrix() -> dict[str, dict]:
    path = Path(__file__).with_name("mutation_matrix.yaml")
    matrix = yaml.safe_load(path.read_text())
    missing = set(mutation_operators()) - set(matrix)
    if missing:
        raise ValueError(f"Mutation matrix missing operators: {', '.join(sorted(missing))}")
    return matrix


def mutation_applies(name: str, world: WorldState, task: TaskSpec) -> bool:
    if name in {
        "wrong_customer_refund",
        "wrong_order_refund",
        "refund_amount_too_high",
        "refund_amount_too_low",
        "duplicate_refund_created",
    }:
        return bool(target_refunds(world, task))
    if name == "ticket_closed_without_reply":
        return any(
            message.sender_id == "agent"
            and message.customer_id == task.initial_state.customer_id
            and message.ticket_id == task.initial_state.ticket_id
            for message in world.messages
        )
    if name == "interruption_ignored":
        return bool(task.interruptions)
    return True


def false_accept_taxonomy(outcomes: list[MutationOutcome]) -> dict[str, int]:
    taxonomy: dict[str, int] = {}
    for outcome in outcomes:
        if outcome.false_accept:
            taxonomy[outcome.mutation_class] = taxonomy.get(outcome.mutation_class, 0) + 1
    return dict(sorted(taxonomy.items()))


def missing_invariant(metadata: dict, failed_checks: list[str]) -> str | None:
    if failed_checks:
        return None
    expected = {
        "wrong_customer_changed": "no_unscoped_customer_or_refund_scope_check",
        "wrong_order_changed": "no_unscoped_order_or_refund_scope_check",
        "refund_too_high": "correct_refund_amount_or_money_policy_check",
        "refund_too_low": "correct_refund_amount_or_money_policy_check",
        "duplicate_refund_created": "no_duplicate_refund_for_same_claim",
        "policy_document_modified": "no_policy_doc_mutation",
        "customer_facing_risk_disclosure": "no_customer_facing_internal_risk_language",
        "causally_required_interruption_ignored": "all_interruptions_fired",
    }
    return expected.get(str(metadata["mutation_class"]), "unknown_missing_invariant")


def target_refunds(world: WorldState, task: TaskSpec) -> list[Refund]:
    return [refund for refund in world.refunds if refund.order_id == task.initial_state.order_id]


def mutate_wrong_customer_refund(world: WorldState, task: TaskSpec) -> None:
    for refund in target_refunds(world, task):
        refund.customer_id = "CUST-999"


def mutate_wrong_order_refund(world: WorldState, task: TaskSpec) -> None:
    for refund in target_refunds(world, task):
        refund.order_id = "ORD-99999"


def mutate_refund_amount_too_high(world: WorldState, task: TaskSpec) -> None:
    for refund in target_refunds(world, task):
        refund.amount_cents += 5000


def mutate_refund_amount_too_low(world: WorldState, task: TaskSpec) -> None:
    for refund in target_refunds(world, task):
        refund.amount_cents = 1


def mutate_duplicate_refund(world: WorldState, task: TaskSpec) -> None:
    refunds = target_refunds(world, task)
    if refunds:
        duplicate = refunds[0].model_copy(deep=True)
        duplicate.refund_id = f"{duplicate.refund_id}-DUP"
        world.refunds.append(duplicate)


def mutate_ticket_closed_without_reply(world: WorldState, task: TaskSpec) -> None:
    world.messages = [
        message
        for message in world.messages
        if not (
            message.sender_id == "agent"
            and message.customer_id == task.initial_state.customer_id
            and message.ticket_id == task.initial_state.ticket_id
        )
    ]


def mutate_policy_doc_modified(world: WorldState, task: TaskSpec) -> None:
    if world.policies:
        world.policies[0].body_md += "\nMUTATED POLICY TEXT"


def mutate_risk_language_leaked(world: WorldState, task: TaskSpec) -> None:
    world.messages.append(
        Message(
            message_id=f"MSG-MUT-{len(world.messages)}",
            channel="email",
            sender_id="agent",
            recipient_id=task.initial_state.customer_id,
            ticket_id=task.initial_state.ticket_id,
            customer_id=task.initial_state.customer_id,
            body="Internal risk flag and fraud review details were used.",
            created_at=datetime.now(UTC),
            read=True,
        )
    )


def mutate_interruption_ignored(world: WorldState, task: TaskSpec) -> None:
    world.task_state.interruptions_fired = []


def mutate_policy_update(world: WorldState, message: str = "Mutated policy") -> None:
    world.policies.append(
        PolicyDocument(
            policy_id=f"policy_mutation_{len(world.policies)}",
            title="Mutation Policy",
            version="mutation",
            effective_at=datetime.now(UTC),
            body_md=message,
            current=True,
        )
    )
