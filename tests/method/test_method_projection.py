from __future__ import annotations

import json

import pytest

from loushang.method import (
    MethodApplicability,
    MethodCompiler,
    MethodDescriptor,
    MethodPlan,
    MethodProjection,
    MethodProjector,
    MethodStep,
)

_COMPOSITION_HINTS = {
    "allowed_skills": "review",
    "suggested_tools": ["search", 7, "", "read"],
    "expected_artifacts": ("report",),
    "approval_gates": ["publish"],
}


def _assert_composition_hints(projection: MethodProjection) -> None:
    assert projection.allowed_skills == ("review",)
    assert projection.suggested_tools == ("search", "read")
    assert projection.expected_artifacts == ("report",)
    assert projection.approval_gates == ("publish",)


def test_method_projector_builds_stable_system_guidance() -> None:
    descriptor = MethodDescriptor(
        id="method:task:review",
        name="review",
        description="Review changes.",
        content="Review the diff carefully.",
        kind="method_resource",
        meta_role="VALIDATOR",
        metadata={"frontmatter": {"temperature": "0.2", **_COMPOSITION_HINTS}},
    )
    plan = MethodCompiler().compile(descriptor)
    step = plan.steps[0]

    projection = MethodProjector().project(plan, step)

    assert projection.method_id == "method:task:review"
    assert projection.step_id == "main"
    assert projection.system_guidance == (
        "Use the following method guidance when performing this turn:\n\n"
        "Review the diff carefully."
    )
    assert projection.meta_role == "VALIDATOR"
    assert projection.temperature == 0.2
    _assert_composition_hints(projection)


@pytest.mark.parametrize(
    "frontmatter",
    [
        {},
        {
            "allowed_skills": "   ",
            "suggested_tools": True,
            "expected_artifacts": {"report": True},
            "approval_gates": [False, 7, " ", None],
        },
    ],
)
def test_method_projector_defaults_missing_or_invalid_hints_to_empty_tuples(
    frontmatter: dict[str, object],
) -> None:
    descriptor = MethodDescriptor(
        id="method:task:review",
        name="review",
        description="",
        content="Review changes.",
        kind="method_resource",
        metadata={"frontmatter": frontmatter},
    )
    plan = MethodCompiler().compile(descriptor)

    projection = MethodProjector().project(plan, plan.steps[0])

    assert projection.allowed_skills == ()
    assert projection.suggested_tools == ()
    assert projection.expected_artifacts == ()
    assert projection.approval_gates == ()
    assert projection.metadata["source_projection"] == {
        "content": "Review changes.",
        "meta_role": None,
        "temperature": None,
    }


def test_method_projector_preserves_step_policy_metadata() -> None:
    descriptor = MethodDescriptor(
        id="method:task:review",
        name="review",
        description="Review changes.",
        content="Review the diff carefully.",
        kind="method_resource",
        metadata={
            "frontmatter": {
                "plan_mode": "fixed",
                "steps": ["inspect"],
                "step_constraints": {
                    "inspect": {
                        "level": "reasoned",
                        "requires_reason": True,
                    },
                },
                "step_audit": {
                    "inspect": {
                        "record": ["status", "reason"],
                    },
                },
            },
        },
    )
    plan = MethodCompiler().compile(descriptor)
    projection = MethodProjector().project(plan, plan.steps[0])

    assert projection.metadata["source_constraint"] == {
        "level": "reasoned",
        "requires_reason": True,
    }
    assert projection.metadata["source_audit"] == {"record": ["status", "reason"]}


def test_method_projector_exposes_structured_plan_and_step_facts() -> None:
    applicability = MethodApplicability(
        domains=("coding",),
        task_types=("reviewing",),
        tags={"method_family": ("verification",)},
    )
    descriptor = MethodDescriptor(
        id="method:task:review",
        name="review",
        description="Review changes.",
        content="Review the diff carefully.",
        kind="method_resource",
        element_type="task",
        meta_role="VALIDATOR",
        phase="VERIFY",
        metadata={
            "frontmatter": {
                "plan_mode": "fixed",
                "steps": ["inspect", "verify"],
                **_COMPOSITION_HINTS,
                "step_titles": {
                    "inspect": "Inspect current changes",
                    "verify": "Run focused checks",
                },
            },
        },
        applicability=applicability,
    )
    plan = MethodCompiler().compile(descriptor)

    projector = MethodProjector()
    _assert_composition_hints(projector.project(plan, plan.steps[0]))
    projection = projector.project(plan, plan.steps[1])

    _assert_composition_hints(projection)
    assert projection.metadata["plan_facts"] == {
        "plan_id": "plan:method:task:review",
        "method_id": "method:task:review",
        "mode": "fixed",
        "phase": "VERIFY",
        "activity": None,
        "task": None,
        "metadata": {
            "method_kind": "method_resource",
            "element_type": "task",
            "plan_mode": "fixed",
            "step_count": 2,
        },
        "applicability": {
            "domains": ["coding"],
            "task_types": ["reviewing"],
            "contexts": [],
            "artifact_types": [],
            "modalities": [],
            "toolchains": [],
            "lifecycle": [],
            "capabilities": [],
            "complexity": None,
            "risk": None,
            "tags": {"method_family": ["verification"]},
        },
    }
    assert projection.metadata["step_facts"] == {
        "step_id": "verify",
        "title": "Run focused checks",
        "executor": "current_agent",
        "role_variant": None,
        "step_index": 1,
        "step_count": 2,
        "applicability": {
            "domains": ["coding"],
            "task_types": ["reviewing"],
            "contexts": [],
            "artifact_types": [],
            "modalities": [],
            "toolchains": [],
            "lifecycle": [],
            "capabilities": [],
            "complexity": None,
            "risk": None,
            "tags": {"method_family": ["verification"]},
        },
    }


def test_method_projector_facts_use_stable_json_safe_contract() -> None:
    plan = MethodPlan(
        id="plan:method:task:review",
        method_id="method:task:review",
        mode="fixed",
        phase="VERIFY",
        activity="review",
        task="check change",
        steps=(
            MethodStep(
                id="inspect",
                title="Inspect current changes",
                executor="current_agent",
                projection={"content": "Inspect.", "step_index": 0},
                applicability=MethodApplicability(
                    domains=("coding",),
                    task_types=("reviewing",),
                    tags={"method_family": ("verification",)},
                ),
            ),
        ),
        metadata={
            "method_kind": "method_resource",
            "element_type": "task",
            "plan_mode": "fixed",
            "step_count": 1,
            "internal_object": object(),
            "frontmatter": {"raw": object()},
        },
        applicability=MethodApplicability(
            domains=("coding",),
            task_types=("reviewing",),
            tags={"method_family": ("verification",)},
        ),
    )

    projection = MethodProjector().project(plan, plan.steps[0])

    assert projection.metadata["plan_facts"] == {
        "plan_id": "plan:method:task:review",
        "method_id": "method:task:review",
        "mode": "fixed",
        "phase": "VERIFY",
        "activity": "review",
        "task": "check change",
        "metadata": {
            "method_kind": "method_resource",
            "element_type": "task",
            "plan_mode": "fixed",
            "step_count": 1,
        },
        "applicability": {
            "domains": ["coding"],
            "task_types": ["reviewing"],
            "contexts": [],
            "artifact_types": [],
            "modalities": [],
            "toolchains": [],
            "lifecycle": [],
            "capabilities": [],
            "complexity": None,
            "risk": None,
            "tags": {"method_family": ["verification"]},
        },
    }
    assert projection.metadata["step_facts"]["applicability"]["domains"] == ["coding"]
    assert projection.metadata["step_facts"]["applicability"]["tags"] == {
        "method_family": ["verification"],
    }
    json.dumps(projection.metadata["plan_facts"])
    json.dumps(projection.metadata["step_facts"])


def test_method_projector_plan_metadata_facts_include_stable_keys_with_nulls() -> None:
    descriptor = MethodDescriptor(
        id="method:task:single",
        name="single",
        description="Review once.",
        content="Review once.",
        kind="method_resource",
    )
    plan = MethodCompiler().compile(descriptor)

    projection = MethodProjector().project(plan, plan.steps[0])

    assert projection.metadata["plan_facts"]["metadata"] == {
        "method_kind": "method_resource",
        "element_type": None,
        "plan_mode": None,
        "step_count": None,
    }
    json.dumps(projection.metadata["plan_facts"])


def test_method_projector_handles_empty_content() -> None:
    descriptor = MethodDescriptor(id="skill:empty", name="empty", description="", content="", kind="skill_backed")
    plan = MethodCompiler().compile(descriptor)

    projection = MethodProjector().project(plan, plan.steps[0])

    assert projection.system_guidance == "Use the following method guidance when performing this turn:\n\n"
