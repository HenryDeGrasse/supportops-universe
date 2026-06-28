from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel

from supportops.domain.store import diff_world, load_world, save_world, snapshot_world
from supportops.seeds.base import build_world
from supportops.tasks.loader import get_task

ADMIN_HEADER_VALUE = "true"


def require_admin(x_supportops_admin: str | None = Header(default=None)) -> None:
    if x_supportops_admin != ADMIN_HEADER_VALUE:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


router = APIRouter(dependencies=[Depends(require_admin)])


class ResetIn(BaseModel):
    seed: int = 42
    scenario: str = "base"
    task_id: str | None = None


@router.post("/reset")
def reset(payload: ResetIn) -> dict:
    seed = payload.seed
    scenario = payload.scenario
    task_id = payload.task_id
    if payload.task_id:
        try:
            task = get_task(payload.task_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        seed = task.seed
        scenario = task.initial_state.scenario
        task_id = task.task_id
    try:
        world = build_world(seed, scenario, task_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    before = load_world()
    save_world(world, "current")
    save_world(world, "initial")
    return {"state": world.model_dump(mode="json"), "diff": diff_world(before, world)}


@router.get("/state")
def state() -> dict:
    return snapshot_world()


@router.get("/diff")
def diff() -> dict:
    initial = load_world("initial")
    current = load_world("current")
    return diff_world(initial, current)


@router.get("/task")
def task() -> dict:
    return load_world().task_state.model_dump(mode="json")
