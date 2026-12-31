from __future__ import annotations

import asyncio
import json

import pytest

from loushang.ai.types import AssistantMessage, TextPart, Usage, UserMessage
from loushang.appserver.execution.model import ExecutionRequestV1
from loushang.appserver.execution.session_commands import SessionCommandInvocationV1
from loushang.coding.hosted.execution import CodingHostedExecutionSessionV1
from loushang.coding.session.manager import SessionManager

from .test_hosted_execution import _binding


def _bookmark(payload: dict[str, object]) -> SessionCommandInvocationV1:
    return SessionCommandInvocationV1("bookmark", json.dumps({"v": 1, **payload}))


async def _write(hosted: CodingHostedExecutionSessionV1, execution_id: str, payload: dict[str, object]):
    hosted.start_execution(ExecutionRequestV1(execution_id, "", command=_bookmark(payload)))
    outcome = await hosted.wait_execution(execution_id)
    assert outcome.command_result is not None, outcome
    return outcome.command_result.data


async def _read(hosted: CodingHostedExecutionSessionV1, payload: dict[str, object]):
    return (await hosted.read_session_command(_bookmark(payload))).data


async def _message(manager: SessionManager, text: str) -> str:
    return await manager.append_message(
        UserMessage(
            role="user",
            content=[TextPart(type="text", text=text)],
            timestamp=0.0,
        )
    )


async def _reply(manager: SessionManager, text: str) -> str:
    return await manager.append_message(
        AssistantMessage(
            role="assistant",
            content=[TextPart(type="text", text=text)],
            api="anthropic-messages",
            endpoint="anthropic-messages",
            provider="faux",
            model="faux",
            response_id=None,
            usage=Usage(
                input=0, output=0, cache_read=0, cache_write=0, total_tokens=0, cost={}
            ),
            stop_reason="stop",
            error_message=None,
            timestamp=0,
        )
    )


def test_bookmark_does_not_overwrite_existing_display_label(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        message_id = await _message(manager, "root")
        await manager.append_label(message_id, "legacy-label")
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            result = await _write(
                hosted,
                "bookmark-set",
                {
                    "op": "set",
                    "recordId": message_id,
                    "expectedRevision": revision,
                    "name": "field-bookmark",
                },
            )
            assert result["status"] == "ok"
            assert result["bookmark"] == {"recordId": message_id, "name": "field-bookmark"}
            assert manager.get_label(message_id) == "legacy-label"
            assert manager.get_bookmarks() == {message_id: "field-bookmark"}
            assert manager.revision == revision + 1
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_two_consecutive_bookmarks_survive_reopen_without_moving_leaf(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        first = await _message(manager, "first")
        second = await _message(manager, "second")
        reply = await _reply(manager, "answer")
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            first_write = await _write(
                hosted,
                "bookmark-first",
                {"op": "set", "recordId": first, "expectedRevision": revision, "name": "one"},
            )
            second_write = await _write(
                hosted,
                "bookmark-second",
                {
                    "op": "set",
                    "recordId": reply,
                    "expectedRevision": first_write["revision"],
                    "name": "two",
                },
            )
            assert second_write["status"] == "ok"
            assert manager.get_leaf_id() == reply

            reloaded = await SessionManager.load(manager.get_session_file())
            assert reloaded.get_leaf_id() == reply
            assert reloaded.get_bookmarks() == {first: "one", reply: "two"}

            # Continuing after reopen must append to the real leaf, not a bookmark.
            continued = await reloaded.append_message(
                UserMessage(
                    role="user",
                    content=[TextPart(type="text", text="continue")],
                    timestamp=0.0,
                )
            )
            assert reloaded.get_leaf_id() == continued
            assert [row.record_id for row in reloaded.get_branch()] == [
                first,
                second,
                reply,
                continued,
            ]
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_stale_bookmark_write_returns_conflict_and_current_revision(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        message_id = await _message(manager, "root")
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            current = await _write(
                hosted,
                "bookmark-current",
                {
                    "op": "set",
                    "recordId": message_id,
                    "expectedRevision": revision,
                    "name": "current",
                },
            )
            assert current["status"] == "ok"
            stale = await _write(
                hosted,
                "bookmark-stale",
                {
                    "op": "set",
                    "recordId": message_id,
                    "expectedRevision": revision,
                    "name": "stale",
                },
            )
            assert stale["error"] == "bookmark_conflict"
            assert stale["revision"] == revision + 1
            assert manager.get_bookmarks() == {message_id: "current"}
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_bookmark_read_show_rename_remove_and_search(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        question = await _message(manager, "Why is the build red?")
        reply = await _reply(manager, "Because the cache is stale.")
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            marked = await _write(
                hosted,
                "mark",
                {
                    "op": "set",
                    "recordId": question,
                    "expectedRevision": revision,
                    "name": "  decision  ",
                },
            )
            assert marked["bookmark"]["name"] == "decision"

            by_text = await _read(hosted, {"op": "list", "query": "build"})
            assert [item["recordId"] for item in by_text["bookmarks"]] == [question]
            by_name = await _read(hosted, {"op": "list", "query": "decis"})
            assert [item["recordId"] for item in by_name["bookmarks"]] == [question]
            listed = await _read(hosted, {"op": "list"})

            shown = await _read(hosted, {"op": "show", "recordId": question})
            assert shown["bookmark"]["name"] == "decision"
            assert shown["record"]["text"] == "Why is the build red?"
            assert manager.get_leaf_id() == reply
            assert [row.record_id for row in manager.get_branch()] == [question, reply]

            renamed = await _write(
                hosted,
                "rename",
                {
                    "op": "set",
                    "recordId": question,
                    "expectedRevision": listed["revision"],
                    "name": "final",
                },
            )
            assert renamed["bookmark"]["name"] == "final"

            removed = await _write(
                hosted,
                "remove",
                {
                    "op": "remove",
                    "recordId": question,
                    "expectedRevision": renamed["revision"],
                },
            )
            assert removed["status"] == "ok"
            assert manager.get_bookmarks() == {}
            assert manager.get_label(question) is None
            assert manager.get_entries()[0].payload.content[0].text == "Why is the build red?"

            # Removed bookmarks disappear from reads; stale cursor conflicts.
            empty = await _read(hosted, {"op": "list"})
            assert empty["bookmarks"] == []
            stale_cursor = await _read(
                hosted, {"op": "list", "cursor": f"list:{listed['revision']}::0:{'0' * 16}"}
            )
            assert stale_cursor["error"] == "bookmark_conflict"
            assert stale_cursor["revision"] == manager.revision
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_bookmark_show_pages_lossless_large_text_in_live_and_detached(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        archive_text = "档案" * 4000
        control_text = "a" + "\x01" * 4200
        archive_id = await _message(manager, archive_text)
        control_id = await _message(manager, control_text)
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            for record_id, name, tag in ((archive_id, "档案", "archive"), (control_id, "控制", "control")):
                marked = await _write(
                    hosted,
                    f"mark-{tag}",
                    {
                        "op": "set",
                        "recordId": record_id,
                        "expectedRevision": revision,
                        "name": name,
                    },
                )
                revision = marked["revision"]

            for record_id, expected in ((archive_id, archive_text), (control_id, control_text)):
                chunks = []
                cursor = None
                while True:
                    payload: dict[str, object] = {"op": "show", "recordId": record_id}
                    if cursor is not None:
                        payload["cursor"] = cursor
                    page = await _read(hosted, payload)
                    assert "truncated" not in page, page
                    assert len(json.dumps(page, ensure_ascii=False).encode()) <= 12_000
                    chunks.append(page["record"]["text"])
                    if page["textComplete"]:
                        break
                    cursor = page["nextText"]
                assert "".join(chunks) == expected
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_bookmark_list_pages_and_rejects_cross_query_cursor(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        ids = [
            await _message(manager, f"message {index} " + "x" * 300)
            for index in range(67)
        ]
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            for index, record_id in enumerate(ids):
                name = "第1册" if index == 66 else ""
                marked = await _write(
                    hosted,
                    f"mark-{index}",
                    {
                        "op": "set",
                        "recordId": record_id,
                        "expectedRevision": revision,
                        "name": name,
                    },
                )
                revision = marked["revision"]

            first = await _read(hosted, {"op": "list"})
            assert len(first["bookmarks"]) > 0
            assert first["complete"] is False
            assert "next" in first

            # Reusing the unfiltered cursor with a new query must be rejected.
            reused = await _read(hosted, {"op": "list", "query": "第1册", "cursor": first["next"]})
            assert reused["error"] == "bookmark_conflict"
            assert reused["revision"] == revision

            found = await _read(hosted, {"op": "list", "query": "第1册"})
            assert [item["recordId"] for item in found["bookmarks"]] == [ids[66]]
            assert found["complete"] is True
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_bookmark_repeated_set_blank_remove_twice_and_conflict(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        message_id = await _message(manager, "root")
        await manager.append_label(message_id, "legacy-label")
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            first = await _write(
                hosted,
                "set-1",
                {
                    "op": "set",
                    "recordId": message_id,
                    "expectedRevision": revision,
                    "name": "first",
                },
            )
            second = await _write(
                hosted,
                "set-2",
                {
                    "op": "set",
                    "recordId": message_id,
                    "expectedRevision": first["revision"],
                    "name": "second",
                },
            )
            blank = await _write(
                hosted,
                "set-blank",
                {
                    "op": "set",
                    "recordId": message_id,
                    "expectedRevision": second["revision"],
                    "name": "   ",
                },
            )
            assert blank["bookmark"]["name"] == ""
            assert manager.get_bookmarks() == {message_id: ""}

            removed = await _write(
                hosted,
                "remove-1",
                {
                    "op": "remove",
                    "recordId": message_id,
                    "expectedRevision": blank["revision"],
                },
            )
            again = await _write(
                hosted,
                "remove-2",
                {
                    "op": "remove",
                    "recordId": message_id,
                    "expectedRevision": removed["revision"],
                },
            )
            assert again["status"] == "ok"
            assert manager.get_bookmarks() == {}
            assert manager.get_label(message_id) == "legacy-label"

            stale = await _write(
                hosted,
                "stale",
                {
                    "op": "set",
                    "recordId": message_id,
                    "expectedRevision": revision,
                    "name": "stale",
                },
            )
            assert stale["error"] == "bookmark_conflict"
            assert stale["revision"] == manager.revision
            assert manager.get_bookmarks() == {}
            assert manager.get_label(message_id) == "legacy-label"
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 10))


def test_reloaded_hosted_session_keeps_label_branch_whitespace_and_continues(tmp_path) -> None:
    from loushang.agent import synthetic_model_transport
    from loushang.harness.transcript import build_agent_transcript_session_context

    from .test_hosted_execution import _stream

    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        first = await _message(manager, "  legacy question  ")
        await manager.append_label(first, "legacy")
        manager.branch(first)
        second = await _message(manager, "\tfollow up\t")
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            one = await _write(
                hosted,
                "mark-1",
                {"op": "set", "recordId": first, "expectedRevision": revision, "name": " 第一  "},
            )
            two = await _write(
                hosted,
                "mark-2",
                {"op": "set", "recordId": second, "expectedRevision": one["revision"], "name": ""},
            )
            assert two["status"] == "ok"
        finally:
            await hosted.close()
            await binding.close()

        reloaded = await SessionManager.load(manager.get_session_file())
        assert reloaded.get_leaf_id() == second
        assert [row.record_id for row in reloaded.get_branch()] == [first, second]
        assert reloaded.get_label(first) == "legacy"
        assert reloaded.get_bookmarks() == {first: "第一", second: ""}

        sent: list[list[str]] = []

        @synthetic_model_transport
        async def stream(model, context, options=None):
            sent.append([
                part.text
                for message in context.messages
                if isinstance(message.content, list)
                for part in message.content
                if hasattr(part, "text")
            ])
            return await _stream(model, context, options)

        binding2, _ = await _binding(
            tmp_path, manager=reloaded, persist=True, stream_fn=stream
        )
        hosted2 = CodingHostedExecutionSessionV1(binding2)
        try:
            listed = (await hosted2.read_session_command(_bookmark({"op": "list"}))).data
            assert [item["recordId"] for item in listed["bookmarks"]] == [first, second]
            shown = (
                await hosted2.read_session_command(
                    _bookmark({"op": "show", "recordId": first})
                )
            ).data
            assert shown["record"]["text"] == "  legacy question  "
            assert reloaded.get_leaf_id() == second

            hosted2.start_execution(ExecutionRequestV1("continue", "next turn"))
            outcome = await hosted2.wait_execution("continue")
            assert outcome.status.name == "SUCCEEDED"
            assert reloaded.get_label(first) == "legacy"
            assert sent and sent[0][0] == "  legacy question  "
            assert "\tfollow up\t" in sent[0]
            assert "next turn" in sent[0]
            assert all("第一" not in text for text in sent[0])
            records = reloaded.get_entries()
            assert [row.record_id for row in reloaded.get_branch()][:2] == [first, second]
            context = build_agent_transcript_session_context(records, reloaded.get_leaf_id())
            assert all("bookmark" not in (getattr(m, "role", "") or "") for m in context.messages)
            assert len([m for m in context.messages if m.role == "user"]) == 3
        finally:
            await hosted2.close()
            await binding2.close()

    asyncio.run(asyncio.wait_for(scenario(), 30))


def test_hosted_tui_bookmark_list_show_set_and_remove(tmp_path) -> None:
    from loushang.harnesstui.mux.shell import HostedMuxShellV1
    from loushang.tui.input import InputEvent

    from .test_hosted_session_commands import _remote, _screen, _service, _submit

    async def esc(shell) -> None:
        shell.handle(InputEvent(kind="key", key="esc"))
        async with asyncio.timeout(3):
            while shell.pending_actions:
                await asyncio.sleep(0.01)

    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        first = await _message(manager, "Why is the build red?")
        await manager.append_extension_data("internal.note", {"hidden": True})
        second = await _message(manager, "  padded follow-up  ")
        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        async with _service(binding) as (_, scope, selector, _):
            async with _remote(scope) as remote:
                shell = HostedMuxShellV1(
                    remote,
                    selector=selector,
                    product_id="coding",
                    scopes=((binding.identity.scope, binding.identity.scope_fingerprint),),
                )
                await shell.start()
                try:
                    await _submit(shell, f"/bookmark set {first} decision")
                    await esc(shell)
                    await _submit(shell, f"/bookmark set {second} padded")
                    await esc(shell)
                    assert manager.get_bookmarks() == {first: "decision", second: "padded"}

                    await _submit(shell, "/bookmark list")
                    screen = _screen(shell)
                    assert first in screen and "decision" in screen
                    assert second in screen and "padded" in screen
                    await esc(shell)

                    await _submit(shell, f"/bookmark show {first}")
                    screen = _screen(shell)
                    assert "Why is the build red?" in screen
                    assert second in screen, screen
                    assert "internal.note" not in screen
                    await esc(shell)

                    await _submit(shell, f"/bookmark rename {first} final")
                    await esc(shell)
                    await _submit(shell, "/bookmark list decision")
                    assert first not in _screen(shell)
                    await esc(shell)
                    await _submit(shell, "/bookmark list final")
                    assert first in _screen(shell)
                    await esc(shell)

                    await _submit(shell, f"/bookmark remove {first}")
                    await esc(shell)
                    await _submit(shell, "/bookmark list")
                    screen = _screen(shell)
                    assert first not in screen
                    assert second in screen
                finally:
                    await shell.close()
        assert manager.get_leaf_id() == second

    asyncio.run(asyncio.wait_for(scenario(), 20))


def test_deep_history_bookmark_lookup_and_pagination_beyond_gui_snapshot(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        shared_text = "重要结论：缓存需要重建。"
        early_user = await _message(manager, shared_text)
        early_assistant = await _reply(manager, shared_text)
        assert early_user != early_assistant

        extra_ids: list[str] = []
        for index in range(12):
            text = f"缓存说明 {index} " + ("内容" * 500)
            extra_ids.append(await _reply(manager, text))
        filler_ids: list[str] = []
        for index in range(1300 - 2 - len(extra_ids)):
            filler_ids.append(await _message(manager, f"filler {index}"))
        assert len(manager.get_entries()) == 1300
        leaf_before = manager.get_leaf_id()
        branch_before = [row.record_id for row in manager.get_branch()]
        content_before = [row.payload for row in manager.get_entries()]

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            # GUI snapshots stay bounded to recent rows and omit the early records.
            snapshot = (await hosted.snapshot_execution()).source
            # 128 recent rows plus one omission notice row.
            assert len(snapshot.records) <= 129
            assert any("Earlier messages omitted" in row.text for row in snapshot.records)
            assert early_user not in {row.record_id for row in snapshot.records}
            assert early_assistant not in {row.record_id for row in snapshot.records}

            revision = manager.revision
            marked = [
                (early_user, "早期用户"),
                (early_assistant, "早期助手"),
                *((record_id, f"缓存{index}") for index, record_id in enumerate(extra_ids)),
            ]
            for record_id, name in marked:
                result = await _write(
                    hosted,
                    f"mark-{record_id}",
                    {
                        "op": "set",
                        "recordId": record_id,
                        "expectedRevision": revision,
                        "name": name,
                    },
                )
                assert result["status"] == "ok"
                revision = result["revision"]

            seen: list[str] = []
            pages = 0
            cursor: str | None = None
            while True:
                payload: dict[str, object] = {"op": "list", "query": "缓存"}
                if cursor is not None:
                    payload["cursor"] = cursor
                page = await _read(hosted, payload)
                pages += 1
                assert len(json.dumps(page, ensure_ascii=False).encode()) <= 12_000
                seen.extend(item["recordId"] for item in page["bookmarks"])
                if page["complete"]:
                    break
                cursor = page["next"]
            assert pages >= 2
            assert seen.count(early_user) == 1
            assert seen.count(early_assistant) == 1
            assert set(seen) == {early_user, early_assistant, *extra_ids}

            shown_user = await _read(hosted, {"op": "show", "recordId": early_user})
            shown_assistant = await _read(hosted, {"op": "show", "recordId": early_assistant})
            assert shown_user["record"]["text"] == shared_text
            assert shown_assistant["record"]["text"] == shared_text
            assert shown_user["next"]["recordId"] == early_assistant
            assert shown_assistant["previous"]["recordId"] == early_user
            assert manager.get_leaf_id() == leaf_before
            assert [row.record_id for row in manager.get_branch()] == branch_before
            assert [row.payload for row in manager.get_entries()[:1300]] == content_before
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 120))


def test_bookmark_search_matches_canonical_equivalent_unicode(tmp_path) -> None:
    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        composed = "caf\u00e9 note"
        decomposed = "cafe\u0301 note"
        first = await _message(manager, composed)
        second = await _message(manager, decomposed)
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            for record_id, tag in ((first, "one"), (second, "two")):
                marked = await _write(
                    hosted,
                    f"mark-{tag}",
                    {
                        "op": "set",
                        "recordId": record_id,
                        "expectedRevision": revision,
                        "name": f"caf\u00e9-{tag}",
                    },
                )
                revision = marked["revision"]

            for query in ("caf\u00e9", "cafe\u0301", "CAF\u00c9"):
                page = await _read(hosted, {"op": "list", "query": query})
                found = {item["recordId"] for item in page["bookmarks"]}
                assert found == {first, second}, (query, found)

            shown = await _read(hosted, {"op": "show", "recordId": first})
            assert shown["record"]["text"] == composed
            shown_decomposed = await _read(hosted, {"op": "show", "recordId": second})
            assert shown_decomposed["record"]["text"] == decomposed
            # Stored original text and record ids are never rewritten.
            assert manager.get_entry(first).payload.content[0].text == composed
            assert manager.get_entry(second).payload.content[0].text == decomposed
            assert manager.get_bookmarks() == {first: "caf\u00e9-one", second: "caf\u00e9-two"}
        finally:
            await hosted.close()
            await binding.close()

    asyncio.run(asyncio.wait_for(scenario(), 20))


def test_history_replay_shared_read_write_and_restore_keeps_original_name(tmp_path) -> None:
    from loushang.coding.hosted.execution import _detached_bookmarks
    from loushang.harness.session._coding_resume_history import (
        read_coding_resume_snapshot,
    )

    async def scenario() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=True
        )
        first = await _message(manager, "  old question  ")
        await _reply(manager, "old answer")
        revision = len(manager.get_entries())

        binding, _ = await _binding(tmp_path, manager=manager, persist=True)
        hosted = CodingHostedExecutionSessionV1(binding)
        try:
            marked = await _write(
                hosted,
                "mark",
                {
                    "op": "set",
                    "recordId": first,
                    "expectedRevision": revision,
                    "name": "原名",
                },
            )
            assert marked["status"] == "ok"
        finally:
            await hosted.close()
            await binding.close()

        path = manager.get_session_file()
        history = read_coding_resume_snapshot(path, max_bytes=1024 * 1024)
        # Detached/history replay shares the same persisted bookmark data and
        # exposes read-only list/show only.
        listed = _detached_bookmarks(
            history.records, json.dumps({"v": 1, "op": "list"}),
            selected_records=history.selected_records,
        )
        assert listed["v"] == 1 and listed["detached"] is True
        assert [item["recordId"] for item in listed["bookmarks"]] == [first]
        assert listed["bookmarks"][0]["name"] == "原名"
        shown = _detached_bookmarks(
            history.records,
            json.dumps({"v": 1, "op": "show", "recordId": first}),
            selected_records=history.selected_records,
        )
        assert shown["record"]["text"] == "  old question  "
        assert shown["detached"] is True
        with pytest.raises(ValueError):
            _detached_bookmarks(
                history.records,
                json.dumps({"v": 1, "op": "set", "recordId": first, "name": "改"}),
                selected_records=history.selected_records,
            )
        with pytest.raises(ValueError):
            _detached_bookmarks(
                history.records,
                json.dumps({"v": 1, "op": "remove", "recordId": first}),
                selected_records=history.selected_records,
            )
        # Restore/load path re-reads the same original name from persisted data.
        reloaded = await SessionManager.load(path)
        assert reloaded.get_bookmarks() == {first: "原名"}
        await reloaded.dispose_runtime_profile()

    asyncio.run(asyncio.wait_for(scenario(), 30))
