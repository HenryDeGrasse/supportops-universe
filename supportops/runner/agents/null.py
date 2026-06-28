from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec


class NullAgent:
    name = "null"

    def run(self, task: TaskSpec, world: WorldState, trace) -> WorldState:
        trace.write(0, "observation", {"instruction": task.instruction})
        trace.write(1, "browser_action", {"action": "finish", "reason": "null agent"})
        return world
