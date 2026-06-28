from dataclasses import dataclass
from typing import Any

from supportops.tasks.loader import get_task
from supportops.tasks.schema import TaskSpec


@dataclass
class SupportOpsBrowserGymTask:
    task_id: str

    def __post_init__(self) -> None:
        self.task: TaskSpec = get_task(self.task_id)

    @property
    def goal(self) -> str:
        return self.task.instruction

    @property
    def start_url(self) -> str:
        return self.task.start_url

    def make_observation(self, *, url: str | None = None, dom: str | None = None, screenshot: str | None = None) -> dict[str, Any]:
        return {
            "task_id": self.task.task_id,
            "instruction": self.task.instruction,
            "url": url or self.task.start_url,
            "dom": dom,
            "screenshot": screenshot,
        }

    def action_space(self) -> list[str]:
        return ["click", "type", "select", "scroll", "navigate", "send_msg_to_user", "finish"]


def export_task(task_id: str) -> dict[str, Any]:
    task = SupportOpsBrowserGymTask(task_id)
    return {
        "task_id": task.task.task_id,
        "goal": task.goal,
        "start_url": task.start_url,
        "actions": task.action_space(),
    }
