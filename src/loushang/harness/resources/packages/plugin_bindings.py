"""Durable Plugin source bindings and dependency-closure verification."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from loushang.harness.resources.packages._binding_identity import (
    _plugin_binding_history_key,
    _plugin_source_value,
    _revision_key,
    plugin_source_identity,
)
from loushang.harness.resources.packages._distribution_metadata import (
    _python_distribution_metadata,
)
from loushang.harness.resources.packages.source import (
    is_python_package_source,
)
from loushang.harness.resources.plugins.dependencies import (
    PluginDependencyClosureLock,
    canonical_python_distribution_name,
    lock_plugin_dependency_closure,
)
from loushang.harness.resources.plugins.dependency_grants import (
    PluginDependencyGrantError,
)
from loushang.harness.resources.plugins.distribution_evidence import (
    InstalledPythonDistributionEvidence,
    InstalledPythonDistributionEvidenceError,
)
from loushang.harness.resources.plugins.manifest import PluginManifestError
from loushang.harness.resources.plugins.types import (
    PluginRevisionKind,
    PluginSource,
    PluginSourceBinding,
    PublishedPluginPackage,
    ResolvedPluginPackage,
    VerifiedPluginRevision,
)

if TYPE_CHECKING:
    from loushang.harness.resources.plugins.dependency_grants import (
        PluginDependencyGrantResolver,
    )
    from loushang.harness.resources.plugins.distribution_evidence import (
        InstalledPythonDistributionEvidenceResolver,
    )


class _BindingRecord(Protocol):
    """Installed evidence consumed when checking a Plugin package."""

    @property
    def name(self) -> str: ...
    @property
    def lifecycle(self) -> str: ...
    @property
    def installed_commit(self) -> str | None: ...
    @property
    def resolved_version(self) -> str | None: ...
    @property
    def installed_distributions(self) -> tuple[str, ...]: ...


class _PluginBindingStore(Protocol):
    """Read package evidence and submit a validated binding change to its owner."""

    @property
    def lockfile_path(self) -> Path: ...
    @property
    def _plugin_bindings(self) -> Mapping[str, PluginSourceBinding]: ...
    @property
    def _plugin_binding_history(self) -> Mapping[str, PluginSourceBinding]: ...
    @property
    def _plugin_binding_lock_error(self) -> str | None: ...
    @property
    def _co_distributed_dependency_grant_resolver(
        self,
    ) -> PluginDependencyGrantResolver | None: ...
    @property
    def _installed_distribution_evidence_resolver(
        self,
    ) -> InstalledPythonDistributionEvidenceResolver: ...

    def get_record(self, source: str) -> _BindingRecord | None: ...
    def _refresh_lockfile(self) -> None: ...
    def _commit_plugin_bindings(
        self,
        bindings: dict[str, PluginSourceBinding],
        history: dict[str, PluginSourceBinding],
        *,
        allow_invalid_repair: bool = False,
    ) -> None: ...


class PluginBindingRegistry:
    """Check source bindings and dependency evidence and propose history changes."""

    def __init__(self, materializer: _PluginBindingStore) -> None:
        self._materializer = materializer

    def bind(
        self,
        packages: Sequence[PublishedPluginPackage],
        *,
        allow_plugin_id_change: bool,
    ) -> tuple[PluginSourceBinding, ...]:
        """Atomically bind resolved descriptors without accepting Plugin renames."""
        materializer = self._materializer
        self._assert_bindable_plugin_packages(packages)
        candidates = tuple(self._plugin_binding(package) for package in packages)
        if not allow_plugin_id_change:
            self._assert_plugin_binding_lock_valid()
        next_bindings = dict(materializer._plugin_bindings)
        next_history = dict(materializer._plugin_binding_history)
        for package, candidate in zip(packages, candidates, strict=True):
            if not allow_plugin_id_change:
                self._assert_plugin_binding(candidate, package, bindings=next_bindings)
            next_bindings[candidate.source_identity] = candidate
            next_history[_plugin_binding_history_key(candidate)] = candidate
        if (
            next_bindings == materializer._plugin_bindings
            and next_history == materializer._plugin_binding_history
        ) and not (
            allow_plugin_id_change
            and materializer._plugin_binding_lock_error is not None
        ):
            return candidates
        materializer._commit_plugin_bindings(
            next_bindings, next_history, allow_invalid_repair=allow_plugin_id_change
        )
        return candidates

    def validate_plugin_package(self, package: ResolvedPluginPackage) -> None:
        """Validate one descriptor against an existing binding without writing."""
        self._assert_plugin_binding_lock_valid()
        candidate = PluginSourceBinding(
            source=_plugin_source_value(package.source),
            source_identity=plugin_source_identity(package.source),
            source_kind=package.source.kind,
            plugin_id=package.manifest.name,
            manifest_digest=package.manifest_digest,
        )
        self._assert_plugin_binding(candidate, package)

    def get_by_identity(
        self,
        source_identity: str,
    ) -> PluginSourceBinding | None:
        """Return durable binding evidence without reopening its mutable source."""
        materializer = self._materializer
        if not isinstance(source_identity, str) or not source_identity:
            raise ValueError("Plugin source identity must be non-empty")
        materializer._refresh_lockfile()
        return materializer._plugin_bindings.get(source_identity)

    def get_by_revision(
        self,
        source_identity: str,
        *,
        content_digest: str,
        dependency_lock_digest: str,
    ) -> PluginSourceBinding | None:
        """Return one exact immutable binding without following its current head."""
        materializer = self._materializer
        if not isinstance(source_identity, str) or not source_identity:
            raise ValueError("Plugin source identity must be non-empty")
        if not isinstance(content_digest, str) or not content_digest:
            raise ValueError("Plugin content digest must be non-empty")
        if not isinstance(dependency_lock_digest, str) or not dependency_lock_digest:
            raise ValueError("Plugin dependency-lock digest must be non-empty")
        materializer._refresh_lockfile()
        self._assert_plugin_binding_lock_valid()
        # Refresh rejects duplicate canonical keys before we consult this mapping.
        key = _revision_key(source_identity, content_digest, dependency_lock_digest)
        binding = materializer._plugin_binding_history.get(key)
        if (
            binding is None
            or binding.source_identity != source_identity
            or binding.content_digest != content_digest
            or binding.dependency_lock is None
            or binding.dependency_lock.digest != dependency_lock_digest
        ):
            return None
        return binding

    def forget(self, source: str | Path | PluginSource) -> None:
        materializer = self._materializer
        key = plugin_source_identity(source)
        if key not in materializer._plugin_bindings:
            return
        next_bindings = dict(materializer._plugin_bindings)
        del next_bindings[key]
        next_history = {
            history_key: binding
            for history_key, binding in materializer._plugin_binding_history.items()
            if binding.source_identity != key
        }
        materializer._commit_plugin_bindings(next_bindings, next_history)

    def _assert_bindable_plugin_packages(
        self,
        packages: Sequence[PublishedPluginPackage],
    ) -> None:
        for package in packages:
            if not isinstance(package, PublishedPluginPackage):
                raise PluginManifestError(
                    "Plugin source binding requires a published package: "
                    f"{package.root}",
                    code="unpublished_plugin_package",
                    path=package.root,
                )
            handle = package.revision_handle
            content_digest = package.content_digest
            dependency_lock = package.dependency_lock
            if (
                handle.root != package.root
                or handle.content_digest != content_digest
                or dependency_lock.package_content_digest != content_digest
            ):
                raise PluginManifestError(
                    f"Plugin source binding revision evidence does not match: "
                    f"{package.root}",
                    code="invalid_plugin_revision_publication",
                    path=package.root,
                )
            handle.verify()
            if dependency_lock != self._plugin_dependency_lock(package):
                raise PluginManifestError(
                    "Plugin dependency closure does not match the published "
                    f"revision: {package.root}",
                    code="plugin_dependency_closure_changed",
                    path=package.root,
                )

    def _assert_plugin_binding_lock_valid(self) -> None:
        materializer = self._materializer
        if materializer._plugin_binding_lock_error is None:
            return
        raise PluginManifestError(
            materializer._plugin_binding_lock_error,
            code="plugin_binding_lock_invalid",
            path=materializer.lockfile_path,
        )

    def _assert_plugin_binding(
        self,
        candidate: PluginSourceBinding,
        package: ResolvedPluginPackage,
        *,
        bindings: Mapping[str, PluginSourceBinding] | None = None,
    ) -> None:
        current = self._materializer._plugin_bindings if bindings is None else bindings
        bound = current.get(candidate.source_identity)
        if bound is None or bound.plugin_id == candidate.plugin_id:
            return
        raise PluginManifestError(
            f"Plugin source identity changed from {bound.plugin_id!r} to "
            f"{candidate.plugin_id!r}: {candidate.source}",
            code="plugin_identity_changed",
            path=package.manifest_path or package.root,
        )

    def _plugin_binding(
        self,
        package: PublishedPluginPackage,
    ) -> PluginSourceBinding:
        source = package.source
        source_value = _plugin_source_value(source)
        revision: str | None = None
        revision_kind: PluginRevisionKind | None = None
        if source.kind == "remote" and source.url is not None:
            record = self._materializer.get_record(source.url)
            if record is not None and record.installed_commit:
                revision = record.installed_commit
                revision_kind = "git_commit"
            elif record is not None and record.resolved_version:
                revision = record.resolved_version
                revision_kind = "python_version"
        if revision is None:
            revision = package.content_digest
            revision_kind = "content_sha256"
        return PluginSourceBinding(
            source=source_value,
            source_identity=plugin_source_identity(source),
            source_kind=source.kind,
            plugin_id=package.manifest.name,
            manifest_digest=package.manifest_digest,
            content_digest=package.content_digest,
            revision=revision,
            revision_kind=revision_kind,
            dependency_lock=package.dependency_lock,
        )

    def _plugin_dependency_lock(
        self,
        package: VerifiedPluginRevision,
    ) -> PluginDependencyClosureLock:
        materializer = self._materializer
        content_digest = package.content_digest
        record = None
        source_url = package.source.url
        if package.source.kind == "remote" and source_url is not None:
            record = materializer.get_record(source_url)
            if is_python_package_source(source_url) and (
                record is None
                or record.lifecycle != "installed"
                or not record.installed_distributions
            ):
                raise PluginManifestError(
                    "Python Plugin package has no complete installed distribution "
                    f"closure: {source_url}",
                    code="plugin_dependency_closure_incomplete",
                    path=package.root,
                )
        try:
            actual_distributions = _python_distribution_metadata(
                package.root,
                record.name if record is not None else package.manifest.name,
            )["distributions"]
        except Exception as exc:
            raise PluginManifestError(
                f"Plugin dependency closure could not be read: {package.root}: {exc}",
                code="invalid_plugin_dependency_closure",
                path=package.root,
            ) from exc
        handle = package.revision_handle
        handle.verify()
        if (
            source_url is not None
            and is_python_package_source(source_url)
            and record is not None
        ):
            try:
                recorded_lock = lock_plugin_dependency_closure(
                    package_content_digest=content_digest,
                    installed_distributions=record.installed_distributions,
                )
                actual_lock = lock_plugin_dependency_closure(
                    package_content_digest=content_digest,
                    installed_distributions=actual_distributions,
                )
            except (TypeError, ValueError) as exc:
                raise PluginManifestError(
                    f"Invalid Plugin dependency closure: {package.root}: {exc}",
                    code="invalid_plugin_dependency_closure",
                    path=package.root,
                ) from exc
            if recorded_lock != actual_lock:
                raise PluginManifestError(
                    "Python Plugin installed distribution closure changed before "
                    f"publication: {source_url}",
                    code="plugin_dependency_closure_changed",
                    path=package.root,
                )
        granted_distributions = self._co_distributed_plugin_distributions(package)
        try:
            return lock_plugin_dependency_closure(
                package_content_digest=content_digest,
                installed_distributions=tuple(
                    sorted({*actual_distributions, *granted_distributions})
                ),
            )
        except (TypeError, ValueError) as exc:
            raise PluginManifestError(
                f"Invalid Plugin dependency closure: {package.root}: {exc}",
                code="invalid_plugin_dependency_closure",
                path=package.root,
            ) from exc

    def _co_distributed_plugin_distributions(
        self,
        package: VerifiedPluginRevision,
    ) -> tuple[str, ...]:
        materializer = self._materializer
        resolver = materializer._co_distributed_dependency_grant_resolver
        if resolver is None:
            return ()
        source_identity = plugin_source_identity(package.source)
        try:
            granted = resolver.resolve(
                plugin_id=package.manifest.name,
                source_identity=source_identity,
            )
        except PluginDependencyGrantError as exc:
            raise PluginManifestError(
                str(exc),
                code=exc.code,
                path=package.root,
            ) from exc
        except Exception as exc:
            raise PluginManifestError(
                "Product Plugin dependency grant resolution failed",
                code="invalid_plugin_dependency_grant",
                path=package.root,
            ) from exc
        if not isinstance(granted, tuple) or any(
            not isinstance(item, str) for item in granted
        ):
            raise PluginManifestError(
                "Product Plugin dependency grant is invalid",
                code="invalid_plugin_dependency_grant",
                path=package.root,
            )
        try:
            normalized = tuple(
                canonical_python_distribution_name(item) for item in granted
            )
        except (TypeError, ValueError) as exc:
            raise PluginManifestError(
                "Product Plugin dependency grant is invalid",
                code="invalid_plugin_dependency_grant",
                path=package.root,
            ) from exc
        if normalized != granted or len(set(normalized)) != len(normalized):
            raise PluginManifestError(
                "Product Plugin dependency grant is not canonical",
                code="invalid_plugin_dependency_grant",
                path=package.root,
            )
        if not normalized:
            return ()
        source_root = package.source.path
        manifest_path = package.manifest_path
        if source_root is None or manifest_path is None:
            raise PluginManifestError(
                "Product Plugin dependency grant has no source evidence",
                code="plugin_dependency_distribution_source_mismatch",
                path=package.root,
            )
        try:
            relative_manifest = manifest_path.relative_to(package.root)
        except ValueError as exc:
            raise PluginManifestError(
                "Product Plugin dependency grant has invalid source evidence",
                code="plugin_dependency_distribution_source_mismatch",
                path=package.root,
            ) from exc
        source_manifest = (source_root.resolve() / relative_manifest).resolve()
        evidence: list[InstalledPythonDistributionEvidence] = []
        try:
            for name in normalized:
                item = materializer._installed_distribution_evidence_resolver.resolve(
                    name,
                    required_paths=(source_manifest,),
                )
                if not isinstance(item, InstalledPythonDistributionEvidence):
                    raise TypeError("Installed distribution evidence is invalid")
                evidence.append(item)
        except InstalledPythonDistributionEvidenceError as exc:
            raise PluginManifestError(
                str(exc),
                code=exc.code,
                path=source_manifest,
            ) from exc
        except Exception as exc:
            raise PluginManifestError(
                "Product Plugin dependency evidence resolution failed",
                code="invalid_plugin_dependency_grant",
                path=source_manifest,
            ) from exc
        return tuple(
            f"{item.distribution.name}=={item.distribution.version}"
            for item in evidence
        )
