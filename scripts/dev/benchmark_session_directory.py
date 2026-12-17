"""Opt-in local discovery probe. Creates only disposable header-only transcripts."""

from __future__ import annotations

import argparse
import asyncio
import gc
import json
import os
import tempfile
import time
import tracemalloc
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from loushang.harness.cli.session_resolution import resolve_latest_session_file
from loushang.harness.conversation import (
    ConversationHeader,
    ConversationJsonlHeaderCodec,
)
from loushang.harness.session.transcript_lifecycle import AgentTranscriptSessionRuntime
from loushang.harness.transcript import SessionQuery, _id_lookup, session_catalog
from loushang.harness.transcript.lifecycle import _default_session_filename


def seed(root, i):
    identifier = str(UUID(int=i))
    header = ConversationHeader(
        conversation_id=identifier,
        version=1,
        created_at="2026-07-19T00:00:00Z",
        metadata={"cwd": "/workspace"},
    )
    path = root / _default_session_filename(header)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(
            json.dumps(ConversationJsonlHeaderCodec().encode_header(header)) + "\n"
        )
    return identifier, path


def rchar():
    try:
        return int(Path("/proc/self/io").read_text().splitlines()[0].split()[1])
    except (OSError, ValueError, IndexError):
        return None


def exercise(root, size, state, *, private_home=False):
    runtime = AgentTranscriptSessionRuntime(session_dir=root, lifecycle=None)
    counts = {}

    def instrument(name, module=session_catalog):
        original = getattr(module, name)

        def counted(*args, **kwargs):
            counts[name] = counts.get(name, 0) + 1
            return original(*args, **kwargs)

        return patch.object(module, name, counted)

    original_lstat = Path.lstat

    def count_lstat(path, *args, **kwargs):
        if path.suffix == ".jsonl":
            counts["transcript_lstat"] = counts.get("transcript_lstat", 0) + 1
        return original_lstat(path, *args, **kwargs)

    def measure(operation, call):
        counts.clear()
        gc.collect()
        tracemalloc.start()
        before = rchar()
        start = time.perf_counter()
        result = None
        try:
            result = call()
        except (ValueError, RuntimeError) as exc:
            if "discovery was truncated" not in str(exc):
                raise
            if size > 4096 and (
                counts.get("load_agent_transcript_header")
                or counts.get("load_agent_transcript_file")
            ):
                raise RuntimeError(
                    "Read transcripts after known metadata truncation"
                ) from exc
            status = {"truncated": True}
        else:
            if hasattr(result, "items"):
                status = dict(
                    rows=len(result.items),
                    index=result.index_state,
                    restart=result.restart_required,
                    issues=[issue.code for issue in result.discovery_issues],
                )
            else:
                status = {"found": result is not None}
        finally:
            elapsed = time.perf_counter() - start
            _, peak = tracemalloc.get_traced_memory()
            after = rchar()
            tracemalloc.stop()
        print(
            json.dumps(
                dict(
                    size=size,
                    state=state,
                    operation=operation,
                    elapsed_ms=round(elapsed * 1000, 3),
                    peak_python_bytes=peak,
                    process_read_chars=after - before
                    if after is not None and before is not None
                    else None,
                    calls=counts,
                    **status,
                )
            ),
            flush=True,
        )
        return result

    if state == "indexed-ids":
        direct = AgentTranscriptSessionRuntime(session_dir=root, lifecycle=None)
        key = str(UUID(int=1))
        started = time.perf_counter()
        found = direct.resolve_discovered_session_source(key)
        elapsed = time.perf_counter() - started
        if key not in found.path.name:
            raise RuntimeError("Uninstrumented lookup returned a different session")
        print(
            json.dumps(
                dict(
                    operation="id-uninstrumented", size=size, elapsed_ms=elapsed * 1000
                )
            ),
            flush=True,
        )

    with (
        patch.object(Path, "lstat", count_lstat),
        instrument("_entry_status", _id_lookup),
        instrument("_bounded_candidate"),
        instrument("load_agent_transcript_header"),
        instrument("load_agent_transcript_file"),
        instrument("_decode_summary_index_item"),
    ):
        page = runtime.try_query_session_index_page
        first = measure("first", lambda: page(limit=10))
        if state == "grown" and (
            counts.get("_decode_summary_index_item")
            or not first.bounded_fallback
            or first.index_state != "stale"
        ):
            raise RuntimeError("Truncated directory loaded the old projection cache")
        if (
            state != "fresh"
            and size > 50
            and not any(
                issue.code == "discovery_truncated" for issue in first.discovery_issues
            )
        ):
            raise RuntimeError(
                "Preview omitted candidates without reporting truncation"
            )
        if first.has_more and first.items:
            cursor = first.items[-1].after_cursor
            second = measure("next", lambda: page(cursor=cursor, limit=10))
            if state == "fresh" and (
                second.restart_required or counts.get("_decode_summary_index_item")
            ):
                raise RuntimeError("Stable continuation reloaded the directory")
        identifier = str(UUID(int=1))
        sparse = measure(
            "sparse", lambda: page(SessionQuery(text=identifier), limit=10)
        )
        if state == "fresh" and (
            len(sparse.items) != 1
            or sparse.items[0].item.projection.session_id != identifier
        ):
            raise RuntimeError("Sparse query did not find the requested identity")
        if state == "fresh":
            if os.name == "posix" and counts.get("_decode_summary_index_item"):
                raise RuntimeError("Repeated search redecoded the local index")
            cold_page = AgentTranscriptSessionRuntime(
                session_dir=root, lifecycle=None
            ).try_query_session_index_page
            cold_sparse = measure(
                "sparse-cold",
                lambda: cold_page(SessionQuery(text=identifier), limit=10),
            )
            if [row.item for row in cold_sparse.items] != [
                row.item for row in sparse.items
            ]:
                raise RuntimeError("Prior search changed sparse results")
        measure(
            "latest", lambda: resolve_latest_session_file(runtime, cwd="/workspace")
        )
        if counts.get("load_agent_transcript_header"):
            raise RuntimeError("Small transcript required a second header read")
        after_listing = measure(
            "id-after-latest",
            lambda: runtime.resolve_discovered_session_source(identifier),
        )
        if (
            after_listing is not None
            and os.name == "posix"
            and counts.get("load_agent_transcript_header") != 1
        ):
            raise RuntimeError("Complete discovery lost verified identity exclusions")
        # Keep the original cold ID lookup separate from a prior full discovery.
        cold = AgentTranscriptSessionRuntime(session_dir=root, lifecycle=None)
        resolved = measure(
            "id", lambda: cold.resolve_discovered_session_source(identifier)
        )
        if (
            private_home
            and state == "fresh"
            and os.name == "posix"
            and counts.get("load_agent_transcript_header") != 1
        ):
            raise RuntimeError("Unchanged private directory reread unrelated headers")
        if state == "indexed-ids" and (
            resolved is None
            or counts.get("load_agent_transcript_header") != 1
            or counts.get("_entry_status") != size
        ):
            raise RuntimeError(
                "Large ID lookup must check each file identity and exactly one header"
            )
        if after_listing != resolved:
            raise RuntimeError("Prior discovery changed the selected source")
        if resolved is not None and identifier not in resolved.path.name:
            raise RuntimeError("Unexpected session resolved")
        if resolved is not None:
            if counts.get("load_agent_transcript_file"):
                raise RuntimeError("Reference resolution replayed a transcript")
            second_id = str(UUID(int=size))
            repeated = measure(
                "id-next", lambda: cold.resolve_discovered_session_source(second_id)
            )
            if repeated is None or second_id not in repeated.path.name:
                raise RuntimeError("Incorrect subsequent session")
            if os.name == "posix" and counts.get("load_agent_transcript_header") != 1:
                raise RuntimeError("Unchanged nonmatching headers were reread")

            if state == "indexed-ids":
                from loushang.coding.session.manager import SessionManager

                async def load_selected():
                    session = await SessionManager.load(repeated.path, persist=False)
                    try:
                        return session.get_header().conversation_id
                    finally:
                        await session.dispose_runtime_profile()

                if (
                    measure("load-selected", lambda: asyncio.run(load_selected()))
                    != second_id
                ):
                    raise RuntimeError("Opened an unexpected conversation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=1000)
    parser.add_argument("--parent", type=Path, required=True)
    parser.add_argument(
        "--index-prefix",
        type=int,
        help="Build an index before growing the directory beyond the discovery budget",
    )
    parser.add_argument(
        "--private-home",
        action="store_true",
        help="Measure a disposable catalog under a private platform home.",
    )
    parser.add_argument("--index-ids", action="store_true")
    args = parser.parse_args()
    if args.index_ids and (
        not args.private_home or args.size <= 4096 or args.index_prefix is not None
    ):
        parser.error("--index-ids needs --private-home, size > 4096 and no prefix")
    if not 1 <= args.size <= 100000:
        parser.error("size must be between 1 and 100000")
    if args.index_prefix is not None and not 1 <= args.index_prefix <= 4096 < args.size:
        parser.error("Expected 1 <= index prefix <= 4096 < directory size")
    with tempfile.TemporaryDirectory(dir=args.parent) as tmp:
        root = Path(tmp)
        if args.private_home:
            os.environ["LOUSHANG_HOME"] = str(root.resolve())
            root = root / "sessions"
            root.mkdir(mode=0o700)
        for i in range(1, args.size + 1):
            _, last_path = seed(root, i)
            if i == args.index_prefix:
                runtime = AgentTranscriptSessionRuntime(
                    session_dir=root, lifecycle=None
                )
                if len(runtime.refresh_session_index()) != i:
                    raise RuntimeError("Incomplete prefix fixture")
        if args.index_ids:
            catalog = session_catalog.AgentTranscriptSessionCatalog(root)
            started = time.perf_counter()
            if catalog.rebuild_large_id_index() != args.size:
                raise RuntimeError("Incomplete ID fixture")
            print(
                json.dumps(
                    dict(
                        operation="index-ids",
                        size=args.size,
                        elapsed_ms=(time.perf_counter() - started) * 1000,
                    )
                ),
                flush=True,
            )
            hint = _id_lookup._target(root, create=False).with_suffix(".large")
            for changed in (False, True):
                before = hint.stat()
                if changed:
                    # Preserve the fixture ID and directory cardinality while
                    # invalidating one source binding.
                    last_path.write_bytes(b" " + last_path.read_bytes())
                started = time.perf_counter()
                with patch.object(
                    session_catalog,
                    "load_agent_transcript_header",
                    wraps=session_catalog.load_agent_transcript_header,
                ) as read_header:
                    count = catalog.rebuild_large_id_index(incremental=True)
                replaced = hint.stat().st_ino != before.st_ino
                if replaced != changed:
                    raise RuntimeError("Unexpected ID index replacement")
                if count != args.size or read_header.call_count != int(changed):
                    raise RuntimeError("Unexpected incremental ID refresh reads")
                print(
                    json.dumps(
                        dict(
                            operation="refresh-ids",
                            size=args.size,
                            headers=read_header.call_count,
                            replaced=replaced,
                            elapsed_ms=(time.perf_counter() - started) * 1000,
                        )
                    ),
                    flush=True,
                )
            exercise(root, args.size, "indexed-ids", private_home=True)
            return
        if args.index_prefix is not None:
            exercise(root, args.size, "grown")
            return
        exercise(root, args.size, "missing")
        if args.size <= 4096:
            runtime = AgentTranscriptSessionRuntime(session_dir=root, lifecycle=None)
            if len(runtime.refresh_session_index()) != args.size:
                raise RuntimeError("Incomplete fixture")
            exercise(root, args.size, "fresh", private_home=args.private_home)
            seed(root, args.size + 1)
            exercise(root, args.size + 1, "stale")


if __name__ == "__main__":
    main()
