from pathlib import Path

import yaml

from supportops.tasks.schema import TaskSpec, load_task

TASK_DIR = Path(__file__).parent / "specs"
SUITE_DIR = Path(__file__).parent / "suites"


def get_task(task_id: str) -> TaskSpec:
    path = TASK_DIR / f"{task_id}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Unknown task: {task_id}")
    return load_task(str(path))


def list_tasks(suite: str | None = None) -> list[TaskSpec]:
    if suite:
        suite_path = SUITE_DIR / f"{suite}.yaml"
        if suite_path.exists():
            data = yaml.safe_load(suite_path.read_text())
            return [get_task(task_id) for task_id in data["task_ids"]]
        raise FileNotFoundError(f"Unknown suite: {suite}")
    return [load_task(str(path)) for path in sorted(TASK_DIR.glob("*.yaml"))]
