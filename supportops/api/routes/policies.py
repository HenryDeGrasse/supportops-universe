from fastapi import APIRouter, HTTPException

from supportops.api.deps import get_world

router = APIRouter()


@router.get("")
def list_policies(q: str | None = None) -> list[dict]:
    world = get_world()
    policies = world.policies
    if q:
        needle = q.lower()
        policies = [
            p
            for p in policies
            if needle in p.title.lower() or needle in p.body_md.lower() or needle in p.policy_id.lower()
        ]
    return [p.model_dump(mode="json") for p in sorted(policies, key=lambda p: (p.title, not p.current, p.version))]


@router.get("/search")
def search_policies(q: str) -> list[dict]:
    return list_policies(q)


@router.get("/{policy_id}/compare")
def compare_policy(policy_id: str) -> dict:
    world = get_world()
    policy = next((p for p in world.policies if p.policy_id == policy_id), None)
    if not policy:
        raise HTTPException(404, "Policy not found")
    related = None
    if policy.supersedes_policy_id:
        related = next((p for p in world.policies if p.policy_id == policy.supersedes_policy_id), None)
    else:
        related = next((p for p in world.policies if p.supersedes_policy_id == policy.policy_id), None)
    return {
        "policy": policy.model_dump(mode="json"),
        "related_policy": related.model_dump(mode="json") if related else None,
        "relationship": relationship_label(policy, related),
    }


@router.get("/{policy_id}")
def get_policy(policy_id: str) -> dict:
    world = get_world()
    policy = next((p for p in world.policies if p.policy_id == policy_id), None)
    if not policy:
        raise HTTPException(404, "Policy not found")
    return policy.model_dump(mode="json")


def relationship_label(policy, related) -> str | None:
    if related is None:
        return None
    if policy.supersedes_policy_id == related.policy_id:
        return "selected_supersedes_related"
    if related.supersedes_policy_id == policy.policy_id:
        return "related_supersedes_selected"
    return "related_version"
