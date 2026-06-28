from supportops.domain.models import WorldState
from supportops.domain.store import load_world, save_world


def get_world() -> WorldState:
    return load_world()


def persist_world(world: WorldState) -> None:
    save_world(world)
