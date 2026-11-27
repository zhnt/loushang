"""Transport bindings and terminal commands for Plugin management."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    Literal,
    Protocol,
    TextIO,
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
from loushang.harness.plugin_management.desired_command import PluginDesiredActionV1
from loushang.harness.plugin_management.operations import (
    PLUGIN_DESIRED_ACTIONS,
    desired_state_for_action,
)
from loushang.harness.plugin_management.read_binding import (
    empty_management_read_ports,
    read_only_management_ports,
)
from loushang.harness.workspace.paths import resolve_workspace_directory_identity


class _StandalonePluginArgs(Protocol):
    @property
    def cwd(self) -> str | None: ...
    @property
    def discover_local_plugins(self) -> bool: ...
    @property
    def explain_plugin_operation(self) -> str | None: ...
    @property
    def repair_plugin_desired_operation(self) -> str | None: ...


class _PluginWorkspaceClient(Protocol):
    def assert_workspace_current(self) -> None: ...


_PluginArgsT = TypeVar("_PluginArgsT", bound=_StandalonePluginArgs)
_PluginClientT = TypeVar("_PluginClientT", bound=_PluginWorkspaceClient)


def run_standalone_plugin_management(
    args: _PluginArgsT,
    *,
    cwd: str | Path | None,
    stdout: TextIO | None,
    stderr: TextIO,
    open_client: Callable[..., _PluginClientT],
    workspace_unavailable: str,
    client_error: type[Exception],
    render_blocked_discovery: Callable[[_PluginArgsT, str], str],
    discover: Callable[..., int],
    explain: Callable[..., int],
    repair: Callable[..., int],
    preview: Callable[..., int],
) -> int:
    """Resolve and bind the original workspace before dispatching an operator command."""
    try:
        root, identity = resolve_workspace_directory_identity(
            cwd or args.cwd or Path.cwd(),
            unavailable=lambda: ValueError(workspace_unavailable),
        )
        client = open_client(root, expected_workspace_identity=identity)
    except (OSError, RuntimeError, ValueError) as error:
        if isinstance(error, client_error):
            code = getattr(error, "code")
        elif args.discover_local_plugins:
            code = "local_discovery_workspace_unavailable"
        elif args.repair_plugin_desired_operation is not None:
            code = "plugin_repair_workspace_unavailable"
        elif args.explain_plugin_operation is not None:
            code = "plugin_explanation_workspace_unavailable"
        else:
            code = "plugin_preview_workspace_unavailable"
        if args.discover_local_plugins:
            (stdout or sys.stdout).write(render_blocked_discovery(args, code))
        else:
            stderr.write(f"Error: {code}\n")
        return 1

    if args.repair_plugin_desired_operation is not None:
        workspace_operation = repair
    elif args.discover_local_plugins:
        return discover(args, client=client, stdout=stdout or sys.stdout, stderr=stderr)
    elif args.explain_plugin_operation is not None:
        return explain(args, client=client, stdout=stdout or sys.stdout, stderr=stderr)
    else:
        workspace_operation = preview
    return workspace_operation(
        args,
        project_root=root,
        workspace_guard=client.assert_workspace_current,
        stdout=stdout or sys.stdout,
        stderr=stderr,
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


@runtime_checkable
class PluginManagementCliCommandOwnerStrategy(Protocol):
    """Owner commands and Product-owned legacy startup cleanup."""

    def fenced_product_exists(self) -> bool: ...

    def open_fenced_ports(self) -> PluginManagementApplicationPorts: ...

    def acquire_legacy_startup(self) -> Callable[[], None] | None: ...

    def open_legacy_ports(self) -> PluginManagementApplicationPorts: ...

    def bind_legacy_compatibility(self) -> Callable[[], None] | None: ...


def bind_plugin_management_cli_commands(
    profile: PluginManagementCliProfile,
    owner: PluginManagementCliCommandOwnerStrategy,
) -> PluginManagementCliBinding:
    """Open one command owner; roll back a Product startup claim on failure."""

    if profile is None or not isinstance(profile, PluginManagementCliProfile):
        raise TypeError("Plugin management command Product profile is required")
    if not isinstance(owner, PluginManagementCliCommandOwnerStrategy):
        raise TypeError("Plugin management command owner strategy is required")
    if owner.fenced_product_exists():
        return profile.bind(owner.open_fenced_ports(), fresh_product=True)
    release_on_failure = owner.acquire_legacy_startup()
    try:
        ports = owner.open_legacy_ports()
        publish = owner.bind_legacy_compatibility()
        if publish is not None:
            publish()
        return profile.bind(ports, publish_compatibility=publish)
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


async def dispatch_plugin_terminal_command(
    text: str,
    *,
    has_attachments: bool,
    session_commands: Callable[[], object],
    queries: Mapping[str, tuple[_TerminalQuery | None, _TerminalRenderer]],
    explain: Callable[[str], dict[str, object]] | None,
    command: _TerminalCommand | None,
    repair_package: _TerminalCommand | None,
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

    if text in queries:
        query, render = queries[text]
        return await _run_terminal_query(query, render, "Plugin preview is unavailable.")
    words = text.split()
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
    document = client.submit_desired(
        plugin_id=plugin_id,
        action=cast(PluginDesiredActionV1, action),
        expected_inventory_revision=revision,
        operation_id=operation_id,
        correlation_id=f"{product_id}:tui:plugins:{action}:submit",
    )
    return _format_terminal_operation(document, operation_id=operation_id, action=action)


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
    document: dict[str, object], *, operation_id: str, action: str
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
    "bind_plugin_management_cli_commands",
    "bind_plugin_management_cli_read",
    "execute_plugin_management_terminal_command",
    "is_plugin_terminal_error_code",
    "is_plugin_terminal_string_list",
    "PluginTerminalCommandClient",
    "run_standalone_plugin_management",
    "valid_plugin_terminal_identifier",
]
