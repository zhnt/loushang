"""Transport-neutral exact Desired State commands through the management owner."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import ClassVar, Generic, Literal, Protocol, TypeVar, cast

from loushang.harness.plugin_management.boundary.application import (
    PluginManagementApplicationCommandV1,
    PluginManagementApplicationPorts,
    PluginManagementApplicationResultV1,
    PluginManagementInstallationViewV1,
    PluginManagementQueryV1,
)
from loushang.harness.plugin_management.model.operations import (
    PLUGIN_DESIRED_ACTIONS,
    PluginManagementCommandV1,
    PluginManagementOperationEventV1,
)
from loushang.harness.plugin_management.model.operations import (
    PluginDesiredActionV1 as PluginDesiredActionV1,
)
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.sdk_surface import _restore_module_identities

PluginDesiredRepairDispositionV1 = Literal[
    "unknown", "already_terminal", "replayed_pending"
]


class PluginDesiredCommandRepairError(RuntimeError):
    """A repair request cannot replay the observed operation under this owner."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class PluginDesiredCommandAuthorityV1:
    """Product-owned scope and audit identity; transports cannot choose these."""

    product_id: str
    installation_scope: Literal["process", "tenant", "workspace"]
    scope_id: str
    actor_id: str
    policy_revision: str

    def __post_init__(self) -> None:
        for name in ("product_id", "scope_id", "actor_id", "policy_revision"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(f"Plugin desired command {name} is invalid")
        if self.installation_scope not in {"process", "tenant", "workspace"}:
            raise ValueError("Plugin desired command Installation scope is invalid")


@dataclass(frozen=True, slots=True)
class PluginDesiredCommandRequestV1:
    """One caller-chosen idempotency identity and explicit Desired State CAS."""

    correlation_id: str
    operation_id: str
    plugin_id: str
    action: PluginDesiredActionV1
    expected_inventory_revision: int

    def __post_init__(self) -> None:
        for name in ("correlation_id", "operation_id", "plugin_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(f"Plugin desired command {name} is invalid")
        if self.action not in PLUGIN_DESIRED_ACTIONS:
            raise ValueError("Plugin desired command action is unsupported")
        if (
            type(self.expected_inventory_revision) is not int
            or self.expected_inventory_revision < 0
        ):
            raise ValueError("Plugin desired command inventory revision is invalid")


def submit_plugin_desired_command(
    ports: PluginManagementApplicationPorts,
    authority: PluginDesiredCommandAuthorityV1,
    request: PluginDesiredCommandRequestV1,
) -> PluginManagementApplicationResultV1:
    """Submit exactly one owner command; the journal owns replay and CAS refusal."""

    if not isinstance(ports, PluginManagementApplicationPorts):
        raise TypeError("Plugin management application ports are required")
    if not isinstance(authority, PluginDesiredCommandAuthorityV1):
        raise TypeError("Plugin desired command Product authority is required")
    if not isinstance(request, PluginDesiredCommandRequestV1):
        raise TypeError("Plugin desired command request is required")
    command = PluginManagementCommandV1.for_desired_action(
        request.action,
        operation_id=request.operation_id,
        expected_inventory_revision=request.expected_inventory_revision,
        installation_key=PluginInstallationKeyV1(
            product_id=authority.product_id,
            installation_scope=authority.installation_scope,
            scope_id=authority.scope_id,
            plugin_id=request.plugin_id,
        ),
        actor_id=authority.actor_id,
        policy_revision=authority.policy_revision,
    )
    result = ports.commands.submit(
        PluginManagementApplicationCommandV1(
            correlation_id=request.correlation_id,
            command=command,
        )
    )
    if (
        not isinstance(result, PluginManagementApplicationResultV1)
        or result.correlation_id != request.correlation_id
        or not isinstance(result.operation, PluginManagementOperationEventV1)
        or result.operation.command != command
    ):
        raise RuntimeError("Plugin command owner returned different operation evidence")
    return result


@dataclass(frozen=True, slots=True)
class PluginDesiredRepairResultV1:
    correlation_id: str
    disposition: PluginDesiredRepairDispositionV1
    status_before: Literal["accepted", "running", "terminal"] | None
    result: PluginManagementApplicationResultV1 | None

    def __post_init__(self) -> None:
        if not isinstance(self.correlation_id, str) or not self.correlation_id:
            raise ValueError("Plugin desired repair correlation id is invalid")
        if self.disposition == "unknown":
            if self.status_before is not None or self.result is not None:
                raise ValueError("Unknown Plugin repair cannot carry an operation")
        elif (
            self.disposition not in {"already_terminal", "replayed_pending"}
            or self.result is None
            or self.result.correlation_id != self.correlation_id
            or (
                self.disposition == "already_terminal"
                and self.status_before != "terminal"
            )
            or (
                self.disposition == "replayed_pending"
                and self.status_before not in {"accepted", "running"}
            )
        ):
            raise ValueError("Plugin desired repair evidence is invalid")

    def to_dict(self) -> dict[str, object]:
        return {
            "correlationId": self.correlation_id,
            "disposition": self.disposition,
            "statusBefore": self.status_before,
            "result": None if self.result is None else self.result.to_dict(),
            "resultVersion": 1,
        }


def resume_plugin_desired_operation(
    ports: PluginManagementApplicationPorts,
    authority: PluginDesiredCommandAuthorityV1,
    *,
    operation_id: str,
    correlation_id: str,
) -> PluginDesiredRepairResultV1:
    """Re-submit only this Product's original pending A1 command.

    Reading an unknown or terminal operation is inert. A concurrent owner may
    finish a pending command before replay, so the disposition reports the
    observed pre-submit status rather than claiming this caller performed it.
    """

    if not isinstance(ports, PluginManagementApplicationPorts):
        raise TypeError("Plugin management application ports are required")
    if not isinstance(authority, PluginDesiredCommandAuthorityV1):
        raise TypeError("Plugin desired command Product authority is required")
    for value, name in (
        (operation_id, "operation id"),
        (correlation_id, "correlation id"),
    ):
        if not isinstance(value, str) or not value or value != value.strip():
            raise ValueError(f"Plugin desired repair {name} is invalid")
    observed = ports.commands.operation(
        operation_id, correlation_id=correlation_id
    )
    if observed is None:
        return PluginDesiredRepairResultV1(
            correlation_id=correlation_id,
            disposition="unknown",
            status_before=None,
            result=None,
        )
    if (
        not isinstance(observed, PluginManagementApplicationResultV1)
        or observed.correlation_id != correlation_id
        or not isinstance(observed.operation, PluginManagementOperationEventV1)
    ):
        raise PluginDesiredCommandRepairError(
            "Plugin desired repair operation evidence is incompatible",
            code="plugin_management_repair_evidence_invalid",
        )
    event = observed.operation
    command = event.command
    mutation = command.mutation
    key = mutation.installation_key
    if (
        command.action not in PLUGIN_DESIRED_ACTIONS
        or mutation.package_revision is not None
    ):
        raise PluginDesiredCommandRepairError(
            "Plugin desired repair does not own this operation kind",
            code="plugin_management_repair_unsupported_operation",
        )
    if (
        mutation.operation_id != operation_id
        or mutation.idempotency_key != operation_id
        or key.product_id != authority.product_id
        or key.installation_scope != authority.installation_scope
        or key.scope_id != authority.scope_id
        or mutation.actor_id != authority.actor_id
        or mutation.policy_revision != authority.policy_revision
    ):
        raise PluginDesiredCommandRepairError(
            "Plugin desired repair operation belongs to another authority",
            code="plugin_management_repair_foreign_operation",
        )
    if event.status == "terminal":
        return PluginDesiredRepairResultV1(
            correlation_id=correlation_id,
            disposition="already_terminal",
            status_before="terminal",
            result=observed,
        )
    replayed = submit_plugin_desired_command(
        ports,
        authority,
        PluginDesiredCommandRequestV1(
            correlation_id=correlation_id,
            operation_id=operation_id,
            plugin_id=key.plugin_id,
            action=cast(PluginDesiredActionV1, command.action),
            expected_inventory_revision=mutation.expected_inventory_revision,
        ),
    )
    if replayed.operation.status != "terminal":
        raise RuntimeError("Plugin desired repair did not settle the operation")
    return PluginDesiredRepairResultV1(
        correlation_id=correlation_id,
        disposition="replayed_pending",
        status_before=event.status,
        result=replayed,
    )


class _PluginDesiredCommandRoute(ABC):
    """Open the original command owner before building or replaying an intent."""

    __slots__ = ()

    @abstractmethod
    def _ports(self) -> PluginManagementApplicationPorts: ...

    @abstractmethod
    def _authority(self) -> PluginDesiredCommandAuthorityV1: ...

    def _submit_desired_result(
        self, request: Callable[[], PluginDesiredCommandRequestV1],
    ) -> PluginManagementApplicationResultV1:
        return submit_plugin_desired_command(self._ports(), self._authority(), request())

    def _repair_desired_result(
        self, operation_id: str, *, correlation_id: str,
    ) -> PluginDesiredRepairResultV1:
        return resume_plugin_desired_operation(
            self._ports(), self._authority(), operation_id=operation_id,
            correlation_id=correlation_id,
        )

    def _desired_operation_result(
        self, operation_id: str, *, correlation_id: str,
    ) -> PluginManagementApplicationResultV1 | None:
        return self._ports().commands.operation(operation_id, correlation_id=correlation_id)


class _DesiredWorkspaceLayout(Protocol):
    @property
    def scope_id(self) -> str: ...


class _LocalDesiredCommandOwner(Protocol):
    @property
    def workspace(self) -> Path: ...

    @property
    def workspace_identity(self) -> tuple[int, int]: ...

    @property
    def layout(self) -> _DesiredWorkspaceLayout: ...

    def _ports(self) -> PluginManagementApplicationPorts: ...


_LocalDesiredOwnerT = TypeVar("_LocalDesiredOwnerT", bound=_LocalDesiredCommandOwner)


@dataclass(frozen=True, slots=True)
class WorkspacePluginDesiredRpcClient(
    _PluginDesiredCommandRoute, Generic[_LocalDesiredOwnerT],
):
    """Use the same fenced workspace owner with a distinct RPC authority."""

    local: _LocalDesiredOwnerT
    product_id: str
    actor_id: str
    policy_revision: str

    @classmethod
    def bind_workspace_opener(
        cls,
        open_local: Callable[[Path], _LocalDesiredOwnerT],
        *,
        product_id: str,
        actor_id: str,
        policy_revision: str,
    ) -> Callable[[Path], WorkspacePluginDesiredRpcClient[_LocalDesiredOwnerT]]:
        def open_workspace(workspace: Path) -> WorkspacePluginDesiredRpcClient[_LocalDesiredOwnerT]:
            return cls(open_local(workspace), product_id, actor_id, policy_revision)

        return open_workspace

    @property
    def installation_scope(self) -> Literal["workspace"]:
        return "workspace"

    @property
    def scope_id(self) -> str:
        return self.local.layout.scope_id

    def submit_desired(
        self, request: PluginDesiredCommandRequestV1,
    ) -> PluginManagementApplicationResultV1:
        return self._submit_desired_result(lambda: request)

    repair = _PluginDesiredCommandRoute._repair_desired_result
    operation = _PluginDesiredCommandRoute._desired_operation_result

    def _ports(self) -> PluginManagementApplicationPorts:
        return self.local._ports()

    def _authority(self) -> PluginDesiredCommandAuthorityV1:
        return PluginDesiredCommandAuthorityV1(
            product_id=self.product_id,
            installation_scope="workspace",
            scope_id=self.scope_id,
            actor_id=self.actor_id,
            policy_revision=self.policy_revision,
        )


class _PluginDesiredCommandClient(_PluginDesiredCommandRoute):
    """Query and act through the existing Desired State owner of one scope."""

    __slots__ = ()
    _product_id: ClassVar[str]
    _product_label: ClassVar[str]
    _installation_scope: ClassVar[Literal["process", "tenant", "workspace"]]

    @property
    @abstractmethod
    def _scope_id(self) -> str: ...

    def snapshot(
        self, *, correlation_id: str, plugin_ids: tuple[str, ...] = ()
    ) -> dict[str, object]:
        ports = self._ports()
        return ports.queries.snapshot(
            PluginManagementQueryV1(
                correlation_id=correlation_id,
                product_id=self._product_id,
                installation_scope=self._installation_scope,
                scope_id=self._scope_id,
                plugin_ids=tuple(sorted(set(plugin_ids))),
            )
        ).to_dict()

    def submit_desired(
        self,
        *,
        plugin_id: str,
        action: PluginDesiredActionV1,
        expected_inventory_revision: int,
        operation_id: str,
        correlation_id: str,
    ) -> dict[str, object]:
        return self._submit_desired_result(
            lambda: PluginDesiredCommandRequestV1(
                correlation_id=correlation_id,
                operation_id=operation_id,
                plugin_id=plugin_id,
                action=action,
                expected_inventory_revision=expected_inventory_revision,
            ),
        ).to_dict()

    def repair_own_desired_operation(
        self, operation_id: str, *, correlation_id: str
    ) -> dict[str, object]:
        """Settle only a pending command originally issued by this SDK owner."""

        return self._repair_desired_result(
            operation_id, correlation_id=correlation_id,
        ).to_dict()

    def operation(
        self, operation_id: str, *, correlation_id: str
    ) -> dict[str, object] | None:
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ValueError(f"{self._product_label} management operation id is invalid")
        if not isinstance(correlation_id, str) or not correlation_id.strip():
            raise ValueError(f"{self._product_label} management correlation id is invalid")
        result = self._desired_operation_result(
            operation_id, correlation_id=correlation_id
        )
        return None if result is None else result.to_dict()


@dataclass(slots=True)
class PluginPackageRemovalAttempt:
    """Retain the command identity for read-only failure observation."""

    operation_id: str | None = None
    pending: bool = False


def remove_installed_plugin_package(
    ports: PluginManagementApplicationPorts,
    attempt: PluginPackageRemovalAttempt,
    *,
    query: PluginManagementQueryV1,
    correlation_id: str,
    actor_id: str,
    policy_revision: str,
    max_attempts: int,
    operation_id_for_revision: Callable[[int], str],
) -> PluginManagementInstallationViewV1 | None:
    """Submit exact Desired State removal and retry a stale inventory CAS."""
    plugin_id, = query.plugin_ids
    for _ in range(max_attempts):
        projection = ports.queries.snapshot(query)
        if len(projection.installations) != 1:
            raise ValueError(f"Product Plugin Installation is unavailable: {plugin_id}")
        view = projection.installations[0]
        if view.selected_package_revision is None or view.desired_state not in {
            "installed_disabled",
            "installed_enabled",
        }:
            raise ValueError(f"Product Plugin is not installed: {plugin_id}")
        revision = projection.owner_revisions.desired_state
        operation_id = operation_id_for_revision(revision)
        attempt.operation_id = operation_id
        result = ports.commands.submit(
            PluginManagementApplicationCommandV1(
                correlation_id=correlation_id,
                command=PluginManagementCommandV1.for_desired_action(
                    "remove",
                    operation_id=operation_id,
                    expected_inventory_revision=revision,
                    installation_key=view.installation_key,
                    actor_id=actor_id,
                    policy_revision=policy_revision,
                ),
            )
        )
        operation = result.operation
        if not isinstance(operation, PluginManagementOperationEventV1):
            raise RuntimeError("Product uninstall returned incompatible evidence")
        terminal = operation.result
        if terminal is not None and terminal.disposition == "succeeded":
            after = ports.queries.snapshot(
                replace(query, correlation_id=f"{correlation_id}:after")
            )
            return after.installations[0] if len(after.installations) == 1 else None
        error_code = (
            "plugin_management_operation_incomplete"
            if terminal is None or terminal.error_code is None
            else terminal.error_code
        )
        attempt.pending = terminal is None
        if error_code != "plugin_inventory_revision_conflict":
            raise RuntimeError(f"Product uninstall failed: {error_code}")
    raise RuntimeError("Product uninstall could not linearize")


__all__ = [
    "PluginDesiredActionV1",
    "PluginDesiredCommandAuthorityV1",
    "PluginDesiredCommandRepairError",
    "PluginDesiredCommandRequestV1",
    "PluginDesiredRepairDispositionV1",
    "PluginDesiredRepairResultV1",
    "resume_plugin_desired_operation",
    "submit_plugin_desired_command",
]


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.desired_command"
)
