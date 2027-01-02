"""Project and invoke hosted Session commands through the existing Execution guard."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from typing import TYPE_CHECKING, Any, Generic, Literal, Protocol, TypeVar, cast

from loushang.ai.model import normalize_model_selection
from loushang.ai.model.selection import is_usable_model_selection
from loushang.appserver.execution.session_commands import (
    SessionCommandCatalogV1,
    SessionCommandChoiceV1,
    SessionCommandInvocationV1,
    SessionCommandResultV1,
)
from loushang.appserver.protocol import AppErrorCodeV1, AppServiceError
from loushang.appservice.execution_contract import ExecutionOutcomeV1, ExecutionStatusV1
from loushang.appservice.execution_guard import ExecutionControlV1
from loushang.harness.commands import (
    CommandCatalog,
    CommandDescriptor,
    complete_slash_commands,
    normalize_command_name,
)
from loushang.harness.session import CommandExecutionResult
from loushang.harness.session.commands.catalog import STANDARD_SESSION_COMMANDS
from loushang.harness.session.commands.execution import language_server_command_mutates
from loushang.harness.transcript.maintenance import CompactionAborted, NothingToCompact

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession


SessionT = TypeVar("SessionT", bound="AgentProductSession", covariant=True)

# The owning command pack declares which operations can use this execution
# path. Lifecycle and local commands keep their existing entry points.
_HOSTED = {
    definition.name: definition.hosted
    for definition in STANDARD_SESSION_COMMANDS
    if definition.hosted
}


_PENDING_TOOLS: CommandDescriptor[Any] = CommandDescriptor(
    "tools", "Inspect currently registered tools (read only)", "builtin",
)

QUEUE_CONTROL = SessionCommandChoiceV1(
    "queue", "Inspect or withdraw pending user input", "command-control-v1",
    (), "[take VERSION [NONCE] | receipt VERSION NONCE]", "requires_command_control_v1",
)


def history_catalog(prefix: str, *, restore: bool = False) -> SessionCommandCatalogV1:
    """History reads stay inert. Only opted-in products can explicitly restore."""
    if prefix == "/jobs":
        return SessionCommandCatalogV1((SessionCommandChoiceV1(
            "jobs", "Observe workspace commands", "command-control-v1",
            (), "", "requires_command_control_v1",
        ),))
    choices = [
        SessionCommandChoiceV1("session", "Show session info", "builtin", (), "", None, True),
        SessionCommandChoiceV1("tree", "View session history", "builtin", (), "", None, True),
    ]
    if restore:
        choices.append(SessionCommandChoiceV1("restore", "Restore session controls", "builtin", (), "", None))
    choices.extend(
        SessionCommandChoiceV1(name, "", "builtin", (), "", "requires_live_session")
        for name in ("rename", "compact", "extensions", "tools", "lsp", "shell", "shell-context",
                     "btw", "branch", "fork", "clone", "import", "export")
    )
    return SessionCommandCatalogV1(tuple(choices))


def _text(value: str, size: int) -> str:
    return (
        value.replace("\x00", "")
        .encode("utf-8")[:size]
        .decode("utf-8", errors="ignore")
    )


_ExclusiveAction = Callable[[Callable[[], None]], Awaitable[dict[str, object]]]


class HostedSessionCommands(Generic[SessionT]):
    def __init__(self, session: SessionT) -> None:
        self._session = session

    def _catalog(self) -> CommandCatalog:
        return CommandCatalog(
            item
            for item in self._session.list_commands()
            if isinstance(item, CommandDescriptor)
        )

    def _product_command_mode(self, name: str, args: str) -> Literal["read", "session"] | None:
        return None

    def _mode(self, name: str, args: str = "") -> str | None:
        product_mode = self._product_command_mode(name, args)
        if product_mode is not None:
            return product_mode
        if name == "tools" and not args.strip():
            return "read"
        return _HOSTED.get(name)

    def _product_observer(self, item: CommandDescriptor, args: str = "") -> Callable[[], dict[str, object]] | None:
        return None

    def _exclusive(self, item: CommandDescriptor, args: str) -> _ExclusiveAction | None:
        return None

    def _has_observer(self, item: CommandDescriptor) -> bool:
        return item is _PENDING_TOOLS or self._product_observer(item) is not None

    def _unavailable(self, item: CommandDescriptor, args: str = "") -> str | None:
        if self._has_observer(item):
            if args.strip() and (item is _PENDING_TOOLS or (
                self._product_observer(item, args) is None and self._exclusive(item, args) is None
            )):
                return "requires_published_tools" if item is _PENDING_TOOLS else "no_arguments"
            mode: str | None = "read"
        else:
            mode = self._mode(item.effective_invocation_name) if item.source == "builtin" else None
        if mode is None:
            return "requires_a_different_command_route"
        if mode == "model" and not is_usable_model_selection(
            normalize_model_selection(self._session.agent.model)
        ):
            return "model_required"
        if not self._session.execution_available:
            return "session_unavailable"
        return None

    async def catalog(self, prefix: str) -> SessionCommandCatalogV1:
        catalog = self._catalog()
        command, separator, args = prefix.lstrip().partition(" ")
        match = catalog.lookup(command)
        commands = []
        if (
            prefix == "/jobs" and catalog.lookup("jobs") is None
            and callable(getattr(self._session, "command_jobs", None))
        ):
            commands.append(SessionCommandChoiceV1(
                "jobs", "Observe or stop a workspace command", "command-control-v1",
                (), "[output ID | stop ID]", "requires_command_control_v1",
            ))
        if prefix == "/queue" and catalog.lookup("queue") is None:
            commands.append(QUEUE_CONTROL)
        for item in catalog.commands():
            name = item.effective_invocation_name
            try:
                commands.append(
                    SessionCommandChoiceV1(
                        name,
                        _text(item.description or "", 512),
                        _text(item.source, 64),
                        tuple(
                            alias
                            for alias in map(normalize_command_name, item.aliases)
                            if catalog.lookup(alias) is item
                            and len(alias.encode("utf-8")) <= 128
                        )[:8],
                        _text(item.argument_hint or "", 256),
                        self._unavailable(item, args if item is match else ""),
                        read_only=item.source == "builtin" and (
                            (self._product_observer(item) is not None
                             and self._exclusive(item, args if item is match else "") is None)
                            or self._mode(name, args if item is match else "") == "read"
                        ),
                    )
                )
            except ValueError:
                continue
        if (
            separator
            and match is not None
            and not self._has_observer(match)
            and self._unavailable(match) is None
        ):
            raw = await self._session.get_command_argument_completions(
                match.effective_invocation_name, args
            )
            completions = [
                value
                for item in raw or []
                if isinstance(item, Mapping)
                and isinstance(value := item.get("value"), str)
            ]
        elif separator:
            completions = []
        else:
            completions = [
                str(item["value"])
                for item in complete_slash_commands(command, catalog.commands())
                if (winner := catalog.lookup(str(item["value"]))) is not None
                and self._unavailable(winner) is None
            ]
        if len(commands) > 128:
            commands.sort(key=lambda entry: entry.unavailable_reason is not None)
        return SessionCommandCatalogV1(
            tuple(commands[:128]),
            tuple(
                dict.fromkeys(
                    value for value in completions if _text(value, 256) == value
                )
            )[:256],
            len(commands) > 128 or len(completions) > 256,
        )

    def control(
        self, invocation: SessionCommandInvocationV1, receipts: dict[str, tuple[str, bool]],
    ) -> SessionCommandResultV1:
        if invocation.name not in {"jobs", "queue"} or self._catalog().lookup(invocation.name) is not None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        try:
            if invocation.name == "queue":
                return self._queue_control(invocation.args, receipts)
            return SessionCommandResultV1.from_data(self._session.command_jobs(invocation.args))
        except (KeyError, ValueError, RuntimeError) as error:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from error

    def _queue_control(
        self, args: str, receipts: dict[str, tuple[str, bool]],
    ) -> SessionCommandResultV1:
        """Read one bounded page or withdraw exactly the queue inspected by the client."""
        self._session.runtime.execution_admission.require_current()
        queue = self._session.runtime.queue
        snapshot = queue.get_queue_snapshot()
        items = (*snapshot.steering, *snapshot.follow_up)
        contents = json.dumps([(i.id, i.kind, i.text) for i in items], ensure_ascii=False)
        version = hashlib.sha256(contents.encode()).hexdigest()
        operation = re.fullmatch(r"(take|receipt) ([0-9a-f]{64}) ([0-9a-f]{32})", args)
        if operation:
            verb, expected, nonce = operation.groups()
            previous = receipts.get(nonce)
            if previous is None:
                # No await between compare-and-take and publication. A lookup that
                # beats a delayed take seals it as declined, never removes input.
                taken = verb == "take" and expected == version and bool(items) and queue.take_user_input(snapshot)
                if len(receipts) >= 128:
                    del receipts[next(iter(receipts))]
                receipts[nonce] = (expected, taken)
            else:
                taken = previous == (expected, True)
            return SessionCommandResultV1.from_data({"taken": True} if taken else {"changed": True})
        if args.startswith("take "):
            if not items or args != "take " + version or not queue.take_user_input(snapshot):
                return SessionCommandResultV1.from_data({"changed": True})
            return SessionCommandResultV1.from_data({"taken": True})
        data: dict[str, object] = {
            "version": version, "steering": [i.text for i in snapshot.steering],
            "followUp": [i.text for i in snapshot.follow_up],
        }
        # Large drafts use the same bounded inspection pattern as approval details.
        if not args:
            try:
                return SessionCommandResultV1.from_data(data)
            except ValueError:
                offset = 0
        elif args.startswith("part:") and args.removeprefix("part:").isdecimal():
            offset = int(args.removeprefix("part:")) * 2048
        else:
            raise ValueError("invalid queue operation")
        text = json.dumps(data, ensure_ascii=False)
        if offset >= len(text):
            raise ValueError("invalid queue page")
        return SessionCommandResultV1.from_data({
            "version": version, "part": text[offset:offset + 2048], "more": offset + 2048 < len(text),
        })

    def _resolve_ready(self, invocation: SessionCommandInvocationV1) -> CommandDescriptor:
        descriptor = self._catalog().lookup(invocation.name)
        if descriptor is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        canonical = descriptor.effective_invocation_name
        if self._unavailable(descriptor, invocation.args) is not None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        controller = self._session._composition.command_controller
        if controller.extract_extension_command_invocation(f"/{canonical}") is not None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return descriptor

    def require_ready(self, invocation: SessionCommandInvocationV1) -> str:
        descriptor = self._resolve_ready(invocation)
        if self._has_observer(descriptor) and self._exclusive(descriptor, invocation.args) is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return descriptor.effective_invocation_name

    async def read(
        self, invocation: SessionCommandInvocationV1
    ) -> SessionCommandResultV1:
        descriptor = self._resolve_ready(invocation)
        name = descriptor.effective_invocation_name
        if self._exclusive(descriptor, invocation.args) is not None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        observe = self._product_observer(descriptor, invocation.args)
        if observe is None and self._mode(name, invocation.args) != "read":
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        self._session.runtime.execution_admission.require_current()
        if observe is not None:
            try:
                return _project_result(observe(), self._project_product_fields)
            except (ValueError, RuntimeError) as error:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from error
        if descriptor is _PENDING_TOOLS:
            reader = self._session._composition.command_controller.pending_tool_reader()
            if reader is None or invocation.args.strip():
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            result = await reader()
            if result is None or not isinstance(result.result, dict):
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            return _project_result({
                **result.result,
                "toolsPending": True,
                "message": "Read only. The first execution may register more tools.",
            }, self._project_product_fields)
        return _project_result(
            await self._dispatch(name, invocation.args), self._project_product_fields
        )

    def _invoke(
        self, name: str, args: str
    ) -> tuple[Coroutine[Any, Any, CommandExecutionResult | None], bool]:
        product_mode = self._product_command_mode(name, args)
        if product_mode is not None:
            binding = self._session._product_session_commands().get(name)
            if binding is None:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            _, execute = binding

            async def invoke_product() -> CommandExecutionResult | None:
                return cast("CommandExecutionResult | None", await execute(args))

            return invoke_product(), product_mode == "session"
        return (
            self._session._composition.command_controller.execute_builtin_command_async(
                name, args
            ),
            name == "rename",
        )

    def _project_product_fields(self, data: dict[str, object]) -> None:
        pass

    async def _dispatch(self, name: str, args: str) -> dict[str, object]:
        # Invoke the admitted builtin even if an extension is published
        # while other work is settling.
        invocation, settle_on_interrupt = self._invoke(name, args)
        if settle_on_interrupt:
            # Join an entered metadata write or process stop before releasing
            # the guard. Its actual outcome survives an interrupt request.
            task = asyncio.create_task(invocation)
            try:
                outcome = await asyncio.shield(task)
            except asyncio.CancelledError:
                outcome = await task
        else:
            outcome = await invocation
        result = outcome.result if outcome is not None else None
        if not isinstance(result, dict) or result.get("source") != "builtin":
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        return result

    async def execute(
        self, invocation: SessionCommandInvocationV1
    ) -> ExecutionOutcomeV1:
        session = self._session
        descriptor = self._resolve_ready(invocation)
        name = descriptor.effective_invocation_name
        exclusive = self._exclusive(descriptor, invocation.args)
        if self._has_observer(descriptor) and exclusive is None:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
        admission = session.runtime.execution_admission
        admission.require_current()
        admission.require_unbound_run()
        if exclusive is not None:
            # Product takes an exclusive reservation. A normal input ticket
            # would prevent that reservation and does not exclude other inputs.
            def recheck() -> None:
                if self._resolve_ready(invocation) is not descriptor:
                    raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)

            result = await exclusive(recheck)
            data = _project_result(result, self._project_product_fields)
            if result.get("status") != "ok":
                return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, "command_unavailable", command_result=data)
            return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED, command_result=data)
        ticket = admission.begin_input()
        try:
            if self._mode(name, invocation.args) == "model":
                await session.prepare_execution()
            ticket.check()
            admission.require_current()
            if self.require_ready(invocation) != name:
                raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE)
            # Dispatch through the same Session runtime and bound pack as the
            # Embedded TUI. Catalog changes are checked again after preparation.
            if name == "tree":
                _check_navigation_budget(invocation.args.strip())
            result = await self._dispatch(name, invocation.args)
            if name == "rename" and result.get("status") == "ok":
                result["persisted"] = session.session_manager.is_persisted()
                if not result["persisted"]:
                    result["message"] = (
                        "Session renamed. This Session has no durable transcript yet."
                    )
            data = _project_result(result, self._project_product_fields)
            if result.get("status") != "ok":
                error = (
                    "command_invalid_arguments"
                    if result.get("status") == "error"
                    else "command_unavailable"
                )
                return ExecutionOutcomeV1(
                    ExecutionStatusV1.FAILED, error, command_result=data
                )
            return ExecutionOutcomeV1(ExecutionStatusV1.SUCCEEDED, command_result=data)
        except NothingToCompact:
            # Share one safe reason with both clients, without exposing provider errors.
            return ExecutionOutcomeV1(ExecutionStatusV1.FAILED, "nothing_to_compact")
        except CompactionAborted:
            return ExecutionOutcomeV1(ExecutionStatusV1.INTERRUPTED)
        finally:
            ticket.close()

    def create_work(
        self,
        invocation: SessionCommandInvocationV1,
        wait_for_title: Callable[[], Awaitable[None]],
    ) -> _CommandWork[SessionT]:
        return _CommandWork(self, invocation, wait_for_title)


class _SessionActions(Protocol):
    """Product-provided actions. Protocol envelopes stay at the Hosted boundary."""

    def extend(
        self, catalog: CommandCatalog, *, fallback: CommandDescriptor | None = None,
    ) -> CommandCatalog: ...
    def exclusive(self, item: CommandDescriptor, args: str) -> _ExclusiveAction | None: ...
    def observer(self, item: CommandDescriptor, args: str = "") -> Callable[[], dict[str, object]] | None: ...
    def mode(self, name: str, args: str) -> Literal["read", "session"] | None: ...
    def control(self, name: str, args: str) -> dict[str, object]: ...
    async def dispatch(self, name: str, args: str) -> dict[str, object]: ...
    async def close(self) -> None: ...


class HostedLanguageServerCommands(HostedSessionCommands[SessionT]):
    """Opt a product command into hosted language-server admission and projection."""

    def __init__(
        self, session: SessionT, *, command: str, disabled_message: str,
        actions_factory: Callable[[SessionT], _SessionActions] | None = None,
        observe_pending_tools: bool = False,
    ) -> None:
        super().__init__(session)
        self._observe_pending_tools = observe_pending_tools
        self._language_server_command = command
        self._language_server_disabled_message = disabled_message
        self._actions = actions_factory(session) if actions_factory else None

    async def close(self) -> None:
        if self._actions:
            await self._actions.close()

    def _product_observer(self, item: CommandDescriptor, args: str = "") -> Callable[[], dict[str, object]] | None:
        return self._actions.observer(item, args) if self._actions else None

    def _exclusive(self, item: CommandDescriptor, args: str) -> _ExclusiveAction | None:
        return self._actions.exclusive(item, args) if self._actions and args else None

    def _catalog(self) -> CommandCatalog:
        catalog = super()._catalog()
        if not self._actions:
            return catalog
        pending = (
            self._observe_pending_tools
            and self._session.execution_available
            and self._session._composition.command_controller.pending_tool_reader() is not None
        )
        return self._actions.extend(catalog, fallback=_PENDING_TOOLS if pending else None)

    async def catalog(self, prefix: str) -> SessionCommandCatalogV1:
        if self._actions and prefix in {"/archive", "/aside"}:
            return SessionCommandCatalogV1((SessionCommandChoiceV1(
                prefix[1:], "Session transfer", "command-control-v1", (), "", "requires_command_control_v1",
            ),))
        return await super().catalog(prefix)

    def control(
        self, invocation: SessionCommandInvocationV1, receipts: dict[str, tuple[str, bool]],
    ) -> SessionCommandResultV1:
        if not self._actions or invocation.name not in {"archive", "aside"}:
            return super().control(invocation, receipts)
        self._session.runtime.execution_admission.require_current()
        try:
            return SessionCommandResultV1.from_data(self._actions.control(invocation.name, invocation.args))
        except (ValueError, OSError, RuntimeError, OverflowError) as exc:
            raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from exc

    async def _dispatch(self, name: str, args: str) -> dict[str, object]:
        if self._actions and self._actions.mode(name, args):
            return await self._actions.dispatch(name, args)
        return await super()._dispatch(name, args)

    def _product_command_mode(self, name: str, args: str) -> Literal["read", "session"] | None:
        if name == self._language_server_command:
            return "session" if language_server_command_mutates(args) else "read"
        return self._actions.mode(name, args) if self._actions else None

    def _project_product_fields(self, data: dict[str, object]) -> None:
        if data.get("command") != self._language_server_command:
            return
        data.pop("display", None)
        if isinstance(servers := data.get("servers"), list):
            data["servers"] = [
                {key: value for key, value in entry.items() if key != "last_error"}
                for entry in servers
                if isinstance(entry, Mapping)
            ]
        if data.get("enabled") is False:
            data.setdefault("message", self._language_server_disabled_message)
        elif data.get("servers") == []:
            data.setdefault("message", "No language server has been started in this session.")


def _draft_ref(source: str, text: str) -> dict[str, object]:
    raw = text.encode()
    return {"version": 1, "source": source, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _check_navigation_budget(source: str) -> None:
    """Reject unrepresentable IDs before moving the leaf or publishing a sibling."""
    try:
        SessionCommandInvocationV1("tree", f"draft-v1:18446744073709551615:{'0' * 64}:{source}")
        # Both opaque sibling IDs are bounded to 512 ASCII bytes by the protocol.
        ref = dict(_draft_ref(source, ""), size=2**64 - 1)
        for identity in ({"selected": source}, {"createdSessionId": "x" * 512, "createdContinuityId": "y" * 512}):
            SessionCommandResultV1.from_data({"command": "tree", "source": "builtin", "status": "ok", "draftRef": ref, **identity})
    except ValueError as exc:
        raise AppServiceError(AppErrorCodeV1.OPERATION_UNAVAILABLE) from exc


def _project_result(
    result: dict[str, object],
    project_product_fields: Callable[[dict[str, object]], None],
) -> SessionCommandResultV1:
    data = dict(result)
    if isinstance(session := data.get("session"), Mapping):
        data.pop("message", None)
        public_session = {
            key: session[key]
            for key in (
                "session_id",
                "session_name",
                "entry_count",
                "message_count",
                "custom_message_count",
                "active_tool_count",
                "is_retrying",
                "is_compacting",
                "context",
            )
            if key in session
        }
        if isinstance(status := session.get("compaction"), Mapping):
            public_session["compaction"] = {
                key: value for key, value in status.items() if key != "last_error"
            }
        data["session"] = public_session
    if isinstance(compaction := data.get("result"), Mapping):
        public = {
            key: value
            for key, value in compaction.items()
            if key in {"first_kept_entry_id", "tokens_before", "summary"}
        }
        if isinstance(summary := compaction.get("summary"), str):
            public["summary"] = _text(summary, 4096)
        data["result"] = public
    if isinstance(tools := data.get("available_tools"), list):
        descriptions_left = 4096
        public_tools: list[dict[str, object]] = []
        for entry in tools:
            if not isinstance(entry, dict):
                continue
            public_tool = {
                key: value
                for key, value in entry.items()
                if key in {"name", "active", "allowed"}
            }
            if isinstance(description := entry.get("description"), str):
                description = _text(description, min(256, descriptions_left))
                if description:
                    public_tool["description"] = description
                    descriptions_left -= len(
                        json.dumps(description, ensure_ascii=False).encode("utf-8")
                    )
            descriptions_left = max(0, descriptions_left)
            public_tools.append(public_tool)
        data["available_tools"] = public_tools
    if data.get("command") == "extensions":
        data.pop("display", None)
        if isinstance(extensions := data.get("extensions"), list):
            data["extensions"] = [
                _public_extension(entry)
                for entry in extensions
                if isinstance(entry, Mapping)
            ]
        if isinstance(extension := data.get("extension"), Mapping):
            data["extension"] = _public_extension(extension)
    project_product_fields(data)
    source = data.pop("draftSource", data.get("selected"))
    if data.get("command") == "tree" and isinstance(source, str) and isinstance(data.get("draft"), str):
        try:
            return SessionCommandResultV1.from_data(data)
        except ValueError:
            # Keep the committed navigation receipt, replacing only the large text.
            ref = _draft_ref(source, str(data.pop("draft")))
            return SessionCommandResultV1.from_data({**data, "draftRef": ref})
    try:
        return SessionCommandResultV1.from_data(data)
    except (ValueError, TypeError):
        # The operation has already happened. Report that fact even if its
        # complete payload could not fit in the bounded result ledger.
        return SessionCommandResultV1.from_data(
            {
                "command": data.get("command"),
                "status": data.get("status"),
                "truncated": True,
            }
        )


def _public_extension(entry: Mapping[str, object]) -> dict[str, object]:
    public = {
        key: entry[key]
        for key in (
            "id",
            "name",
            "runtimeName",
            "version",
            "enabled",
            "permissionLevel",
        )
        if key in entry
    }
    diagnostics = entry.get("diagnostics")
    if isinstance(diagnostics, list):
        public["diagnostics"] = [
            {"code": item["code"]}
            for item in diagnostics
            if isinstance(item, Mapping) and isinstance(item.get("code"), str)
        ]
    return public


class _CommandWork(Generic[SessionT]):
    def __init__(
        self,
        commands: HostedSessionCommands[SessionT],
        invocation: SessionCommandInvocationV1,
        wait_for_title: Callable[[], Awaitable[None]],
    ) -> None:
        self._commands, self._invocation = commands, invocation
        self._wait_for_title = wait_for_title
        self._interrupted = False

    async def run(self, control: ExecutionControlV1) -> ExecutionOutcomeV1:
        try:
            await self._wait_for_title()
            return await self._commands.execute(self._invocation)
        except asyncio.CancelledError:
            self._interrupted = True
            raise

    async def settle(self) -> None:
        await self._commands._session.settle_execution(interrupted=self._interrupted)
