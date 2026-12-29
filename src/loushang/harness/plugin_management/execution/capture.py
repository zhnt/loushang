"""Private capture of the existing desired/migration compatibility inputs."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Hashable, Iterator
from contextlib import AbstractContextManager, ExitStack, contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Generic, Literal, Protocol, TypeVar, cast

from loushang.harness.journal import journal_file_lock_at, read_journal_file_at
from loushang.harness.journal._lookup import decode_index_record, journal_index
from loushang.harness.journal.jsonl import (
    _open_private_regular_text_at,
    _read_private_regular_text_at,
)
from loushang.harness.plugin_management.execution.migration import (
    PluginEnablementCompatibilityProjectionV1,
    PluginEnablementCompatibilityProjector,
    _project_migrated_keys,
    assert_captured_legacy_mutation_allowed,
    decode_plugin_enablement_migration_snapshots,
)
from loushang.harness.plugin_management.gc.reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.plugin_management.state.ledger import (
    _indexed_selection,
    decode_plugin_desired_state_snapshot,
)
from loushang.harness.resources.packages._private_directory import (
    _assert_private_directory_chain_stable,
    _capture_existing_private_directory_chain,
    _open_existing_private_state_root,
    _pin_portable_private_directory_chain,
    _PrivateStateErrorFactory,
    _supports_descriptor_relative_private_state_io,
    _supports_portable_private_state_io,
)
from loushang.harness.sdk_surface import _restore_module_identities


class _EnablementCaptureLayout(Protocol):
    @property
    def root(self) -> Path: ...
    @property
    def private_state_base(self) -> Path: ...
    @property
    def coordination_lock(self) -> Path: ...
    @property
    def desired_state(self) -> Path: ...
    @property
    def enablement_migration(self) -> Path: ...
    @property
    def scope_id(self) -> str: ...
    @property
    def package_gc_reservations(self) -> Path: ...


@dataclass(frozen=True, slots=True)
class _EnablementCapture:
    desired_raw: str
    migration_raw: str


class _EnablementWriterLayout(_EnablementCaptureLayout, Hashable, Protocol):
    pass


_EnablementLayoutT = TypeVar("_EnablementLayoutT", bound=_EnablementWriterLayout)
_EnablementWriterT = TypeVar("_EnablementWriterT")
_EnablementWriterContra = TypeVar("_EnablementWriterContra", contravariant=True)


class _CompatibilityReconciler(Protocol[_EnablementWriterContra]):
    def reconcile(
        self,
        writer: _EnablementWriterContra,
        *,
        capture: Callable[[], AbstractContextManager[_EnablementCapture | None]],
        project: Callable[[_EnablementCapture], tuple[PluginEnablementCompatibilityProjectionV1, frozenset[str]]],
        coordination_missing: Callable[[], Exception],
    ) -> None: ...



class LegacyPluginEnablementWriter(Generic[_EnablementLayoutT, _EnablementWriterT]):
    """Publish the derived enablement view and guard mutations of its old settings."""

    __slots__ = ()
    layout: _EnablementLayoutT
    _registry: _CompatibilityReconciler[_EnablementWriterT]
    _product_id: ClassVar[str]
    _installation_scope: ClassVar[Literal["process", "tenant", "workspace"]]

    @staticmethod
    def _capture_existing(layout: _EnablementLayoutT) -> AbstractContextManager[_EnablementCapture | None]:
        raise NotImplementedError

    @staticmethod
    def _project_captured(
        layout: _EnablementLayoutT, capture: _EnablementCapture,
    ) -> tuple[PluginEnablementCompatibilityProjectionV1, frozenset[str]]:
        raise NotImplementedError

    def _coordination_missing(self) -> Exception:
        raise NotImplementedError

    def reconcile(self) -> None:
        self._registry.reconcile(
            cast(_EnablementWriterT, self), capture=lambda: self._capture_existing(self.layout),
            project=lambda capture: self._project_captured(self.layout, capture),
            coordination_missing=self._coordination_missing,
        )

    def _assert_legacy_mutation_allowed(self, plugin_id: str) -> None:
        key = PluginInstallationKeyV1(
            product_id=self._product_id,
            installation_scope=self._installation_scope,
            scope_id=self.layout.scope_id,
            plugin_id=plugin_id,
        )
        with self._capture_existing(self.layout) as capture:
            if capture is not None:
                assert_captured_legacy_mutation_allowed(
                    capture.migration_raw, path=self.layout.enablement_migration, key=key,
                )


def project_captured_plugin_enablement(
    layout: _EnablementCaptureLayout,
    capture: _EnablementCapture | None,
    *,
    product_id: str,
    installation_scope: Literal["process", "tenant", "workspace"],
) -> tuple[PluginEnablementCompatibilityProjectionV1, frozenset[str]]:
    """Replay only the committed records from one already-authorized capture."""
    if capture is None:
        return PluginEnablementCompatibilityProjectionV1(0, 0, ()), frozenset()
    desired = decode_plugin_desired_state_snapshot(
        capture.desired_raw,
        path=layout.desired_state,
        gc_gate=PluginPackageGcReservationJournal(layout.package_gc_reservations),
    )
    return PluginEnablementCompatibilityProjector.from_snapshots(
        desired,
        decode_plugin_enablement_migration_snapshots(
            capture.migration_raw, path=layout.enablement_migration
        ),
        product_id=product_id,
        installation_scope=installation_scope,
        scope_id=layout.scope_id,
    )


def project_existing_plugin_enablement(
    layout: _EnablementCaptureLayout,
    *,
    product_id: str,
    installation_scope: Literal["process", "tenant", "workspace"],
    capture: _EnablementCapture | None,
    open_capture: Callable[[], AbstractContextManager[_EnablementCapture | None]],
) -> tuple[PluginEnablementCompatibilityProjectionV1, frozenset[str]]:
    """Replay while the fresh capture's locks are held, or use the caller's capture."""
    with nullcontext(capture) if capture is not None else open_capture() as captured:
        return project_captured_plugin_enablement(
            layout, captured, product_id=product_id, installation_scope=installation_scope,
        )


def _plugin_enablement_capture_lock_names(
    layout: _EnablementCaptureLayout,
) -> tuple[str, ...]:
    """Return the owner lock order for one cross-journal compatibility read."""

    return (
        f"{layout.coordination_lock.name}.lock",
        f"{layout.enablement_migration.name}.migration.lock",
        f"{layout.desired_state.name}.lock",
        f"{layout.enablement_migration.name}.lock",
    )


def _read_private_state_file(
    directory_fd: int,
    name: str,
    *,
    error_factory: _PrivateStateErrorFactory,
) -> str:
    if Path(name).name != name:
        raise ValueError("Private state filename must be one component")
    return _read_private_regular_text_at(
        directory_fd,
        name,
        encoding="utf-8",
        private_file_error=lambda: error_factory("journal_not_private"),
    )


@contextmanager
def _capture_existing_plugin_enablement_state(
    layout: _EnablementCaptureLayout,
    *,
    error_factory: _PrivateStateErrorFactory,
) -> Iterator[_EnablementCapture | None]:
    """Pin one private root and capture compatibility ledgers beneath it."""

    if not _supports_descriptor_relative_private_state_io():
        if _supports_portable_private_state_io():
            with _capture_existing_plugin_enablement_state_portable(
                layout, error_factory=error_factory
            ) as capture:
                yield capture
            return
        if not (
            _capture_existing_private_directory_chain(
                layout.root, layout.private_state_base, error_factory=error_factory
            )
            is not None
        ):
            yield None
            return
        raise error_factory("handles_unavailable")

    with _locked_posix_enablement_root(layout, error_factory) as descriptor:
        if descriptor is None:
            yield None
            return
        yield _EnablementCapture(
            _read_private_state_file(
                descriptor,
                layout.desired_state.name,
                error_factory=error_factory,
            ),
            _read_private_state_file(
                descriptor,
                layout.enablement_migration.name,
                error_factory=error_factory,
            ),
        )


@contextmanager
def _locked_posix_enablement_root(
    layout: _EnablementCaptureLayout,
    error_factory: _PrivateStateErrorFactory,
) -> Iterator[int | None]:
    descriptor = _open_existing_private_state_root(
        layout.root, layout.private_state_base, error_factory=error_factory
    )
    if descriptor is None:
        yield None
        return
    try:
        with ExitStack() as locks:
            for name in _plugin_enablement_capture_lock_names(layout):
                locks.enter_context(
                    journal_file_lock_at(
                        descriptor,
                        name,
                        "exclusive",
                        create=True,
                    )
                )
            yield descriptor
    finally:
        os.close(descriptor)


_Projection = tuple[PluginEnablementCompatibilityProjectionV1, frozenset[str]]


@contextmanager
def _session_compatibility_projection(
    layout: _EnablementCaptureLayout,
    *,
    product_id: str,
    installation_scope: Literal["process", "tenant", "workspace"],
    error_factory: _PrivateStateErrorFactory,
) -> Iterator[_Projection | None]:
    """Use the existing private root and owner locks even on an index hit."""

    def project(capture: _EnablementCapture) -> _Projection:
        return project_captured_plugin_enablement(
            layout,
            capture,
            product_id=product_id,
            installation_scope=installation_scope,
        )

    if not _supports_descriptor_relative_private_state_io():
        with _capture_existing_plugin_enablement_state(
            layout, error_factory=error_factory
        ) as raw:
            yield None if raw is None else project(raw)
        return

    with _locked_posix_enablement_root(layout, error_factory) as descriptor:
        if descriptor is None:
            yield None
            return

        def pin(path: Path):
            return _open_private_regular_text_at(
                descriptor,
                path.name,
                encoding="utf-8",
                private_file_error=lambda: error_factory("journal_not_private"),
            )

        # Only the pinned children can supply raw data. A hit additionally
        # requires each index stamp to match the exact handle we admitted.
        with (
            pin(layout.desired_state) as desired,
            pin(layout.enablement_migration) as migration,
        ):
            result = _indexed_compatibility(
                layout,
                product_id,
                installation_scope,
                desired.fileno() if desired is not None else None,
                migration.fileno() if migration is not None else None,
            )
            if result is None:
                result = project(
                    _EnablementCapture(
                        desired.read() if desired is not None else "",
                        migration.read() if migration is not None else "",
                    )
                )
        yield result


def _indexed_compatibility(
    layout: _EnablementCaptureLayout,
    product_id: str,
    installation_scope: str,
    desired_fd: int | None,
    migration_fd: int | None,
) -> _Projection | None:
    scope = (product_id, installation_scope, layout.scope_id)
    with journal_index(layout.enablement_migration.resolve(), admission=True) as migration:
        if (
            migration is None
            or not migration.matches_open_source(migration_fd)
            or not migration.contains("compatibility-view", "")
        ):
            return None
        keys = []
        for revision, raw in migration.db.execute(
            "SELECT rev,payload FROM entries WHERE kind='migrated-key' AND key=?",
            (json.dumps(scope),),
        ):
            key = PluginInstallationKeyV1.from_dict(decode_index_record(raw))
            if (key.product_id, key.installation_scope, key.scope_id) != scope:
                raise ValueError("Unexpected indexed migration scope")
            keys.append((key, revision))
    gate = PluginPackageGcReservationJournal(layout.package_gc_reservations)
    with journal_index(layout.desired_state.resolve(), gate=gate, admission=True) as index:
        if index is None or not index.matches_open_source(desired_fd):
            return None
        desired = _indexed_selection(index, tuple(key for key, _ in keys))
    return _project_migrated_keys(desired, tuple(keys))


@contextmanager
def _capture_existing_plugin_enablement_state_portable(
    layout: _EnablementCaptureLayout,
    *,
    error_factory: _PrivateStateErrorFactory,
) -> Iterator[_EnablementCapture | None]:
    """Capture through lock and journal children rooted at one Windows handle."""

    directory_chain = _capture_existing_private_directory_chain(
        layout.root, layout.private_state_base, error_factory=error_factory
    )
    if directory_chain is None:
        yield None
        return
    try:
        with _pin_portable_private_directory_chain(
            directory_chain, error_factory=error_factory
        ) as descriptor:
            if descriptor is None:
                raise OSError("Windows private state root handle is unavailable")
            _assert_private_directory_chain_stable(
                directory_chain, error_factory=error_factory
            )
            with ExitStack() as locks:
                for index, name in enumerate(
                    _plugin_enablement_capture_lock_names(layout)
                ):
                    locks.enter_context(
                        journal_file_lock_at(
                            descriptor,
                            name,
                            "exclusive",
                            create=index > 0,
                        )
                    )
                _assert_private_directory_chain_stable(
                    directory_chain, error_factory=error_factory
                )
                capture = _EnablementCapture(
                    read_journal_file_at(
                        descriptor,
                        layout.desired_state.name,
                    ),
                    read_journal_file_at(
                        descriptor,
                        layout.enablement_migration.name,
                    ),
                )
                _assert_private_directory_chain_stable(
                    directory_chain, error_factory=error_factory
                )
                yield capture
    except OSError:
        raise error_factory("not_private") from None


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management._enablement_capture"
)
