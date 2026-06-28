import json
import sqlite3
from pathlib import Path

from supportops.config import settings
from supportops.domain.models import WorldState


def _db_path() -> Path:
    if settings.database_url.startswith("sqlite:///"):
        return Path(settings.database_url.replace("sqlite:///", "", 1))
    return Path("supportops.db")


def init_db() -> None:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute("create table if not exists kv (key text primary key, value text not null)")


def save_world(world: WorldState, key: str = "current") -> None:
    init_db()
    payload = world.model_dump_json()
    with sqlite3.connect(_db_path()) as conn:
        conn.execute(
            "insert into kv(key, value) values (?, ?) "
            "on conflict(key) do update set value=excluded.value",
            (key, payload),
        )


def load_world(key: str = "current") -> WorldState:
    init_db()
    with sqlite3.connect(_db_path()) as conn:
        row = conn.execute("select value from kv where key = ?", (key,)).fetchone()
    if not row:
        world = WorldState()
        save_world(world, key)
        return world
    return WorldState.model_validate(json.loads(row[0]))


def snapshot_world(key: str = "current") -> dict:
    return load_world(key).model_dump(mode="json")


def diff_world(before: WorldState, after: WorldState) -> dict:
    diff: dict[str, dict[str, object]] = {}
    before_data = before.model_dump(mode="json")
    after_data = after.model_dump(mode="json")
    for key, before_value in before_data.items():
        after_value = after_data.get(key)
        if before_value != after_value:
            diff[key] = {"before": before_value, "after": after_value}
    return diff
