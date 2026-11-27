"""Internal Product transaction for one accepted legacy data-only Wheel."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Literal, Self

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.package_product._legacy_local_migration import (
    LegacyLocalAdoptionBinding,
    _LegacyLocalInstallationResult,
    _LegacyLocalInstallPolicy,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1,
)

from ..control.settings_store import open_coding_workspace_settings
from .epoch_layout import resolve_coding_package_epoch_layout
from .legacy_data_trust import trust_class_for_legacy_data_resource
from .legacy_local_acceptance import (
    CodingLegacyLocalAcceptanceV1,
    _acceptance_protocol,
)
from .legacy_review import _reviewed_local_builtin_choices
from .legacy_skill_cutover_admission import (
    require_coding_fenced_single_legacy_data,
    require_coding_fenced_single_legacy_skill_snapshot,
)
from .legacy_source_consumption import _consumption_protocol
from .product_runtime import (
    _CODING_BUILTIN_BOOTSTRAP_POLICY,
    CODING_PACKAGE_PRODUCT_POLICY_REVISION,
    open_coding_fenced_product_application_owner,
)


class CodingLegacyLocalInstallationError(RuntimeError):
    """A reviewed local Plugin cannot be installed by this Product operation."""


_INSTALL_POLICY = _LegacyLocalInstallPolicy(
    product_id="coding",
    install_prefix="coding-legacy-local-install:",
    enable_prefix="coding-legacy-local-enable:",
    session_prefix="coding-legacy-local:",
    source_trust=trust_class_for_legacy_data_resource,
    error_type=CodingLegacyLocalInstallationError,
)


def _legacy_local_adoption_binding(
    lifecycle: CodingPluginLifecycleStateLayout, workspace: Path, plugin_id: str
) -> LegacyLocalAdoptionBinding[CodingLegacyLocalAcceptanceV1]:
    return LegacyLocalAdoptionBinding(
        resolve_roots=lambda: resolve_coding_package_epoch_layout(lifecycle).fenced_runtime_open_kwargs(),
        open_settings=partial(open_coding_workspace_settings, workspace),
        open_application=partial(open_coding_fenced_product_application_owner, lifecycle, workspace=workspace),
        acceptance=partial(
            _acceptance_protocol,
            lifecycle,
            plugin_id=plugin_id,
            policy_revision=CODING_PACKAGE_PRODUCT_POLICY_REVISION,
        ),
        require_frozen_source=partial(
            require_coding_fenced_single_legacy_skill_snapshot, lifecycle, plugin_id=plugin_id
        ),
        require_live_source=partial(
            require_coding_fenced_single_legacy_data, lifecycle, plugin_id=plugin_id
        ),
        source_consumption=partial(_consumption_protocol, lifecycle),
        plugin_id=plugin_id,
        install_policy=_INSTALL_POLICY,
        read_scope_id=lambda: lifecycle.scope_id,
        reviewed_choices=lambda accepted: _reviewed_local_builtin_choices(accepted.review),
        bootstrap_policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
    )


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalInstallReceiptV1:
    acceptance_id: str
    operation_id: str
    desired_command_id: str
    plugin_id: str
    package_revision: PluginPackageRevisionRefV1

    @classmethod
    def _from_replay(cls, result: _LegacyLocalInstallationResult, plugin_id: str) -> Self:
        return cls(
            result.acceptance_id, result.install_operation_id, result.install_command_id,
            plugin_id, result.package_revision,
        )


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalEnablementReceiptV1:
    acceptance_id: str
    install_operation_id: str
    install_command_id: str
    enable_operation_id: str
    plugin_id: str
    package_revision: PluginPackageRevisionRefV1

    @classmethod
    def _from_replay(cls, result: _LegacyLocalInstallationResult, plugin_id: str) -> Self:
        return cls(
            result.acceptance_id, result.install_operation_id, result.install_command_id,
            result.enable_operation_id, plugin_id, result.package_revision,
        )


def install_coding_accepted_legacy_local_plugin(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    workspace: Path,
    plugin_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
) -> CodingLegacyLocalInstallReceiptV1:
    """Run one accepted data-only Wheel through the real B Package Product."""

    result = _replay_accepted_installation(
        lifecycle,
        workspace=workspace,
        plugin_id=plugin_id,
        runtime_version=runtime_version,
        runtime_protocol_epoch=runtime_protocol_epoch,
        enable=False,
    )
    return CodingLegacyLocalInstallReceiptV1._from_replay(result, plugin_id)


def enable_coding_accepted_legacy_local_skill(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    workspace: Path,
    plugin_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
) -> CodingLegacyLocalEnablementReceiptV1:
    """Carry an accepted old enabled Skill into B only after its install handoff."""

    return enable_coding_accepted_legacy_local_data_plugin(
        lifecycle,
        workspace=workspace,
        plugin_id=plugin_id,
        runtime_version=runtime_version,
        runtime_protocol_epoch=runtime_protocol_epoch,
        resource_kind="skill",
    )


def enable_coding_accepted_legacy_local_data_plugin(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    workspace: Path,
    plugin_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
    resource_kind: Literal["skill", "prompt", "theme"],
) -> CodingLegacyLocalEnablementReceiptV1:
    """Enable one accepted, installed data Resource of the selected type."""

    result = _replay_accepted_installation(
        lifecycle,
        workspace=workspace,
        plugin_id=plugin_id,
        runtime_version=runtime_version,
        runtime_protocol_epoch=runtime_protocol_epoch,
        enable=True,
        resource_kind=resource_kind,
    )
    return CodingLegacyLocalEnablementReceiptV1._from_replay(result, plugin_id)


def _replay_accepted_installation(
    lifecycle: CodingPluginLifecycleStateLayout,
    *,
    workspace: Path,
    plugin_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
    enable: bool,
    resource_kind: Literal["skill", "prompt", "theme"] | None = None,
) -> _LegacyLocalInstallationResult:
    return _legacy_local_adoption_binding(lifecycle, workspace, plugin_id).replay_installation(
        runtime_version=runtime_version,
        runtime_protocol_epoch=runtime_protocol_epoch,
        enable=enable,
        resource_kind=resource_kind,
    )


__all__ = [
    "CodingLegacyLocalInstallationError",
    "CodingLegacyLocalInstallReceiptV1",
    "CodingLegacyLocalEnablementReceiptV1",
    "install_coding_accepted_legacy_local_plugin",
    "enable_coding_accepted_legacy_local_skill",
    "enable_coding_accepted_legacy_local_data_plugin",
]
