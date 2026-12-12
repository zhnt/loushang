"""Small native Extension author journey owned by Coding."""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.coding.composition.bootstrap import create_agent_session, create_services
from loushang.coding.package.product_runtime import (
    bind_disposable_coding_product_bootstrap,
)
from loushang.coding.resources.runtime import CodingResourceLoader
from loushang.coding.session.manager import SessionManager
from loushang.harness.cli.application import (
    create_authoring_extension_source,
    run_authoring_extension_cli,
)
from loushang.harness.config.agent import SettingsManager
from loushang.harness.plugin_authoring._offline_smoke import (
    OfflineAuthoringModel,
    smoke_authoring_extension,
)

if TYPE_CHECKING:
    from loushang.ai.model import Model
    from loushang.coding.session.agent_session import AgentSession

_PROGRAM = "loushang-coding-extension"
_NAME = re.compile(r"[a-z][a-z0-9_]*\Z")
_OFFLINE_MODEL = OfflineAuthoringModel(
    api_prefix="coding-extension-smoke",
    response_id="extension-smoke",
    response_text="Extension smoke complete.",
    model_id="offline-extension-smoke",
    model_name="Offline Extension Smoke",
    endpoint="extension-smoke-offline",
)


def main(argv: Sequence[str] | None = None) -> int:
    return run_authoring_extension_cli(
        argv,
        program=_PROGRAM,
        description="Create or prove a trusted workspace Python Extension.",
        destination_help="file under .loushang/extensions/",
        smoke_help="run one Extension tool in a disposable offline Coding Session",
        create_source=create_extension_source,
        smoke_source=smoke_extension_source,
    )


def create_extension_source(destination: str | Path) -> dict[str, object]:
    """Create a trusted single-file Extension without replacing existing source."""

    return create_authoring_extension_source(
        destination, name_pattern=_NAME, program=_PROGRAM, profile_id="coding-native-extension-v1",
    )


def smoke_extension_source(
    source_file: str | Path,
    *,
    tool_name: str,
    arguments: dict[str, object],
    expected_text: str | None = None,
) -> dict[str, object]:
    """Prove a trusted Extension tool through real Coding Session execution.

    The temporary workspace isolates Product files, not Python execution. The
    source runs in this process with the caller's own permissions.
    """

    return smoke_authoring_extension(
        source_file,
        tool_name=tool_name,
        name_pattern=_NAME,
        source_directory=Path(".loushang", "extensions"),
        bind_product=lambda root, workspace, digest: bind_disposable_coding_product_bootstrap(
            root, workspace, namespace_id=digest, runtime_version="0.1.0",
        ),
        offline_model=_OFFLINE_MODEL,
        transcript_type=SessionManager,
        build_session=_build_extension_session,
        arguments=arguments,
        expected_text=expected_text,
        session_label="Coding Session",
    )


def _build_extension_session(
    workspace: Path, manager: SessionManager, model: Model, settings: SettingsManager,
) -> AgentSession:
    return create_agent_session(
        session_manager=manager,
        model=model,
        system_prompt="Run the author Extension tool.",
        tools=[],
        services=create_services(
            settings_manager=settings,
            resource_loader=CodingResourceLoader(
                workspace_root=workspace, project_resource_mode="standard"
            ),
        ),
    )


__all__ = ["create_extension_source", "main", "smoke_extension_source"]
