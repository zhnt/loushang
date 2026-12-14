from pathlib import Path

import pytest

from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.hosted.resume import CodingDeferredHostedSessionV1
from loushang.coding.resume.activation_plan import ResumePlanningConfiguration
from loushang.coding.runtime import AgentSessionRuntime
from loushang.harness.resources.loader import ResourceLoader


@pytest.mark.parametrize(
    ("owner", "attribute"),
    (
        (AgentSessionRuntime, "_resume_planning_configuration"),
        (CodingDeferredHostedSessionV1, "_planning_configuration"),
    ),
)
def test_resume_configuration_factory_does_not_bind_session(owner: type, attribute: str) -> None:
    session = object.__new__(owner)
    configure = getattr(session, attribute)
    composition = resolve_coding_composition_set()
    configuration = configure(
        current_composition=composition,
        workspace_root=Path.cwd(),
        resource_loader=ResourceLoader(),
        subject_digest=lambda: "subject",
        policy_digest=lambda: "policy",
    )
    assert configure is ResumePlanningConfiguration
    assert configuration.current_composition is composition
