"""Explicitly selected Coding execution port; default Hosted composition is unchanged."""

from __future__ import annotations

from functools import partial

from loushang.apphost.integrations._session_commands import HostedLanguageServerCommands
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
)
from loushang.apphost.integrations.session_control import (
    CodingHostedSessionBindingV1,
    CodingHostedSessionV1,
    _ExecutionSessionServiceAdapter,
    _ForegroundExecutionPublication,
    _HostedInteractiveGoalExecution,
)
from loushang.appservice.execution_registry import ExecutionLimitsV1
from loushang.appservice.execution_service import (
    HostedExecutionServiceBindingV1,
)
from loushang.coding.composition.capability_metadata import (
    _SESSION_COMMAND_NAME,
    _SESSION_DISABLED_MESSAGE,
)

from .catalog import _OwnedHostedTranscript
from .resume import CodingDeferredHostedSessionV1
from .session import CodingRealHostedSessionV1
from .session_actions import CodingSessionActions, history_page


class CodingHostedExecutionSessionV1(
    _ExecutionSessionServiceAdapter[
        CodingHostedSnapshotProjectionV1,
        CodingHostedEventProjectionV1,
        CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1,
    ],
    CodingHostedSessionV1,
    _HostedInteractiveGoalExecution,
):
    """Own the optional capability and the legacy surface on one real binding.

    The caller transfers exclusive binding ownership. No second Hosted adapter
    or direct input driver may run against that same AgentSession concurrently.
    """

    _restore_type = CodingDeferredHostedSessionV1
    _detached_goal_type = CodingDeferredHostedSessionV1
    _session_commands_factory = staticmethod(partial(
        HostedLanguageServerCommands, actions_factory=CodingSessionActions,
        command=_SESSION_COMMAND_NAME, disabled_message=_SESSION_DISABLED_MESSAGE,
    ))

    _execution_live_type = CodingRealHostedSessionV1

    def __init__(
        self,
        binding: CodingRealHostedSessionV1 | CodingDeferredHostedSessionV1,
        *,
        owner: CodingHostedSessionBindingV1 | None = None,
    ) -> None:
        super().__init__(binding, owner=owner)

        self._commands: HostedLanguageServerCommands | None = None

    def _read_detached_command(self, name: str, args: str) -> dict[str, object]:
        """Read admitted history without acquiring a writer or creating a model turn."""
        binding = self._product_binding
        if not isinstance(binding, CodingDeferredHostedSessionV1):
            raise ValueError("no detached history")
        binding._source.require_current_source()
        history = binding._source.history
        if name == "session" and not args:
            return {"session": {
                "session_id": self.identity.session_id, "session_name": binding.project_title(),
                "entry_count": len(history.records), "active_tool_count": 0, "is_compacting": False,
            }}
        if name == "tree":
            return history_page(
                history.records, {row.record_id for row in history.selected_records}, name, args,
            )
        if name == "bookmark":
            return _detached_bookmarks(history.records, args, selected_records=history.selected_records)
        raise ValueError("runtime required")

    def _require_session_commands(self) -> HostedLanguageServerCommands:
        """Keep transient operations across polls, never across Session replacement."""
        commands = super()._require_session_commands()
        assert isinstance(commands, HostedLanguageServerCommands)
        if self._commands is None or self._commands._session is not commands._session:
            manager = commands._session.session_manager
            if isinstance(manager, _OwnedHostedTranscript) and isinstance(self._product_binding, CodingDeferredHostedSessionV1):
                source = self._product_binding._source
                manager._creation_factory = source.writer_factory
                manager._catalog_scope = source.record.scope
            self._commands = commands
        return self._commands

    async def _dispose_execution_resources(self) -> None:
        if self._commands is not None:
            await self._commands.close()
        await super()._dispose_execution_resources()

    def _allows_interactive_goal(self) -> bool:
        return type(self) is CodingHostedExecutionSessionV1


def _detached_bookmarks(records, args: str, *, selected_records=()) -> dict[str, object]:
    import json

    from loushang.harness.transcript.bookmark_query import (
        bookmark_list_result,
        bookmark_show_result,
    )
    from loushang.harness.transcript.bookmarks import build_bookmark_index

    if not args.strip():
        payload: dict[str, object] = {}
    else:
        parsed = json.loads(args)
        if not isinstance(parsed, dict) or parsed.get("v") != 1:
            raise ValueError("invalid bookmark payload")
        payload = parsed
    op = payload.get("op")
    by_id = {row.record_id: row for row in records}
    index = build_bookmark_index(records)

    def get_record(record_id: str):
        return by_id.get(record_id)

    def get_path(record_id: str):
        path = []
        current = by_id.get(record_id)
        seen: set[str] = set()
        while current is not None and current.record_id not in seen:
            seen.add(current.record_id)
            path.append(current)
            current = by_id.get(current.parent_id) if current.parent_id else None
        path.reverse()
        return path

    def get_children(record_id: str):
        return [row for row in records if row.parent_id == record_id]

    revision = len(records)
    if op == "list":
        result = bookmark_list_result(
            index, get_record, revision=revision, payload=payload
        )
        result["detached"] = True
        return result
    if op == "show":
        record_id = payload.get("recordId")
        if not isinstance(record_id, str) or not record_id:
            raise ValueError("missing bookmark record id")
        result = bookmark_show_result(
            index,
            get_record,
            get_path,
            get_children,
            revision=revision,
            record_id=record_id,
            payload=payload,
            active_path=selected_records or records,
        )
        result["detached"] = True
        return result
    raise ValueError("runtime required")


def create_coding_execution_service_binding(
    application_id: str, *, service_instance_id: str | None = None,
    limits: ExecutionLimitsV1 = ExecutionLimitsV1(),
) -> HostedExecutionServiceBindingV1:
    """Explicit composition selection; create a fresh value per application instance."""
    return _EXECUTION_PUBLICATION.bind_service(
        application_id,
        service_instance_id=service_instance_id, limits=limits,
    )


_EXECUTION_PUBLICATION: _ForegroundExecutionPublication[
    CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1,
] = _ForegroundExecutionPublication(
    publish_execution=CodingHostedExecutionSessionV1,
)


__all__ = ["CodingHostedExecutionSessionV1"]
