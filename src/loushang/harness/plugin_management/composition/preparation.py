"""Managed revision verification, enablement and runtime preparation."""

from __future__ import annotations

import secrets
from collections.abc import Callable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Protocol,
    TypeVar,
    runtime_checkable,
)

from loushang.harness.plugin_management.execution.migration import (
    PluginEnablementMigrationCoordinator,
    plugin_enablement_legacy_input_fingerprint,
)
from loushang.harness.plugin_management.model.records import (
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.state.ledger import (
    PluginDesiredStateLedger,
    desired_recovery_reads,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.capabilities.contracts import CapabilityDefinition
    from loushang.harness.resources.packages.materializer import PackageMaterializer
    from loushang.harness.resources.plugins.authority import (
        PluginResolutionAuthority,
        PluginRuntimeResolution,
    )
    from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
    from loushang.harness.resources.plugins.types import (
        InstalledPlugin,
        PluginSourceBinding,
        PublishedPluginPackage,
    )




class _ManagedPluginLease(Protocol):
    @property
    def package_revision(self) -> PluginPackageRevisionRefV1: ...
    @property
    def instance_revision_ref(self) -> PluginInstanceRevisionRef: ...
    def close(self) -> None: ...


_ManagedLeaseT = TypeVar("_ManagedLeaseT", bound=_ManagedPluginLease, covariant=True)
_AssemblyT = TypeVar("_AssemblyT")
_ConfigurationT = TypeVar("_ConfigurationT")


class _ManagedPluginLifecycle(Protocol[_ManagedLeaseT]):
    @property
    def desired(self) -> PluginDesiredStateLedger: ...
    @property
    def enablement_migrations(self) -> PluginEnablementMigrationCoordinator: ...
    def installation_key(self, plugin_id: str) -> PluginInstallationKeyV1: ...
    def migrate_legacy_enablement(
        self,
        key: PluginInstallationKeyV1,
        package_revision: PluginPackageRevisionRefV1 | None,
        *,
        legacy_disabled: bool,
        manifest_enabled_default: bool,
        legacy_input_fingerprint: str,
    ) -> object: ...
    def acquire_session(
        self,
        key: PluginInstallationKeyV1,
        *,
        session_id: str,
        lease_attempt_id: str,
        owner_contributions: tuple[tuple[str, tuple[str, ...]], ...],
        session_owner_id: str | None = None,
    ) -> _ManagedLeaseT: ...


@runtime_checkable
class _RevisionVerifier(Protocol):
    def confirms_missing_revision(
        self, key: PluginInstallationKeyV1, ref: PluginInstanceRevisionRef,
        package: PluginPackageRevisionRefV1,
    ) -> bool: ...


@dataclass(frozen=True, slots=True)
class _OptionalRevisions:
    eligible: frozenset[str]
    record: Callable[[str], None]

    def omit(
        self,
        lifecycle: object,
        key: PluginInstallationKeyV1,
        ref: PluginInstanceRevisionRef,
        package: PluginPackageRevisionRefV1,
        binding: PluginSourceBinding,
        error: BaseException,
    ) -> bool:
        from loushang.harness.resources.plugins.revisions import (
            _MissingPublishedRevision,
        )

        if (
            not isinstance(error, _MissingPublishedRevision)
            or key.plugin_id not in self.eligible
            or not binding.plugin_id == key.plugin_id == package.plugin_id
            or binding.source_identity != package.package_source_identity
            or binding.content_digest != package.package_content_digest
            or error.path.name != package.package_content_digest
            or binding.dependency_lock is None
            or binding.dependency_lock.digest != package.dependency_lock_digest
        ):
            return False
        verifier = getattr(lifecycle, "instances", None)
        if not isinstance(verifier, _RevisionVerifier):
            return False
        if not verifier.confirms_missing_revision(key, ref, package):
            return False
        self.record(key.plugin_id)
        return True


class _ManagedPluginSpec(Protocol):
    @property
    def plugin_id(self) -> str: ...
    @property
    def source_root(self) -> Callable[[], Path]: ...


class _ManagedCapabilitySpec(_ManagedPluginSpec, Protocol):
    @property
    def capability(self) -> CapabilityDefinition: ...
    @property
    def provider_contribution_id(self) -> str: ...
    @property
    def tool_contribution_id(self) -> str: ...


_SpecT = TypeVar("_SpecT", bound=_ManagedPluginSpec)


@dataclass(frozen=True, slots=True)
class _ManagedPluginErrors:
    facts: Mapping[str, tuple[str, str]]
    make_error: Callable[[str, str], Exception]
    cleanup_notes: Mapping[str, str]

    def make(self, kind: str, plugin_id: str = "") -> Exception:
        message, code = self.facts[kind]
        return self.make_error(message.format(plugin_id=plugin_id), code)


def _migrate_managed_plugin_enablement(
    lifecycle: _ManagedPluginLifecycle[_ManagedPluginLease],
    key: PluginInstallationKeyV1,
    revision: PluginPackageRevisionRefV1 | None,
    *,
    legacy_disabled: bool,
    manifest_enabled_default: bool,
) -> None:
    desired = lifecycle.desired
    with (
        desired_recovery_reads(desired.path)
        if desired.uses_session_projection()
        else nullcontext()
    ):
        lifecycle.migrate_legacy_enablement(
            key,
            revision,
            legacy_disabled=legacy_disabled,
            manifest_enabled_default=manifest_enabled_default,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=legacy_disabled,
                manifest_enabled_default=manifest_enabled_default,
            ),
        )


_ResolvedManagedLeaseT = TypeVar("_ResolvedManagedLeaseT", bound=_ManagedPluginLease)


def _prepare_managed_plugin_runtime(
    *,
    lifecycle: _ManagedPluginLifecycle[_ResolvedManagedLeaseT],
    package_materializer: PackageMaterializer,
    plugin_id: str,
    session_id: str,
    session_owner_id: str | None,
    legacy_disabled: bool,
    source_root: Callable[[], Path],
    owner_contributions: Callable[[], tuple[tuple[str, tuple[str, ...]], ...]],
    finish: Callable[
        [PluginRuntimeResolution, PluginInstanceRevisionRef, _ResolvedManagedLeaseT], _AssemblyT
    ],
    errors: _ManagedPluginErrors,
    state_cleanup: Callable[[], None] | None,
    authority: PluginResolutionAuthority | None = None,
    optional_revisions: _OptionalRevisions | None = None,
    preserve_group_failure: (
        Callable[[PublishedPluginPackage | None, _ResolvedManagedLeaseT | None], None] | None
    ) = None,
) -> _AssemblyT | None:
    """Resolve and pin one exact managed runtime; Product projects its plan."""
    from loushang.harness.resources.plugins.authority import (
        PluginResolutionAuthority,
        PluginRuntimeResolution,
    )
    from loushang.harness.resources.plugins.manifest import PluginManifestError
    from loushang.harness.resources.plugins.revisions import PluginRevisionError
    from loushang.harness.resources.plugins.types import PluginSource

    grouped = preserve_group_failure is not None
    error_plugin_id = plugin_id if grouped else ""
    key = lifecycle.installation_key(plugin_id)
    snapshot = lifecycle.desired.session_selection((key,))
    state = snapshot.installation(key)
    seen = any((item.installation_key == key for item in snapshot.installations))
    if seen and not lifecycle.enablement_migrations.journal.has_session_receipt(key):
        _migrate_managed_plugin_enablement(
            lifecycle,
            key,
            state.selection.package_revision,
            legacy_disabled=legacy_disabled,
            manifest_enabled_default=True,
        )
        state = lifecycle.desired.session_selection((key,)).installation(key)
    runtime: PluginRuntimeResolution | None = None
    lease: _ResolvedManagedLeaseT | None = None
    acquired_package: PublishedPluginPackage | None = None
    try:
        if not seen:
            if authority is None:
                authority = PluginResolutionAuthority()
            runtime = authority.publish_sources(
                (PluginSource(path=source_root()),), binding_store=package_materializer
            )
            [package] = runtime.packages
            [binding] = runtime.bindings
            acquired_package = package
            revision = PluginPackageRevisionRefV1.from_published_package(
                package, source_identity=binding.source_identity
            )
            _migrate_managed_plugin_enablement(
                lifecycle, key, revision,
                legacy_disabled=legacy_disabled,
                manifest_enabled_default=package.manifest.enabled,
            )
            state = lifecycle.desired.session_selection((key,)).installation(key)
        if state.selection.desired_state != "installed_enabled":
            if grouped and acquired_package is not None:
                acquired_package.revision_handle.close()
            elif runtime is not None:
                runtime.close()
            if state_cleanup is not None:
                state_cleanup()
            return None
        selected_revision = state.selection.package_revision
        selected_instance = state.selection.instance_revision_ref
        if selected_revision is None or selected_instance is None:
            raise errors.make("management_selection_incomplete", error_plugin_id)
        if runtime is None:
            try:
                replay_binding = package_materializer.get_plugin_binding_by_revision(
                    selected_revision.package_source_identity,
                    content_digest=selected_revision.package_content_digest,
                    dependency_lock_digest=selected_revision.dependency_lock_digest,
                )
            except PluginManifestError as exc:
                kind = "binding_replay_invalid" if grouped else "binding_lock_replay_invalid"
                raise errors.make(kind, error_plugin_id) from exc
            if replay_binding is None:
                raise errors.make("binding_replay_unavailable", error_plugin_id)
            try:
                package = package_materializer.reopen_plugin_package(replay_binding)
                acquired_package = package
            except PluginRevisionError as exc:
                if grouped and optional_revisions is not None and optional_revisions.omit(
                    lifecycle, key, selected_instance, selected_revision, replay_binding, exc
                ):
                    return None
                if grouped:
                    kind = "revision_replay_failed"
                elif exc.code == "plugin_revision_unavailable":
                    kind = "revision_replay_unavailable"
                else:
                    kind = "revision_replay_integrity_failed"
                raise errors.make(kind, error_plugin_id) from exc
            except PluginManifestError as exc:
                if grouped:
                    raise
                raise errors.make("binding_replay_invalid", error_plugin_id) from exc
            runtime = PluginRuntimeResolution(
                packages=(package,), plugins=(), bindings=(replay_binding,)
            )
        [package] = runtime.packages
        [binding] = runtime.bindings
        actual_revision = PluginPackageRevisionRefV1.from_published_package(
            package, source_identity=binding.source_identity
        )
        if actual_revision != selected_revision:
            raise errors.make("selected_revision_mismatch", error_plugin_id)
        lease = lifecycle.acquire_session(
            key,
            session_id=session_id.strip() if grouped else session_id,
            lease_attempt_id=secrets.token_hex(16),
            owner_contributions=owner_contributions(),
            session_owner_id=session_owner_id,
        )
        if (
            lease.package_revision != selected_revision
            or lease.instance_revision_ref != selected_instance
        ):
            raise errors.make("session_lease_mismatch", error_plugin_id)
        return finish(runtime, selected_instance, lease)
    except BaseException as error:
        if preserve_group_failure is not None:
            preserve_group_failure(acquired_package, lease)
            raise
        if lease is not None:
            try:
                lease.close()
            except BaseException as cleanup_error:
                error.add_note(
                    errors.cleanup_notes["lease"].format(error=cleanup_error)
                )
        if runtime is not None:
            try:
                runtime.close()
            except BaseException as cleanup_error:
                error.add_note(
                    errors.cleanup_notes["revision"].format(error=cleanup_error)
                )
        if state_cleanup is not None:
            try:
                state_cleanup()
            except BaseException as cleanup_error:
                error.add_note(
                    errors.cleanup_notes["state"].format(error=cleanup_error)
                )
        raise


def _resolve_managed_plugin_runtimes(
    configurations: Mapping[str, _ConfigurationT],
    specs: Sequence[_SpecT],
    *,
    session_id: str,
    package_materializer: PackageMaterializer,
    lifecycle: _ManagedPluginLifecycle[_ResolvedManagedLeaseT] | None,
    session_owner_id: str | None,
    legacy_disabled_plugin_ids: frozenset[str],
    owner_contributions: Callable[[_SpecT], tuple[tuple[str, tuple[str, ...]], ...]],
    errors: _ManagedPluginErrors,
    optional_revisions: _OptionalRevisions | None = None,
    attach_failure: Callable[
        [BaseException, PluginRuntimeResolution, Mapping[str, _ResolvedManagedLeaseT]], None
    ],
) -> tuple[
    PluginRuntimeResolution, Mapping[str, _ConfigurationT], Mapping[str, _ResolvedManagedLeaseT]
]:
    """Retain the exact ordered prefix and leases for the Product custodian."""
    from loushang.harness.resources.plugins.authority import (
        PluginResolutionAuthority,
        PluginRuntimeResolution,
    )
    from loushang.harness.resources.plugins.types import PluginSource

    authority = PluginResolutionAuthority()
    if lifecycle is None:
        return (
            authority.publish_sources(
                (PluginSource(path=spec.source_root()) for spec in specs),
                binding_store=package_materializer,
            ),
            dict(configurations),
            {},
        )
    packages: list[PublishedPluginPackage] = []
    plugins: list[InstalledPlugin] = []
    bindings: list[PluginSourceBinding] = []
    selected_configurations: dict[str, _ConfigurationT] = {}
    leases: dict[str, _ResolvedManagedLeaseT] = {}
    current_package: PublishedPluginPackage | None = None

    def preserve_failure(
        package: PublishedPluginPackage | None, lease: _ResolvedManagedLeaseT | None
    ) -> None:
        nonlocal current_package
        if lease is not None:
            leases[spec.plugin_id] = lease
        current_package = package

    def include(
        runtime: PluginRuntimeResolution,
        _: PluginInstanceRevisionRef,
        lease: _ResolvedManagedLeaseT,
    ) -> None:
        [package] = runtime.packages
        [binding] = runtime.bindings
        leases[spec.plugin_id] = lease
        packages.append(package)
        plugins.append(authority.project_package(package))
        bindings.append(binding)
        selected_configurations[spec.plugin_id] = configurations[spec.plugin_id]

    try:
        for spec in specs:
            current_package = None
            _prepare_managed_plugin_runtime(
                lifecycle=lifecycle,
                package_materializer=package_materializer,
                plugin_id=spec.plugin_id,
                session_id=session_id,
                session_owner_id=session_owner_id,
                legacy_disabled=spec.plugin_id in legacy_disabled_plugin_ids,
                source_root=spec.source_root,
                owner_contributions=partial(owner_contributions, spec),
                finish=include,
                errors=errors,
                state_cleanup=None,
                authority=authority,
                optional_revisions=optional_revisions,
                preserve_group_failure=preserve_failure,
            )
        return (
            PluginRuntimeResolution(
                packages=tuple(packages),
                plugins=tuple(plugins),
                bindings=tuple(bindings),
            ),
            selected_configurations,
            leases,
        )
    except BaseException as error:
        failure_packages = list(packages)
        if current_package is not None and current_package not in failure_packages:
            failure_packages.append(current_package)
        attach_failure(
            error,
            PluginRuntimeResolution(
                packages=tuple(failure_packages),
                plugins=tuple(plugins),
                bindings=tuple(bindings),
            ),
            dict(leases),
        )
        raise


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.assembly"
)
