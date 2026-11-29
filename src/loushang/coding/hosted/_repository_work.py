"""Repository-specific command selection inside the original guarded invocation."""

from __future__ import annotations

import json

from loushang.coding.adapters._goal_repository_review import REPOSITORY_REVIEW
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


async def drive_repository(invocation):
    owner, setup = invocation.owner, invocation.setup
    goal_id, task = setup.goal_id, setup.repository.task

    fail = invocation._fail_goal

    async def command(action, **fields):
        invocation.checkpoint()
        await invocation._execute_counted_goal_command(setup.config.max_advances, action, **fields)

    while invocation.advances < setup.config.max_advances:
        invocation.checkpoint()
        if owner.controller.fenced or not invocation._recording_available():
            return fail("work_recording_unavailable")
        try:
            task.snapshot()
        except Exception:
            return fail("task_changed")
        view = await owner.query(goal_id)
        invocation.checkpoint()
        if view.goal.status == "completed":
            if invocation._has_current_goal_evidence(view) and invocation._recording_available():
                return invocation._complete_goal()
            return fail("goal_evidence_unavailable")
        if view.goal.status != "active" or setup.allowance.fenced:
            return fail("goal_stopped")
        batches = owner.controller.history.batches
        last = batches[-1] if batches else None
        phase = last.source.get("phase") if last is not None else None
        run = (
            owner._work.get_run_for_operation(last.operation_id)
            if last is not None
            else None
        )
        state = view.goal
        if phase == "review":
            return fail(
                "review_rejected"
                if view.reason == "review_rejected"
                else "goal_evidence_unavailable"
            )
        if phase == "verification":
            if view.reason != "review_required":
                return fail("verification_failed")
            failure = await invocation._request_trusted_goal_review(
                setup.config.max_advances,
                read_material=lambda: review_material(owner, goal_id),
                reviewer=setup.config.reviewer,
                reviewer_id=setup.config.reviewer_id,
                record=REPOSITORY_REVIEW,
                read_basis=owner.review_basis,
                submit_review=owner.submit_review,
            )
            if failure is not None:
                return failure
        elif phase == "repair":
            if run is None or run.status != "completed":
                return fail("repair_failed")
            if invocation.advances + 2 > setup.config.max_advances:
                return fail("advance_budget_exhausted")
            invocation.reason = "verifying"
            await command(
                owner.verify_current,
                command_id=f"{invocation.execution_id}:verify",
                revision=state.revision,
                epoch=state.epoch,
                expected_inventory=task.snapshot(),
            )
        else:
            if run is not None and run.status != "completed":
                return fail("goal_stopped")
            invocation.reason = "planning"
            await command(
                owner.advance,
                command_id=f"{invocation.execution_id}:advance:{invocation.advances}",
                revision=state.revision,
                epoch=state.epoch,
            )
            batches = owner.controller.history.batches
            last = batches[-1] if batches else None
            if last is not None and last.source.get("phase") == "repair" and last.run_receipt:
                run = owner._work.get_run(last.run_receipt)
                if run.status == "completed":
                    invocation.begin_closeout()
        # Final original command may be the sixth. Observe it without a seventh.
        invocation.checkpoint()
        if owner.controller.fenced or not invocation._recording_available():
            return fail("work_recording_unavailable")
        view = await owner.query(goal_id)
        invocation.checkpoint()
        if view.goal.status == "completed" and invocation._has_current_goal_evidence(view):
            if not invocation._recording_available():
                return fail("work_recording_unavailable")
            return invocation._complete_goal()
        if view.reason == "review_rejected":
            return fail("review_rejected")
    return fail("advance_budget_exhausted")
