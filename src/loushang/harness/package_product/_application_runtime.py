"""Bind and recheck the authorities shared by fenced Package applications."""

from __future__ import annotations

import asyncio
import inspect
import json
import os
import stat
import sys
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field, replace
from functools import partial
from hashlib import sha256
from pathlib import Path
from threading import RLock
from types import TracebackType
from typing import (
    Any,
    ClassVar,
    Generic,
    Literal,
    NamedTuple,
    Protocol,
    Self,
    TypedDict,
    TypeVar,
    cast,
)

from loushang.harness.conversation import ConversationHeader
from loushang.harness.journal import JournalLoadPolicy
from loushang.harness.package_product.execution.source_catalog import (
    WindowsRecordT,
    _DataWheelSourceCatalog,
    _DependencyWheelSourceCatalog,
    _LegacyLocalSourceCatalog,
    _PosixWorkerSourceCatalog,
    _WindowsWorkerSourceCatalog,
)
from loushang.harness.package_product.migration.layout import (
    LegacyPluginLifecycleLayout,
    LegacyProductEpochLayout,
)
from loushang.harness.package_product.migration.runtime import (
    _FencedRuntime,
    handoff_product_open,
    legacy_product_fence_exists,
    matches_epoch_layout,
    open_native_fenced_product_epoch,
    open_read_only_fenced_product,
)
from loushang.harness.package_product.sources.wheel import LegacyAcceptanceT
from loushang.harness.package_product.worker.history.access import (
    WORKER_OPT_IN_JOURNAL_NAME,
    _ReadOnlyOptIn,
    bind_product_worker_opt_in_journal,
    read_posix_product_worker_opt_in_decision,
)
from loushang.harness.plugin_management.application import (
    PluginBackupRetentionProjectionSourcePort,
    PluginManagementApplicationCommandV1,
    PluginManagementApplicationPorts,
    PluginManagementApplicationResultV1,
    PluginManagementCommandApplication,
    PluginManagementProjectionV1,
    PluginManagementQueryV1,
    PluginManagementReadModelProjector,
    PluginManagementSourceSnapshotV1,
    PluginSourceProjectionSourcePort,
)
from loushang.harness.plugin_management.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
from loushang.harness.plugin_management.operation_explanation import (
    PluginOperationExplanationProjector,
    PluginOperationExplanationRequestV1,
    PluginOperationExplanationV1,
    observe_partial_handoff_desired_commit,
)
from loushang.harness.plugin_management.operations import (
    PluginManagementOperationEventV1,
)
from loushang.harness.plugin_management.package_gc_binding import (
    PluginPackageGcBindingJournal,
)
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.plugin_management.package_operation_explanation import (
    PackageOperationExplanationProjector,
    PackageOperationExplanationV1,
)
from loushang.harness.plugin_management.private_data_confirmation import (
    PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME,
    PluginPrivateDataConfirmationJournal,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PRIVATE_DATA_DELETION_JOURNAL_NAME,
    bind_private_data_journals,
)
from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1
from loushang.harness.plugin_management.service import PluginManagementService
from loushang.harness.resources.packages.plugin_lifecycle._exact_product_source import (
    InstalledProductWheelInventory,
)
from loushang.harness.resources.packages.plugin_lifecycle.journal import (
    PackageLifecycleJournal,
)
from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
    PackageEpochRuntimeLeaseRegistryError,
)
from loushang.harness.resources.packages.plugin_lifecycle.retention_handoff import (
    PackageRetentionHandoffJournal,
    PackageRetentionHandoffReceiptV1,
)
from loushang.harness.resources.packages.product_contract import (
    PACKAGE_REPAIR_ACTIONS_V1,
    PackageRepairActionV1,
    PackageRepairResultV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelPolicy,
    PackageProductLocalWorkerAdmissionV1,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
    inspect_windows_product_private_directory_identity,
)
from loushang.harness.resume_effects import _NativeOwnerT
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.package_candidate import WorkerPackageCandidateV1
from loushang.harness.workspace.paths import (
    WorkspaceOperationGuard,
    _BoundWorkspaceProductDirectory,
    resolve_workspace_directory_identity,
)

from .product_local_wheel_runtime import (
    READ_ONLY_PRODUCT_JOURNAL_POLICY,
    PosixLocalWheelProductHostInputs,
    PosixLocalWheelProductRuntimeFactory,
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductRuntimeFactory,
    WindowsLocalWheelProductSessionOwner,
    _ApplicationWorkerProductRuntimeFactory,
    _LocalWheelSelectedManifestReader,
    _repair_ordinary_posix_runtime_leases,
    _repair_ordinary_windows_runtime_leases,
    _SessionOwnedProductRuntimeFactory,
    bind_read_only_local_wheel_manifests,
    bind_read_only_product_desired_state,
)
from .product_runtime import (
    PackageProductRuntimeFactoryPort,
    _perform_package_repair,
    guard_unbound_factory,
)

_GC_RESERVATIONS_NAME = "gc-reservations.jsonl"
_GC_BINDINGS_NAME = "gc-bindings.jsonl"
_DESIRED_NAME = "desired-state.jsonl"
_MANAGEMENT_NAME = "management-operations.jsonl"
_REPAIR_ACTIONS = frozenset(PACKAGE_REPAIR_ACTIONS_V1)
_RepairResultT = TypeVar("_RepairResultT")
_ProductSessionOwner = (
    PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner
)


def require_synchronous_admission(
    check: Callable[[], None], *, invalid_check: str, invalid_return: str
) -> None:
    if not callable(check) or inspect.iscoroutinefunction(check):
        raise TypeError(invalid_check)
    invoke_current_admission(check, invalid_return=invalid_return)


def invoke_current_admission(
    check: Callable[[], None], *, invalid_return: str
) -> None:
    """Invoke an already admitted synchronous check and reject returned values."""
    result = cast(Callable[[], object], check)()
    if result is not None:
        if inspect.iscoroutine(result):
            result.close()
        raise TypeError(invalid_return)


def require_current_product_admission(
    check: Callable[[], None] | None, *, label: str
) -> None:
    if check is not None:
        require_synchronous_admission(
            check,
            invalid_check=f"{label} requires a synchronous current admission check",
            invalid_return=f"{label} admission check must return None",
        )


def is_explicit_worker_plugin_id(plugin_id: object) -> bool:
    return not (
        not isinstance(plugin_id, str)
        or not plugin_id
        or plugin_id != plugin_id.strip()
    )


class SourceCatalogIdentity(TypedDict):
    source_root: Path
    store_id: str
    namespace_id: str
    scope_id: str


class FencedSourceCatalogRoots(NamedTuple):
    state_root: Path
    identity: SourceCatalogIdentity


def fenced_source_catalog_roots(
    runtime: _FencedRuntime,
    *,
    scope_id: str,
    no_namespace: str,
    state_root: Path | None = None,
    read_only: bool = False,
    require_existing_source: bool = False,
) -> FencedSourceCatalogRoots:
    """Bind one native fence to its Catalog and controlled Source roots."""
    switch = runtime.cutover_result.switch_receipt
    if switch is None:
        raise ValueError(no_namespace)
    if require_existing_source:
        # Management ports observe a previously established Source authority.
        # A write port may prepare it only after that observation succeeds.
        if not isinstance(runtime, PackageProductPosixFencedRuntimeOwner):
            raise TypeError("Existing Product Source catalog requires a POSIX epoch")
        source_root = runtime.control_root / "product-sources"
        try:
            private_product_state_identity(
                source_root, unsafe_message="Fenced Product Source root is unsafe"
            )
        except FileNotFoundError as exc:
            raise ValueError("Fenced Product Source root is absent") from exc
        if not read_only:
            runtime.prepare_product_source_root()
        state_root = runtime.control_root / "product-state"
    elif read_only:
        state_root = runtime.control_root / "product-state"
        source_root = runtime.control_root / "product-sources"
        if isinstance(runtime, PackageProductWindowsFencedRuntimeOwner):
            runtime.observe_current_epoch_fence()
            inspect_windows_product_private_directory_identity(state_root)
            inspect_windows_product_private_directory_identity(source_root)
        elif isinstance(runtime, PackageProductPosixFencedRuntimeOwner):
            runtime.require_existing_product_state_root()
        else:
            raise TypeError("Read-only Product Source catalog requires a native epoch")
    else:
        if state_root is None:
            state_root = runtime.prepare_product_state_root()
        source_root = runtime.prepare_product_source_root()
    return FencedSourceCatalogRoots(
        state_root,
        SourceCatalogIdentity(
            source_root=source_root,
            store_id=runtime.registry.store_id,
            namespace_id=switch.namespace_id,
            scope_id=scope_id,
        ),
    )


@contextmanager
def fenced_source_catalog_scope(
    runtime: _FencedRuntime, *, scope_id: str, no_namespace: str
) -> Iterator[FencedSourceCatalogRoots]:
    """Hold the opened epoch while a controlled Source is pinned."""
    with closing(runtime):
        yield fenced_source_catalog_roots(
            runtime, scope_id=scope_id, no_namespace=no_namespace
        )


_SourceRecordT_co = TypeVar("_SourceRecordT_co", covariant=True)
_SourceRecordT = TypeVar("_SourceRecordT")
_SourceLayoutT = TypeVar("_SourceLayoutT", bound=LegacyPluginLifecycleLayout)


class _InertPosixSourceCatalog(Protocol[_SourceRecordT_co]):
    def capture(
        self, source: Path, *, epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        expected_digest: str | None = None,
    ) -> _SourceRecordT_co: ...


@dataclass(frozen=True, slots=True)
class FencedProductSourceCatalogs(Generic[_SourceLayoutT, WindowsRecordT, LegacyAcceptanceT]):
    """Use the same local Source authorities for capture, replay and cache checks."""

    legacy: type[_LegacyLocalSourceCatalog[Any, Any, LegacyAcceptanceT]]
    data: type[_DataWheelSourceCatalog]
    dependency: type[_DependencyWheelSourceCatalog]
    posix_worker: type[_PosixWorkerSourceCatalog[WindowsRecordT]]
    windows_worker: type[_WindowsWorkerSourceCatalog[WindowsRecordT]]
    data_trust_class: str
    legacy_trust_classes: frozenset[str]
    installed_wheels: InstalledProductWheelInventory
    policy_revision: str
    quota_profile_revision: str
    authority_id: str
    max_transport_bytes: int
    product_label: str
    identity_prefix: str
    layout_type: type[_SourceLayoutT]
    resolve_epoch: Callable[[_SourceLayoutT], LegacyProductEpochLayout]
    read_legacy_acceptance: Callable[..., LegacyAcceptanceT | None]

    @property
    def _no_namespace(self) -> str:
        return f"{self.product_label} Package Product root is not fenced"

    def root_store_identity(self, epoch: LegacyProductEpochLayout) -> str:
        return f"{self.identity_prefix}-root-store:{epoch.store_id}"

    def matches_selected_product(
        self,
        owner: FencedOrdinaryProductApplication[_SessionManagerT],
        *,
        scope_id: str,
    ) -> bool:
        roots = owner.selected_source_catalog_roots(scope_id)
        if roots is None:
            return False
        policy = owner.runtime_owner.product_owner.policy
        expected_data, observed_data = self.data.for_roots(roots).project_policy_group(
            policy, trust_class=self.data_trust_class
        )
        expected_legacy, observed_legacy = self.legacy.for_roots(
            roots, policy_revision=policy.policy_revision
        ).project_policy_group(policy, trust_classes=self.legacy_trust_classes)
        return expected_data == observed_data and expected_legacy == observed_legacy

    def compose_policy(
        self,
        runtime: _FencedRuntime,
        lifecycle: _SourceLayoutT,
        *,
        scope_id: str,
        include_capabilities: bool,
        include_worker_candidates: bool,
        read_only: bool,
        state_root: Path | None = None,
    ) -> tuple[
        FencedSourceCatalogRoots, PackageProductLocalWheelPolicy, PosixLocalWheelProductHostInputs
    ]:
        """Bind the first-party inventory and then the fenced local Source catalogs."""
        roots = fenced_source_catalog_roots(
            runtime, scope_id=scope_id, no_namespace=self._no_namespace,
            state_root=state_root, read_only=read_only,
        )
        installed_wheels = self.installed_wheels
        files = installed_wheels.files
        windows = isinstance(runtime, PackageProductWindowsFencedRuntimeOwner)
        if windows:
            if read_only and include_worker_candidates:
                raise ValueError("Read-only Windows Product cannot bind Worker candidates")
            operation = files.inspect_windows if read_only else files.publish_windows
        else:
            operation = files.inspect_posix if read_only else files.publish_posix
        inspect_capabilities_first = read_only and not windows
        source_root = roots.identity["source_root"]
        base = installed_wheels.access_base(source_root, operation)
        # Preview verifies all requested Wheels before observing the host.
        capabilities = (
            installed_wheels.access_capabilities(source_root, operation)
            if inspect_capabilities_first and include_capabilities else ()
        )
        host = PosixLocalWheelProductHostInputs.current_host(
            max_transport_bytes=self.max_transport_bytes
        )
        fingerprint = host.environment.fingerprint
        if not inspect_capabilities_first and include_capabilities:
            capabilities = installed_wheels.access_capabilities(source_root, operation)
        policy = installed_wheels.bind_base(
            base,
            project_scope_id=roots.identity["scope_id"],
            resolution_environment_fingerprint=fingerprint,
            policy_revision=self.policy_revision,
            quota_profile_revision=self.quota_profile_revision,
            authority_id=self.authority_id,
        )
        if include_capabilities:
            policy = installed_wheels.extend_policy(policy, capabilities)
        selected_revision = policy.policy_revision

        def acceptance_reader(plugin_id: str) -> LegacyAcceptanceT | None:
            if isinstance(runtime, PackageProductWindowsFencedRuntimeOwner):
                return None
            return self.read_legacy_acceptance(
                lifecycle, runtime, plugin_id=plugin_id, policy_revision=selected_revision
            )

        legacy = self.legacy.for_roots(
            roots, policy_revision=selected_revision, acceptance_reader=acceptance_reader
        )
        policy = legacy.read_extend_policy(policy) if read_only else legacy.extend_policy(policy)
        policy = self.data.for_roots(roots, read_only=read_only).extend_policy(policy)
        if isinstance(runtime, PackageProductPosixFencedRuntimeOwner):
            policy = self.dependency.for_roots(roots, read_only=read_only).extend_policy(policy)
        if include_worker_candidates:
            if isinstance(runtime, PackageProductWindowsFencedRuntimeOwner):
                worker = self.windows_worker(
                    epoch_runtime=runtime, state_root=roots.state_root, **roots.identity
                )
                policy = worker.extend_policy(policy)
            else:
                policy = self.posix_worker.for_roots(roots, read_only=read_only).extend_policy(policy)
        return roots, policy, host

    def capture_inert_posix(
        self,
        source: Path,
        lifecycle: _SourceLayoutT,
        *,
        catalog: Callable[[FencedSourceCatalogRoots], _InertPosixSourceCatalog[_SourceRecordT]],
        expected_digest: str | None = None,
    ) -> _SourceRecordT:
        """Pin one data or dependency Source in the current POSIX epoch."""
        epoch = self.resolve_epoch(lifecycle)
        scope_id = lifecycle.scope_id
        runtime = PackageProductPosixFencedRuntimeOwner.open(**epoch.fenced_runtime_open_kwargs())
        with fenced_source_catalog_scope(
            runtime, scope_id=scope_id, no_namespace=self._no_namespace
        ) as bound:
            return catalog(bound).capture(source, epoch_runtime=runtime, expected_digest=expected_digest)

    def capture_worker(
        self,
        source: Path,
        lifecycle: _SourceLayoutT,
        *,
        admission: PackageProductLocalWorkerAdmissionV1,
    ) -> WindowsRecordT:
        """Capture a Worker Source using only its native fenced Catalog."""
        epoch = self.resolve_epoch(lifecycle)
        scope_id = lifecycle.scope_id
        runtime = open_native_fenced_product_epoch(**epoch.fenced_runtime_open_kwargs())
        with fenced_source_catalog_scope(
            runtime, scope_id=scope_id, no_namespace=self._no_namespace
        ) as bound:
            if isinstance(runtime, PackageProductWindowsFencedRuntimeOwner):
                return self.windows_worker(
                    epoch_runtime=runtime, state_root=bound.state_root, **bound.identity
                ).capture(source, admission=admission)
            return self.posix_worker.for_roots(bound).capture(
                source, admission=admission, epoch_runtime=runtime
            )


@dataclass(frozen=True, slots=True)
class _ManagementDataSourceProjection:
    catalog: _DataWheelSourceCatalog
    desired_state: PluginDesiredStateLedger
    owner_revision_prefix: str

    def snapshot(self) -> PluginManagementSourceSnapshotV1:
        return self.catalog.project_management_source_snapshot(
            self.desired_state, owner_revision_prefix=self.owner_revision_prefix
        )


class _ValidateProductTopology(Protocol):
    def __call__(
        self, *, state_root: Path, scope_id: str, epoch_runtime: _FencedRuntime,
        gc_gate: PluginPackageGcReservationJournal, before_load: Callable[[], None] | None,
        require_current_admission: Callable[[], None] | None,
    ) -> None: ...


def _require_product_layout(
    lifecycle: object, *, layout_type: type[LegacyPluginLifecycleLayout], label: str,
) -> None:
    if not isinstance(lifecycle, layout_type):
        raise TypeError(f"{label} lifecycle layout is required")


def _require_product_open_inputs(
    lifecycle: object, epoch_runtime: object, *,
    layout_type: type[LegacyPluginLifecycleLayout], product_label: str,
) -> None:
    _require_product_layout(lifecycle, layout_type=layout_type, label=f"{product_label} Package")
    if not isinstance(
        epoch_runtime, (PackageProductPosixFencedRuntimeOwner, PackageProductWindowsFencedRuntimeOwner),
    ):
        raise TypeError(f"{product_label} Package Product epoch owner is required")


def _require_fenced_workspace_authority(
    runtime: _FencedRuntime, layout: LegacyProductEpochLayout, *, product_label: str
) -> None:
    if not matches_epoch_layout(runtime, layout):
        raise ValueError(f"{product_label} Package Product workspace authority changed")


def open_fenced_product_management_state(
    epoch: _FencedRuntime,
    lifecycle: _SourceLayoutT,
    *,
    layout_type: type[_SourceLayoutT],
    resolve_layout: Callable[[_SourceLayoutT], LegacyProductEpochLayout],
    worker_opt_in_journal: Callable[..., object],
    deletion_journal: Callable[[Path], object],
    state_type: Callable[..., _ApplicationStateT],
    validate_topology: _ValidateProductTopology,
    before_recovery: Callable[[], None] | None,
    require_current_admission: Callable[[], None] | None,
    product_label: str,
    admit_revision: Callable[[PluginPackageRevisionRefV1], None] | None = None,
) -> _ApplicationStateT:
    """Recover fenced management state and bind its private Product journals."""
    _require_product_open_inputs(lifecycle, epoch, layout_type=layout_type, product_label=product_label)
    layout = resolve_layout(lifecycle)
    scope_id = lifecycle.scope_id
    _require_fenced_workspace_authority(epoch, layout, product_label=product_label)
    label = f"{product_label} Product"
    require_current_product_admission(require_current_admission, label=label)
    if before_recovery is not None:
        before_recovery()
    state_root = epoch.prepare_product_state_root()
    require_current_product_admission(require_current_admission, label=label)
    if before_recovery is not None:
        before_recovery()
    metadata = state_root.lstat()
    epoch.assert_current()
    gate = PluginPackageGcReservationJournal(
        state_root / _GC_RESERVATIONS_NAME,
        parent_identity=(metadata.st_dev, metadata.st_ino),
    )
    require_current_product_admission(require_current_admission, label=label)
    validate_topology(
        state_root=state_root, scope_id=scope_id, epoch_runtime=epoch, gc_gate=gate,
        before_load=before_recovery, require_current_admission=require_current_admission,
    )
    desired = PluginDesiredStateLedger(state_root / _DESIRED_NAME, gc_gate=gate)
    management = PluginManagementService(
        desired_state=desired, operation_journal_path=state_root / _MANAGEMENT_NAME, admit_revision=admit_revision,
    )
    from loushang.harness.journal._lookup import interactive_session_start

    management.recover(
        session_start=(
            sys.platform == "linux"
            and isinstance(epoch, PackageProductPosixFencedRuntimeOwner)
            and interactive_session_start()
            and before_recovery is None
            and require_current_admission is None
        ),
        before_replay=before_recovery,
        require_current_admission=require_current_admission,
    )
    gc_bindings = PluginPackageGcBindingJournal(state_root / _GC_BINDINGS_NAME)
    opt_in = bind_product_worker_opt_in_journal(
        worker_opt_in_journal, state_root, scope_id=scope_id, gc_gate=gate,
        store_id=epoch.registry.store_id,
    )
    confirmation, deletion = bind_private_data_journals(state_root, deletion_journal)
    epoch.assert_current()
    return state_type(
        state_root,
        gate,
        desired,
        management,
        gc_bindings,
        worker_opt_in=opt_in,
        private_data_confirmation=confirmation,
        private_data_deletion=deletion,
    )


def private_product_state_identity(
    state_root: Path, *, unsafe_message: str
) -> tuple[int, int]:
    metadata = state_root.lstat()
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or stat.S_IMODE(metadata.st_mode) & 0o077
        or metadata.st_uid != os.geteuid()
    ):
        raise ValueError(unsafe_message)
    return metadata.st_dev, metadata.st_ino


def open_read_only_product_management_state(
    state_root: Path,
) -> tuple[PluginDesiredStateLedger, PluginManagementService, JournalLoadPolicy]:
    """Open existing state and operation authorities with strict read policies."""

    try:
        private_product_state_identity(
            state_root, unsafe_message="Fenced Product management state is unsafe"
        )
    except FileNotFoundError as exc:
        raise ValueError("Fenced Product management state is absent") from exc
    desired = bind_read_only_product_desired_state(state_root).desired
    return desired, bind_read_only_product_management(state_root, desired), READ_ONLY_PRODUCT_JOURNAL_POLICY


def bind_read_only_product_management(
    state_root: Path, desired: PluginDesiredStateLedger
) -> PluginManagementService:
    return PluginManagementService(
        desired_state=desired,
        operation_journal_path=state_root / _MANAGEMENT_NAME,
        load_policy=READ_ONLY_PRODUCT_JOURNAL_POLICY,
    )


class PackageChangeFailureEvidence(NamedTuple):
    stage: str
    committed_revision: dict[str, object] | None
    desired_inventory_revision: int | None
    handoff_receipt_id: str | None
    handoff_evidence: str
    join_status: str


class PackageRemovalFailureEvidence(NamedTuple):
    operation_status: str
    actor_id: str | None
    pending_operation: bool
    committed_revision: int | None


class _FencedProductOperationExplanationQuery(Generic[_SourceLayoutT]):
    """Read the operation through its original workspace and management owner."""

    __slots__ = ()
    layout: _SourceLayoutT
    workspace_guard: Callable[[], None] | None
    _product_id: ClassVar[str]
    _fence_exists: Callable[[_SourceLayoutT], bool]
    _bind_owner: Callable[
        [_SourceLayoutT, Callable[[], None] | None], FencedProductManagementApplication[_SourceLayoutT],
    ]
    _error: Callable[[str], RuntimeError]
    _repair_command: Callable[[dict[str, object]], str | None]

    def explain_plugin_operation(
        self, request: PluginOperationExplanationRequestV1
    ) -> PluginOperationExplanationV1:
        with WorkspaceOperationGuard(self.workspace_guard):
            if not isinstance(request, PluginOperationExplanationRequestV1):
                raise TypeError("Plugin operation explanation requires a typed request")
            if request.product_id != self._product_id or request.scope_id != self.layout.scope_id:
                raise self._error("plugin_explanation_scope_mismatch")
            if os.name != "posix":
                raise self._error("plugin_explanation_platform_unsupported")
            if not self._fence_exists(self.layout):
                raise self._error("plugin_explanation_product_not_fenced")
            owner = self._bind_owner(self.layout, self.workspace_guard)
            explanation = owner.explain_plugin_operation(
                operation_id=request.operation_id,
                correlation_id=request.correlation_id,
                partial_handoff_from=self._bind_owner(self.layout, None),
            )
            return replace(explanation, repair_command=self._repair_command(explanation.to_dict()))



_ManagementLayoutContra = TypeVar(
    "_ManagementLayoutContra", bound=LegacyPluginLifecycleLayout, contravariant=True,
)


class _OpenProductManagementState(Protocol[_ManagementLayoutContra]):
    def __call__(
        self, layout: _ManagementLayoutContra, runtime: PackageProductPosixFencedRuntimeOwner,
        /, *, before_recovery: Callable[[], None],
    ) -> _FencedSessionState: ...


class FencedProductManagementApplication(Generic[_SourceLayoutT]):
    """Scope each management or Package observation to its POSIX Product epoch."""

    __slots__ = ()
    layout: _SourceLayoutT
    workspace_guard: Callable[[], None] | None
    _data_sources: type[_DataWheelSourceCatalog]
    _source_revision_prefix: str
    _resolve_product_epoch: staticmethod[[_SourceLayoutT], LegacyProductEpochLayout]
    _open_product_state: _OpenProductManagementState[_SourceLayoutT]

    def _open_epoch(self, *, read_only: bool) -> PackageProductPosixFencedRuntimeOwner:
        return PackageProductPosixFencedRuntimeOwner.open(
            **self._resolve_product_epoch(self.layout).fenced_runtime_open_kwargs(), read_only=read_only
        )

    _bind_backup_retention: staticmethod[
        [_SourceLayoutT, PackageProductPosixFencedRuntimeOwner],
        PluginBackupRetentionProjectionSourcePort,
    ]

    def _bind_management_sources(
        self,
        runtime: PackageProductPosixFencedRuntimeOwner,
        desired_state: PluginDesiredStateLedger,
        *,
        read_only: bool,
    ) -> PluginSourceProjectionSourcePort:
        roots = fenced_source_catalog_roots(
            runtime,
            scope_id=self.layout.scope_id,
            no_namespace="Fenced Product Source namespace is unavailable",
            read_only=read_only,
            require_existing_source=True,
        )
        return _ManagementDataSourceProjection(
            self._data_sources.for_roots(roots, read_only=read_only),
            desired_state,
            self._source_revision_prefix,
        )

    def assert_workspace_current(self) -> None:
        if self.workspace_guard is not None:
            self.workspace_guard()

    def open(
        self, *, read_only: bool
    ) -> tuple[PackageProductPosixFencedRuntimeOwner, PluginManagementApplicationPorts]:
        self.assert_workspace_current()
        runtime = self._open_epoch(read_only=read_only)
        try:
            self.assert_workspace_current()
            if read_only:
                desired, management, _ = open_read_only_product_management_state(
                    runtime.control_root / "product-state"
                )
            else:
                runtime.prepare_product_state_root()
                state = self._open_product_state(
                    self.layout, runtime, before_recovery=self.assert_workspace_current,
                )
                desired, management = state.desired_state, state.management
            ports = PluginManagementApplicationPorts(
                commands=PluginManagementCommandApplication(management),
                queries=PluginManagementReadModelProjector(
                    desired_state=desired,
                    operations=management,
                    retirement=management.retirement_projection,
                    source=self._bind_management_sources(runtime, desired, read_only=read_only),
                    backup_retention=self._bind_backup_retention(self.layout, runtime),
                ),
            )
            runtime.assert_current()
            self.assert_workspace_current()
            return runtime, ports
        except BaseException:
            runtime.close()
            raise

    @contextmanager
    def scope(
        self, *, read_only: bool
    ) -> Iterator[
        tuple[PackageProductPosixFencedRuntimeOwner, PluginManagementApplicationPorts]
    ]:
        runtime, ports = self.open(read_only=read_only)
        try:
            yield runtime, ports
            runtime.assert_current()
            self.assert_workspace_current()
        finally:
            runtime.close()

    def bind_ports(self) -> PluginManagementApplicationPorts:
        return PluginManagementApplicationPorts(
            commands=_FencedManagementCommands(self),
            queries=_FencedManagementQueries(self),
        )

    def explain_package_operation(
        self, operation_id: str
    ) -> PackageOperationExplanationV1:
        with self.scope(read_only=True) as (runtime, _):
            return PackageOperationExplanationProjector(
                PackageLifecycleJournal(
                    runtime.control_root / "product-state" / "lifecycle.jsonl"
                )
            ).explain_operation(operation_id)

    def explain_plugin_operation(
        self,
        operation_id: str,
        *,
        correlation_id: str,
        partial_handoff_from: FencedProductManagementApplication | None = None,
    ) -> PluginOperationExplanationV1:
        with self.scope(read_only=True) as (runtime, ports):
            state_root = runtime.control_root / "product-state"
            explanation = PluginOperationExplanationProjector(
                package_operations=PackageLifecycleJournal(
                    state_root / "lifecycle.jsonl"
                ),
                management_commands=ports.commands,
                handoffs=PackageRetentionHandoffJournal(state_root / "handoff.jsonl"),
            ).explain_operation(operation_id, correlation_id=correlation_id)
        if partial_handoff_from is None:
            return explanation
        return observe_partial_handoff_desired_commit(
            explanation,
            operation_id=operation_id,
            read_handoff=partial_handoff_from.read_package_handoff,
            read_commit=partial_handoff_from.read_handoff_desired_commit,
        )

    def read_package_handoff(
        self, operation_id: str
    ) -> PackageRetentionHandoffReceiptV1 | None:
        with self.scope(read_only=True) as (runtime, _):
            return PackageRetentionHandoffJournal(
                runtime.control_root / "product-state" / "handoff.jsonl"
            ).read_operation(operation_id)

    def read_desired_transition(
        self, operation_id: str
    ) -> PluginDesiredStateJournalTransition | None:
        runtime, _ = self.open(read_only=True)
        with closing(runtime):
            return read_fenced_product_desired_transition(runtime, operation_id)

    def read_handoff_desired_commit(
        self, handoff: PackageRetentionHandoffReceiptV1
    ) -> tuple[int, dict[str, object], Literal["owner_receipt", "verified_transition"]] | None:
        return verify_handoff_desired_commit(
            handoff, read_transition=self.read_desired_transition
        )

    def observe_package_change_failure(
        self, operation_id: str
    ) -> PackageChangeFailureEvidence:
        """Observe the last provable A2 stage through read-only owner calls."""
        stage = "unknown"
        committed_revision: dict[str, object] | None = None
        inventory_revision: int | None = None
        receipt_id: str | None = None
        try:
            handoff = self.read_package_handoff(operation_id)
            if handoff is not None:
                stage = handoff.state
                receipt_id = handoff.receipt_id
                desired_commit = self.read_handoff_desired_commit(handoff)
                if desired_commit is not None:
                    inventory_revision, committed_revision, _ = desired_commit
                    if handoff.state == "dependency_pinned":
                        stage = "desired_committed"
        except (OSError, RuntimeError, ValueError):
            pass
        try:
            explanation = self.explain_plugin_operation(
                operation_id, correlation_id=f"cli:failed-package:{operation_id}"
            )
            handoff_evidence: str = explanation.handoff_evidence
            join_status: str = explanation.join_status
        except (OSError, RuntimeError, ValueError):
            handoff_evidence = "not_checked"
            join_status = "not_checked"
        return PackageChangeFailureEvidence(
            stage,
            committed_revision,
            inventory_revision,
            receipt_id,
            handoff_evidence,
            join_status,
        )

    def observe_package_removal_failure(
        self,
        ports: PluginManagementApplicationPorts,
        operation_id: str,
        *,
        pending_operation: bool,
    ) -> PackageRemovalFailureEvidence:
        """Observe a removal command and its Desired commit independently."""
        operation_status = "unknown"
        actor_id: str | None = None
        committed_revision: int | None = None
        try:
            observed = ports.commands.operation(
                operation_id, correlation_id=f"cli:failed-uninstall:{operation_id}"
            )
            if observed is not None and isinstance(
                observed.operation, PluginManagementOperationEventV1
            ):
                operation_status = observed.operation.status
                actor_id = observed.operation.command.mutation.actor_id
                pending_operation = operation_status != "terminal"
        except (OSError, RuntimeError, ValueError):
            pass
        try:
            transition = self.read_desired_transition(operation_id)
            if transition is not None and transition.mutation.desired_state == "absent":
                committed_revision = transition.inventory_revision
        except (OSError, RuntimeError, ValueError):
            pass
        return PackageRemovalFailureEvidence(
            operation_status, actor_id, pending_operation, committed_revision
        )


@dataclass(frozen=True, slots=True)
class _FencedManagementQueries:
    owner: FencedProductManagementApplication

    def snapshot(self, query: PluginManagementQueryV1) -> PluginManagementProjectionV1:
        with self.owner.scope(read_only=True) as (_, ports):
            self.owner.assert_workspace_current()
            return ports.queries.snapshot(query)


@dataclass(frozen=True, slots=True)
class _FencedManagementCommands:
    owner: FencedProductManagementApplication

    def submit(
        self, request: PluginManagementApplicationCommandV1
    ) -> PluginManagementApplicationResultV1:
        with self.owner.scope(read_only=False) as (_, ports):
            self.owner.assert_workspace_current()
            return ports.commands.submit(request)

    def operation(
        self, operation_id: str, *, correlation_id: str
    ) -> PluginManagementApplicationResultV1 | None:
        with self.owner.scope(read_only=True) as (_, ports):
            self.owner.assert_workspace_current()
            return ports.commands.operation(operation_id, correlation_id=correlation_id)


def read_fenced_product_desired_transition(
    runtime: PackageProductPosixFencedRuntimeOwner,
    operation_id: str,
) -> PluginDesiredStateJournalTransition | None:
    """Read the exact Desired transition under the existing observation fence."""

    desired = PluginDesiredStateLedger(
        runtime.control_root / "product-state" / _DESIRED_NAME,
        load_policy=READ_ONLY_PRODUCT_JOURNAL_POLICY,
    )
    _snapshot, transitions = desired.capture_read_only()
    matches = [
        transition
        for transition in transitions
        if transition.mutation.operation_id == operation_id
    ]
    runtime.assert_current()
    if len(matches) > 1:
        raise ValueError("Desired operation identity is ambiguous")
    return matches[0] if matches else None


def verify_handoff_desired_commit(
    handoff: PackageRetentionHandoffReceiptV1,
    *,
    read_transition: Callable[[str], PluginDesiredStateJournalTransition | None],
) -> (
    tuple[int, dict[str, object], Literal["owner_receipt", "verified_transition"]]
    | None
):
    """Prove an exact Desired commit even before handoff settlement is journaled."""

    desired_request = handoff.request.desired_request
    if handoff.desired_receipt is not None:
        return (
            handoff.desired_receipt.inventory_revision,
            desired_request.root_ref.to_dict(),
            "owner_receipt",
        )
    if handoff.state != "dependency_pinned":
        return None
    transition = read_transition(desired_request.command_id)
    if transition is None:
        return None
    key = transition.mutation.installation_key
    selected = transition.committed_state.selection.package_revision
    if (
        transition.mutation.expected_inventory_revision
        != desired_request.expected_inventory_revision
        or transition.inventory_revision
        != desired_request.expected_inventory_revision + 1
        or (key.product_id, key.scope_id, key.plugin_id)
        != (
            desired_request.product_id,
            desired_request.scope_id,
            desired_request.plugin_id,
        )
        or selected is None
        or selected.plugin_version != desired_request.root_ref.version
        or selected.package_content_digest != desired_request.root_ref.artifact_digest
    ):
        return None
    return (
        transition.inventory_revision,
        desired_request.root_ref.to_dict(),
        "verified_transition",
    )


def product_management_paths_match(
    state_root: Path,
    *,
    gc_gate: PluginPackageGcReservationJournal,
    desired_state: PluginDesiredStateLedger,
    management: PluginManagementService,
    gc_bindings: PluginPackageGcBindingJournal,
) -> bool:
    return (
        gc_gate.path == state_root / _GC_RESERVATIONS_NAME
        and desired_state.path == state_root / _DESIRED_NAME
        and management.operation_journal_path == state_root / _MANAGEMENT_NAME
        and management.retirement_intent_journal_path
        == state_root / f"{_MANAGEMENT_NAME}.retirement-intents"
        and management.retirement_set_journal_path
        == state_root / f"{_MANAGEMENT_NAME}.retirement-sets"
        and gc_bindings.path == state_root / _GC_BINDINGS_NAME
    )


class _JournalPath(Protocol):
    @property
    def path(self) -> Path: ...


_WorkerOptInJournalT = TypeVar("_WorkerOptInJournalT", bound=_JournalPath)
_DeletionJournalT = TypeVar("_DeletionJournalT", bound=_JournalPath)


@dataclass(frozen=True, slots=True)
class FencedProductStateOwners(Generic[_WorkerOptInJournalT, _DeletionJournalT]):
    """The journals recovered and pinned by one fenced Product epoch."""

    state_root: Path
    gc_gate: PluginPackageGcReservationJournal
    desired_state: PluginDesiredStateLedger
    management: PluginManagementService
    gc_bindings: PluginPackageGcBindingJournal
    worker_opt_in: _WorkerOptInJournalT
    private_data_confirmation: PluginPrivateDataConfirmationJournal
    private_data_deletion: _DeletionJournalT


class _SessionOwnerFields(TypedDict):
    workspace: Path
    management: PluginManagementService
    desired_state: PluginDesiredStateLedger
    gc_bindings: PluginPackageGcBindingJournal
    gc_gate: PluginPackageGcReservationJournal
    actor_id: str
    desired_policy_revision: str
    runtime_version: str
    runtime_protocol_epoch: int


class _FencedSessionState(Protocol):
    @property
    def state_root(self) -> Path: ...
    @property
    def management(self) -> PluginManagementService: ...
    @property
    def desired_state(self) -> PluginDesiredStateLedger: ...
    @property
    def gc_bindings(self) -> PluginPackageGcBindingJournal: ...
    @property
    def gc_gate(self) -> PluginPackageGcReservationJournal: ...
    @property
    def worker_opt_in(self) -> _JournalPath: ...
    @property
    def private_data_confirmation(self) -> _JournalPath: ...
    @property
    def private_data_deletion(self) -> _JournalPath: ...


@dataclass(frozen=True, slots=True)
class CodingWorkerCandidateReadEvidenceV1:
    """Selected candidate identity observed without a Worker-use decision."""

    candidate: WorkerPackageCandidateV1
    artifact_digest: str
    native_platform: str


_restore_identity(
    CodingWorkerCandidateReadEvidenceV1, __name__, "loushang.coding.package_product_preview", set(),
)


_OptInDecisionT = TypeVar("_OptInDecisionT")


@dataclass(init=False, repr=False, eq=False)
class _FencedProductPreviewState:
    __slots__ = ()
    epoch_runtime: PackageProductPosixFencedRuntimeOwner
    policy: PackageProductLocalWheelPolicy
    selected_manifests: _LocalWheelSelectedManifestReader
    gc_gate: PluginPackageGcReservationJournal
    worker_candidates: bool = False


class _FencedProductManifestCustody(_FencedProductPreviewState):
    """Own the read-only epoch for one selected manifest observation."""

    __slots__ = ()
    _preview_label: str

    def close(self) -> None:
        self.epoch_runtime.close()

    def __enter__(self) -> Self:
        with handoff_product_open(
            self, cleanup_note=f"{self._preview_label} Product preview epoch cleanup also failed"
        ):
            self.epoch_runtime.assert_current()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()


@dataclass(slots=True)
class _SettlementManifestReader(_FencedProductManifestCustody):
    _preview_label: str = field(kw_only=True)


class FencedProductManifestPreview(
    _FencedProductManifestCustody, Generic[_OptInDecisionT],
):
    """Add Worker observations to the same read-only epoch custody."""

    __slots__ = ()
    _preview_source_catalogs: ClassVar[Callable[[], FencedProductSourceCatalogs]]
    _opt_in_journal: Callable[..., _ReadOnlyOptIn[_OptInDecisionT]]

    @classmethod
    def open(
        cls,
        layout: LegacyPluginLifecycleLayout,
        *,
        workspace_guard: Callable[[], None] | None = None,
        worker_candidates: bool = False,
    ) -> Self:
        """Open the exact selected manifest lease with the Product's source policy."""
        return open_fenced_product_manifest_reader(
            layout,
            workspace_guard=workspace_guard,
            source_catalogs=cls._preview_source_catalogs(),
            include_worker_candidates=worker_candidates,
            preview_type=cls,
        )

    def selected_worker_candidate(self, plugin_id: str) -> WorkerPackageCandidateV1:
        """Verify inert bytes of one currently selected Worker."""
        return self.selected_worker_candidate_evidence(plugin_id).candidate

    def selected_worker_candidate_evidence(self, plugin_id: str) -> CodingWorkerCandidateReadEvidenceV1:
        if not self.worker_candidates:
            raise PermissionError("Worker candidate read was not selected")
        from .sources.worker import read_selected_worker_candidate

        candidate, digest, platform = read_selected_worker_candidate(
            self.epoch_runtime, self.selected_manifests, self.policy, plugin_id,
        )
        return CodingWorkerCandidateReadEvidenceV1(candidate, digest, platform)

    def worker_opt_in_decision(self, plugin_id: str) -> _OptInDecisionT | None:
        """Read a retained decision under the existing read-only GC guard."""
        return read_posix_product_worker_opt_in_decision(
            self.epoch_runtime, plugin_id, journal=self._opt_in_journal,
            policy=self.policy, gc_gate=self.gc_gate,
        )

@dataclass(slots=True)
class _WorkerManifestReader(
    FencedProductManifestPreview[_OptInDecisionT],
):
    _preview_label: str = field(kw_only=True)
    _opt_in_journal: Callable[..., _ReadOnlyOptIn[_OptInDecisionT]] = field(kw_only=True, repr=False)


_ManifestPreviewT = TypeVar("_ManifestPreviewT", bound=_FencedProductManifestCustody)


def open_fenced_product_manifest_reader(
    lifecycle: _SourceLayoutT,
    *,
    workspace_guard: Callable[[], None] | None,
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, WindowsRecordT, LegacyAcceptanceT],
    include_worker_candidates: bool,
    preview_type: Callable[..., _ManifestPreviewT],
) -> _ManifestPreviewT:
    """Transfer an admitted read-only epoch with its exact selected manifests."""
    if workspace_guard is not None:
        workspace_guard()
    _require_product_layout(
        lifecycle, layout_type=source_catalogs.layout_type, label=f"{source_catalogs.product_label} Plugin",
    )
    epoch = source_catalogs.resolve_epoch(lifecycle)
    scope_id = lifecycle.scope_id
    with open_read_only_fenced_product(**epoch.fenced_runtime_open_kwargs()) as runtime:
        if workspace_guard is not None:
            workspace_guard()
        source_roots, policy, _host = source_catalogs.compose_policy(
            runtime, lifecycle,
            scope_id=scope_id,
            include_capabilities=True, include_worker_candidates=include_worker_candidates,
            read_only=True,
        )
        selected, gate = bind_read_only_local_wheel_manifests(
            runtime,
            policy=policy,
            plugin_store_root=epoch.epoch_root(source_roots.identity["namespace_id"]),
            root_store_identity=source_catalogs.root_store_identity(epoch),
        )
        runtime.assert_current()
        if workspace_guard is not None:
            workspace_guard()
        return preview_type(
            epoch_runtime=runtime,
            policy=policy,
            selected_manifests=selected,
            gc_gate=gate,
            worker_candidates=include_worker_candidates,
        )


def open_fenced_product_settlement_reader(
    lifecycle: _SourceLayoutT,
    *,
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, WindowsRecordT, LegacyAcceptanceT],
) -> _FencedProductManifestCustody:
    """Open the original read-only manifest lease for local adoption settlement."""
    return open_fenced_product_manifest_reader(
        lifecycle,
        workspace_guard=None,
        source_catalogs=source_catalogs,
        include_worker_candidates=False,
        preview_type=partial(_SettlementManifestReader, _preview_label=source_catalogs.product_label),
    )


def open_fenced_product_worker_reader(
    lifecycle: _SourceLayoutT,
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, WindowsRecordT, LegacyAcceptanceT],
    *,
    journal: Callable[..., _ReadOnlyOptIn[_OptInDecisionT]],
) -> FencedProductManifestPreview[_OptInDecisionT]:
    """Hold selected Worker and opt-in evidence under the same read-only epoch."""
    return open_fenced_product_manifest_reader(
        lifecycle,
        workspace_guard=None,
        source_catalogs=source_catalogs,
        include_worker_candidates=True,
        preview_type=partial(
            _WorkerManifestReader, _preview_label=source_catalogs.product_label, _opt_in_journal=journal,
        ),
    )


def bind_fenced_product_session_owner(
    lifecycle: _SourceLayoutT,
    epoch_runtime: _FencedRuntime,
    state: _FencedSessionState,
    *,
    state_type: type[_FencedSessionState],
    bind_owner: Callable[[_ProductSessionOwner], _ApplicationRuntimeT],
    workspace: Path,
    runtime_version: str,
    runtime_protocol_epoch: int,
    actor_id: str,
    desired_policy_revision: str,
    workspace_scope: Callable[[Path], str],
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, WindowsRecordT, LegacyAcceptanceT],
    include_capabilities: bool,
    include_worker_candidates: bool,
) -> _ApplicationRuntimeT:
    """Validate one fenced workspace and transfer its admitted Session owner."""
    product_label = source_catalogs.product_label
    _require_product_open_inputs(
        lifecycle, epoch_runtime, layout_type=source_catalogs.layout_type, product_label=product_label,
    )
    if not isinstance(state, state_type):
        raise TypeError(f"{product_label} Package Product state owners are required")
    scope_id = lifecycle.scope_id
    label = f"{product_label} Product"
    package_label = f"{product_label} Package Product"
    state_root = state.state_root
    journals = (
        (state.worker_opt_in, WORKER_OPT_IN_JOURNAL_NAME),
        (state.private_data_confirmation, PRIVATE_DATA_CONFIRMATION_JOURNAL_NAME),
        (state.private_data_deletion, PRIVATE_DATA_DELETION_JOURNAL_NAME),
    )
    fields = _SessionOwnerFields(
        workspace=workspace, management=state.management, desired_state=state.desired_state,
        gc_bindings=state.gc_bindings, gc_gate=state.gc_gate, actor_id=actor_id,
        desired_policy_revision=desired_policy_revision, runtime_version=runtime_version,
        runtime_protocol_epoch=runtime_protocol_epoch,
    )
    if (
        not isinstance(workspace, Path)
        or not workspace.is_absolute()
        or ".." in workspace.parts
        or workspace != workspace.resolve(strict=True)
    ):
        raise ValueError(f"{label} workspace is not canonical")
    if workspace_scope(lifecycle.historical_origin or workspace) != scope_id:
        raise ValueError(f"{label} workspace scope changed")
    if not isinstance(runtime_version, str) or not runtime_version:
        raise ValueError(f"{label} runtime version is required")
    if type(runtime_protocol_epoch) is not int or runtime_protocol_epoch < 1:
        raise ValueError(f"{label} runtime protocol epoch is invalid")
    epoch = source_catalogs.resolve_epoch(lifecycle)
    _require_fenced_workspace_authority(epoch_runtime, epoch, product_label=product_label)
    current_root = epoch_runtime.prepare_product_state_root()
    if (
        state_root != current_root
        or not product_management_paths_match(
            current_root,
            gc_gate=fields["gc_gate"],
            desired_state=fields["desired_state"],
            management=fields["management"],
            gc_bindings=fields["gc_bindings"],
        )
        or any(journal.path != current_root / name for journal, name in journals)
    ):
        raise ValueError(f"{package_label} state authority changed")
    roots, policy, host_inputs = source_catalogs.compose_policy(
        epoch_runtime, lifecycle,
        scope_id=scope_id,
        state_root=current_root,
        include_capabilities=include_capabilities, include_worker_candidates=include_worker_candidates,
        read_only=False,
    )
    root_store_identity = source_catalogs.root_store_identity(epoch)
    dependency_store_identity = f"{source_catalogs.identity_prefix}-dependency-store:{epoch.store_id}"
    recovery_identity = f"{source_catalogs.identity_prefix}-recovery:{epoch.store_id}"
    if isinstance(epoch_runtime, PackageProductWindowsFencedRuntimeOwner):
        owner: _ProductSessionOwner = WindowsLocalWheelProductSessionOwner(
            epoch_runtime=epoch_runtime,
            host_inputs=host_inputs,
            policy=policy,
            root_store_identity=root_store_identity,
            dependency_store_identity=dependency_store_identity,
            recovery_identity=recovery_identity,
            **fields,
        )
    else:
        owner = PosixLocalWheelProductSessionOwner(
            epoch_runtime=epoch_runtime,
            state_root=state_root,
            plugin_store_root=epoch.epoch_root(roots.identity["namespace_id"]),
            policy=policy,
            environment=host_inputs.environment,
            acquisition_budgets=host_inputs.acquisition_budgets,
            inspection_budgets=host_inputs.inspection_budgets,
            closure_budgets=host_inputs.closure_budgets,
            root_store_identity=root_store_identity,
            dependency_store_identity=dependency_store_identity,
            recovery_identity=recovery_identity,
            **fields,
        )
    return bind_owner(owner)


def fingerprint_product_resume_epoch(
    workspace: Path,
    *,
    runtime: _FencedRuntime | None,
    legacy_roots: tuple[Path, Path, Path] | None,
    domain: bytes,
    label: str,
) -> str:
    """Observe storage identity without selecting or preparing a Product."""
    fence = None
    document: dict[str, object]
    if runtime is None:
        if legacy_roots is None:
            raise RuntimeError(f"{label} epoch is unavailable")
        control_root, state_root, package_root = legacy_roots
        if legacy_product_fence_exists(control_root):
            raise RuntimeError(f"{label} storage epoch changed")
        identity = workspace.stat()
        document = {
            "workspace": str(workspace),
            "workspaceIdentity": [identity.st_dev, identity.st_ino],
            "storage": "legacy",
            "stateRoot": str(state_root),
            "packageRoot": str(package_root),
        }
    else:
        fence = runtime.observe_current_epoch_fence()
        document = {"workspace": str(workspace), "fence": fence.to_dict()}
    encoded = json.dumps(
        document, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode()
    if len(encoded) > 8192:
        raise ValueError(f"{label} epoch dependency exceeds its byte budget")
    if runtime is not None and runtime.observe_current_epoch_fence() != fence:
        raise RuntimeError(f"{label} epoch changed")
    return sha256(domain + encoded).hexdigest()


def require_product_owner_for_factory(
    factory: PosixLocalWheelProductRuntimeFactory
    | WindowsLocalWheelProductRuntimeFactory,
    applications: Iterable[tuple[_ProductSessionOwner, _FencedRuntime]],
    *,
    owner_changed: str,
) -> _ProductSessionOwner:
    matching: list[_ProductSessionOwner] = []
    for product, runtime in applications:
        if isinstance(factory, PosixLocalWheelProductRuntimeFactory):
            if (
                not isinstance(product, PosixLocalWheelProductSessionOwner)
                or factory.state_root != product.state_root
            ):
                continue
        elif (
            not isinstance(product, WindowsLocalWheelProductSessionOwner)
            or factory.epoch_runtime is not product.epoch_runtime
            or factory.policy is not product.policy
            or factory.expected_cwd != product.workspace
        ):
            continue
        if (
            factory.management is product.management
            and factory.desired_state is product.desired_state
            and factory.gc_bindings is product.gc_bindings
            and factory.gc_gate is product.gc_gate
            and factory.runtime_lease.registry is runtime.registry
        ):
            matching.append(product)
    if len(matching) != 1:
        raise RuntimeError(owner_changed)
    factory.assert_workspace_current()
    matching[0].assert_root_gc_authority_current()
    return matching[0]


@dataclass(frozen=True, slots=True)
class ProductWorkspaceWitness:
    """Recheck the original Session workspace through its admitting factory."""

    session_id: str
    workspace: Path
    _assert_current: Callable[[], None] = field(repr=False, compare=False)
    _product_label: ClassVar[str]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.session_id, str)
            or not self.session_id
            or not isinstance(self.workspace, Path)
            or not self.workspace.is_absolute()
            or not callable(self._assert_current)
        ):
            raise ValueError(f"{self._product_label} Product workspace witness is invalid")

    def assert_current(self) -> None:
        self._assert_current()


_WorkspaceWitnessT = TypeVar("_WorkspaceWitnessT")


def bind_product_workspace_witness(
    factory: object,
    *,
    session_id: str,
    witness: Callable[..., _WorkspaceWitnessT],
    product_label: str,
) -> _WorkspaceWitnessT | None:
    """Pin the admitted Session workspace through the selected native factory."""
    if isinstance(factory, _SessionOwnedProductRuntimeFactory):
        factory = factory.factory
    if isinstance(factory, _ApplicationWorkerProductRuntimeFactory):
        factory = factory.factory
    if not isinstance(
        factory,
        (PosixLocalWheelProductRuntimeFactory, WindowsLocalWheelProductRuntimeFactory),
    ):
        return None
    return witness(
        session_id=session_id,
        workspace=factory.admit_session_workspace(
            session_id, changed=f"{product_label} Product Session workspace witness changed Session"
        ),
        _assert_current=factory.assert_workspace_current,
    )


class _FencedProductApplication(Protocol):
    @property
    def epoch_runtime(self) -> _FencedRuntime: ...

    def close(self) -> None: ...


class _ProductSessionIdentity(Protocol):
    def get_header(self) -> ConversationHeader: ...
    def package_product_workspace(self) -> Path: ...
    def legacy_plugin_workspace(self) -> Path | None: ...


_SessionManagerT = TypeVar("_SessionManagerT", bound=_ProductSessionIdentity)
_ProductSessionFactory = (
    PosixLocalWheelProductRuntimeFactory | WindowsLocalWheelProductRuntimeFactory
)


class OrdinaryProductSessionOwner(Generic[_SessionManagerT]):
    """Issue one ordinary Session factory from an original fenced Product."""

    __slots__ = ()
    product_owner: _ProductSessionOwner
    _product_id: str
    _label: str
    _runtime_id_prefix: str
    _session_manager_type: type[_ProductSessionIdentity]

    def __post_init__(self) -> None:
        if (
            not isinstance(
                self.product_owner,
                (PosixLocalWheelProductSessionOwner, WindowsLocalWheelProductSessionOwner),
            )
            or self.product_owner.policy.product_id != self._product_id
        ):
            raise ValueError(f"{self._label} Package Product owner is required")

    def factory_for_session(self, manager: _SessionManagerT) -> _ProductSessionFactory:
        if not isinstance(manager, self._session_manager_type):
            raise TypeError(f"{self._label} Product Session manager is required")
        from loushang.harness.journal._lookup import interactive_session_start

        session_id = manager.get_header().conversation_id
        if interactive_session_start() and isinstance(
            self.product_owner, PosixLocalWheelProductSessionOwner
        ):
            return self.product_owner.factory_for_session(
                session_id=session_id, cwd=manager.package_product_workspace(),
                runtime_id=self._runtime_id_prefix + sha256(session_id.encode()).hexdigest(),
                session_only=True,
            )
        return self.product_owner.factory_for_session(
            session_id=session_id,
            cwd=manager.package_product_workspace(),
            runtime_id=self._runtime_id_prefix + sha256(session_id.encode()).hexdigest(),
        )


class FencedOrdinaryProductApplication(Generic[_SessionManagerT]):
    """Keep the original epoch through factory creation and ordinary recovery."""

    __slots__ = ()
    epoch_runtime: _FencedRuntime
    runtime_owner: OrdinaryProductSessionOwner[_SessionManagerT]
    _label: str
    _runtime_id_prefix: str

    def __post_init__(self) -> None:
        if self.runtime_owner.product_owner.epoch_runtime is not self.epoch_runtime:
            raise ValueError(f"{self._label} Product application epoch owner changed")

    def factory_for_session(self, manager: _SessionManagerT) -> _ProductSessionFactory:
        try:
            return self.runtime_owner.factory_for_session(manager)
        except PackageEpochRuntimeLeaseRegistryError as error:
            if error.code != "package_epoch_lease_orphaned":
                raise
            repair_ordinary_product_runtime_leases(
                self.runtime_owner.product_owner,
                self.epoch_runtime,
                runtime_id_prefix=self._runtime_id_prefix,
                error_prefix=self._label,
            )
            return self.runtime_owner.factory_for_session(manager)

    async def repair_package(
        self,
        action: PackageRepairActionV1,
        operation_id: str,
        *,
        workspace: Path,
        max_bytes: int,
        result_factory: Callable[..., _RepairResultT],
    ) -> _RepairResultT:
        """Run the exact repair on this application's Product and temporary runtime."""
        return await _perform_package_repair(
            self.runtime_owner.product_owner, action, operation_id,
            product_id=self.runtime_owner._product_id, workspace=workspace,
            max_bytes=max_bytes, result_factory=result_factory,
        )

    def close(self) -> None:
        self.epoch_runtime.close()

    def selected_source_catalog_roots(self, scope_id: str) -> FencedSourceCatalogRoots | None:
        """Observe the selected Product's roots without preparing them again."""
        product = self.runtime_owner.product_owner
        switch = self.epoch_runtime.cutover_result.switch_receipt
        if switch is None:
            return None
        return FencedSourceCatalogRoots(
            product.state_root,
            SourceCatalogIdentity(
                source_root=product.policy.source_root,
                store_id=self.epoch_runtime.registry.store_id,
                namespace_id=switch.namespace_id,
                scope_id=scope_id,
            ),
        )


_NativeProductT = TypeVar("_NativeProductT", bound=_ProductSessionOwner)


@contextmanager
def hold_fenced_application_product(
    application: FencedOrdinaryProductApplication,
    product_type: type[_NativeProductT],
    epoch_type: type[_FencedRuntime] | None = None,
    *,
    error: str,
    exact_type: bool = False,
    check_opened: Callable[[], None] | None = None,
    check_completed: Callable[[], None] | None = None,
    cleanup_note: str = "Private-data Product cleanup also failed",
) -> Iterator[_NativeProductT]:
    """Hold the original application while a command uses its admitted Product."""
    if check_opened is not None:
        with handoff_product_open(application, cleanup_note=cleanup_note):
            check_opened()
    with closing(application):
        product = application.runtime_owner.product_owner
        matches = (
            type(product) is product_type if exact_type else isinstance(product, product_type)
        )
        if not matches or (
            epoch_type is not None and not isinstance(application.epoch_runtime, epoch_type)
        ):
            raise ValueError(error)
        yield cast(_NativeProductT, product)
        if check_completed is not None:
            check_completed()


_WorkspaceProductClientT = TypeVar("_WorkspaceProductClientT")


def open_workspace_product_client(
    workspace: str | Path, *,
    resolve_layout: Callable[[Path], _SourceLayoutT],
    make_client: Callable[[Path, _SourceLayoutT, tuple[int, int]], _WorkspaceProductClientT],
    unavailable: Callable[[], Exception],
    layout: _SourceLayoutT | None = None,
) -> _WorkspaceProductClientT:
    """Pin the directory before resolving the layout or constructing the offline client."""
    root, identity = resolve_workspace_directory_identity(workspace, unavailable=unavailable)
    return make_client(root, layout or resolve_layout(root), identity)


@dataclass(frozen=True, slots=True)
class FencedPackageRepairClient(
    _BoundWorkspaceProductDirectory[_SourceLayoutT], Generic[_SourceLayoutT, _RepairResultT],
):
    """Admit a workspace and keep its original Package application through repair."""

    layout: _SourceLayoutT
    runtime_version: str
    _max_source_bytes: ClassVar[int]
    _error_type: ClassVar[type[RuntimeError]]
    _open_application: Callable[..., FencedOrdinaryProductApplication[Any]] = field(kw_only=True, repr=False, compare=False)
    _runtime_protocol_epoch: int = field(kw_only=True, repr=False, compare=False)

    @classmethod
    def open_workspace(
        cls, workspace: str | Path, *,
        runtime_version: str | None,
        resolve_layout: Callable[[Path], _SourceLayoutT],
        installed_version: Callable[[], str],
        runtime_protocol_epoch: int,
        open_application: Callable[..., FencedOrdinaryProductApplication[Any]],
    ) -> Self:
        """Pin the POSIX workspace before constructing its Product repair client."""
        if os.name != "posix":
            raise cls._error_type("package_repair_posix_only")
        return open_workspace_product_client(
            workspace,
            resolve_layout=resolve_layout,
            make_client=lambda root, layout, identity: cls(
                root, layout, identity,
                runtime_version if runtime_version is not None else installed_version(),
                _open_application=open_application,
                _runtime_protocol_epoch=runtime_protocol_epoch,
            ),
            unavailable=lambda: cls._error_type("package_repair_workspace_not_directory"),
        )

    @property
    def _result_type(self) -> type[_RepairResultT]:
        raise NotImplementedError

    def _open_repair_application(self) -> FencedOrdinaryProductApplication[Any]:
        return self._open_application(
            self.layout,
            workspace=self.workspace,
            runtime_version=self.runtime_version,
            runtime_protocol_epoch=self._runtime_protocol_epoch,
            require_current_admission=self._assert_workspace_identity,
        )

    @classmethod
    def _workspace_change_error(cls) -> RuntimeError:
        return cls._error_type("package_repair_workspace_changed")

    def perform(
        self, action: PackageRepairActionV1, operation_id: str,
    ) -> _RepairResultT:
        """Run the same scoped repair for synchronous operators."""
        return asyncio.run(self.aperform(action, operation_id))

    async def aperform(
        self, action: PackageRepairActionV1, operation_id: str,
    ) -> _RepairResultT:
        """Keep the same fence for both the preflight check and owner settlement."""
        if action not in _REPAIR_ACTIONS:
            raise self._error_type("package_repair_unsupported_action")
        if (
            not isinstance(operation_id, str)
            or not operation_id
            or operation_id != operation_id.strip()
        ):
            raise self._error_type("package_repair_invalid_operation_id")

        self._assert_workspace_identity()
        with closing(self._open_repair_application()) as owner:
            self._assert_workspace_identity()
            return await owner.repair_package(
                action, operation_id, workspace=self.workspace,
                max_bytes=self._max_source_bytes, result_factory=self._result_type,
            )


class CodingPackageRepairError(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class CodingPackageRepairResultV1(PackageRepairResultV1):
    """Package repair evidence exposed by the Coding management SDK."""


def repair_ordinary_product_runtime_leases(
    product: _ProductSessionOwner,
    epoch_runtime: _FencedRuntime,
    *,
    runtime_id_prefix: str,
    error_prefix: str,
) -> None:
    if isinstance(product, WindowsLocalWheelProductSessionOwner):
        _repair_ordinary_windows_runtime_leases(
            product, epoch_runtime, runtime_id_prefix=runtime_id_prefix, error_prefix=error_prefix
        )
    elif isinstance(product, PosixLocalWheelProductSessionOwner):
        _repair_ordinary_posix_runtime_leases(
            product, epoch_runtime, runtime_id_prefix=runtime_id_prefix, error_prefix=error_prefix
        )
    else:
        raise RuntimeError(f"{error_prefix} ordinary orphan recovery requires POSIX Product")


_ApplicationT = TypeVar("_ApplicationT", bound=_FencedProductApplication)
_FencedRuntimeT = TypeVar("_FencedRuntimeT", bound=_FencedRuntime)
_ReceiptT = TypeVar("_ReceiptT")
_SettingsT = TypeVar("_SettingsT")
_ApplicationStateT = TypeVar("_ApplicationStateT")
_ApplicationRuntimeT = TypeVar("_ApplicationRuntimeT")


def _require_explicit_candidate(value: bool, *, label: str) -> None:
    if type(value) is not bool:
        raise TypeError(f"{label} candidate selection must be explicit")


_ApplicationLayoutContra = TypeVar(
    "_ApplicationLayoutContra", bound=LegacyPluginLifecycleLayout, contravariant=True
)
_ApplicationStateCo = TypeVar("_ApplicationStateCo", covariant=True)
_ApplicationStateContra = TypeVar("_ApplicationStateContra", contravariant=True)
_ApplicationRuntimeCo = TypeVar("_ApplicationRuntimeCo", covariant=True)


class _OpenFencedApplicationState(Protocol[_ApplicationLayoutContra, _ApplicationStateCo]):
    def __call__(
        self, lifecycle: _ApplicationLayoutContra, epoch: _FencedRuntime, /, *,
        require_current_admission: Callable[[], None] | None,
    ) -> _ApplicationStateCo: ...


class _BindFencedApplicationRuntime(
    Protocol[_ApplicationLayoutContra, _ApplicationStateContra, _ApplicationRuntimeCo]
):
    def __call__(
        self, lifecycle: _ApplicationLayoutContra, epoch: _FencedRuntime,
        state: _ApplicationStateContra, /, *,
        workspace: Path, runtime_version: str, runtime_protocol_epoch: int,
        include_capabilities: bool, include_worker_candidates: bool,
    ) -> _ApplicationRuntimeCo: ...


@dataclass(frozen=True, slots=True)
class FencedProductApplicationOpening(
    Generic[_SourceLayoutT, _ApplicationStateT, _ApplicationRuntimeT, _ApplicationT]
):
    """Open the existing Product epoch and bind its supported Session runtimes."""

    resolve_layout: Callable[[_SourceLayoutT], LegacyProductEpochLayout]
    open_state: _OpenFencedApplicationState[_SourceLayoutT, _ApplicationStateT]
    bind_runtime: _BindFencedApplicationRuntime[_SourceLayoutT, _ApplicationStateT, _ApplicationRuntimeT]
    bind_application: Callable[[_FencedRuntime, _ApplicationRuntimeT], _ApplicationT]
    product_label: str

    def open_application(
        self,
        lifecycle: _SourceLayoutT,
        *,
        workspace: Path,
        runtime_version: str,
        runtime_protocol_epoch: int,
        worker_candidates: bool = False,
        windows_candidate: bool = False,
        require_current_admission: Callable[[], None] | None = None,
    ) -> _ApplicationT:
        """Admit an epoch and publish its application only after runtime binding."""
        product_label = self.product_label
        _require_explicit_candidate(worker_candidates, label=f"{product_label} Worker")
        _require_explicit_candidate(windows_candidate, label=f"{product_label} Windows Product")
        if os.name == "nt" and not windows_candidate:
            raise RuntimeError(f"{product_label} Windows Product Session route is not yet admitted")
        layout = self.resolve_layout(lifecycle)
        label = f"{product_label} Product"
        require_current_product_admission(require_current_admission, label=label)
        epoch = open_native_fenced_product_epoch(**layout.fenced_runtime_open_kwargs())
        with handoff_product_open(
            epoch, cleanup_note=f"{label} epoch cleanup also failed"
        ):
            state = self.open_state(lifecycle, epoch, require_current_admission=require_current_admission)
            require_current_product_admission(require_current_admission, label=label)
            runtime = self.bind_runtime(
                lifecycle, epoch, state, workspace=workspace, runtime_version=runtime_version,
                runtime_protocol_epoch=runtime_protocol_epoch,
                include_capabilities=True, include_worker_candidates=worker_candidates,
            )
            return self.bind_application(epoch, runtime)


_FencedApplicationStateT = TypeVar("_FencedApplicationStateT", bound=_FencedSessionState)


def bind_fenced_application_opening(
    *,
    source_catalogs: FencedProductSourceCatalogs[_SourceLayoutT, WindowsRecordT, LegacyAcceptanceT],
    state_type: type[_FencedApplicationStateT],
    open_state: _OpenFencedApplicationState[_SourceLayoutT, _FencedApplicationStateT],
    bind_owner: Callable[[_ProductSessionOwner], _ApplicationRuntimeT],
    bind_application: Callable[[_FencedRuntime, _ApplicationRuntimeT], _ApplicationT],
    workspace_scope: Callable[[Path], str],
    actor_id: str,
    desired_policy_revision: str,
) -> FencedProductApplicationOpening[
    _SourceLayoutT, _FencedApplicationStateT, _ApplicationRuntimeT, _ApplicationT
]:
    """Bind application opening and Session ownership to the same Source epoch."""
    return FencedProductApplicationOpening(
        resolve_layout=source_catalogs.resolve_epoch, open_state=open_state,
        bind_runtime=partial(
            bind_fenced_product_session_owner,
            state_type=state_type, bind_owner=bind_owner,
            workspace_scope=workspace_scope, source_catalogs=source_catalogs,
            actor_id=actor_id, desired_policy_revision=desired_policy_revision,
        ),
        bind_application=bind_application, product_label=source_catalogs.product_label,
    )


@contextmanager
def hold_accepted_product_adoption(
    *,
    open_epoch: Callable[[], _FencedRuntimeT],
    accept_review: Callable[[_FencedRuntimeT], _ReceiptT],
    open_application: Callable[[], _ApplicationT],
) -> Iterator[tuple[_ReceiptT, _ApplicationT]]:
    """Commit approval and release its epoch before opening the adoption owner."""
    with closing(open_epoch()) as epoch:
        receipt = accept_review(epoch)
    with closing(open_application()) as application:
        yield receipt, application


def close_product_applications(
    owners: dict[Path, _ApplicationT], retained: list[_ApplicationT]
) -> None:
    """Close every owner and retain failed releases for another close attempt."""
    failures: list[BaseException] = []
    for workspace, owner in tuple(owners.items()):
        try:
            owner.close()
        except BaseException as error:
            failures.append(error)
        else:
            del owners[workspace]
    for owner in tuple(retained):
        try:
            owner.close()
        except BaseException as error:
            failures.append(error)
        else:
            retained.remove(owner)
    if failures:
        raise failures[0]


class LegacyProductWorkspace(NamedTuple):
    control_root: Path
    state_root: Path
    package_root: Path


class _HostedResumeWorkspace(Protocol):
    @property
    def anchor(self) -> Path: ...

    @property
    def legacy_plugin_origin(self) -> Path | None: ...


_WorkspaceSettingsContra = TypeVar("_WorkspaceSettingsContra", contravariant=True)


class _ProductWorkspaceOpening(Protocol[_SessionManagerT, _WorkspaceSettingsContra]):
    def __call__(
        self,
        workspace: Path,
        owner: FencedOrdinaryProductApplication[_SessionManagerT] | None,
        /,
        *,
        historical_origin: Path | None,
        settings_manager: _WorkspaceSettingsContra | None,
        windows_candidate: bool,
        worker_candidates: bool,
        require_current_admission: Callable[[], None] | None,
    ) -> FencedOrdinaryProductApplication[_SessionManagerT] | LegacyProductWorkspace: ...


class FencedProductApplicationSelection(Generic[_SessionManagerT, _SettingsT, _NativeOwnerT]):
    """Own workspace selection, Resume observation and retained epoch lifetimes."""

    _application_label: str
    _resume_epoch_domain: bytes
    _session_manager_type: type[_SessionManagerT]
    _open_product_workspace: _ProductWorkspaceOpening[_SessionManagerT, _SettingsT]
    _worker_resume_owner_type: type[_NativeOwnerT]
    _worker_factory: Callable[
        [_ProductSessionFactory, Self], PackageProductRuntimeFactoryPort
    ] | None = None
    _session_owned_factory: Callable[
        [_ProductSessionFactory, Self], PackageProductRuntimeFactoryPort
    ]

    def __init__(
        self, *, windows_candidate: bool = False, worker_candidates: bool = False,
    ) -> None:
        label = self._application_label
        _require_explicit_candidate(windows_candidate, label=f"{label} Windows Product")
        _require_explicit_candidate(worker_candidates, label=f"{label} Worker")
        self._windows_candidate = windows_candidate
        self._worker_candidates = worker_candidates
        self._owners: dict[Path, FencedOrdinaryProductApplication[_SessionManagerT]] = {}
        self._legacy_workspaces: dict[Path, LegacyProductWorkspace] = {}
        self._retained_owners: list[FencedOrdinaryProductApplication[_SessionManagerT]] = []
        self._lock = RLock()
        self._selection_in_progress = False
        self._fenced = False

    @staticmethod
    def local_windows_candidate() -> bool:
        return sys.platform == "win32"

    @classmethod
    def for_local_application(cls, worker_candidates: bool = False) -> Self:
        """Select the host Package route while retaining explicit Worker admission."""
        return cls(
            windows_candidate=cls.local_windows_candidate(),
            worker_candidates=worker_candidates,
        )

    @classmethod
    def require_resume_selection(
        cls,
        selection: Self | None,
        include_candidates: bool,
        plugin_id: str | None,
        *,
        require_selected_plugin: bool = False,
    ) -> bool:
        """Require the Product's original application owner for a Worker Resume."""
        if selection is not None and not isinstance(selection, cls):
            raise TypeError(f"{cls._application_label} Resume Product application owner is invalid")
        selected = plugin_id is not None
        if (
            type(include_candidates) is not bool
            or (selected and not is_explicit_worker_plugin_id(plugin_id))
            or ((include_candidates or selected) and selection is None)
            or (require_selected_plugin and not selected)
        ):
            raise ValueError(f"{cls._application_label} Resume Worker requires its application Product owner")
        return include_candidates or selected

    @classmethod
    def bind_resume_factory(
        cls,
        manager: _SessionManagerT,
        *,
        selection: Self | None,
        worker_candidates: bool,
        worker_plugin_id: str | None,
        require_selected_plugin: bool,
        read_settings: Callable[[], _SettingsT | None],
        windows_candidate: Callable[[], bool],
    ) -> Callable[[], PackageProductRuntimeFactoryPort | None]:
        """Admit the selected route now and acquire its factory after Writer admission."""
        include_worker = cls.require_resume_selection(
            selection, worker_candidates, worker_plugin_id,
            require_selected_plugin=require_selected_plugin,
        )
        if selection is None:
            return lambda: cls.acquire_direct_factory_for_session(
                manager, read_settings=read_settings, windows_candidate=windows_candidate(),
            )
        return lambda: selection.borrow_factory_for_session(
            manager, settings_manager=read_settings(), include_worker=include_worker,
        )

    def _open_workspace_selection(
        self,
        workspace: Path,
        owner: FencedOrdinaryProductApplication[_SessionManagerT] | None,
        *,
        settings_manager: _SettingsT | None,
        require_current_admission: Callable[[], None] | None,
        historical_origin: Path | None = None,
    ) -> FencedOrdinaryProductApplication[_SessionManagerT] | LegacyProductWorkspace:
        """Apply Product compatibility and opening policy under the selection lock."""
        return self._open_product_workspace(
            workspace, owner, historical_origin=historical_origin,
            settings_manager=settings_manager, windows_candidate=self._windows_candidate,
            worker_candidates=self._worker_candidates,
            require_current_admission=require_current_admission,
        )

    def _select_workspace(
        self,
        workspace: Path,
        *,
        settings_manager: _SettingsT | None,
        require_current_admission: Callable[[], None] | None,
        historical_origin: Path | None = None,
    ) -> FencedOrdinaryProductApplication[_SessionManagerT] | None:
        self._require_open()
        previous = self._owners.get(workspace)
        selected = self._open_workspace_selection(
            workspace,
            previous,
            settings_manager=settings_manager,
            require_current_admission=require_current_admission,
            historical_origin=historical_origin,
        )
        if isinstance(selected, LegacyProductWorkspace):
            self._legacy_workspaces[workspace] = selected
            return None
        if selected is previous:
            return selected
        if previous is not None:
            self._retained_owners.append(previous)
        else:
            self._legacy_workspaces.pop(workspace, None)
        self._owners[workspace] = selected
        return selected

    def factory_for_session(
        self, manager: _SessionManagerT, *, settings_manager: _SettingsT | None = None
    ) -> _ProductSessionFactory | None:
        """Select workspace storage and issue the Session factory under one lock."""
        if not isinstance(manager, self._session_manager_type):
            raise TypeError(
                f"{self._application_label} Product Session manager is required"
            )
        # A legacy Session may name a workspace that has yet to be created.
        workspace = manager.package_product_workspace().resolve(strict=False)
        with self._workspace_selection_scope():
            owner = self._select_workspace(
                workspace,
                settings_manager=settings_manager,
                require_current_admission=None,
                historical_origin=manager.legacy_plugin_workspace(),
            )
            return owner.factory_for_session(manager) if owner is not None else None

    @classmethod
    def acquire_direct_factory_for_session(
        cls,
        manager: _SessionManagerT,
        *,
        read_settings: Callable[[], _SettingsT | None],
        worker_candidates: bool = False,
        windows_candidate: bool = False,
    ) -> PackageProductRuntimeFactoryPort | None:
        """Open a one-Session selection and transfer ownership with its factory."""
        selection = cls(worker_candidates=worker_candidates, windows_candidate=windows_candidate)
        with handoff_product_open(
            selection, cleanup_note=f"{selection._application_label} Product owner cleanup also failed"
        ):
            factory = selection.factory_for_session(manager, settings_manager=read_settings())
            if factory is not None:
                with guard_unbound_factory(factory):
                    return selection._session_owned_factory(factory, selection)
        selection.close()
        return None

    def acquire_independent_factory_for_session(
        self,
        manager: _SessionManagerT,
        *,
        read_settings: Callable[[], _SettingsT | None],
    ) -> PackageProductRuntimeFactoryPort | None:
        """Recheck ordinary storage under the same platform policy with a Session-owned lease."""
        return self.acquire_direct_factory_for_session(
            manager, read_settings=read_settings, windows_candidate=self._windows_candidate,
        )

    def borrow_factory_for_session(
        self,
        manager: _SessionManagerT,
        *,
        settings_manager: _SettingsT | None,
        worker_factory: Callable[[_ProductSessionFactory, Self], PackageProductRuntimeFactoryPort]
        | None = None,
        include_worker: bool = False,
    ) -> PackageProductRuntimeFactoryPort | None:
        """Borrow a factory lease while the application retains its selection."""

        if include_worker and worker_factory is None:
            worker_factory = self._worker_factory
            if worker_factory is None:
                raise TypeError(f"{self._application_label} Worker requires its factory")
        factory = self.factory_for_session(manager, settings_manager=settings_manager)
        if worker_factory is None:
            return factory
        with guard_unbound_factory(factory):
            if not isinstance(
                factory,
                (PosixLocalWheelProductRuntimeFactory, WindowsLocalWheelProductRuntimeFactory),
            ):
                raise TypeError(f"{self._application_label} Worker requires Product selection")
            return worker_factory(factory, self)

    def prepare_hosted_resume_epoch(
        self,
        workspace: Path,
        require_subject: Callable[[], None],
        *,
        hosted_workspace: _HostedResumeWorkspace | None,
        read_settings: Callable[[], _SettingsT],
    ) -> str:
        """Bind Hosted Resume to its original Product workspace and admission."""
        return self.prepare_resume_epoch(
            hosted_workspace.anchor if hosted_workspace is not None else workspace,
            require_current_admission=require_subject,
            settings_manager=read_settings(),
            historical_origin=hosted_workspace.legacy_plugin_origin if hosted_workspace is not None else None,
            recheck_caller_after_selection=True,
        )

    def prepare_resume_epoch(
        self,
        workspace: Path,
        *,
        require_current_admission: Callable[[], None],
        settings_manager: _SettingsT | None = None,
        historical_origin: Path | None = None,
        recheck_caller_after_selection: bool = False,
    ) -> str:
        """Select and recheck original storage before creating any Session lease."""
        label = self._application_label
        _require_canonical_resume_workspace(
            workspace, message=f"{label} Resume requires a canonical absolute workspace"
        )
        invalid_check = f"{label} Resume requires a synchronous current owner check"
        if not callable(require_current_admission) or inspect.iscoroutinefunction(
            require_current_admission
        ):
            raise TypeError(invalid_check)

        def check_caller() -> None:
            invoke_current_admission(
                require_current_admission,
                invalid_return=f"{label} Resume owner check must return None",
            )

        def current() -> None:
            check_caller()
            self._require_open()

        with self._workspace_selection_scope():
            current()
            self._select_workspace(
                workspace,
                settings_manager=settings_manager,
                require_current_admission=current,
                historical_origin=historical_origin,
            )
            current()
            fingerprint = self.resume_epoch_fingerprint(workspace)

        if recheck_caller_after_selection:
            check_caller()
        return fingerprint

    def resume_worker_effect_owner(self, workspace: Path) -> _NativeOwnerT:
        """Freeze the Worker obligation under the original Product selection lock."""
        from loushang.harness.worker.product_activation import (
            ProductWorkerActivationCoordinator,
        )

        label = self._application_label
        _require_canonical_resume_workspace(
            workspace, message=f"{label} Resume epoch workspace must be canonical"
        )
        with self._lock:
            owner = self._owners.get(workspace)
            if self._fenced or owner is None or not self._worker_candidates:
                raise RuntimeError(f"{label} Worker Product selection is unavailable")
            product = owner.runtime_owner.product_owner
            product.assert_root_gc_authority_current()
            return ProductWorkerActivationCoordinator.resume_effect_owner(
                product_id=product.policy.product_id,
                product_scope_id=product.policy.project_scope_id,
                owner_type=self._worker_resume_owner_type,
            )

    def product_owner_for_factory(
        self, factory: _ProductSessionFactory
    ) -> _ProductSessionOwner:
        """Recover only the Product owner that issued this exact Session factory."""
        label = self._application_label
        if not isinstance(
            factory,
            (PosixLocalWheelProductRuntimeFactory, WindowsLocalWheelProductRuntimeFactory),
        ):
            raise TypeError(f"{label} Worker requires a Product Session factory")
        with self._lock:
            if self._fenced or not self._worker_candidates:
                raise RuntimeError(f"{label} Worker Product selection is unavailable")
            return require_product_owner_for_factory(
                factory,
                (
                    (owner.runtime_owner.product_owner, owner.epoch_runtime)
                    for owner in (*self._owners.values(), *self._retained_owners)
                ),
                owner_changed=f"{label} Worker Product Session owner changed",
            )

    def selected_legacy_workspace(
        self, workspace: Path, *, state_root: Path, package_root: Path,
    ) -> bool:
        """Observe an existing compatibility selection without opening a writer."""
        with self._lock:
            selected = self._legacy_workspaces.get(workspace)
            return (
                not self._fenced
                and not self._selection_in_progress
                and workspace not in self._owners
                and selected is not None
                and selected.state_root == state_root
                and selected.package_root == package_root
                and not legacy_product_fence_exists(selected.control_root)
            )

    def resume_epoch_fingerprint(self, workspace: Path) -> str:
        """Observe the selected storage without opening or repairing a Product."""
        label = f"{self._application_label} Resume"
        _require_canonical_resume_workspace(
            workspace, message=f"{label} epoch workspace must be canonical"
        )
        with self._lock:
            owner = self._owners.get(workspace)
            if self._fenced:
                raise RuntimeError(f"{label} epoch is unavailable")
            return fingerprint_product_resume_epoch(
                workspace,
                runtime=None if owner is None else owner.epoch_runtime,
                legacy_roots=self._legacy_workspaces.get(workspace)
                if owner is None
                else None,
                domain=self._resume_epoch_domain,
                label=label,
            )

    def fence(self) -> None:
        with self._lock:
            self._fenced = True

    def close(self) -> None:
        with self._lock:
            self._reject_nested_selection()
            self._fenced = True
            self._legacy_workspaces.clear()
            close_product_applications(self._owners, self._retained_owners)

    @contextmanager
    def _workspace_selection_scope(self) -> Iterator[None]:
        # An admission check can observe the owner without nesting selection.
        with self._lock:
            self._reject_nested_selection()
            self._require_open()
            self._selection_in_progress = True
            try:
                yield
            finally:
                self._selection_in_progress = False

    def _reject_nested_selection(self) -> None:
        if self._selection_in_progress:
            raise RuntimeError(
                f"{self._application_label} Product workspace selection is in progress"
            )

    def _require_open(self) -> None:
        if self._fenced:
            raise RuntimeError(
                f"{self._application_label} Product application is closing"
            )


def _require_canonical_resume_workspace(workspace: Path, *, message: str) -> None:
    if (
        not isinstance(workspace, Path)
        or not workspace.is_absolute()
        or workspace != workspace.resolve(strict=True)
    ):
        raise ValueError(message)
