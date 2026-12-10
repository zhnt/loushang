"""Resolve model choices for a Coding Workspace before a Session exists."""

from pathlib import Path

from loushang.ai.model import (
    Model,
    ModelSelection,
)
from loushang.coding.composition.bootstrap import (
    create_coding_workspace_services as create_hosted_services,
)
from loushang.foundation.reasoning import ThinkingLevel
from loushang.harness.session.model_resolution import (
    preview_workspace_models_from_services,
)


def preview_workspace_models(
    workspace: Path | None, explicit: Model | ModelSelection | None,
) -> tuple[Model | None, list[Model], ThinkingLevel | None]:
    return preview_workspace_models_from_services(workspace, explicit, open_services=create_hosted_services)
