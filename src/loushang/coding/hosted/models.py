"""Resolve model choices for a Coding Workspace before a Session exists."""

from pathlib import Path

from loushang.ai.model import (
    Model,
    ModelSelection,
)
from loushang.coding.composition.bootstrap import BootstrapServices, create_services
from loushang.coding.control.settings_store import open_coding_workspace_settings
from loushang.foundation.reasoning import ThinkingLevel
from loushang.harness.session.model_resolution import (
    preview_workspace_model_catalog,
)


def create_hosted_services(workspace: Path | None) -> BootstrapServices:
    return create_services(settings_manager=open_coding_workspace_settings(workspace))


def preview_workspace_models(
    workspace: Path | None, explicit: Model | ModelSelection | None,
) -> tuple[Model | None, list[Model], ThinkingLevel | None]:
    services = create_hosted_services(workspace)
    return preview_workspace_model_catalog(
        catalog=services.model_registry, loader=services.resource_loader,
        settings_manager=services.settings_manager, workspace=workspace, explicit=explicit,
    )
