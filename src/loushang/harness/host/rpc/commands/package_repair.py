"""Optional Product-scoped Package repair command for the JSONL RPC host."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generic, Protocol, TypeVar, cast

from loushang.harness.host.rpc.arguments import request_exact_string
from loushang.harness.host.rpc.output import RpcOutput
from loushang.harness.host.rpc.routing import LegacyRpcHandler, _WorkspacePin
from loushang.harness.resources.packages.product_contract import (
    PACKAGE_REPAIR_ACTIONS_V1,
    PACKAGE_REPAIR_INSPECTIONS_V1,
    PackageRepairActionV1,
    PackageRepairResultPort,
    is_package_operator_code,
    package_operator_error_code,
    package_repair_result_document,
)

_COMMAND = "repair_plugin_package_v1"
_SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,255}\Z")
_ACTIONS = frozenset(PACKAGE_REPAIR_ACTIONS_V1)


class PackageRepairRpcResultPort(PackageRepairResultPort, Protocol):
    """Package repair evidence supplied by a Product RPC binding."""


class PackageRepairRpcClientPort(Protocol):
    @property
    def product_id(self) -> str: ...

    @property
    def scope_id(self) -> str: ...

    async def perform(
        self, action: str, operation_id: str
    ) -> PackageRepairRpcResultPort: ...


_LocalRepairResultCo = TypeVar(
    "_LocalRepairResultCo", bound=PackageRepairRpcResultPort, covariant=True,
)


class _PackageRepairWorkspaceLayout(Protocol):
    @property
    def scope_id(self) -> str: ...


class _LocalPackageRepairClient(_WorkspacePin, Protocol[_LocalRepairResultCo]):
    @property
    def layout(self) -> _PackageRepairWorkspaceLayout: ...

    async def aperform(
        self, action: PackageRepairActionV1, operation_id: str,
    ) -> _LocalRepairResultCo: ...


@dataclass(frozen=True, slots=True)
class PackageRepairRpcClientBinding(Generic[_LocalRepairResultCo]):
    """Expose only a bound local repair client's Product and workspace scope."""

    local: _LocalPackageRepairClient[_LocalRepairResultCo]
    product_id: str

    @classmethod
    def bind_workspace_opener(
        cls,
        open_local: Callable[[Path], _LocalPackageRepairClient[_LocalRepairResultCo]],
        *,
        product_id: str,
    ) -> Callable[[Path], PackageRepairRpcClientBinding[_LocalRepairResultCo]]:
        def open_workspace(workspace: Path) -> PackageRepairRpcClientBinding[_LocalRepairResultCo]:
            return cls(open_local(workspace), product_id)

        return open_workspace

    @property
    def scope_id(self) -> str:
        return self.local.layout.scope_id

    async def perform(self, action: str, operation_id: str) -> _LocalRepairResultCo:
        return await self.local.aperform(cast(PackageRepairActionV1, action), operation_id)


class RpcPackageRepairCommands:
    """Expose explicit A2 actions only when a Product supplies the client."""

    def __init__(
        self,
        *,
        get_cwd: Callable[[], str],
        bind_client: Callable[[str], PackageRepairRpcClientPort],
        output: RpcOutput,
    ) -> None:
        self._get_cwd = get_cwd
        self._bind_client = bind_client
        self._output = output

    def bindings(self) -> tuple[tuple[str, LegacyRpcHandler], ...]:
        return ((_COMMAND, self.repair_plugin_package),)

    async def repair_plugin_package(
        self, command_id: str | None, payload: dict[str, Any]
    ) -> None:
        correlation = request_exact_string(payload.get("correlationId", command_id))
        product_id = request_exact_string(payload.get("productId"))
        scope_id = request_exact_string(payload.get("scopeId"))
        operation_id = request_exact_string(payload.get("operationId"))
        action = payload.get("action")
        if (
            correlation is None
            or product_id is None
            or scope_id is None
            or operation_id is None
            or not isinstance(action, str)
            or action not in _ACTIONS
        ):
            self._error(command_id, "invalid_request")
            return
        try:
            cwd = self._get_cwd()
            if not isinstance(cwd, str) or not cwd:
                raise ValueError("Package repair has no current workspace")
            client = self._bind_client(cwd)
            if client.product_id != product_id or client.scope_id != scope_id:
                self._error(command_id, "package_repair_scope_mismatch")
                return
            result = await client.perform(cast(str, action), operation_id)
            document = _safe_result(
                result, action=cast(str, action), operation_id=operation_id
            )
        except Exception as exc:
            self._error(command_id, package_operator_error_code(
                exc, fallback="package_repair_unavailable",
            ))
            return
        self._output.success(
            command=_COMMAND,
            request_id=command_id,
            data={"correlationId": correlation, **document},
        )

    def _error(self, command_id: str | None, code: str) -> None:
        self._output.error(
            command=_COMMAND, request_id=command_id, error=code, code=code
        )


def _safe_result(
    result: PackageRepairRpcResultPort, *, action: str, operation_id: str
) -> dict[str, object]:
    if (
        result.operation_id != operation_id
        or not is_package_operator_code(result.phase)
    ):
        raise ValueError("Package repair result changed identity")
    if action in PACKAGE_REPAIR_INSPECTIONS_V1:
        if (
            result.phase
            != (
                "transaction_pinned" if action == "inspect-staging" else "set_published"
            )
            or (action == "inspect-published" and result.missing_node_ids != ())
            or not isinstance(result.checkpoint_id, str)
            or _SAFE_ID.fullmatch(result.checkpoint_id) is None
            or type(result.staged_node_count) is not int
            or result.staged_node_count < 0
            or type(result.missing_node_ids) is not tuple
            or any(
                not isinstance(node, str) or _SAFE_ID.fullmatch(node) is None
                for node in result.missing_node_ids
            )
            or result.disposition is not None
        ):
            raise ValueError("Package repair inspection result is invalid")
        return package_repair_result_document(
            result, operation_id=operation_id, inspection=True
        )
    exact_handoff = action == "repair-handoff"
    if exact_handoff:
        if (
            result.phase != "committed"
            or result.decision_id is not None
            or result.staged_node_count is not None
            or result.disposition not in {"committed", "aborted"}
            or (result.disposition == "committed" and result.failure_code is not None)
            or (
                result.disposition == "aborted"
                and result.failure_code != "package_handoff_aborted"
            )
        ):
            raise ValueError("Exact Package handoff result is invalid")
    elif (
        result.staged_node_count is not None
        or not is_package_operator_code(result.disposition)
        or not isinstance(result.decision_id, str)
        or _SAFE_ID.fullmatch(result.decision_id) is None
        or (
            result.failure_code is not None
            and not is_package_operator_code(result.failure_code)
        )
    ):
        raise ValueError("Package repair mutation result is invalid")
    document = package_repair_result_document(
        result, operation_id=operation_id, inspection=False, exact_handoff=exact_handoff
    )
    return {"operationId": operation_id, "phase": document["phase"], **document}


__all__ = [
    "PackageRepairRpcClientPort",
    "PackageRepairRpcResultPort",
    "RpcPackageRepairCommands",
]
