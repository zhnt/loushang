"""Bind Coding's deployed legacy enablement view to the existing owners."""

from __future__ import annotations

from contextlib import AbstractContextManager
from contextlib import nullcontext as nullcontext
from dataclasses import dataclass, field
from typing import Literal

from loushang.harness.config.agent._legacy_compatibility import (
    LegacyPluginCompatibilityRegistry as _ConfigLegacyPluginCompatibilityRegistry,
)
from loushang.harness.config.agent._legacy_compatibility import (
    bind_legacy_plugin_compatibility_registry,
)
from loushang.harness.config.agent.manager import (
    LegacyPluginCompatibilityProjectionV1 as LegacyPluginCompatibilityProjectionV1,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleError,
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.plugin_management import (
    PluginEnablementCompatibilityProjectionV1,
    _enablement_capture,
)
from loushang.harness.plugin_management import (
    PluginEnablementMigrationError as PluginEnablementMigrationError,
)
from loushang.harness.plugin_management import (
    PluginInstallationKeyV1 as PluginInstallationKeyV1,
)
from loushang.harness.plugin_management import (
    decode_plugin_enablement_migration_snapshots as decode_plugin_enablement_migration_snapshots,
)
from loushang.harness.plugin_management._enablement_capture import (
    LegacyPluginEnablementWriter,
)
from loushang.harness.resources.packages import _private_directory as _private_state_io
from loushang.harness.sdk_surface import _restore_identity

CODING_PRODUCT_ID = "coding"
_LAYOUT_REQUIRED = "Coding Plugin lifecycle layout is required"
_MEMBERSHIP_INSTALLATION_SCOPE: Literal["workspace"] = "workspace"
_COMPATIBILITY_CACHE_ATTRIBUTE = (
    "_loushang_coding_plugin_enablement_compatibility_writer"
)



class CodingPluginEnablementCompatibilityError(RuntimeError):
    """Stable failure to establish the minimum fence-aware runtime."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(slots=True)
class CodingPluginEnablementCompatibilityWriter(
    LegacyPluginEnablementWriter[
        CodingPluginLifecycleStateLayout, "CodingPluginEnablementCompatibilityWriter"
    ]
):
    """Bind the shared compatibility writer to the deployed Coding records."""

    layout: CodingPluginLifecycleStateLayout
    _registry: _CodingPluginEnablementCompatibilityRegistry = field(repr=False)

    def _reconcile_session(self) -> None:
        self._registry.reconcile(
            self,
            capture=lambda: _enablement_capture._session_compatibility_projection(
                self.layout,
                product_id=self._product_id,
                installation_scope=self._installation_scope,
                error_factory=_private_state_read_error,
            ),
            project=lambda view: view,
            coordination_missing=self._coordination_missing,
        )

    _product_id = CODING_PRODUCT_ID
    _installation_scope = "workspace"
    _capture_existing = staticmethod(lambda layout: _capture_existing_plugin_enablement_state(layout))
    _project_captured = staticmethod(
        lambda layout, capture: project_coding_plugin_enablement_compatibility(layout, _capture=capture),
    )
    _coordination_missing = staticmethod(lambda: CodingPluginEnablementCompatibilityError(
        "Coding Plugin lifecycle coordination evidence disappeared",
        code="coding_plugin_compatibility_coordination_missing",
    ))


class _CodingPluginEnablementCompatibilityRegistry(
    _ConfigLegacyPluginCompatibilityRegistry[
        CodingPluginLifecycleStateLayout, CodingPluginEnablementCompatibilityWriter
    ]
):
    __slots__ = ()
    _product_label = "Coding"

    def _make_writer(
        self, layout: CodingPluginLifecycleStateLayout
    ) -> CodingPluginEnablementCompatibilityWriter:
        return CodingPluginEnablementCompatibilityWriter(layout, self)

    def _writer_layout(
        self, writer: CodingPluginEnablementCompatibilityWriter
    ) -> CodingPluginLifecycleStateLayout:
        return writer.layout

    def _guard_writer(
        self, writer: CodingPluginEnablementCompatibilityWriter, plugin_id: str
    ) -> None:
        writer._assert_legacy_mutation_allowed(plugin_id)


def _migrated_compatibility_plugin_ids(
    layout: CodingPluginLifecycleStateLayout,
) -> frozenset[str]:
    _projection, migrated = project_coding_plugin_enablement_compatibility(layout)
    return migrated


def bind_coding_plugin_enablement_compatibility(
    layout: CodingPluginLifecycleStateLayout, settings_manager: object | None
) -> CodingPluginEnablementCompatibilityWriter | None:
    """Bind one exact writer or fail closed for an existing legacy peer."""
    return bind_legacy_plugin_compatibility_registry(
        layout,
        settings_manager,
        registry_type=_CodingPluginEnablementCompatibilityRegistry,
        cache_attribute=_COMPATIBILITY_CACHE_ATTRIBUTE,
        migrated_ids=_migrated_compatibility_plugin_ids,
        error_factory=lambda message, code: CodingPluginEnablementCompatibilityError(
            message, code=code
        ),
        product_label="Coding",
        error_prefix="coding_plugin_compatibility",
    )



def project_coding_plugin_enablement_compatibility(
    layout: CodingPluginLifecycleStateLayout,
    *,
    _capture: _enablement_capture._EnablementCapture | None = None,
) -> tuple[PluginEnablementCompatibilityProjectionV1, frozenset[str]]:
    """Read Coding's derived downgrade view without exposing owner stores."""

    if not isinstance(layout, CodingPluginLifecycleStateLayout):
        raise TypeError(_LAYOUT_REQUIRED)
    return _enablement_capture.project_existing_plugin_enablement(
        layout, product_id=CODING_PRODUCT_ID, installation_scope=_MEMBERSHIP_INSTALLATION_SCOPE,
        capture=_capture, open_capture=lambda: _capture_existing_plugin_enablement_state(layout),
    )


def _capture_existing_plugin_enablement_state(
    layout: CodingPluginLifecycleStateLayout,
) -> AbstractContextManager[_enablement_capture._EnablementCapture | None]:
    return _enablement_capture._capture_existing_plugin_enablement_state(
        layout,
        error_factory=_private_state_read_error,
    )


def _private_state_read_error(
    reason: _private_state_io._PrivateStateErrorReason,
) -> CodingPluginLifecycleError:
    message = {
        "outside_base": "Coding Plugin state root is outside its private base",
        "not_private": "Coding Plugin state root is not private",
        "journal_not_private": "Coding Plugin state journal is not private",
        "handles_unavailable": "Secure Coding Plugin state handles are unavailable",
    }[reason]
    return CodingPluginLifecycleError(
        message, code="coding_plugin_state_permissions_failed"
    )

__all__ = [
    "CodingPluginEnablementCompatibilityError",
    "CodingPluginEnablementCompatibilityWriter",
    "bind_coding_plugin_enablement_compatibility",
]

_seen_exports: set[int] = set()
for _value in (
    CodingPluginEnablementCompatibilityError,
    CodingPluginEnablementCompatibilityWriter,
    _CodingPluginEnablementCompatibilityRegistry,
    _migrated_compatibility_plugin_ids,
    bind_coding_plugin_enablement_compatibility,
):
    _restore_identity(
        _value, __name__, "loushang.coding.plugin_enablement_compatibility", _seen_exports
    )
