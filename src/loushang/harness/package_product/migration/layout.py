"""Represent the original epoch, pre-B members and lifecycle paths."""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Self,
    TypedDict,
    TypeVar,
)

from loushang.foundation.platform_paths import PlatformPaths, resolve_platform_paths
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    _SHA256,
    _require_safe_id,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackageProductPreBSnapshotSharedMemberV1,
    inspect_legacy_product_domain_members,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.resources.packages.materializer import PackageMaterializer


_MaterializerT = TypeVar("_MaterializerT", bound="PackageMaterializer")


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


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_runtime"
)
