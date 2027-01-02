"""Transport bindings and terminal commands for Plugin management."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Awaitable, Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Concatenate,
    Generic,
    Literal,
    ParamSpec,
    Protocol,
    Self,
    TypeGuard,
    TypeVar,
    cast,
    runtime_checkable,
)

from loushang.harness.host.types import HostActionResult
from loushang.harness.plugin_management import (
    PluginManagementApplicationPorts,
    PluginManagementProjectionV1,
    PluginManagementQueryV1,
)
from loushang.harness.plugin_management.application import (
    PluginSourceProjectionSourcePort,
)
from loushang.harness.plugin_management.current_preview import (
    LocalDiscoveryEvidenceError,
    _LocalDiscoveryPreview,
)
from loushang.harness.plugin_management.desired_command import (
    PluginDesiredActionV1,
    PluginDesiredCommandAuthorityV1,
    PluginDesiredCommandRepairError,
    PluginDesiredRepairResultV1,
    _PluginDesiredCommandClient,
    resume_plugin_desired_operation,
)
from loushang.harness.plugin_management.operations import (
    PLUGIN_DESIRED_ACTIONS,
    desired_state_for_action,
)
from loushang.harness.plugin_management.read_binding import (
    empty_management_read_ports,
    read_only_management_ports,
)
from loushang.harness.workspace.paths import (
    WorkspaceOperationGuard,
    _BoundWorkspaceProductDirectory,
    assert_workspace_directory_identity,
    capture_workspace_directory_identity,
    is_workspace_directory_identity,
    read_workspace_directory_identity,
    require_workspace_directory,
    resolve_workspace_directory_identity,
)

if TYPE_CHECKING:
    from loushang.harness.cli._discovery.contracts import BindProject, PinnedChange
    from loushang.harness.cli._plugin_center import PackageChange, Recovery
    from loushang.harness.cli._plugin_diagnostics import InspectWheel
    from loushang.harness.cli.package_lifecycle import (
        _PackageRepairOperatorClient,
        _PackageRepairOperatorResult,
    )
    from loushang.harness.cli.plugin_listing import PluginBrowser
    from loushang.harness.package_product._application_runtime import (
        FencedProductManagementApplication,
    )
    from loushang.harness.plugin_management.current_preview import (
        PluginCurrentCompositionPreviewV1,
        PluginCurrentPreviewRequestV1,
    )
    from loushang.harness.plugin_management.operation_explanation import (
        PluginOperationExplanationQueryPort,
    )


def _validate_profile_identity(
    product_id: str,
    installation_scope: str,
    scope_id: str,
    actor_id: str,
    policy_revision: str,
) -> None:
    for value, name in (
        (product_id, "Product id"),
        (scope_id, "scope id"),
        (actor_id, "actor id"),
        (policy_revision, "policy revision"),
    ):
        if not isinstance(value, str) or not value:
            raise ValueError(f"{name} must be non-empty")
    if installation_scope not in {"process", "tenant", "workspace"}:
        raise ValueError("Unsupported Plugin Installation scope")


@dataclass(frozen=True, slots=True)
class PluginManagementCliBinding:
    ports: PluginManagementApplicationPorts
    product_id: str
    installation_scope: Literal["process", "tenant", "workspace"]
    scope_id: str
    actor_id: str
    policy_revision: str
    publish_compatibility_projection: Callable[[], None] | None = None
    fresh_product: bool = False

    def __post_init__(self) -> None:
        _validate_profile_identity(
            self.product_id,
            self.installation_scope,
            self.scope_id,
            self.actor_id,
            self.policy_revision,
        )
        if type(self.fresh_product) is not bool:
            raise TypeError("Plugin management Product mode is invalid")

    def query(
        self,
        *,
        correlation_id: str,
        plugin_ids: tuple[str, ...] = (),
    ) -> PluginManagementProjectionV1:
        return self.ports.queries.snapshot(
            PluginManagementQueryV1(
                correlation_id=correlation_id,
                product_id=self.product_id,
                installation_scope=self.installation_scope,
                scope_id=self.scope_id,
                plugin_ids=tuple(sorted(set(plugin_ids))),
            )
        )

    def publish_compatibility(self) -> None:
        """Publish an optional Product-owned downgrade view after a write."""

        if self.publish_compatibility_projection is not None:
            self.publish_compatibility_projection()


@dataclass(frozen=True, slots=True)
class PluginManagementCliProfile:
    """Immutable Product facts shared by the command and read bindings."""

    product_id: str
    installation_scope: Literal["process", "tenant", "workspace"]
    scope_id: str
    actor_id: str
    policy_revision: str
    def __post_init__(self) -> None:
        _validate_profile_identity(
            self.product_id,
            self.installation_scope,
            self.scope_id,
            self.actor_id,
            self.policy_revision,
        )


    def desired_authority(self) -> PluginDesiredCommandAuthorityV1:
        return PluginDesiredCommandAuthorityV1(
            product_id=self.product_id,
            installation_scope=self.installation_scope,
            scope_id=self.scope_id,
            actor_id=self.actor_id,
            policy_revision=self.policy_revision,
        )

    def bind(
        self,
        ports: PluginManagementApplicationPorts,
        *,
        publish_compatibility: Callable[[], None] | None = None,
        fresh_product: bool = False,
    ) -> PluginManagementCliBinding:
        return PluginManagementCliBinding(
            ports, self.product_id, self.installation_scope, self.scope_id,
            self.actor_id, self.policy_revision, publish_compatibility, fresh_product,
        )


@runtime_checkable
class PluginManagementCliReadOwnerStrategy(Protocol):
    """Only owner reads needed to choose fenced, legacy, or empty state."""

    @property
    def source(self) -> PluginSourceProjectionSourcePort: ...

    def fenced_product_exists(self) -> bool: ...

    def open_fenced_ports(self) -> PluginManagementApplicationPorts: ...

    def legacy_state_exists(self) -> bool: ...

    def open_legacy_read_ports(self) -> PluginManagementApplicationPorts: ...


class _PluginManagementCliCommandOwner(Protocol):
    def fenced_product_exists(self) -> bool: ...

    def open_fenced_ports(self) -> PluginManagementApplicationPorts: ...

    def bind_legacy_compatibility(self) -> Callable[[], None] | None: ...


@runtime_checkable
class PluginManagementCliCommandOwnerStrategy(_PluginManagementCliCommandOwner, Protocol):
    """Owner commands and Product-owned legacy startup cleanup."""

    def acquire_legacy_startup(self) -> Callable[[], None] | None: ...

    def open_legacy_ports(self) -> PluginManagementApplicationPorts: ...


@runtime_checkable
class _ScopedPluginManagementCliCommandOwner(_PluginManagementCliCommandOwner, Protocol):
    def complete_legacy_binding(
        self, finish: Callable[[PluginManagementApplicationPorts], PluginManagementCliBinding]
    ) -> PluginManagementCliBinding: ...


def bind_plugin_management_cli_commands(
    profile: PluginManagementCliProfile,
    owner: PluginManagementCliCommandOwnerStrategy | _ScopedPluginManagementCliCommandOwner,
) -> PluginManagementCliBinding:
    """Complete publication inside the command owner's startup scope."""

    if profile is None or not isinstance(profile, PluginManagementCliProfile):
        raise TypeError("Plugin management command Product profile is required")
    if not isinstance(owner, (PluginManagementCliCommandOwnerStrategy, _ScopedPluginManagementCliCommandOwner)):
        raise TypeError("Plugin management command owner strategy is required")
    if owner.fenced_product_exists():
        return profile.bind(owner.open_fenced_ports(), fresh_product=True)

    def finish(ports: PluginManagementApplicationPorts) -> PluginManagementCliBinding:
        publish = owner.bind_legacy_compatibility()
        if publish is not None:
            publish()
        return profile.bind(ports, publish_compatibility=publish)

    if isinstance(owner, _ScopedPluginManagementCliCommandOwner):
        return owner.complete_legacy_binding(finish)
    release_on_failure = owner.acquire_legacy_startup()
    try:
        return finish(owner.open_legacy_ports())
    except BaseException:
        if release_on_failure is not None:
            release_on_failure()
        raise


def bind_plugin_management_cli_read(
    profile: PluginManagementCliProfile,
    owner: PluginManagementCliReadOwnerStrategy,
) -> PluginManagementCliBinding:
    """Choose the owner's existing state without starting or repairing it."""

    if profile is None or not isinstance(profile, PluginManagementCliProfile):
        raise TypeError("Plugin management read Product profile is required")
    if not isinstance(owner, PluginManagementCliReadOwnerStrategy):
        raise TypeError("Plugin management read owner strategy is required")
    if owner.fenced_product_exists():
        ports = owner.open_fenced_ports()
        fresh_product = True
    elif owner.legacy_state_exists():
        ports = owner.open_legacy_read_ports()
        fresh_product = False
    else:
        ports = empty_management_read_ports(owner.source)
        fresh_product = False
    return profile.bind(read_only_management_ports(ports), fresh_product=fresh_product)


class _PluginManagementWorkspaceLayout(Protocol):
    @property
    def root(self) -> Path: ...


_WorkspaceLayoutT = TypeVar("_WorkspaceLayoutT", bound=_PluginManagementWorkspaceLayout)
_ManagementLayoutCo = TypeVar("_ManagementLayoutCo", covariant=True)


class _AdmittedManagementWorkspace(Protocol[_ManagementLayoutCo]):
    @property
    def workspace(self) -> Path: ...

    @property
    def layout(self) -> _ManagementLayoutCo: ...

    def assert_workspace_current(self) -> None: ...

_LegacyCliFinish = Callable[[PluginManagementApplicationPorts], PluginManagementCliBinding]


def _observe_management_workspace(workspace: Path) -> tuple[int, int] | None:
    try:
        return read_workspace_directory_identity(workspace)
    except OSError:
        return None


class _LegacyCompatibilityWriter(Protocol):
    def reconcile(self) -> None: ...


_ReadClientT = TypeVar("_ReadClientT", bound="WorkspacePluginManagementReadClient")
_CommandClientT = TypeVar("_CommandClientT", bound=_PluginDesiredCommandClient)
_MANAGEMENT_DIRECTORY_UNAVAILABLE = "Plugin management workspace is unavailable"


@dataclass(frozen=True, slots=True)
class WorkspacePluginManagementCli(Generic[_WorkspaceLayoutT]):
    """Bind the existing read or command route to one observed workspace."""

    resolve_layout: Callable[[Path], _WorkspaceLayoutT]
    matches_layout: Callable[[Path, _WorkspaceLayoutT], bool]
    make_source: Callable[[_WorkspaceLayoutT, Path, object | None], PluginSourceProjectionSourcePort]
    make_profile: Callable[[_WorkspaceLayoutT], PluginManagementCliProfile]
    fenced_product_exists: Callable[[_WorkspaceLayoutT], bool]
    bind_fenced_owner: Callable[
        [_WorkspaceLayoutT, Callable[[], None] | None], FencedProductManagementApplication
    ]
    open_legacy_read: Callable[
        [_WorkspaceLayoutT, PluginSourceProjectionSourcePort], PluginManagementApplicationPorts
    ]
    bind_legacy_commands: Callable[
        [_WorkspaceLayoutT, PluginSourceProjectionSourcePort, _LegacyCliFinish], PluginManagementCliBinding
    ]
    bind_legacy_compatibility: Callable[[_WorkspaceLayoutT, object | None], _LegacyCompatibilityWriter | None]
    workspace_changed: Callable[[], Exception]
    repair_not_fenced: str

    def open_read_client(
        self,
        workspace: str | Path,
        *,
        expected_workspace_identity: tuple[int, int] | None,
        make_client: Callable[[Path, _WorkspaceLayoutT, tuple[int, int]], _ReadClientT],
        changed: Callable[[], Exception],
    ) -> _ReadClientT:
        root, identity = resolve_workspace_directory_identity(
            workspace, unavailable=partial(ValueError, _MANAGEMENT_DIRECTORY_UNAVAILABLE),
        )
        if expected_workspace_identity is not None and identity != expected_workspace_identity:
            raise changed()
        client = make_client(root, self.resolve_layout(root), identity)
        client.assert_workspace_current()
        return client

    def open_command_client(
        self,
        workspace: str | Path,
        *,
        require_fenced: Callable[[_WorkspaceLayoutT], None],
        make_client: Callable[[Path, _WorkspaceLayoutT, tuple[int, int]], _CommandClientT],
    ) -> _CommandClientT:
        root = require_workspace_directory(workspace, unavailable=_MANAGEMENT_DIRECTORY_UNAVAILABLE)
        layout = self.resolve_layout(root)
        require_fenced(layout)
        identity = capture_workspace_directory_identity(root, unavailable=_MANAGEMENT_DIRECTORY_UNAVAILABLE)
        return make_client(root, layout, identity)

    def bind(
        self,
        cwd: str | Path,
        settings: object | None,
        *,
        read_only: bool,
        expected_workspace_identity: tuple[int, int] | None = None,
    ) -> PluginManagementCliBinding:
        workspace = Path(cwd).expanduser().resolve(strict=False)
        layout = self.resolve_layout(workspace)
        identity = _observe_management_workspace(workspace)
        if expected_workspace_identity is not None:
            self._require_workspace(workspace, expected_workspace_identity)
            identity = expected_workspace_identity
        return self._bind_workspace(
            workspace, layout, settings, read_only=read_only,
            require_current=partial(self._require_workspace, workspace, identity),
            observed=identity is not None,
        )

    def bind_admitted_read(
        self,
        client: _AdmittedManagementWorkspace[_WorkspaceLayoutT],
        settings: object | None,
    ) -> PluginManagementCliBinding:
        """Read using the original client's layout and directory authority."""
        require_current = client.assert_workspace_current
        require_current()
        return self._bind_workspace(
            client.workspace, client.layout, settings, read_only=True,
            require_current=require_current, observed=True,
        )

    def _bind_workspace(
        self,
        workspace: Path,
        layout: _WorkspaceLayoutT,
        settings: object | None,
        *,
        read_only: bool,
        require_current: Callable[[], None],
        observed: bool,
    ) -> PluginManagementCliBinding:
        owner = _WorkspacePluginManagementOwner(
            operations=self, layout=layout,
            source=self.make_source(layout, workspace, settings),
            settings=settings, read_only=read_only,
            require_current=require_current, observed=observed,
        )
        profile = self.make_profile(layout)
        if read_only:
            return bind_plugin_management_cli_read(profile, owner)
        return bind_plugin_management_cli_commands(profile, owner)

    def open_fenced_ports(
        self,
        layout: _WorkspaceLayoutT,
        require_current: Callable[[], None],
    ) -> PluginManagementApplicationPorts:
        """Bind the same workspace guard to the epoch ports for every transport."""
        return self.bind_fenced_owner(layout, require_current).bind_ports()

    def repair_desired(
        self,
        client: _AdmittedManagementWorkspace[_WorkspaceLayoutT],
        operation_id: str,
    ) -> PluginDesiredRepairResultV1:
        """Replay a Desired operation under the CLI authority of the admitted Product."""
        layout = client.layout
        require_current = client.assert_workspace_current
        require_current()
        if not self.fenced_product_exists(layout):
            raise PluginDesiredCommandRepairError(
                self.repair_not_fenced, code=self.repair_not_fenced,
            )
        ports = self.open_fenced_ports(layout, require_current)
        return resume_plugin_desired_operation(
            ports, self.make_profile(layout).desired_authority(),
            operation_id=operation_id, correlation_id="cli:repair-plugin-desired-operation",
        )

    def _require_workspace(self, workspace: Path, identity: tuple[int, int] | None) -> None:
        assert_workspace_directory_identity(
            workspace, identity, changed=self.workspace_changed,
            read_identity=_observe_management_workspace,
        )


@dataclass(frozen=True, slots=True)
class _WorkspacePluginManagementOwner(Generic[_WorkspaceLayoutT]):
    operations: WorkspacePluginManagementCli[_WorkspaceLayoutT]
    layout: _WorkspaceLayoutT
    source: PluginSourceProjectionSourcePort
    settings: object | None
    read_only: bool

    require_current: Callable[[], None]
    observed: bool

    def _check_observed_workspace(self) -> None:
        if self.observed:
            self.require_current()

    def fenced_product_exists(self) -> bool:
        if self.read_only:
            self._check_observed_workspace()
        return self.operations.fenced_product_exists(self.layout)

    def open_fenced_ports(self) -> PluginManagementApplicationPorts:
        return self.operations.open_fenced_ports(self.layout, self.require_current)

    def legacy_state_exists(self) -> bool:
        self._check_observed_workspace()
        try:
            self.layout.root.lstat()
        except FileNotFoundError:
            return False
        return True

    def open_legacy_read_ports(self) -> PluginManagementApplicationPorts:
        self._check_observed_workspace()
        return self.operations.open_legacy_read(self.layout, self.source)

    def complete_legacy_binding(self, finish: _LegacyCliFinish) -> PluginManagementCliBinding:
        return self.operations.bind_legacy_commands(self.layout, self.source, finish)

    def bind_legacy_compatibility(self) -> Callable[[], None] | None:
        writer = self.operations.bind_legacy_compatibility(self.layout, self.settings)
        return None if writer is None else writer.reconcile


class _WorkspaceManagementScope(_PluginManagementWorkspaceLayout, Protocol):
    @property
    def scope_id(self) -> str: ...


_WorkspaceScopeT = TypeVar("_WorkspaceScopeT", bound=_WorkspaceManagementScope)


class _WorkspacePluginManagementClient(_BoundWorkspaceProductDirectory[_WorkspaceScopeT]):
    """Open the Product ports under the client's original workspace guard."""

    __slots__ = ()
    _management_cli: WorkspacePluginManagementCli[_WorkspaceScopeT]

    def _workspace_matches_layout(self) -> bool:
        return self._management_cli.matches_layout(self.workspace, self.layout)

    def _admit_fenced_management_ports(self) -> None:
        """Apply any extra route-specific admission before opening the ports."""

    @contextmanager
    def _hold_fenced_management_ports(self) -> Iterator[PluginManagementApplicationPorts]:
        require_current = self._assert_workspace_identity
        with WorkspaceOperationGuard(require_current):
            self._admit_fenced_management_ports()
            yield self._management_cli.open_fenced_ports(self.layout, require_current)


class _WorkspacePreviewOwner(_LocalDiscoveryPreview, Protocol):
    def preview_current(
        self, request: PluginCurrentPreviewRequestV1,
    ) -> PluginCurrentCompositionPreviewV1: ...

    def owner_revisions(self) -> tuple[str, str, str]: ...

    def configured_capabilities(self) -> dict[str, str]: ...


class WorkspacePluginManagementReadClient(_WorkspacePluginManagementClient[_WorkspaceScopeT]):
    """Keep the pinned workspace through the complete management query."""

    __slots__ = ()
    _product_id: ClassVar[str]
    _product_label: ClassVar[str]
    _project_support_status: Callable[..., dict[str, object]]

    if TYPE_CHECKING:
        def __init__(
            self, workspace: Path, layout: _WorkspaceScopeT, workspace_identity: tuple[int, int],
        ) -> None: ...

    @classmethod
    def open_workspace(
        cls, workspace: str | Path, *, expected_workspace_identity: tuple[int, int] | None = None,
    ) -> Self:
        """Bind the read projection to the observed workspace before resolving its layout."""
        return cls._management_cli.open_read_client(
            workspace, expected_workspace_identity=expected_workspace_identity,
            make_client=cls, changed=cls._workspace_change_error,
        )

    def __post_init__(self) -> None:
        if not self._workspace_matches_layout() or not is_workspace_directory_identity(
            self.workspace_identity
        ):
            raise ValueError(f"{self._product_label} management read workspace is invalid")

    @property
    def product_id(self) -> str:
        return self._product_id

    @property
    def installation_scope(self) -> Literal["workspace"]:
        return "workspace"

    @property
    def scope_id(self) -> str:
        return self.layout.scope_id

    _make_preview_query: Callable[
        [Path, _WorkspaceScopeT, Callable[[], None]], _WorkspacePreviewOwner,
    ]
    _make_explanation_query: Callable[
        [_WorkspaceScopeT, Callable[[], None]], PluginOperationExplanationQueryPort,
    ]

    def _require_read_scope(self) -> None:
        self._assert_workspace_identity()
        if not self._workspace_matches_layout():
            raise self._workspace_change_error()

    def bind_preview(self) -> _WorkspacePreviewOwner:
        with WorkspaceOperationGuard(self._require_read_scope):
            return self._make_preview_query(self.workspace, self.layout, self._require_read_scope)

    def bind_explanation(self) -> PluginOperationExplanationQueryPort:
        with WorkspaceOperationGuard(self._require_read_scope):
            return self._make_explanation_query(self.layout, self._require_read_scope)

    def snapshot(self, query: PluginManagementQueryV1) -> PluginManagementProjectionV1:
        if (
            not isinstance(query, PluginManagementQueryV1)
            or query.product_id != self._product_id
            or query.installation_scope != "workspace"
            or query.scope_id != self.layout.scope_id
        ):
            raise ValueError("Plugin management read changed workspace scope")
        with WorkspaceOperationGuard(self._require_read_scope), self._hold_fenced_management_ports() as ports:
            return ports.queries.snapshot(query)

    def management_snapshot(
        self,
        *,
        correlation_id: str,
        settings_manager: object | None = None,
        plugin_ids: tuple[str, ...] = (),
    ) -> dict[str, object]:
        """Read the management owner projection without startup or repair."""

        with WorkspaceOperationGuard(self._require_read_scope):
            binding = self._management_cli.bind_admitted_read(self, settings_manager)
            return binding.query(
                correlation_id=correlation_id, plugin_ids=plugin_ids,
            ).to_dict()

    def assert_workspace_current(self) -> None:
        """Keep the original workspace identity across a CLI or RPC operation."""

        self._assert_workspace_identity()

    def local_discovery_is_fenced(self) -> bool:
        """Recheck the pinned layout before discovery can open fenced evidence."""
        layout = self._management_cli.resolve_layout(self.workspace)
        if layout != self.layout:
            raise LocalDiscoveryEvidenceError("local_discovery_scope_changed")
        return self._management_cli.fenced_product_exists(layout)

    def support_status(
        self, *, correlation_id: str, composition_set_id: str,
    ) -> dict[str, object]:
        """Join management and preview under the original workspace scope."""
        from loushang.harness.plugin_management.support_evidence import (
            read_workspace_plugin_support_status,
        )

        return read_workspace_plugin_support_status(
            self, correlation_id=correlation_id, composition_set_id=composition_set_id,
            project=self._project_support_status, require_scope=self._require_read_scope,
        )

    def preview_current(
        self,
        *,
        correlation_id: str,
        composition_set_id: str,
    ) -> dict[str, object]:
        from loushang.harness.plugin_management.current_preview import (
            PluginCurrentPreviewRequestV1,
            project_plugin_current_preview,
        )

        with WorkspaceOperationGuard(self._require_read_scope):
            return project_plugin_current_preview(
                self.bind_preview(),
                PluginCurrentPreviewRequestV1(
                    correlation_id, self.product_id, self.scope_id, composition_set_id,
                ),
            )

    def explain_operation(
        self, operation_id: str, *,
        correlation_id: str,
    ) -> dict[str, object]:
        from loushang.harness.plugin_management.operation_explanation import (
            PluginOperationExplanationRequestV1,
            project_plugin_operation_explanation,
        )

        with WorkspaceOperationGuard(self._require_read_scope):
            return project_plugin_operation_explanation(
                self.bind_explanation(),
                PluginOperationExplanationRequestV1(
                    correlation_id, self.product_id, self.scope_id, operation_id,
                ),
            )


class WorkspacePluginManagementCommandClient(
    _PluginDesiredCommandClient, _WorkspacePluginManagementClient[_WorkspaceScopeT],
):
    """Bind the original Desired State ports under their existing directory guard."""

    __slots__ = ()
    owner_profile: str
    _installation_scope = "workspace"
    _actor_profiles: ClassVar[Mapping[str, tuple[str, str]]]

    if TYPE_CHECKING:
        def __init__(
            self, workspace: Path, layout: _WorkspaceScopeT, workspace_identity: tuple[int, int],
            *, owner_profile: str,
        ) -> None: ...

    @classmethod
    def _open_workspace(cls, workspace: str | Path, *, owner_profile: str) -> Self:
        """Bind one admitted actor profile to the fenced Product command owner."""
        return cls._management_cli.open_command_client(
            workspace, require_fenced=cls._require_fenced,
            make_client=partial(cls, owner_profile=owner_profile),
        )

    @classmethod
    def _unfenced_error(cls) -> Exception:
        raise NotImplementedError

    def __post_init__(self) -> None:
        if not self._workspace_matches_layout():
            raise ValueError(f"{self._product_label} management workspace scope is invalid")
        if not is_workspace_directory_identity(self.workspace_identity):
            raise ValueError(f"{self._product_label} management workspace identity is invalid")
        if not isinstance(self.owner_profile, str) or self.owner_profile not in self._actor_profiles:
            raise ValueError(f"{self._product_label} management owner profile is invalid")

    @property
    def _scope_id(self) -> str:
        return self.layout.scope_id

    @classmethod
    def _require_fenced(cls, layout: _WorkspaceScopeT) -> None:
        if not cls._management_cli.fenced_product_exists(layout):
            raise cls._unfenced_error()

    def _admit_fenced_management_ports(self) -> None:
        self._require_fenced(self.layout)

    def _ports(self) -> PluginManagementApplicationPorts:
        with self._hold_fenced_management_ports() as ports:
            return ports

    def _authority(self) -> PluginDesiredCommandAuthorityV1:
        actor_id, policy_revision = self._actor_profiles[self.owner_profile]
        return PluginDesiredCommandAuthorityV1(
            product_id=self._product_id,
            installation_scope=self._installation_scope,
            scope_id=self._scope_id,
            actor_id=actor_id,
            policy_revision=policy_revision,
        )


_SAFE_CODE = re.compile(r"[a-z0-9_]{1,96}\Z")
_USAGE = (
    "Usage: /plugins [list | explain OPERATION_ID | enable ID | disable ID | "
    "remove ID | repair OPERATION_ID]"
)


def is_plugin_terminal_error_code(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and _SAFE_CODE.fullmatch(value) is not None


def is_plugin_terminal_string_list(value: object) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(
        isinstance(item, str) and item.isprintable() for item in value
    )


def valid_plugin_terminal_identifier(value: str) -> bool:
    return 0 < len(value) <= 256 and value.isascii() and value.isprintable()


_TERMINAL_USAGE = (
    "Usage: /plugins [list | status | explain OPERATION_ID | enable ID | disable ID | "
    "remove ID | repair OPERATION_ID | repair-package ACTION OPERATION_ID]"
)
_TerminalQuery = Callable[[], dict[str, object]]
_TerminalRenderer = Callable[[dict[str, object]], str]
_TerminalCommand = Callable[[str], HostActionResult]


_TerminalArgs = ParamSpec("_TerminalArgs")
_TerminalResult = TypeVar("_TerminalResult")


class _TerminalPluginReadClient(Protocol):
    def management_snapshot(
        self, *, correlation_id: str, settings_manager: object | None, plugin_ids: tuple[str, ...] = (),
    ) -> dict[str, object]: ...

    def preview_current(self, *, correlation_id: str) -> dict[str, object]: ...

    def support_status(self, *, correlation_id: str) -> dict[str, object]: ...

    def explain_operation(
        self, operation_id: str, *, correlation_id: str,
    ) -> dict[str, object]: ...


def bind_workspace_plugin_terminal_dispatch(
    *,
    current_session: Callable[[], object],
    fallback_workspace: str | Path | None,
    open_read_client: Callable[[Path], _TerminalPluginReadClient],
    correlation_prefix: str,
    preview: _TerminalQuery | None,
    inventory: _TerminalQuery | None,
    desired_repair_hint: Callable[[str, str], str | None],
    support: _TerminalQuery | None,
    explain: Callable[[str], dict[str, object]] | None,
    command: _TerminalCommand | None,
    repair_package: _TerminalCommand | None,
    execute_command: Callable[[Path, str], HostActionResult],
    open_package_repair_client: Callable[[str | Path], _PackageRepairOperatorClient],
    package_repair_result: type[_PackageRepairOperatorResult],
    change_package: PackageChange | None = None,
    present_plugins: PluginBrowser | None = None,
    inspect_wheel: InspectWheel | None = None,
    pinned_change: PinnedChange | None = None,
    recovery: Recovery | None = None,
    bind_project: BindProject | None = None,
) -> Callable[[str, bool], Awaitable[HostActionResult]]:
    """Keep default terminal operations on the Session and workspace that admitted them."""
    from loushang.harness.cli.package_lifecycle import (
        execute_package_repair_terminal_command,
    )
    from loushang.harness.cli.plugin_listing import render_plugin_management_list
    from loushang.harness.cli.plugin_preview import (
        render_plugin_preview,
        render_plugin_support_status,
    )


    def scope(*, absolute: bool = False) -> tuple[object, Path]:
        session = current_session()
        manager = getattr(session, "session_manager", None)
        get_cwd = getattr(manager, "get_cwd", None)
        value = get_cwd() if callable(get_cwd) else fallback_workspace
        if value is None or (absolute and (session is None or not Path(value).is_absolute())):
            raise RuntimeError("Plugin workspace is unavailable")
        return session, Path(value).resolve(strict=True)

    def require_scope(session: object, workspace: Path, *, absolute: bool = False) -> None:
        current, current_workspace = scope(absolute=absolute)
        if current is not session or current_workspace != workspace:
            raise RuntimeError("Plugin Session workspace changed")

    def bind_default(
        provided: Callable[_TerminalArgs, _TerminalResult] | None,
        operation: Callable[Concatenate[Path, _TerminalArgs], _TerminalResult],
    ) -> Callable[_TerminalArgs, _TerminalResult] | None:
        if provided is not None or fallback_workspace is None:
            return provided

        def guarded(*args: _TerminalArgs.args, **kwargs: _TerminalArgs.kwargs) -> _TerminalResult:
            session, workspace = scope()
            with WorkspaceOperationGuard(lambda: require_scope(session, workspace)):
                return operation(workspace, *args, **kwargs)

        return guarded

    def read_workspace(workspace: Path, *, route: str) -> dict[str, object]:
        if route == "/plugins list":
            return read_detail(current_session(), workspace, None)
        client = open_read_client(workspace)
        if route == "/plugins":
            return client.preview_current(correlation_id=correlation_prefix)
        return client.support_status(correlation_id=f"{correlation_prefix}:status")

    def explain_workspace(workspace: Path, operation_id: str, /) -> dict[str, object]:
        return open_read_client(workspace).explain_operation(
            operation_id, correlation_id=f"{correlation_prefix}:explain",
        )

    queries = {
        route: (bind_default(provided, partial(read_workspace, route=route)), render)
        for route, (provided, render) in (
            ("/plugins", (preview, render_plugin_preview)),
            ("/plugins list", (inventory, partial(render_plugin_management_list, repair_command=desired_repair_hint))),
            ("/plugins status", (support, render_plugin_support_status)),
        )
    }
    explain_default = bind_default(explain, explain_workspace)
    command_default = bind_default(command, execute_command)
    repair_default = bind_default(
        repair_package, partial(
            execute_package_repair_terminal_command,
            open_client=open_package_repair_client, result_type=package_repair_result,
        ),
    )

    def read_detail(session: object, workspace: Path, plugin_id: str | None) -> dict[str, object]:
        if inventory is not None:
            return inventory()
        route = "detail" if plugin_id is not None else "list"
        return open_read_client(workspace).management_snapshot(
            correlation_id=f"{correlation_prefix}:{route}",
            settings_manager=getattr(session, "settings_manager", None),
            plugin_ids=(plugin_id,) if plugin_id is not None else (),
        )

    async def center(text: str) -> HostActionResult:
        from loushang.harness.cli._plugin_center import dispatch_center

        return await dispatch_center(
            text, scope=partial(scope, absolute=True),
            require_scope=partial(require_scope, absolute=True),
            read=read_detail, change=change_package, present=present_plugins,
            render_list=queries["/plugins list"][1], inspect_wheel=inspect_wheel, pinned_change=pinned_change, recovery=recovery,
            bind_project=bind_project,
        )

    async def dispatch(text: str, has_attachments: bool) -> HostActionResult:
        return await dispatch_plugin_terminal_command(
            text,
            has_attachments=has_attachments,
            session_commands=lambda: getattr(current_session(), "list_commands", None),
            queries=queries,
            explain=explain_default,
            command=command_default,
            repair_package=repair_default,
            center=center if fallback_workspace is not None else None,
        )

    return dispatch


async def dispatch_plugin_terminal_command(
    text: str,
    *,
    has_attachments: bool,
    session_commands: Callable[[], object],
    queries: Mapping[str, tuple[_TerminalQuery | None, _TerminalRenderer]],
    explain: Callable[[str], dict[str, object]] | None,
    command: _TerminalCommand | None,
    repair_package: _TerminalCommand | None,
    center: Callable[[str], Awaitable[HostActionResult]] | None = None,
) -> HostActionResult:
    """Route a reserved Plugin command to the selected workspace binding."""
    if has_attachments:
        return HostActionResult(error_message="/plugins does not accept attachments.")
    provider = session_commands()
    if callable(provider) and any(
        getattr(item, "name", None) == "plugins" for item in provider()
    ):
        return HostActionResult(
            error_message="/plugins conflicts with a selected Session command."
        )

    if center is not None and text in {"/plugins list", "/plugins manage"}:
        return await center(text)
    if text in queries:
        query, render = queries[text]
        result = await _run_terminal_query(query, render, "Plugin preview is unavailable.")
        if text == "/plugins" and center is not None and result.status_message:
            return HostActionResult(status_message=result.status_message + "\nSee /plugins help.")
        return result
    words = text.split()
    from loushang.harness.cli._discovery import ACTIONS

    if center is not None and len(words) >= 2 and words[1] in ACTIONS | {"manage", "rollbacks", "rollback", "help", "info", "versions", "install", "update", "doctor", "inspect"}:
        return await center(text)
    if len(words) == 3 and words[1] == "explain":
        operation_id = words[2]
        if not valid_plugin_terminal_identifier(operation_id):
            return HostActionResult(error_message=_TERMINAL_USAGE)
        from loushang.harness.cli.plugin_explanation import (
            render_plugin_operation_explanation,
        )

        return await _run_terminal_query(
            None if explain is None else partial(explain, operation_id),
            partial(render_plugin_operation_explanation, operation_id=operation_id),
            "Plugin explanation is unavailable.",
        )
    if len(words) == 4 and words[1] == "repair-package":
        command = repair_package
        unavailable = "Package repair is unavailable."
        refused = "Package repair refused: package_repair_unavailable"
    elif len(words) == 3 and words[1] in PLUGIN_DESIRED_ACTIONS | {"repair"}:
        unavailable = "Plugin commands are unavailable."
        refused = "Plugin command failed: plugin_management_unavailable"
    else:
        return HostActionResult(error_message=_TERMINAL_USAGE)
    if command is None:
        return HostActionResult(error_message=unavailable)
    try:
        return await asyncio.to_thread(command, text)
    except Exception:
        return HostActionResult(error_message=refused)


async def _run_terminal_query(
    query: _TerminalQuery | None, render: _TerminalRenderer, unavailable: str
) -> HostActionResult:
    if query is not None:
        try:
            return HostActionResult(status_message=render(await asyncio.to_thread(query)))
        except Exception:
            pass
    return HostActionResult(error_message=unavailable)


class PluginTerminalCommandClient(Protocol):
    @property
    def layout(self) -> object: ...

    def snapshot(
        self, *, correlation_id: str, plugin_ids: tuple[str, ...] = ()
    ) -> dict[str, object]: ...

    def submit_desired(
        self,
        *,
        plugin_id: str,
        action: PluginDesiredActionV1,
        expected_inventory_revision: int,
        operation_id: str,
        correlation_id: str,
    ) -> dict[str, object]: ...

    def repair_own_desired_operation(
        self, operation_id: str, *, correlation_id: str
    ) -> dict[str, object]: ...


def execute_plugin_management_terminal_command(
    workspace: str | Path,
    text: str,
    *,
    open_client: Callable[[str | Path], PluginTerminalCommandClient],
    product_id: str,
) -> HostActionResult:
    """Execute one explicit local command; Product owns every state transition."""

    tokens = text.split()
    if (
        len(tokens) != 3
        or tokens[0] != "/plugins"
        or tokens[1] not in PLUGIN_DESIRED_ACTIONS | {"repair"}
        or not valid_plugin_terminal_identifier(tokens[2])
    ):
        return HostActionResult(error_message=_USAGE)
    action, subject = tokens[1:]
    try:
        client = open_client(workspace)
        if action == "repair":
            return _repair_terminal_operation(client, subject, product_id=product_id)
        return _submit_terminal_operation(client, action, subject, product_id=product_id)
    except Exception as exc:
        code = getattr(exc, "code", None)
        if not is_plugin_terminal_error_code(code):
            code = "plugin_management_unavailable"
        return HostActionResult(error_message=f"Plugin command failed: {code}")


def _submit_terminal_operation(
    client: PluginTerminalCommandClient,
    action: str,
    plugin_id: str,
    *,
    product_id: str,
) -> HostActionResult:
    snapshot = client.snapshot(
        correlation_id=f"{product_id}:tui:plugins:{action}:read",
        plugin_ids=(plugin_id,),
    )
    revisions = snapshot.get("ownerRevisions")
    revision = revisions.get("desiredState") if isinstance(revisions, dict) else None
    installations = snapshot.get("installations")
    if type(revision) is not int or revision < 0 or not isinstance(installations, list):
        raise ValueError("Plugin management snapshot is invalid")
    matches = [
        item
        for item in installations
        if isinstance(item, dict)
        and isinstance(item.get("installationKey"), dict)
        and item["installationKey"].get("pluginId") == plugin_id
    ]
    if len(matches) != 1:
        return HostActionResult(error_message=f"Plugin is not installed: {plugin_id}")
    current = matches[0].get("desiredState")
    if current == desired_state_for_action(action):
        return HostActionResult(status_message=f"Plugin already {current}: {plugin_id}")
    if current not in {"installed_enabled", "installed_disabled"}:
        return HostActionResult(error_message=f"Plugin is not installed: {plugin_id}")
    return submit_observed_desired(client, action, plugin_id, revision, product_id=product_id)


def submit_observed_desired(
    client: PluginTerminalCommandClient, action: str, plugin_id: str, revision: int, *, product_id: str,
    started: Callable[[str], None] | None = None, require_terminal: bool = False,
) -> HostActionResult:
    scope_id = getattr(client.layout, "scope_id", None)
    if not isinstance(scope_id, str) or not scope_id:
        raise ValueError("Plugin management scope is invalid")
    identity = sha256(
        json.dumps(
            {
                "action": action,
                "pluginId": plugin_id,
                "productId": product_id,
                "revision": revision,
                "scopeId": scope_id,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    operation_id = f"tui-plugin-desired:{identity}"
    if started is not None:
        started(operation_id)
    document = client.submit_desired(
        plugin_id=plugin_id,
        action=cast(PluginDesiredActionV1, action),
        expected_inventory_revision=revision,
        operation_id=operation_id,
        correlation_id=f"{product_id}:tui:plugins:{action}:submit",
    )
    return _format_terminal_operation(
        document, operation_id=operation_id, action=action, require_terminal=require_terminal,
    )


def _repair_terminal_operation(
    client: PluginTerminalCommandClient, operation_id: str, *, product_id: str
) -> HostActionResult:
    document = client.repair_own_desired_operation(
        operation_id, correlation_id=f"{product_id}:tui:plugins:repair"
    )
    disposition = document.get("disposition")
    if disposition == "unknown":
        return HostActionResult(status_message=f"Plugin operation unknown: {operation_id}")
    if disposition not in {"already_terminal", "replayed_pending"}:
        raise ValueError("Plugin repair result is invalid")
    result = document.get("result")
    if not isinstance(result, dict):
        raise ValueError("Plugin repair result is invalid")
    outcome = _format_terminal_operation(result, operation_id=operation_id, action="repair")
    if outcome.error_message is not None:
        return outcome
    return HostActionResult(
        status_message=f"Plugin operation {disposition}: {operation_id}; "
        "new Session required to observe changes."
    )


def _format_terminal_operation(
    document: dict[str, object], *, operation_id: str, action: str, require_terminal: bool = False,
) -> HostActionResult:
    event = document.get("operation")
    if not isinstance(event, dict):
        raise ValueError("Plugin operation result is invalid")
    command = event.get("command")
    mutation = command.get("mutation") if isinstance(command, dict) else None
    if not isinstance(mutation, dict) or mutation.get("operationId") != operation_id:
        raise ValueError("Plugin operation changed identity")
    status = event.get("status")
    if status in {"accepted", "running"}:
        if require_terminal:
            return HostActionResult(error_message=f"Pending operation. Check /plugins explain {operation_id}.")
        return HostActionResult(
            status_message=f"Plugin {action} pending: {operation_id}; "
            f"use /plugins repair {operation_id}."
        )
    result = event.get("result")
    if status != "terminal" or not isinstance(result, dict):
        raise ValueError("Plugin operation status is invalid")
    if result.get("disposition") == "succeeded":
        return HostActionResult(
            status_message=f"Plugin {action} succeeded: {operation_id}; "
            "new Session required to observe changes."
        )
    code = result.get("errorCode")
    if (
        result.get("disposition") != "failed"
        or not is_plugin_terminal_error_code(code)
    ):
        raise ValueError("Plugin operation failure is invalid")
    return HostActionResult(
        error_message=f"Plugin {action} failed: {code}; operation {operation_id}"
    )


__all__ = [
    "PluginManagementCliBinding",
    "PluginManagementCliCommandOwnerStrategy",
    "PluginManagementCliProfile",
    "PluginManagementCliReadOwnerStrategy",
    "WorkspacePluginManagementCli",
    "bind_plugin_management_cli_commands",
    "bind_plugin_management_cli_read",
    "execute_plugin_management_terminal_command",
    "is_plugin_terminal_error_code",
    "is_plugin_terminal_string_list",
    "PluginTerminalCommandClient",
    "valid_plugin_terminal_identifier",
]
