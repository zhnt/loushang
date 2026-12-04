"""Disposable, offline Product consumption proof for data Plugin authors."""

from __future__ import annotations

import argparse as argparse
import json as json
import re
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Literal

from loushang.coding.cli.application import run_cli
from loushang.coding.composition.bootstrap import create_agent_session, create_services
from loushang.coding.package.pre_b_snapshot import (
    bind_disposable_coding_product_bootstrap as _bind_authoring_product,
)
from loushang.coding.session.manager import SessionManager
from loushang.coding.ui.plugin_theme import (
    apply_coding_plugin_theme_to_screen,
    parse_coding_plugin_theme_document,
)
from loushang.harness.config.agent import SettingsManager
from loushang.harness.plugin_authoring._offline_smoke import (
    OfflineAuthoringModel,
    run_authoring_wheel_smoke_cli,
    smoke_data_plugin_use,
    smoke_worker_candidate_selection,
)
from loushang.harness.plugin_authoring._offline_smoke import (
    _UseRefusal as _UseRefusal,
)
from loushang.harness.plugin_authoring._offline_smoke import (
    hold_authoring_wheel as hold_authoring_wheel,
)
from loushang.harness.plugin_authoring._offline_smoke import (
    prove_prepared_authoring_resource_use as prove_prepared_authoring_resource_use,
)
from loushang.harness.plugin_authoring._offline_smoke import (
    require_authoring_resource_selection as require_authoring_resource_selection,
)

if TYPE_CHECKING:
    from loushang.ai import Model
    from loushang.coding.session.agent_session import AgentSession
    from loushang.harness.resources.types import ResourceBundle

CodingDataSmokeKind = Literal["skill", "prompt", "theme"]

_ID = re.compile(r"[a-z][a-z0-9]*\Z")
_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
_SMOKE_ARGUMENTS = "Verify the author package."
_OFFLINE_MODEL = OfflineAuthoringModel(
    api_prefix="coding-author-smoke",
    response_id="author-smoke",
    response_text="author smoke complete",
    model_id="author-smoke-model",
    model_name="Author Smoke Model",
    endpoint="author-smoke-offline",
)


def main(argv: Sequence[str] | None = None) -> int:
    return run_authoring_wheel_smoke_cli(
        argv,
        program="loushang-coding-plugin-smoke",
        description="Check a Wheel in a disposable offline Coding Product.",
        smoke_data=smoke_coding_data_wheel,
        smoke_worker=smoke_coding_worker_candidate_wheel,
    )


def smoke_coding_worker_candidate_wheel(
    wheel_path: str | Path,
    *,
    plugin_id: str,
    contribution_id: str,
    owner_id: str,
) -> dict[str, object]:
    """Prove inert native Worker admission and selection in a disposable Product."""

    return smoke_worker_candidate_selection(
        wheel_path=wheel_path,
        bind_product=_bind_authoring_product,
        linux_command_module="loushang.coding.cli.package_worker_native",
        windows_command_module="loushang.coding.cli.package_worker_windows_candidate",
        plugin_id=plugin_id,
        plugin_id_pattern=_ID,
        contribution_id=contribution_id,
        owner_id=owner_id,
        smoke_profile="coding-worker-candidate-selection-v1",
    )


def smoke_coding_data_wheel(
    wheel_path: str | Path,
    *,
    kind: CodingDataSmokeKind,
    plugin_id: str,
    resource_name: str,
) -> dict[str, object]:
    """Install and consume one exact Wheel in a disposable POSIX B workspace.

    This is a Product test journey, not an admission receipt for the caller's
    real workspace. The offline adapter never sends a model request to a network.
    """

    return smoke_data_plugin_use(
        wheel_path=wheel_path,
        bind_product=_bind_authoring_product,
        plugin_id=plugin_id,
        kind=kind,
        resource_name=resource_name,
        invocation_arguments=_SMOKE_ARGUMENTS,
        run_cli=run_cli,
        cli_label="Coding CLI",
        plugin_id_pattern=_ID,
        resource_name_pattern=_NAME,
        offline_model=_OFFLINE_MODEL,
        transcript_type=SessionManager,
        build_session=_build_authoring_session,
        prove_theme=_prove_theme,
        after_enable=(
            (lambda settings: settings.set_theme(f"plugin:{resource_name}", scope="project"))
            if kind == "theme" else None
        ),
    )


def _build_authoring_session(
    manager: SessionManager, model: Model, settings: SettingsManager,
) -> AgentSession:
    return create_agent_session(
        session_manager=manager,
        model=model,
        services=create_services(settings_manager=settings),
        composition_set="coding-standard",
    )


def _prove_theme(
    expected_body: str, settings: SettingsManager, bundle: ResourceBundle,
) -> None:
    expected_tokens = parse_coding_plugin_theme_document(expected_body)
    app = SimpleNamespace(transcript_theme=None, welcome_theme=None)
    current = SimpleNamespace(
        settings_manager=settings, resource_bundle=bundle,
    )
    apply_coding_plugin_theme_to_screen(app, current)
    for token, style in expected_tokens.items():
        resolver = (
            app.welcome_theme
            if token.startswith("welcome.")
            else app.transcript_theme
        )
        applied = resolver.resolve(token)
        if any(applied.get(key) != value for key, value in style.items()):
            raise RuntimeError(f"Screen did not apply Theme token {token}")


__all__ = ["main", "smoke_coding_data_wheel", "smoke_coding_worker_candidate_wheel"]


if __name__ == "__main__":
    raise SystemExit(main())
