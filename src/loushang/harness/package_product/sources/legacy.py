"""Compare approved legacy evidence with one live source."""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal, Protocol

from loushang.harness.resources.packages.product_legacy_source_wheel import (
    _LegacyLocalWheelFields,
)
from loushang.harness.resources.plugins.dependencies import PluginDependencyClosureLock
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


class _BindingHead(Protocol):
    @property
    def plugin_id(self) -> str: ...
    @property
    def source_identity(self) -> str: ...
    @property
    def lockfile_digest(self) -> str: ...
    @property
    def content_digest(self) -> str: ...

    @property
    def manifest_digest(self) -> str: ...

    @property
    def binding_digest(self) -> str: ...
    @property
    def dependency_lock(self) -> PluginDependencyClosureLock: ...


_LegacyResourceKind = Literal["skill", "prompt", "theme"]


class _AcceptedReview(Protocol):
    @property
    def namespace_id(self) -> str: ...

    @property
    def scope_id(self) -> str: ...

    @property
    def policy_revision(self) -> str: ...

    @property
    def store_id(self) -> str: ...

    @property
    def plugin_id(self) -> str: ...
    @property
    def review_id(self) -> str: ...
    @property
    def legacy_source_identity(self) -> str: ...
    @property
    def configured_plugin_source_scope(self) -> str | None: ...

    @property
    def desired_state(self) -> str: ...

    @property
    def legacy_binding_digest(self) -> str: ...

    @property
    def source_content_digest(self) -> str: ...

    @property
    def manifest_digest(self) -> str: ...

    @property
    def dependency_lock_digest(self) -> str: ...

    @property
    def wheel_filename(self) -> str: ...

    @property
    def wheel_artifact_digest(self) -> str: ...


class _AcceptedSource(Protocol):
    @property
    def acceptance_id(self) -> str: ...
    @property
    def review(self) -> _AcceptedReview: ...

    @property
    def resource_kind(self) -> _LegacyResourceKind: ...


def verify_accepted_legacy_wheel(
    accepted: _AcceptedSource,
    binding: _BindingHead,
    wheel: _LegacyLocalWheelFields,
    *,
    desired_state: str,
    inspected_kind: str,
    error_type: Callable[[str], Exception],
) -> None:
    """Prove that the live artifact still matches the approved selection."""
    review = accepted.review
    if (
        inspected_kind != accepted.resource_kind
        or desired_state != review.desired_state
        or binding.plugin_id != review.plugin_id
        or binding.source_identity != review.legacy_source_identity
        or binding.binding_digest != review.legacy_binding_digest
        or binding.content_digest != review.source_content_digest
        or binding.manifest_digest != review.manifest_digest
        or binding.dependency_lock.digest != review.dependency_lock_digest
        or wheel.plugin_id != review.plugin_id
        or wheel.original_source_identity != review.legacy_source_identity
        or wheel.source_content_digest != review.source_content_digest
        or wheel.manifest_digest != review.manifest_digest
        or wheel.filename != review.wheel_filename
        or wheel.artifact_digest != review.wheel_artifact_digest
    ):
        raise error_type("Legacy local Source differs from accepted review")


_restore_identity(
    _BindingHead, __name__, "loushang.harness.package_product._legacy_inventory", set()
)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_local_migration"
)
