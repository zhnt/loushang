"""Legacy Product runtime registration and authenticated old-state observation."""

from __future__ import annotations

import json
import os
import stat
import sys
import threading
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import AbstractContextManager, closing, contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Generic,
    Literal,
    NamedTuple,
    Protocol,
    Self,
    TypedDict,
    TypeVar,
    Unpack,
    cast,
)

from loushang.foundation.platform_paths import PlatformPaths, resolve_platform_paths
from loushang.harness.journal import JournalLockUnavailable, journal_file_lock
from loushang.harness.plugin_management.assembly import (
    assemble_legacy_plugin_management,
)
from loushang.harness.resources.packages._private_directory import (
    prepare_private_directory_tree,
)
from loushang.harness.resources.packages.plugin_lifecycle.adoption import (
    PackageLegacyStateEvidenceV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    _SHA256,
    _require_safe_id,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
    PackagePosixEpochCutoverError,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_snapshot import (
    PackagePosixEpochSnapshotEvidenceStore,
)
from loushang.harness.resources.packages.plugin_lifecycle.snapshot_records import (
    PackageOfflineRestoreSnapshotEvidenceV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_epoch_snapshot import (
    PackageWindowsEpochSnapshotEvidenceStore,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_lease_registry import (
    PackageWindowsEpochRuntimeLeaseRegistry,
    PackageWindowsRuntimeQuiescenceV1,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackagePosixEpochCutoverResultV1,
    PackageProductPosixCutoverAttemptV1,
    PackageProductPreBSnapshotOwner,
    PackageProductPreBSnapshotSharedMemberV1,
    hold_legacy_product_projection_root,
    inspect_legacy_product_domain_members,
    prepare_legacy_product_cutover_root,
    read_legacy_product_projection,
    read_posix_product_pre_b_snapshot,
    reopen_posix_product_cutover,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsCutoverAttemptV1,
    PackageProductWindowsPreBSnapshotOwner,
    read_windows_product_pre_b_snapshot,
    reopen_windows_product_cutover,
)

if TYPE_CHECKING:
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.plugin_management.application import (
        PluginManagementApplicationPorts,
        PluginSourceProjectionSourcePort,
    )
    from loushang.harness.plugin_management.assembly import (
        LegacyPluginLifecycleBindings,
    )
    from loushang.harness.plugin_management.security_acceptance import (
        PluginInstanceSecurityRetirementJournal,
    )
    from loushang.harness.resources.packages.materializer import PackageMaterializer

    from ._legacy_local_migration import FreshProductInputs

_MaterializerT = TypeVar("_MaterializerT", bound="PackageMaterializer")

_FencedRuntime = (
    PackageProductPosixFencedRuntimeOwner | PackageProductWindowsFencedRuntimeOwner
)
_SnapshotStore = (
    PackagePosixEpochSnapshotEvidenceStore | PackageWindowsEpochSnapshotEvidenceStore
)


@contextmanager
def windows_fenced_runtime_quiescence(
    runtime: PackageProductWindowsFencedRuntimeOwner,
    *,
    active_message: str,
    active_error: type[Exception] = ValueError,
    read_only: bool = False,
) -> Iterator[tuple[PackageWindowsEpochRuntimeLeaseRegistry, PackageWindowsRuntimeQuiescenceV1]]:
    """Pin the existing offline lease view before a caller takes its GC guard."""
    registry = runtime.registry
    scope = (
        registry.exclusive_runtime_quiescence(store_id=registry.store_id, read_only=True)
        if read_only
        else registry.exclusive_runtime_quiescence(store_id=registry.store_id)
    )
    with scope as quiescence:
        if quiescence.active_runtime_lease_ids:
            raise active_error(active_message)
        yield registry, quiescence



class FencedRuntimeOpenKwargs(TypedDict):
    authority_root: Path
    control_root: Path
    store_id: str
    epochs_root_name: str


def _absolute_root(path: Path) -> bool:
    return isinstance(path, Path) and path.is_absolute() and ".." not in path.parts


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyPluginLifecycleLayout:
    """Derive the legacy ledger and Package paths for either Session scope."""

    __slots__ = ()
    if TYPE_CHECKING:
        _workspace_digest_domain: ClassVar[bytes]
        _state_workspace_path: ClassVar[tuple[str, ...]]
        _data_workspace_path: ClassVar[tuple[str, ...]]
        _session_namespace: ClassVar[str]

    root: Path
    private_state_base: Path
    package_root: Path
    private_data_base: Path
    scope_id: str
    desired_state: Path
    management_operations: Path
    retirement_intents: Path
    retirement_sets: Path
    instance_runtime: Path
    package_lifecycle: Path
    historical_origin: Path | None = None

    @classmethod
    def _workspace_digest(cls, workspace: Path) -> str:
        return sha256(cls._workspace_digest_domain + os.fsencode(str(workspace))).hexdigest()

    @staticmethod
    def _scope_id_for_digest(digest: str) -> str:
        return f"workspace:{digest}"

    @classmethod
    def workspace_scope_id(cls, workspace: Path) -> str:
        """Project the same workspace identity used by the durable layout."""
        return cls._scope_id_for_digest(cls._workspace_digest(workspace))

    @classmethod
    def matches_workspace(
        cls, workspace: object, layout: object,
        *, resolve_layout: Callable[[Path], Self],
    ) -> bool:
        """Check the canonical directory against the deployed Product layout."""
        return not (
            not isinstance(workspace, Path)
            or not workspace.is_absolute()
            or workspace != workspace.resolve(strict=True)
            or not isinstance(layout, cls)
            or layout != resolve_layout(workspace)
        )

    @classmethod
    def _for_workspace(
        cls,
        cwd: str | Path,
        *,
        platform_paths: PlatformPaths | None,
        historical_origin: Path | None,
    ) -> Self:
        # A catalog already admitted the historical spelling. Do not follow a replacement link.
        if historical_origin is None:
            workspace = Path(cwd).expanduser().resolve(strict=False)
        else:
            if (
                not historical_origin.is_absolute()
                or os.path.normpath(historical_origin) != str(historical_origin)
            ):
                raise ValueError("invalid historical Plugin workspace")
            workspace = historical_origin
        digest = cls._workspace_digest(workspace)
        paths = platform_paths or resolve_platform_paths()
        return cls._for_roots(
            root=paths.state.joinpath(*cls._state_workspace_path, digest),
            private_state_base=paths.home if paths.state.is_relative_to(paths.home) else paths.state,
            package_root=paths.data.joinpath(*cls._data_workspace_path, digest),
            private_data_base=paths.home if paths.data.is_relative_to(paths.home) else paths.data,
            digest=digest,
            historical_origin=historical_origin,
        )

    @classmethod
    def _for_disposable_session(cls, session_dir: str | Path, *, cwd: str | Path) -> Self:
        base = Path(session_dir).expanduser().resolve(strict=False)
        workspace = Path(cwd).expanduser().resolve(strict=False)
        return cls._for_roots(
            root=base / "plugin-state" / cls._session_namespace,
            private_state_base=base,
            package_root=base / "plugin-packages" / cls._session_namespace,
            private_data_base=base,
            digest=cls._workspace_digest(workspace),
        )

    @classmethod
    def _for_roots(
        cls, *, root: Path, private_state_base: Path, package_root: Path,
        private_data_base: Path, digest: str, historical_origin: Path | None = None,
    ) -> Self:
        create: Callable[..., Self] = cls
        return create(
            root=root,
            private_state_base=private_state_base,
            package_root=package_root,
            private_data_base=private_data_base,
            scope_id=cls._scope_id_for_digest(digest),
            desired_state=root / "desired-state.jsonl",
            management_operations=root / "management-operations.jsonl",
            retirement_intents=root / "retirement-intents.jsonl",
            retirement_sets=root / "retirement-sets.jsonl",
            instance_runtime=root / "instance-runtime.jsonl",
            package_lifecycle=root / "package-lifecycle.jsonl",
            historical_origin=historical_origin,
        )

    @property
    def package_install_root(self) -> Path:
        return self.package_root / "installed"

    @property
    def package_lockfile(self) -> Path:
        return self.package_root / "package-lock.json"

    @property
    def plugin_revision_root(self) -> Path:
        return self.package_root / "plugin-revisions"

    def matches_package_materializer(self, materializer: PackageMaterializer) -> bool:
        """Check all three paths before letting a caller-supplied owner write."""
        return materializer.uses_storage_authority(
            install_root=self.package_install_root,
            lockfile_path=self.package_lockfile,
            plugin_revision_root=self.plugin_revision_root,
        )

    def open_package_materializer(self, materializer_type: type[_MaterializerT]) -> _MaterializerT:
        """Open the original package and revision owner with Product source policy."""
        from loushang.harness.resources.packages.materializer import (
            GitPackageMaterializerBackend,
        )

        return materializer_type(
            install_root=self.package_install_root,
            lockfile_path=self.package_lockfile,
            plugin_revision_root=self.plugin_revision_root,
            backend=GitPackageMaterializerBackend(),
        )

    @property
    def owner_generation_evidence(self) -> Path:
        return self.root / "owner-generation-evidence.jsonl"

    @property
    def enablement_migration(self) -> Path:
        return self.root / "enablement-migration.jsonl"

    @property
    def coordination_lock(self) -> Path:
        return self.root / "lifecycle-coordination"

    @property
    def package_gc_reservations(self) -> Path:
        return self.root / "package-gc-reservations.jsonl"


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyProductEpochLayout:
    """Validate and derive the file-backed Package epoch's authority boundaries."""

    __slots__ = ()
    _product_label = "Package Product"
    _store_id_prefix = "package-store:"
    store_id: str
    authority_root: Path
    legacy_root_name: str
    epochs_root_name: str
    control_root: Path
    snapshot_root: Path

    @classmethod
    def for_lifecycle(cls, lifecycle: LegacyPluginLifecycleLayout) -> Self:
        return cls.for_legacy_roots(
            state_root=lifecycle.root,
            package_root=lifecycle.package_root,
            scope=lifecycle.scope_id.removeprefix("workspace:"),
            shared_root_name=lifecycle._session_namespace,
        )

    @classmethod
    def for_legacy_roots(
        cls, *, state_root: Path, package_root: Path, scope: str,
        shared_root_name: str,
    ) -> Self:
        if _SHA256.fullmatch(scope) is None:
            raise ValueError(f"{cls._product_label} workspace identity is invalid")
        if package_root.name not in {scope, shared_root_name}:
            raise ValueError(f"{cls._product_label} legacy Package root is not canonical")
        if package_root.parent == state_root.parent:
            raise ValueError(f"{cls._product_label} Package data and state roots overlap")
        create: Callable[..., Self] = cls
        return create(
            store_id=f"{cls._store_id_prefix}{scope}",
            authority_root=package_root.parent,
            legacy_root_name=package_root.name,
            epochs_root_name=f"{package_root.name}.epochs",
            control_root=state_root.parent / f"{state_root.name}.package-epoch",
            snapshot_root=state_root.parent / f"{state_root.name}.pre-b-snapshots",
        )

    def __post_init__(self) -> None:
        label = f"{self._product_label} Package epoch"
        roots = (self.authority_root, self.control_root, self.snapshot_root)
        if not all(map(_absolute_root, roots)):
            raise ValueError(f"{label} roots must be absolute")
        identity = f"{label} identity"
        if not isinstance(self.store_id, str) or not self.store_id.startswith(self._store_id_prefix):
            raise ValueError(f"{identity} is invalid")
        for item in (self.store_id, self.legacy_root_name, self.epochs_root_name):
            _require_safe_id(item, name=identity)
        if self.legacy_root_name == self.epochs_root_name:
            raise ValueError(f"{identity} is invalid")
        if any(
            left == right or left in right.parents or right in left.parents
            for index, left in enumerate(roots)
            for right in roots[index + 1 :]
        ):
            raise ValueError(f"{label} authorities overlap")

    def fenced_runtime_open_kwargs(self) -> FencedRuntimeOpenKwargs:
        return {
            "authority_root": self.authority_root,
            "control_root": self.control_root,
            "store_id": self.store_id,
            "epochs_root_name": self.epochs_root_name,
        }

    @property
    def legacy_root(self) -> Path:
        return self.authority_root / self.legacy_root_name

    @property
    def epochs_root(self) -> Path:
        return self.authority_root / self.epochs_root_name

    def epoch_root(self, namespace_id: str) -> Path:
        if not isinstance(namespace_id, str) or _SHA256.fullmatch(namespace_id) is None:
            raise ValueError(f"{self._product_label} Package epoch namespace is invalid")
        return self.epochs_root / namespace_id


_LIFECYCLE_JOURNAL_DOMAINS = {
    "desired-state.jsonl": "desired_state",
    "management-operations.jsonl": "desired_state",
    "retirement-intents.jsonl": "instance_state",
    "retirement-sets.jsonl": "instance_state",
    "instance-runtime.jsonl": "instance_state",
    "package-lifecycle.jsonl": "instance_state",
    "owner-generation-evidence.jsonl": "instance_state",
    "enablement-migration.jsonl": "enablement_state",
    "package-gc-reservations.jsonl": "desired_state",
}
_LIFECYCLE_DIRECTORY_MEMBERS = frozenset({"process-startups", "session-owners"})
_LIFECYCLE_MEMBER_DOMAINS = {
    **{name: (domain,) for name, domain in _LIFECYCLE_JOURNAL_DOMAINS.items()},
    **{
        f"{name}.lock": (domain,) for name, domain in _LIFECYCLE_JOURNAL_DOMAINS.items()
    },
    "instance-runtime.security-acceptances.jsonl": ("instance_state",),
    "instance-runtime.security-acceptances.jsonl.lock": ("instance_state",),
    "enablement-migration.jsonl.migration.lock": ("enablement_state",),
    "lifecycle-coordination.lock": ("desired_state",),
    **dict.fromkeys(_LIFECYCLE_DIRECTORY_MEMBERS, ("instance_state",)),
}
_PACKAGE_DIRECTORY_MEMBERS = frozenset({"installed", "plugin-revisions"})
_PACKAGE_MEMBER_DOMAINS = {
    **dict.fromkeys(_PACKAGE_DIRECTORY_MEMBERS, ("store_bytes",)),
    "package-lock.json": ("binding_history", "lock_history"),
    "package-lock.json.lock": ("lock_history",),
}


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyPackagePreBStoreMembers:
    """Inspect and validate the historical Package store's snapshot membership."""

    __slots__ = ()
    _product_label = "Package Product"
    source_root: Path
    store_bytes: tuple[str, ...]
    binding_history: tuple[str, ...]
    lock_history: tuple[str, ...]
    mapping_version: int

    @classmethod
    def observe(cls, root: Path) -> Self:
        members = inspect_legacy_product_domain_members(
            root,
            domains_by_member=_PACKAGE_MEMBER_DOMAINS,
            directory_members=_PACKAGE_DIRECTORY_MEMBERS,
            label=f"{cls._product_label} pre-B Package",
        )
        create: Callable[..., Self] = cls
        return create(
            source_root=root,
            store_bytes=members.get("store_bytes", ()),
            binding_history=members.get("binding_history", ()),
            lock_history=members.get("lock_history", ()),
        )

    def __post_init__(self) -> None:
        label = f"{self._product_label} Package"
        if not _absolute_root(self.source_root):
            raise ValueError(f"{self._product_label} pre-B Package source root is invalid")
        if self.mapping_version != 1:
            raise ValueError(f"Unsupported {self._product_label} pre-B Package source mapping")
        if self.binding_history not in {(), ("package-lock.json",)}:
            raise ValueError(f"{label} binding history mapping is invalid")
        expected_lock = (
            (*self.binding_history, "package-lock.json.lock")
            if "package-lock.json.lock" in self.lock_history
            else self.binding_history
        )
        if self.lock_history != expected_lock:
            raise ValueError(f"{label} lock history mapping is invalid")
        if (
            self.store_bytes != tuple(sorted(set(self.store_bytes)))
            or not set(self.store_bytes) <= _PACKAGE_DIRECTORY_MEMBERS
        ):
            raise ValueError(f"{label} Store member mapping is invalid")

    def domain_members(self) -> dict[str, tuple[str, ...]]:
        return {
            "store_bytes": self.store_bytes,
            "binding_history": self.binding_history,
            "lock_history": self.lock_history,
        }

    def shared_members(self) -> tuple[PackageProductPreBSnapshotSharedMemberV1, ...]:
        return (
            (PackageProductPreBSnapshotSharedMemberV1(
                source_root=self.source_root,
                member_name="package-lock.json",
                domains=_PACKAGE_MEMBER_DOMAINS["package-lock.json"],
            ),)
            if self.binding_history
            else ()
        )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class LegacyLifecyclePreBMembers:
    """Inspect and validate the historical Plugin lifecycle's snapshot membership."""

    __slots__ = ()
    _product_label = "Package Product"
    source_root: Path
    desired_state: tuple[str, ...]
    enablement_state: tuple[str, ...]
    instance_state: tuple[str, ...]
    mapping_version: int

    @classmethod
    def observe_lifecycle(cls, lifecycle: LegacyPluginLifecycleLayout) -> Self:
        return cls.observe(
            lifecycle.root,
            journal_paths=(
                lifecycle.desired_state,
                lifecycle.management_operations,
                lifecycle.retirement_intents,
                lifecycle.retirement_sets,
                lifecycle.instance_runtime,
                lifecycle.package_lifecycle,
                lifecycle.owner_generation_evidence,
                lifecycle.enablement_migration,
                lifecycle.package_gc_reservations,
            ),
        )

    @classmethod
    def observe(cls, root: Path, *, journal_paths: tuple[Path, ...]) -> Self:
        label = f"{cls._product_label} pre-B lifecycle"
        if journal_paths != tuple(root / name for name in _LIFECYCLE_JOURNAL_DOMAINS):
            raise ValueError(f"{label} paths are not canonical")
        members = inspect_legacy_product_domain_members(
            root,
            domains_by_member=_LIFECYCLE_MEMBER_DOMAINS,
            directory_members=_LIFECYCLE_DIRECTORY_MEMBERS,
            label=label,
        )
        create: Callable[..., Self] = cls
        return create(
            source_root=root,
            desired_state=members.get("desired_state", ()),
            enablement_state=members.get("enablement_state", ()),
            instance_state=members.get("instance_state", ()),
        )

    def __post_init__(self) -> None:
        label = f"{self._product_label} pre-B lifecycle"
        if not _absolute_root(self.source_root) or self.mapping_version != 1:
            raise ValueError(f"{label} mapping is invalid")
        if any(
            members != tuple(sorted(set(members)))
            or any(_LIFECYCLE_MEMBER_DOMAINS.get(name) != (domain,) for name in members)
            for domain, members in self.domain_members().items()
        ):
            raise ValueError(f"{label} member mapping is invalid")

    def domain_members(self) -> dict[str, tuple[str, ...]]:
        return {
            "desired_state": self.desired_state,
            "enablement_state": self.enablement_state,
            "instance_state": self.instance_state,
        }


class LegacyReviewFenceIdentity(TypedDict):
    store_id: str
    namespace_id: str
    first_fence_id: str
    snapshot_receipt_id: str


def legacy_review_fence_identity(
    runtime: _FencedRuntime, *, missing: ValueError,
) -> LegacyReviewFenceIdentity:
    """Project the native first-cutover receipts used by review records."""
    result = runtime.cutover_result
    fence, switch = result.fence, result.switch_receipt
    if fence is None or switch is None:
        raise missing
    return LegacyReviewFenceIdentity(
        store_id=fence.store_id,
        namespace_id=switch.namespace_id,
        first_fence_id=fence.fence_id,
        snapshot_receipt_id=fence.request.snapshot_receipt_id,
    )


def native_product_session_blocked(*, windows_candidate: bool) -> bool:
    """Apply the native Session policy to both legacy selection and bootstrap."""
    return (os.name == "posix" and not sys.platform.startswith("linux")) or (
        os.name == "nt" and not windows_candidate
    )


def open_native_fenced_product_epoch(
    *,
    windows: bool | None = None,
    posix_read_only: bool = False,
    **roots: Unpack[FencedRuntimeOpenKwargs],
) -> _FencedRuntime:
    """Open the selected native owner, with read-only reopen on POSIX when required."""
    if windows is None:
        windows = os.name == "nt"
    if windows:
        return PackageProductWindowsFencedRuntimeOwner.open(**roots)
    return PackageProductPosixFencedRuntimeOwner.open(**roots, read_only=posix_read_only)


class _Closeable(Protocol):
    def close(self) -> None: ...


@contextmanager
def handoff_product_open(owner: _Closeable, *, cleanup_note: str) -> Iterator[None]:
    """Transfer the original owner only when its admission or assembly succeeds."""
    try:
        yield
    except BaseException as error:
        try:
            owner.close()
        except BaseException:
            error.add_note(cleanup_note)
        raise


@contextmanager
def open_read_only_fenced_product(
    **roots: Unpack[FencedRuntimeOpenKwargs],
) -> Iterator[PackageProductPosixFencedRuntimeOwner]:
    """Transfer a POSIX read authority only after assembly succeeds."""
    runtime = PackageProductPosixFencedRuntimeOwner.open(**roots, read_only=True)
    with handoff_product_open(
        runtime, cleanup_note="Package Product read-only epoch cleanup also failed"
    ):
        yield runtime


def inspect_fresh_product_epoch(
    roots: FencedRuntimeOpenKwargs,
    *,
    windows: bool,
    verify_snapshot: Callable[[_FencedRuntime], bool],
) -> bool:
    """Check original snapshot evidence within one native epoch lifetime."""
    with closing(
        open_native_fenced_product_epoch(windows=windows, posix_read_only=True, **roots)
    ) as runtime:
        return verify_snapshot(runtime)


@dataclass(frozen=True, slots=True)
class _LegacyFirstSnapshot:
    """Reauthenticate the first fence and its receipt for each observation."""

    runtime: _FencedRuntime
    layout: LegacyProductEpochLayout
    error_type: type[Exception]
    label: str

    @classmethod
    def bind_product(
        cls,
        lifecycle: _SnapshotLifecycleT,
        epoch_runtime: _FencedRuntime,
        *,
        layout_type: type[_SnapshotLifecycleT],
        resolve_epoch: Callable[[_SnapshotLifecycleT], LegacyProductEpochLayout],
        product_label: str,
        error_type: type[Exception],
        fresh: bool = False,
        require_current: bool = False,
    ) -> Self:
        """Admit the Product inputs before a caller can observe the first snapshot."""
        invalid_fresh_owner = f"{product_label} fresh Product snapshot owner is invalid" if fresh else None
        if not isinstance(lifecycle, layout_type):
            raise TypeError(invalid_fresh_owner or f"{product_label} Plugin lifecycle layout is required")
        if not isinstance(epoch_runtime, _FencedRuntime):
            raise TypeError(invalid_fresh_owner or "Fenced Product epoch owner is required")
        if require_current:
            epoch_runtime.assert_current()
        epoch = resolve_epoch(lifecycle)
        if fresh and not matches_epoch_layout(epoch_runtime, epoch):
            raise ValueError(f"{product_label} Package Product workspace authority changed")
        return cls(epoch_runtime, epoch, error_type, f"{product_label} legacy Package")

    def _open(self) -> tuple[_SnapshotStore, PackageOfflineRestoreSnapshotEvidenceV1]:
        runtime = self.runtime
        layout = self.layout
        runtime.assert_current()
        fence = runtime.cutover_result.fence
        if (
            not matches_epoch_layout(runtime, layout)
            or fence is None
            or fence.store_id != layout.store_id
            or fence.epoch != 1
            or fence.request.prior_epoch != 0
        ):
            raise self.error_type(f"{self.label} first fence is unsupported")
        snapshot_owner = (
            PackageWindowsEpochSnapshotEvidenceStore
            if isinstance(runtime, PackageProductWindowsFencedRuntimeOwner)
            else PackagePosixEpochSnapshotEvidenceStore
        )
        snapshots = snapshot_owner(layout.snapshot_root, store_id=layout.store_id)
        receipt_id = fence.request.snapshot_receipt_id
        evidence = snapshots.snapshot(receipt_id)
        if (
            evidence is None
            or evidence.snapshot.receipt_id != receipt_id
            or evidence.snapshot.legacy_root_identity
            != fence.request.legacy_root_identity
        ):
            raise self.error_type(f"{self.label} snapshot is unavailable")
        return snapshots, evidence

    def read_member(
        self, *, domain: str, member_name: str, maximum_bytes: int
    ) -> bytes | None:
        snapshots, evidence = self._open()
        raw = snapshots.read_regular_member(
            evidence.snapshot.receipt_id,
            domain=domain,
            member_name=member_name,
            maximum_bytes=maximum_bytes,
        )
        self.runtime.assert_current()
        return raw

    def read_required_member(
        self, *, domain: str, member_name: str, maximum_bytes: int,
        missing: Callable[[], Exception],
    ) -> bytes:
        """Distinguish an absent member only after rechecking the current fence."""
        raw = self.read_member(
            domain=domain, member_name=member_name, maximum_bytes=maximum_bytes
        )
        if raw is None:
            raise missing()
        return raw

    def assert_snapshot_current(self, snapshot_receipt_id: str) -> None:
        """Verify the original receipt and entire bundle without reopening a member."""
        _, evidence = self._open()
        if evidence.snapshot.receipt_id != snapshot_receipt_id:
            raise self.error_type(f"{self.label} snapshot is unavailable")
        self.runtime.assert_current()

    def list_members(self, *, domain: str) -> tuple[str, ...]:
        snapshots, evidence = self._open()
        members = snapshots.list_domain_members(
            evidence.snapshot.receipt_id, domain=domain
        )
        if members is None:
            raise self.error_type(f"{self.label} snapshot disappeared")
        self.runtime.assert_current()
        return members

    def observe(
        self, *, store_id: str, legacy_root_identity: str
    ) -> PackageLegacyStateEvidenceV1:
        _, evidence = self._open()
        fence = self.runtime.cutover_result.fence
        if (
            fence is None
            or store_id != fence.store_id
            or legacy_root_identity != fence.request.legacy_root_identity
            or evidence.snapshot.store_id != store_id
        ):
            raise self.error_type(f"{self.label} observation authority changed")
        self.runtime.assert_current()
        return PackageLegacyStateEvidenceV1.create(
            store_id=store_id,
            legacy_root_identity=legacy_root_identity,
            state_digest=evidence.snapshot_tree_digest,
            entry_count=evidence.snapshot.entry_count,
            byte_count=evidence.snapshot.byte_count,
        )


LEGACY_PRODUCT_STATE_DOMAINS = (
    "binding_history",
    "desired_state",
    "enablement_state",
    "instance_state",
    "lock_history",
    "store_bytes",
)


def read_fresh_product_source_snapshot(
    reader: _LegacyFirstSnapshot,
    *,
    namespace_id: str,
    source_member: str,
    maximum_bytes: int,
    label: str,
) -> bytes | None:
    """Read fresh settings evidence only from the matching, empty first fence."""
    fence = reader.runtime.cutover_result.fence
    if fence is None or fence.request.namespace_id != namespace_id:
        return None
    for domain in LEGACY_PRODUCT_STATE_DOMAINS:
        if reader.list_members(domain=domain):
            return None
    if reader.list_members(domain="source_configuration") != (source_member,):
        raise RuntimeError(f"{label} fresh Product snapshot is incomplete")
    return reader.read_required_member(
        domain="source_configuration",
        member_name=source_member,
        maximum_bytes=maximum_bytes,
        missing=lambda: RuntimeError(f"{label} fresh Product snapshot is unavailable"),
    )


def require_legacy_snapshot_members(
    list_members: Callable[..., tuple[str, ...] | None],
    expected: Mapping[str, tuple[str, ...]],
    *,
    error: Exception,
) -> None:
    """Check observed membership in order, without treating absence as empty."""
    if any(list_members(domain=domain) != names for domain, names in expected.items()):
        raise error


@contextmanager
def guard_legacy_snapshot_admission(
    message: str, *, code: str, extra_errors: tuple[type[Exception], ...] = ()
) -> Iterator[None]:
    """Report inadmissible evidence while preserving native cutover failures."""
    wrapped_errors = (OSError, ValueError, TypeError) + extra_errors
    try:
        yield
    except PackagePosixEpochCutoverError:
        raise
    except wrapped_errors as exc:
        raise PackagePosixEpochCutoverError(message, code=code) from exc


def legacy_product_projection_parent(lifecycle_root: Path) -> Path:
    """Keep the deployed native location of the private cutover projections."""
    if os.name == "nt":
        return lifecycle_root.parent / f"{lifecycle_root.name}.pre-b-projections"
    return lifecycle_root.parent


_LegacyPreBMembers = LegacyLifecyclePreBMembers | LegacyPackagePreBStoreMembers


def legacy_product_state_has_inputs(
    roots: Iterable[tuple[Path, Callable[[], _LegacyPreBMembers]]],
    *,
    skip_missing: bool,
) -> bool:
    """Observe historical state without acquiring write or repair authority."""
    for root, observe in roots:
        if skip_missing:
            try:
                root.lstat()
            except FileNotFoundError:
                continue
        if any(observe().domain_members().values()):
            return True
    return False


class _LegacyCutoverRoots(Protocol):
    @property
    def control_root(self) -> Path: ...
    @property
    def snapshot_root(self) -> Path: ...
    @property
    def epochs_root(self) -> Path: ...


class _LegacySnapshotLayout(_LegacyCutoverRoots, Protocol):
    @property
    def authority_root(self) -> Path: ...
    @property
    def store_id(self) -> str: ...
    @property
    def legacy_root_name(self) -> str: ...
    @property
    def epochs_root_name(self) -> str: ...


_CutoverRootsT = TypeVar("_CutoverRootsT", bound=_LegacyCutoverRoots)
_SnapshotEvidenceT = TypeVar("_SnapshotEvidenceT")
_PreBSnapshotOwner = PackageProductPreBSnapshotOwner | PackageProductWindowsPreBSnapshotOwner
_CutoverAttempt = PackageProductPosixCutoverAttemptV1 | PackageProductWindowsCutoverAttemptV1
LegacyWorkspaceKind = Literal["fresh", "disabled_only", "configured_source", "legacy_state"]
LegacySourceScope = Literal["global", "project"]
LegacySourceSelection = tuple[tuple[tuple[LegacySourceScope, str], ...], tuple[str, ...]]


class LegacyWorkspaceFacts(NamedTuple):
    kind: LegacyWorkspaceKind
    disables: tuple[tuple[LegacySourceScope, str], ...]
    source_keys: tuple[str, ...]
    lifecycle_names: tuple[str, ...]
    store_names: tuple[str, ...]


def classify_legacy_workspace_members(
    selection: LegacySourceSelection,
    lifecycle: Mapping[str, tuple[str, ...]],
    store: Mapping[str, tuple[str, ...]],
) -> LegacyWorkspaceFacts:
    """Build the review and snapshot input from the same observed membership."""
    disabled, sources = selection
    lifecycle_names, store_names = (
        tuple(f"{domain}:{name}" for domain, names in domains.items() for name in names)
        for domains in (lifecycle, store)
    )
    if lifecycle_names or store_names:
        kind: LegacyWorkspaceKind = "legacy_state"
    elif sources:
        kind = "configured_source"
    elif disabled:
        kind = "disabled_only"
    else:
        kind = "fresh"
    return LegacyWorkspaceFacts(kind, disabled, sources, lifecycle_names, store_names)


_ScopedDisableT = TypeVar("_ScopedDisableT")
_SourceConfigurationT = TypeVar("_SourceConfigurationT")
_WorkspaceClassificationT = TypeVar("_WorkspaceClassificationT")


@dataclass(frozen=True, slots=True)
class LegacySourceClassifier(Generic[_ScopedDisableT, _SourceConfigurationT, _WorkspaceClassificationT]):
    """Project authenticated legacy settings and member facts into Product records."""

    classify_projection: Callable[[object], LegacySourceSelection]
    lifecycle_type: type[LegacyLifecyclePreBMembers]
    package_type: type[LegacyPackagePreBStoreMembers]
    invalid_members: str
    make_disable: Callable[[LegacySourceScope, str], _ScopedDisableT]
    make_configuration: Callable[
        [tuple[_ScopedDisableT, ...], tuple[str, ...]], _SourceConfigurationT
    ]
    make_workspace: Callable[
        [LegacyWorkspaceKind, tuple[_ScopedDisableT, ...], tuple[str, ...], tuple[str, ...], tuple[str, ...]],
        _WorkspaceClassificationT,
    ]

    def configuration(self, source_projection: object) -> _SourceConfigurationT:
        disabled, sources = self.classify_projection(source_projection)
        return self.make_configuration(self._scoped_disables(disabled), sources)

    def workspace(
        self, source_projection: object, *, lifecycle: object, package: object,
    ) -> _WorkspaceClassificationT:
        if not isinstance(lifecycle, self.lifecycle_type) or not isinstance(package, self.package_type):
            raise TypeError(self.invalid_members)
        return self.bind_workspace(classify_legacy_workspace_members(
            self.classify_projection(source_projection), lifecycle.domain_members(), package.domain_members(),
        ))

    def bind_workspace(self, facts: LegacyWorkspaceFacts) -> _WorkspaceClassificationT:
        return self.make_workspace(
            facts.kind, self._scoped_disables(facts.disables), facts.source_keys,
            facts.lifecycle_names, facts.store_names,
        )

    def _scoped_disables(
        self, disabled: tuple[tuple[LegacySourceScope, str], ...],
    ) -> tuple[_ScopedDisableT, ...]:
        return tuple(self.make_disable(scope, plugin_id) for scope, plugin_id in disabled)


class _SnapshotPreparation(Protocol):
    @property
    def owner(self) -> _PreBSnapshotOwner: ...


_SnapshotPreparationT = TypeVar("_SnapshotPreparationT", bound=_SnapshotPreparation)
_CutoverResultT = TypeVar("_CutoverResultT")


def prepare_legacy_product_cutover_roots(
    lifecycle: _LegacyStateRoots,
    *,
    resolve_epoch: Callable[[], _CutoverRootsT],
    label: str,
) -> _CutoverRootsT:
    """Prepare the state roots before either Package data root."""
    if os.name not in {"posix", "nt"}:
        raise RuntimeError("Native Package cutover preparation is required")
    epoch = resolve_epoch()
    windows = os.name == "nt"
    state_roots: tuple[Path, ...] = (lifecycle.root, epoch.control_root, epoch.snapshot_root)
    if windows:
        state_roots += (legacy_product_projection_parent(lifecycle.root),)
    for root in state_roots:
        prepare_legacy_product_cutover_root(
            root, private_base=lifecycle.private_state_base, windows=windows, label=label
        )
    for root in (lifecycle.package_root, epoch.epochs_root):
        prepare_legacy_product_cutover_root(
            root, private_base=lifecycle.private_data_base, windows=windows, label=label
        )
    return epoch


def legacy_product_fence_exists(control_root: Path) -> bool:
    """Observe the journal name only; the native owner validates its contents."""
    try:
        (control_root / "epoch.jsonl").lstat()
    except FileNotFoundError:
        return False
    return True


_SnapshotLifecycleT = TypeVar("_SnapshotLifecycleT", bound="_LegacyStateRoots")
_SnapshotEpochT = TypeVar("_SnapshotEpochT", bound=LegacyProductEpochLayout)


@dataclass(frozen=True, slots=True)
class LegacyProductSnapshotCutover(
    Generic[_SnapshotLifecycleT, _SnapshotEpochT, _SnapshotEvidenceT, _SnapshotPreparationT, _CutoverResultT]
):
    """Prepare, admit, publish and reopen the native first Product fence."""

    inputs: FreshProductInputs[_SnapshotLifecycleT]
    resolve_epoch: Callable[[_SnapshotLifecycleT], _SnapshotEpochT]
    observe_store: Callable[[_SnapshotLifecycleT], LegacyPackagePreBStoreMembers]
    observe_lifecycle: Callable[[_SnapshotLifecycleT], LegacyLifecyclePreBMembers]
    bind_classification: Callable[[LegacyWorkspaceFacts], _SnapshotEvidenceT]
    bind_preparation: Callable[[_PreBSnapshotOwner, Path, _SnapshotEvidenceT], _SnapshotPreparationT]
    bind_result: Callable[[_CutoverAttempt, _PreBSnapshotOwner], _CutoverResultT]
    projection_prefix: str
    pointer_prefix: str

    def prepare_roots(self, lifecycle: _SnapshotLifecycleT) -> _SnapshotEpochT:
        """Prepare only missing private roots for an offline first B cutover."""
        return prepare_legacy_product_cutover_roots(
            lifecycle,
            resolve_epoch=partial(self.resolve_epoch, lifecycle),
            label=f"{self.inputs.projection.label} Package",
        )

    def prepare_and_commit(
        self,
        lifecycle: _SnapshotLifecycleT,
        settings_manager: SettingsManager,
        *,
        namespace_id: str,
        minimum_runtime_version: str,
        minimum_runtime_protocol_epoch: int,
        snapshot_admission: Callable[[_SnapshotPreparationT, PackageEpochCutoverSnapshotReceiptV1], None] | None = None,
        fresh_only: bool = False,
    ) -> _CutoverResultT:
        """Preflight native roots and retain the private projection through commit."""
        projection = self.inputs.projection
        if type(fresh_only) is not bool:
            raise TypeError(f"{projection.label} fresh Product cutover policy is invalid")
        require_fresh = fresh_only or (os.name == "nt" and snapshot_admission is None)
        if require_fresh:
            global_path = settings_manager.global_settings_path
            project_path = settings_manager.project_settings_path
            if global_path is None or project_path is None:
                raise RuntimeError(f"{projection.label} fresh Product settings paths are required")
            projection.require_fresh_inputs(projection.has_pre_fence_inputs(global_path, project_path))
            self.inputs.require_loaded(lifecycle, settings_manager, roots_may_be_absent=True)
        self.prepare_roots(lifecycle)
        if require_fresh:
            self.inputs.require_loaded(lifecycle, settings_manager)
        with hold_legacy_product_projection_root(
            legacy_product_projection_parent(lifecycle.root),
            prefix=self.projection_prefix,
            projection_name=projection.projection_name,
            projection_label=f"{projection.label} Source projection",
        ) as projection_parent:
            return self.commit(
                lifecycle, settings_manager, projection_parent=projection_parent,
                namespace_id=namespace_id,
                minimum_runtime_version=minimum_runtime_version,
                minimum_runtime_protocol_epoch=minimum_runtime_protocol_epoch,
                snapshot_admission=snapshot_admission,
            )

    @contextmanager
    def hold_snapshot(
        self,
        lifecycle: _SnapshotLifecycleT,
        settings_manager: SettingsManager,
        *,
        projection_parent: Path,
    ) -> Iterator[_SnapshotPreparationT]:
        """Pin settings and snapshot members for the native snapshot lifetime."""
        from loushang.harness.config.agent import SettingsManager

        projection = self.inputs.projection
        label = projection.label
        if not isinstance(lifecycle, self.inputs.layout_type):
            raise TypeError(f"{label} Plugin lifecycle layout is required")
        if not isinstance(settings_manager, SettingsManager):
            raise TypeError(f"{label} settings manager is required")
        global_path = settings_manager.global_settings_path
        project_path = settings_manager.project_settings_path
        if not isinstance(global_path, Path) or not isinstance(project_path, Path):
            raise ValueError(f"{label} pre-B Source settings paths are required")
        epoch = self.resolve_epoch(lifecycle)
        projection_name = projection.projection_name
        with (
            projection.hold(
                settings_manager,
                global_settings_path=global_path,
                project_settings_path=project_path,
                projection_parent=projection_parent,
            ) as source_root,
            hold_legacy_product_projection_root(
                projection_parent,
                prefix=self.pointer_prefix,
                projection_name=projection_name,
                projection_label=f"{label} Source projection",
            ) as pointer_root,
        ):
            store = self.observe_store(lifecycle)
            observed_lifecycle = self.observe_lifecycle(lifecycle)
            document = json.loads(read_legacy_product_projection(source_root, name=projection_name))
            selection = projection.classify(document)
            lifecycle_domains, store_domains = observed_lifecycle.domain_members(), store.domain_members()
            evidence = self.bind_classification(
                classify_legacy_workspace_members(selection, lifecycle_domains, store_domains)
            )
            domain_roots: dict[str, Path] = {}
            domain_members: dict[str, tuple[str, ...] | None] = {}
            for observed, members in ((store, store_domains), (observed_lifecycle, lifecycle_domains)):
                if domain_roots.keys() & members.keys():
                    raise ValueError("Legacy Product snapshot domains overlap")
                domain_roots.update(dict.fromkeys(members, observed.source_root))
                domain_members.update(members)
            inert_roots = {
                "fence_record": epoch.control_root,
                "source_configuration": source_root,
                "legacy_root_pointer": pointer_root,
            }
            if domain_roots.keys() & inert_roots.keys():
                raise ValueError("Legacy Product snapshot domains overlap")
            domain_roots.update(inert_roots)
            domain_members.update(dict.fromkeys(inert_roots))
            owner_type = (
                PackageProductWindowsPreBSnapshotOwner
                if os.name == "nt"
                else PackageProductPreBSnapshotOwner
            )
            owner = owner_type(
                epoch.snapshot_root,
                store_id=epoch.store_id,
                domain_roots=domain_roots,
                domain_members=domain_members,
                legacy_root_pointer_name=epoch.legacy_root_name,
                shared_members=store.shared_members(),
            )
            yield self.bind_preparation(owner, source_root, evidence)

    def commit(
        self,
        lifecycle: _SnapshotLifecycleT,
        settings_manager: SettingsManager,
        *,
        projection_parent: Path,
        namespace_id: str,
        minimum_runtime_version: str,
        minimum_runtime_protocol_epoch: int,
        snapshot_admission: Callable[[_SnapshotPreparationT, PackageEpochCutoverSnapshotReceiptV1], None] | None = None,
    ) -> _CutoverResultT:
        """Hold snapshot inputs through admission, native commit and result binding."""
        epoch = self.resolve_epoch(lifecycle)
        with self.hold_snapshot(lifecycle, settings_manager, projection_parent=projection_parent) as prepared:
            owner = prepared.owner
            attempt = owner.cutover_from_legacy(
                authority_root=epoch.authority_root,
                control_root=epoch.control_root,
                legacy_root_name=epoch.legacy_root_name,
                epochs_root_name=epoch.epochs_root_name,
                namespace_id=namespace_id,
                minimum_runtime_version=minimum_runtime_version,
                minimum_runtime_protocol_epoch=minimum_runtime_protocol_epoch,
                snapshot_admission=(
                    None if snapshot_admission is None
                    else lambda snapshot: snapshot_admission(prepared, snapshot)
                ),
            )
            return self.bind_result(attempt, owner)

    def reopen(
        self,
        lifecycle: _SnapshotLifecycleT,
        *,
        read_only: bool = False,
        expected_namespace: str | None = None,
    ) -> PackagePosixEpochCutoverResultV1:
        """Read the committed B fence without reading legacy Source state."""
        return reopen_legacy_product_cutover(
            **self.resolve_epoch(lifecycle).fenced_runtime_open_kwargs(),
            read_only=read_only,
            expected_namespace=expected_namespace,
            label=f"{self.inputs.projection.label} Product",
        )


def reopen_legacy_product_cutover(
    *,
    read_only: bool,
    expected_namespace: str | None = None,
    label: str = "Package Product",
    **roots: Unpack[FencedRuntimeOpenKwargs],
) -> PackagePosixEpochCutoverResultV1:
    reopen = (
        reopen_windows_product_cutover
        if os.name == "nt"
        else reopen_posix_product_cutover
    )
    result = reopen(**roots, read_only=read_only)
    switch = result.switch_receipt
    if expected_namespace is not None and (
        switch is None or switch.namespace_id != expected_namespace
    ):
        raise RuntimeError(f"{label} fence belongs to another cutover")
    return result


class _LegacyStateRoots(Protocol):
    @property
    def root(self) -> Path: ...
    @property
    def private_state_base(self) -> Path: ...
    @property
    def package_root(self) -> Path: ...
    @property
    def private_data_base(self) -> Path: ...
    @property
    def coordination_lock(self) -> Path: ...


class _LegacyEpoch(Protocol):
    @property
    def authority_root(self) -> Path: ...
    @property
    def control_root(self) -> Path: ...
    @property
    def store_id(self) -> str: ...

    def fenced_runtime_open_kwargs(self) -> FencedRuntimeOpenKwargs: ...


def matches_epoch_layout(runtime: _FencedRuntime, epoch: _LegacyEpoch) -> bool:
    return (
        runtime.registry.store_id == epoch.store_id
        and runtime.control_root == epoch.control_root
    )


@dataclass(frozen=True, slots=True)
class LegacyPrivateTreePolicy:
    """Prepare a Product-private directory with the original permission failures."""

    product_label: str
    error_code_prefix: str
    make_error: Callable[[str, str], RuntimeError]

    def prepare_tree(self, path: Path, *, private_base: Path, label: str) -> None:
        code = f"{self.error_code_prefix}_state_permissions_failed"
        prepare_private_directory_tree(
            path,
            private_base=private_base,
            outside_base_error=lambda: self.make_error(
                f"{self.product_label} Plugin {label} root is outside its private base", code,
            ),
            private_error=lambda: self.make_error(
                f"{self.product_label} Plugin state root is not private", code,
            ),
        )


@dataclass(frozen=True, slots=True)
class _LegacyStartupPolicy(LegacyPrivateTreePolicy):
    registration_identity: Callable[[str], str]


_PROCESS_STARTUP_LEASES_LOCK = threading.Lock()
_PROCESS_STARTUP_LEASES: dict[Path, AbstractContextManager[None]] = {}


def prepare_private_state_layout(
    layout: _LegacyStateRoots, *, policy: _LegacyStartupPolicy
) -> None:
    policy.prepare_tree(
        layout.root,
        private_base=layout.private_state_base,
        label="state",
    )
    policy.prepare_tree(
        layout.package_root,
        private_base=layout.private_data_base,
        label="data",
    )
    with journal_file_lock(layout.coordination_lock, "exclusive"):
        pass


def claim_legacy_process_startup(
    hold: Callable[[], bool], release: Callable[[], None], *, lifecycle: bool = False
) -> Callable[[], None] | None:
    """Give the caller rollback authority only for a newly acquired registration."""
    if (lifecycle or sys.platform.startswith("linux") or os.name == "nt") and hold():
        return release
    return None


@contextmanager
def legacy_plugin_management_startup(
    layout: _LegacyStateRoots,
    read_only: bool,
    lifecycle: bool,
    recheck_private_state: bool,
    *,
    policy: _LegacyStartupPolicy,
    hold_startup: Callable[[], bool],
    release_startup: Callable[[], None],
) -> Iterator[bool]:
    """Release only the process startup lease acquired by a failed assembly."""

    rollback = None if read_only else claim_legacy_process_startup(
        hold_startup, release_startup, lifecycle=lifecycle
    )
    try:
        if not read_only and (rollback is None or recheck_private_state):
            prepare_private_state_layout(layout, policy=policy)
        yield rollback is not None
    except BaseException:
        if rollback is not None:
            rollback()
        raise


_LegacyStartupLayoutT = TypeVar("_LegacyStartupLayoutT", bound=LegacyPluginLifecycleLayout)
_LegacyAssemblyT = TypeVar("_LegacyAssemblyT")


@dataclass(frozen=True, slots=True)
class LegacyPluginManagementStartup(Generic[_LegacyStartupLayoutT]):
    """Open management under the workspace's original pre-fence registration."""

    policy: _LegacyStartupPolicy
    lease_path: Callable[[_LegacyStartupLayoutT, str], Path]
    resolve_epoch: Callable[[_LegacyStartupLayoutT], _LegacyEpoch]
    default_startup_id: str
    runtime_version: Callable[[], str]

    def hold(self, layout: _LegacyStartupLayoutT, *, startup_id: str) -> bool:
        return _hold_process_startup_lease(
            layout, startup_id=startup_id, lease_path=self.lease_path(layout, startup_id),
            resolve_epoch=partial(self.resolve_epoch, layout), policy=self.policy,
        )

    def release(self, layout: _LegacyStartupLayoutT, *, startup_id: str) -> None:
        _release_process_startup_lease(self.lease_path(layout, startup_id))

    def bind(
        self, layout: _LegacyStartupLayoutT, *, startup_id: str,
    ) -> Callable[[bool, bool, bool], AbstractContextManager[bool]]:
        """Hold the pre-fence registration across the existing ledger assembly."""
        return partial(
            legacy_plugin_management_startup, layout, policy=self.policy,
            hold_startup=partial(self.hold, layout, startup_id=startup_id),
            release_startup=partial(self.release, layout, startup_id=startup_id),
        )

    def assemble(
        self,
        layout: _LegacyStartupLayoutT,
        *,
        startup_id: str | None = None,
        read_only: bool = False,
        source: PluginSourceProjectionSourcePort | None = None,
        security_acceptances: PluginInstanceSecurityRetirementJournal | None = None,
        build_lifecycle: (
            Callable[[_LegacyStartupLayoutT, str, LegacyPluginLifecycleBindings], _LegacyAssemblyT]
            | None
        ) = None,
        finish_ports: Callable[[PluginManagementApplicationPorts], _LegacyAssemblyT] | None = None,
    ) -> PluginManagementApplicationPorts | _LegacyAssemblyT:
        """Assemble management under the original startup lease through port handoff."""
        selected_startup = startup_id or self.default_startup_id
        return assemble_legacy_plugin_management(
            layout,
            startup_id=selected_startup,
            startup=self.bind(layout, startup_id=selected_startup),
            runtime_version=self.runtime_version,
            read_only=read_only,
            source=source,
            security_acceptances=security_acceptances,
            build_lifecycle=(
                partial(build_lifecycle, layout, selected_startup)
                if build_lifecycle is not None else None
            ),
            finish_ports=finish_ports,
        )

    def finish_command_binding(
        self,
        layout: _LegacyStartupLayoutT,
        source: PluginSourceProjectionSourcePort,
        finish: Callable[[PluginManagementApplicationPorts], _LegacyAssemblyT],
    ) -> _LegacyAssemblyT:
        """Publish the command binding before relinquishing startup custody."""
        return cast(_LegacyAssemblyT, self.assemble(layout, source=source, finish_ports=finish))


def _hold_process_startup_lease(
    layout: _LegacyStateRoots,
    *,
    startup_id: str,
    lease_path: Path,
    resolve_epoch: Callable[[], _LegacyEpoch],
    policy: _LegacyStartupPolicy,
) -> bool:
    with _PROCESS_STARTUP_LEASES_LOCK:
        if lease_path in _PROCESS_STARTUP_LEASES:
            return False
        lease = _legacy_process_startup_scope(
            layout,
            startup_id=startup_id,
            lease_path=lease_path,
            resolve_epoch=resolve_epoch,
            policy=policy,
        )
        try:
            lease.__enter__()
        except JournalLockUnavailable as exc:
            raise policy.make_error(
                f"{policy.product_label} Plugin startup id is active in another process",
                f"{policy.error_code_prefix}_startup_already_active",
            ) from exc
        _PROCESS_STARTUP_LEASES[lease_path] = lease
        return True


@contextmanager
def _legacy_process_startup_scope(
    layout: _LegacyStateRoots,
    *,
    startup_id: str,
    lease_path: Path,
    resolve_epoch: Callable[[], _LegacyEpoch],
    policy: _LegacyStartupPolicy,
) -> Iterator[None]:
    registration = None
    if sys.platform.startswith("linux"):
        from loushang.harness.resources.packages.product_epoch_guard import (
            PackageProductLegacyPreFenceAdmissionError,
            register_package_product_legacy_runtime,
        )

        epoch = resolve_epoch()
        policy.prepare_tree(
            epoch.authority_root,
            private_base=layout.private_data_base,
            label="data",
        )
        policy.prepare_tree(
            epoch.control_root,
            private_base=layout.private_state_base,
            label="state",
        )
        try:
            registration = register_package_product_legacy_runtime(
                epoch.authority_root,
                control_root=epoch.control_root,
                store_id=epoch.store_id,
                startup_id=policy.registration_identity(startup_id),
            )
        except PackageProductLegacyPreFenceAdmissionError as exc:
            raise policy.make_error(str(exc), exc.code) from exc
    elif os.name == "nt":
        from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
            PackageEpochFenceJournal,
        )
        from loushang.harness.resources.packages.plugin_lifecycle.windows_pre_fence_registration import (
            PackageWindowsPreFenceRegistrationError,
            PackageWindowsPreFenceRegistrationOwner,
        )
        from loushang.harness.resources.packages.product_windows_epoch_guard import (
            prepare_windows_product_control_root,
        )

        epoch = resolve_epoch()
        policy.prepare_tree(
            epoch.control_root.parent,
            private_base=layout.private_state_base,
            label="state",
        )
        try:
            prepare_windows_product_control_root(epoch.control_root)
            registration = PackageWindowsPreFenceRegistrationOwner(
                epoch.control_root,
                store_id=epoch.store_id,
                fences=PackageEpochFenceJournal(epoch.control_root / "epoch.jsonl"),
            ).register(
                startup_id=policy.registration_identity(startup_id),
            )
        except (OSError, ValueError, PackageWindowsPreFenceRegistrationError) as exc:
            raise policy.make_error(
                f"{policy.product_label} Windows legacy Package admission failed",
                getattr(
                    exc, "code", f"{policy.error_code_prefix}_state_permissions_failed"
                ),
            ) from exc
    try:
        prepare_private_state_layout(layout, policy=policy)
        with journal_file_lock(
            lease_path,
            "exclusive",
            lock_suffix="",
            blocking=False,
        ):
            yield
    finally:
        if registration is not None:
            registration.release()


def _release_process_startup_lease(
    lease_path: Path,
) -> None:
    with _PROCESS_STARTUP_LEASES_LOCK:
        lease = _PROCESS_STARTUP_LEASES.pop(lease_path, None)
    if lease is not None:
        lease.__exit__(None, None, None)


def _startup_lease_is_inactive(
    lease_path: Path,
    *,
    policy: _LegacyStartupPolicy,
) -> bool:
    with _PROCESS_STARTUP_LEASES_LOCK:
        if lease_path in _PROCESS_STARTUP_LEASES:
            return False
    try:
        metadata = lease_path.lstat()
        getuid = getattr(os, "getuid", None)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or bool(getattr(metadata, "st_reparse_tag", 0))
            or (os.name == "posix" and callable(getuid) and metadata.st_uid != getuid())
        ):
            raise OSError("startup lease is not a private regular file")
        with journal_file_lock(
            lease_path,
            "exclusive",
            lock_suffix="",
            blocking=False,
        ):
            return True
    except JournalLockUnavailable:
        return False
    except OSError as exc:
        raise policy.make_error(
            f"{policy.product_label} Plugin startup liveness evidence is invalid",
            f"{policy.error_code_prefix}_startup_evidence_invalid",
        ) from exc


LegacyCutoverBackupStatus = Literal["retained", "unknown"]
LegacyCutoverBackupReason = Literal[
    "snapshot_verified",
    "snapshot_evidence_missing",
    "snapshot_owner_unavailable",
]
_BackupRecordT = TypeVar("_BackupRecordT")


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _LegacyCutoverBackupFacts:
    """Shared value invariants without slots or nominal Product record ownership."""

    __slots__ = ()
    _backup_label = "Product"

    store_id: str
    namespace_id: str
    snapshot_receipt_id: str
    status: LegacyCutoverBackupStatus
    reason: LegacyCutoverBackupReason
    evidence_id: str | None
    entry_count: int | None
    byte_count: int | None
    status_version: int = 1

    def __post_init__(self) -> None:
        if (
            type(self.status_version) is not int
            or self.status_version != 1
            or not all((self.store_id, self.namespace_id, self.snapshot_receipt_id))
        ):
            raise ValueError(
                f"{self._backup_label} cutover backup status identity is invalid"
            )
        if self.status == "retained":
            if (
                self.reason != "snapshot_verified"
                or self.evidence_id is None
                or self.entry_count is None
                or self.byte_count is None
            ):
                raise ValueError("Retained cutover backup requires owner evidence")
        elif self.status == "unknown":
            if (
                self.reason
                not in {"snapshot_evidence_missing", "snapshot_owner_unavailable"}
                or self.evidence_id is not None
                or self.entry_count is not None
                or self.byte_count is not None
            ):
                raise ValueError("Unknown cutover backup cannot claim evidence")
        else:
            raise ValueError("Unsupported cutover backup status")

    def to_dict(self) -> dict[str, object]:
        return {
            "backupKind": "pre_b_workspace_snapshot",
            "byteCount": self.byte_count,
            "entryCount": self.entry_count,
            "evidenceId": self.evidence_id,
            "expiryStatus": "unknown",
            "namespaceId": self.namespace_id,
            "reason": self.reason,
            "snapshotReceiptId": self.snapshot_receipt_id,
            "status": self.status,
            "statusVersion": self.status_version,
            "storeId": self.store_id,
        }


def inspect_legacy_cutover_backup(
    epoch: LegacyProductEpochLayout,
    *,
    status_factory: Callable[..., _BackupRecordT],
    product_label: str,
) -> _BackupRecordT:
    """Correlate the current native fence, switch and retained snapshot owner."""
    cutover = reopen_legacy_product_cutover(
        **epoch.fenced_runtime_open_kwargs(), read_only=True,
        label=f"{product_label} Product",
    )
    store_id = epoch.store_id
    if cutover.disposition != "fenced" or cutover.fence is None:
        raise RuntimeError(f"{product_label} Package Product fence is unavailable")
    fence = cutover.fence
    receipt_id = fence.request.snapshot_receipt_id
    reason: LegacyCutoverBackupReason
    snapshot_reader = (
        read_windows_product_pre_b_snapshot
        if os.name == "nt"
        else read_posix_product_pre_b_snapshot
    )
    try:
        evidence = snapshot_reader(
            snapshot_root=epoch.snapshot_root,
            store_id=store_id,
            snapshot_receipt_id=receipt_id,
        )
    except FileNotFoundError:
        evidence = None
        reason = "snapshot_owner_unavailable"
    else:
        reason = "snapshot_evidence_missing"
    if evidence is None:
        return status_factory(
            store_id=store_id,
            namespace_id=fence.request.namespace_id,
            snapshot_receipt_id=receipt_id,
            status="unknown",
            reason=reason,
            evidence_id=None,
            entry_count=None,
            byte_count=None,
        )
    snapshot = evidence.snapshot
    if (
        snapshot.store_id != store_id
        or snapshot.legacy_root_identity != fence.request.legacy_root_identity
        or snapshot.quiescence_receipt_id != fence.request.quiescence_receipt_id
        or cutover.switch_receipt is None
        or cutover.switch_receipt.snapshot_receipt_id != receipt_id
    ):
        raise ValueError(
            f"{product_label} cutover backup does not match the current fence"
        )
    return status_factory(
        store_id=store_id,
        namespace_id=fence.request.namespace_id,
        snapshot_receipt_id=receipt_id,
        status="retained",
        reason="snapshot_verified",
        evidence_id=evidence.evidence_id,
        entry_count=snapshot.entry_count,
        byte_count=snapshot.byte_count,
    )
