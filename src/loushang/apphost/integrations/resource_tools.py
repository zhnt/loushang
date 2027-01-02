"""Agent access to files explicitly submitted to the current Session."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol, cast

from loushang.agent.types import AgentToolResult
from loushang.ai.types import TextPart, ToolCall
from loushang.appserver.protocol import AppServiceError
from loushang.harness.authorization import (
    EffectiveExecutionProfile,
    constrain_execution_profile,
)
from loushang.harness.capabilities.tools import ToolSelection
from loushang.harness.effects import FilesystemEffect, ProcessEffect
from loushang.harness.policy import (
    CommandPolicySubject,
    PathPolicySubject,
    PolicyDecision,
    PolicyEvaluator,
    PolicyEvaluatorChain,
    PolicySubject,
    ToolPolicySubject,
    evaluate_policy,
)
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.tools.execution import (
    AuthorizedExecution,
    AuthorizedToolAction,
    AuthorizedToolContext,
    CallableToolActionAdapter,
    DirectExecution,
    DirectToolContext,
    PreparedToolAction,
    ToolCallContext,
)
from loushang.harness.tools.workspace.factory import (
    ToolName,
    ToolsOptions,
    create_tool_definition,
)
from loushang.harness.workspace.operations import (
    ScopedWorkspaceOperations,
    ToolOperations,
)

from ._resource_client_reference import ClientDirectoryOffline
from .resource_access import HostedResourceAccess

if TYPE_CHECKING:
    from loushang.harness.session.bootstrap_utils import NoToolsMode
    from loushang.harness.workspace.hosted import HostedWorkspace

SESSION_FILES = "session_files"


def session_files_tool(get_access: Callable[[], HostedResourceAccess]) -> ToolDefinition:
    async def handle(call: ToolCall, context: DirectToolContext) -> AgentToolResult[None]:
        arguments = call.arguments
        action = arguments.get("action")
        access = get_access()
        try:
            if action == "list":
                text = json.dumps([
                    {"id": item.id, "name": item.name, "sizeBytes": item.size_bytes,
                     "kind": item.kind, "source": item.source}
                    for item in access.associated(kind="file")
                ], ensure_ascii=False)
            elif action == "read" and isinstance(arguments.get("id"), str):
                text = json.dumps(
                    access.read_text(arguments["id"], offset=arguments.get("offset", 0)),
                    ensure_ascii=False,
                )
            elif action in {"client_list", "client_read"} and isinstance(arguments.get("id"), str):
                text = json.dumps(await access.read_client_directory(
                    arguments["id"], "list" if action == "client_list" else "read",
                    arguments.get("path", "."), arguments.get("offset", 0),
                ), ensure_ascii=False)
            else:
                text = "Select list or a read operation with a Session resource ID."
        except ClientDirectoryOffline:
            text = "The client directory is offline. Reconnect the desktop to this session and retry."
        except (AppServiceError, OSError, ValueError):
            text = "The selected Session file is unavailable."
        return AgentToolResult([TextPart(type="text", text=text)], None)

    return ToolDefinition(
        name=SESSION_FILES,
        label="Session files",
        description="List Session resources, read managed UTF-8 files, and list/read client directories by ID. Use resource_ tools for Host references.",
        parameters={
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "read", "client_list", "client_read"]},
                "id": {"type": "string", "description": "File ID returned by list."},
                "path": {"type": "string", "description": "Relative path in the client directory. '.' selects the root."},
                "offset": {"type": "integer", "minimum": 0, "description": "Use nextOffset to read the next page."},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
        execution=DirectExecution(handle),
    )


HOST_RESOURCE_TOOLS: tuple[ToolName, ...] = ("read", "ls", "find", "grep", "edit", "write")
_HOST_TOOL_PREFIX = "resource_"


def original_workspace_tool(name: str) -> str:
    operation = name.removeprefix(_HOST_TOOL_PREFIX)
    return operation if operation in HOST_RESOURCE_TOOLS else name


@dataclass(frozen=True)
class AttachedWorkspacePolicy:
    """Keep extra approval for attachments outside the ordinary project scope."""

    policy: PolicyEvaluator | None
    workspace: HostedWorkspace

    def _project_action(self, subject: ToolPolicySubject) -> bool:
        """Defer standard project actions to the same policy and sandbox as the TUI."""
        root = self.workspace.current_default()
        if root is None or not subject.effects:
            return False
        if subject.tool_name in {"bash", "shell"}:
            # A process can reach every sandbox root, regardless of its initial cwd.
            return (
                self.workspace.roots == (root,) and subject.cwd is not None
                and Path(subject.cwd).resolve().is_relative_to(root)
                and subject.command is not None
                and all(isinstance(effect, ProcessEffect) for effect in subject.effects)
            )
        return (
            subject.tool_name in HOST_RESOURCE_TOOLS and subject.command is None
            and all(
                isinstance(effect, FilesystemEffect)
                and effect.operation in {"read", "write"}
                and all(Path(path).resolve().is_relative_to(root) for path in effect.paths)
                for effect in subject.effects
            )
        )

    async def evaluate(self, subject: PolicySubject, /) -> PolicyDecision | None:
        previous = await evaluate_policy(self.policy, subject) if self.policy is not None else None
        if previous is not None and previous.disposition != "allow":
            return previous
        if isinstance(subject, ToolPolicySubject) and self._project_action(subject):
            return previous
        if isinstance(subject, (PathPolicySubject, CommandPolicySubject)) or (
            isinstance(subject, ToolPolicySubject) and (
                subject.paths or subject.command is not None or
                any(isinstance(effect, (FilesystemEffect, ProcessEffect)) for effect in subject.effects)
            )
        ):
            return PolicyDecision.ask(
                "Allow this operation on an attached Workspace directory?",
                code="workspace.resource_approval",
            )
        return previous


@dataclass(frozen=True)
class HostReferencePolicy:
    policy: PolicyEvaluator

    @classmethod
    def bind_workspace(
        cls, policy: PolicyEvaluator | None, attached: PolicyEvaluator | None,
    ) -> HostReferencePolicy | None:
        """Apply the attached workspace ceiling before resolving Host aliases."""
        if attached is not None:
            evaluators = (attached,) if policy is None else (attached, policy)
            return cls(PolicyEvaluatorChain(evaluators, strategy="most_restrictive"))
        return cls(policy) if policy is not None else None

    async def evaluate(self, subject: PolicySubject, /) -> PolicyDecision | None:
        result = await evaluate_policy(self.policy, subject)
        if not isinstance(subject, ToolPolicySubject) or (result and result.disposition == "deny"):
            return result
        original = original_workspace_tool(subject.tool_name)
        if original == subject.tool_name:
            return result
        original_result = await evaluate_policy(self.policy, replace(subject, tool_name=original))
        if original_result and original_result.disposition in {"deny", "ask"}:
            return original_result
        return result or original_result


def hosted_tool_selected(name: str, active: list[str] | None, allowed: list[str] | None) -> bool:
    return (active is None or name in active) and (allowed is None or name in allowed)


class WorkspaceToolRoots(Protocol):
    """Initial roots select tools. Execution still checks the current workspace."""

    @property
    def roots(self) -> tuple[Path, ...]: ...


def workspace_tools_available(workspace: WorkspaceToolRoots | None) -> bool:
    return workspace is None or bool(workspace.roots)


def hosted_resource_tools(
    get_access: Callable[[], HostedResourceAccess], *, host_paths: bool
) -> list[ToolDefinition]:
    tools = [session_files_tool(get_access)]
    if host_paths:
        tools.extend(_host_reference_tool(operation, get_access) for operation in HOST_RESOURCE_TOOLS)
    return tools


def bind_hosted_session_tools(
    access: HostedResourceAccess,
    tools: list[ToolDefinition] | None,
    *,
    workspace: WorkspaceToolRoots | None,
    resource_tools: bool,
    allowed: list[str] | None = None,
) -> tuple[list[ToolDefinition] | None, NoToolsMode | None, list[str] | ToolSelection]:
    """Apply one tool selection to a newly opened or resumed hosted Session."""
    workspace_tools = workspace_tools_available(workspace)
    if resource_tools:
        tools = [
            *(tools or ()),
            *hosted_resource_tools(lambda: access, host_paths=workspace_tools),
        ]
    allowed_names = ToolSelection.ALL if allowed is None else allowed
    if workspace_tools:
        return tools, None, allowed_names
    if resource_tools:
        return tools, "builtin", [SESSION_FILES]
    return tools, "all", allowed_names


def _host_reference_tool(
    operation: ToolName, get_access: Callable[[], HostedResourceAccess],
) -> ToolDefinition:
    # Keep file enumeration inside the admitted operations, including find/grep.
    base = create_tool_definition(operation, options=ToolsOptions(external_tool_policy="never"))
    execution = base.execution
    assert isinstance(execution, AuthorizedExecution)
    binding_key = base.operation_binding_key
    assert binding_key is not None
    name = _HOST_TOOL_PREFIX + operation
    writes = operation in {"write", "edit"}

    def prepare(call: ToolCall, context: ToolCallContext) -> PreparedToolAction:
        args = dict(call.arguments)
        resource_id = args.pop("resourceId")
        relative = args.get("path") or "."
        if not isinstance(resource_id, str) or not isinstance(relative, str):
            raise ValueError("Select a Session resource ID and relative path")
        ref, target = get_access().resolve_host(resource_id, relative)
        if ref.kind == "file" and operation != "read":
            raise ValueError("This operation requires a directory resource")
        args["path"] = str(target)
        action = execution.action_adapter.prepare(replace(call, arguments=args), context)
        return replace(
            action,
            execution_arguments={**args, "resourceId": resource_id, "relative": relative},
            authorization_arguments={**action.authorization_arguments, "resourceId": resource_id},
        )

    async def execute(
        action: AuthorizedToolAction, context: AuthorizedToolContext,
    ) -> AgentToolResult[Any]:
        args = dict(action.execution_arguments)
        resource_id = args.pop("resourceId")
        relative = args.pop("relative")
        access = get_access()
        ref, target = access.resolve_host(resource_id, relative)
        binding = context.operation_bindings.get(binding_key)
        if str(target) != args["path"] or action.execution_profile is None or binding is None:
            raise PermissionError("Session resource authority changed")
        profile = action.execution_profile
        bounds = EffectiveExecutionProfile(
            readable_roots=(ref.path,),
            writable_roots=(ref.path,) if writes else (),
        )

        def current() -> EffectiveExecutionProfile:
            access.resolve_host(resource_id, relative)
            return constrain_execution_profile(profile, bounds)

        operations = ScopedWorkspaceOperations(
            ref.path, cast(ToolOperations, binding), current(), current
        )
        return await execution.handler(
            replace(action, execution_arguments=args),
            replace(context, operation_bindings={binding_key: operations}),
        )

    schema = dict(base.parameters)
    fields = dict(schema["properties"])
    fields["resourceId"] = {"type": "string", "description": "Host resource ID returned by session_files."}
    if "path" in fields:
        fields["path"] = {"type": "string", "description": "Relative path inside the directory. Use '.' for the root or an individual file."}
    schema["properties"] = fields
    schema["required"] = ["resourceId", *schema.get("required", [])]
    return ToolDefinition(
        name=name,
        label=f"Session resource · {base.label}",
        description=f"{base.description} Use a Host reference ID and a relative path.",
        parameters=schema,
        execution=AuthorizedExecution(CallableToolActionAdapter(prepare), execute),
        execution_mode=base.execution_mode,
        operation_binding_key=binding_key,
    )
