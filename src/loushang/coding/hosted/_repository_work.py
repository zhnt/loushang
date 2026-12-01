"""Repository evidence for a trusted review of current verification."""

from __future__ import annotations

import json

from loushang.harnesswork.goal.records import canonical, freeze


def review_material(owner, goal_id):
    identity, verification = owner._review_evidence(goal_id)
    if not verification["passed"]:
        raise ValueError("current full verification required")
    task = owner._profile.task
    candidate = task.read_files(task.allowed, identity["inventory"])
    initial = dict(task.initial)
    from loushang.coding.adapters._goal_repository_task import digest

    if any(
        digest(v.encode()) != task.config["workspace_start"][n]
        for n, v in initial.items()
    ):
        raise ValueError("initial material changed")
    material = dict(
        identity=identity,
        requirements=task.config["requirements"],
        initial=initial,
        candidate=candidate,
        verification=verification,
    )
    encoded = canonical(material).encode()
    if len(encoded) > 4 * 1024 * 1024:
        raise ValueError("review material exceeds limit")
    return json.loads(canonical(identity)), freeze(json.loads(encoded))
