"""Hosted TUI file, queue and side-question exchange bound to the originating view."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import shlex
import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from secrets import token_hex

Exchange = Callable[[str], Awaitable[dict[str, object]]]


def archive_path(args: str) -> Path:
    """Accept a single quoted filename, defaulting to a local HTML export."""
    paths = shlex.split(args, posix=os.name != "nt") if args else ["session.html"]
    if len(paths) != 1:
        raise ValueError("expected one file")
    return Path(paths[0].strip('"')).expanduser()


async def upload(path: Path, exchange: Exchange) -> str:
    if path.suffix.lower() not in {".zip", ".jsonl"} or not path.is_file():
        raise ValueError("expected a session archive")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        token = (await exchange("begin " + path.suffix[1:].lower()))["token"]
        offset = 0
        while chunk := source.read(6000):
            digest.update(chunk)
            data = base64.b64encode(chunk).decode("ascii")
            reply = await exchange(f"put {token} {offset} {data}")
            offset += len(chunk)
            if reply.get("offset") != offset:
                raise ValueError("incomplete upload")
    return f"{token} {digest.hexdigest()}"


async def download(path: Path, data: dict[str, object], exchange: Exchange) -> bool:
    """Verify before atomic publication. Never overwrite an existing file."""
    token, size = data["token"], data["size"]
    if not isinstance(size, int) or not 0 < size <= 81 * 1024 * 1024:
        raise ValueError("invalid download")
    digest = hashlib.sha256()
    published = False
    try:
        with tempfile.TemporaryDirectory(dir=path.parent) as folder:
            temporary = Path(folder) / "archive"
            with temporary.open("xb") as target:
                while target.tell() < size:
                    part = await exchange(f"get {token} {target.tell()}")
                    chunk = base64.b64decode(str(part["chunk"]), validate=True)
                    if not chunk or target.tell() + len(chunk) > size:
                        raise ValueError("invalid chunk")
                    digest.update(chunk)
                    target.write(chunk)
            if digest.hexdigest() != data["sha256"]:
                raise ValueError("corrupt export")
            os.link(temporary, path)
            published = True
        await exchange(f"end {token}")
    except Exception:
        if not published:
            raise
        # A failed cleanup cannot undo the atomic link or justify a second save.
        return False
    return True


async def history_draft(data: dict[str, object], read: Exchange, limit: int) -> str:
    """Validate the complete original text before exposing anything to the editor."""
    ref = data.get("draftRef")
    if ref is None:
        return str(data.get("draft") or "")
    if not isinstance(ref, dict) or ref.get("version") != 1:
        raise ValueError("unsupported draft")
    size, digest, source = ref["size"], ref["sha256"], ref["source"]
    if type(size) is not int or not 0 < size <= limit:
        raise ValueError("draft_limit")
    if not isinstance(source, str) or not source or data.get("selected", source) != source:
        raise ValueError("invalid draft source")
    raw = bytearray()
    while len(raw) < size:
        offset = len(raw)
        part = await read(f"draft-v1:{offset}:{digest}:{source}")
        chunk = base64.b64decode(str(part["chunk"]), validate=True)
        if part.get("offset") != offset or len(chunk) != min(8192, size - offset):
            raise ValueError("invalid draft page")
        raw.extend(chunk)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("corrupt draft")
    return raw.decode()


async def _inspect_queue(exchange: Exchange) -> tuple[str, str]:
    """Reassemble one version before asking the Host to remove anything."""
    data = await exchange("")
    version = data.get("version")
    if not isinstance(version, str):
        raise ValueError("missing queue version")
    if "part" in data:
        parts = []
        for index in range(1024):
            if index:
                data = await exchange(f"part:{index}")
            part = data.get("part")
            if data.get("version") != version or not isinstance(part, str) or not part:
                raise ValueError("queue changed")
            parts.append(part)
            if data.get("more") is False:
                break
        else:
            raise ValueError("incomplete queue")
        data = json.loads("".join(parts))
        if not isinstance(data, dict) or data.get("version") != version:
            raise ValueError("queue changed")
    steer, follow = data.get("steering"), data.get("followUp")
    if not isinstance(steer, list) or not isinstance(follow, list) or not all(
        isinstance(value, str) for value in steer + follow
    ):
        raise ValueError("invalid queue")
    return version, "\n".join(steer + follow)


class QueueWithdrawal:
    """Keep the inspected text until its exact withdrawal is settled in this editor."""

    def __init__(self) -> None:
        self.pending: tuple[str, str] | None = None

    async def take(
        self, exchange: Exchange, current: Callable[[], bool],
        draft: Callable[[], str], check: Callable[[str], None],
    ) -> str | None:
        """Preflight editor limits, then reconcile uncertainty without repeating the write."""
        def merge(value: str) -> str:
            result = "\n\n".join(filter(None, (value, draft())))
            check(result)
            return result

        if self.pending is None:
            version, text = await _inspect_queue(exchange)
            if not current() or not text:
                return None
            merge(text)
            token = version + " " + token_hex(16)
            self.pending = (token, text)
            try:
                reply = await exchange("take " + token)
            except (OSError, RuntimeError):
                reply = await exchange("receipt " + token)
        else:
            token, text = self.pending
            reply = await exchange("receipt " + token)
        if not current():
            return None
        if reply.get("changed") is True:
            self.pending = None
            raise ValueError("queue changed")
        if reply.get("taken") is not True:
            raise ValueError("unknown queue receipt")
        result = merge(text)  # Preserve edits made while the Host was responding.
        self.pending = None
        return result


class SessionExchange:
    """Stage client files and collect transient results while the view is current."""

    def __init__(
        self, request: Callable[[str, str], Awaitable[dict[str, object]]],
        current: Callable[[], bool],
    ) -> None:
        self.request, self.current = request, current
        self.destination: Path | None = None

    async def archive(self, args: str) -> dict[str, object]:
        if not self.current():
            raise ValueError("Session changed")
        return await self.request("archive", args)

    def export_format(self, args: str) -> str:
        path = archive_path(args)
        if path.exists():
            raise ValueError("Export destination already exists")
        suffix = path.suffix[1:].lower()
        if suffix not in {"html", "jsonl", "zip"}:
            raise ValueError("Expected .html, .jsonl or .zip")
        self.destination = path
        return suffix

    async def stage(self, args: str) -> str:
        return await upload(archive_path(args), self.archive)

    async def save(self, data: dict[str, object]) -> str:
        if self.destination is None:
            raise ValueError("Missing destination")
        cleaned = await download(self.destination, data, self.archive)
        return str(self.destination) + ("" if cleaned else " (saved, cleanup incomplete)")

    async def answer(self, token: str) -> str:
        """Release the original Host question if its view or polling task goes away."""
        finished = False
        try:
            while self.current():
                reply = await self.request("aside", f"get {token}")
                if not reply.get("pending"):
                    finished = True
                    return str(reply.get("answer") or "Question failed")
                if self.current():
                    await asyncio.sleep(0.25)
            return ""
        finally:
            if not finished:
                try:
                    async with asyncio.timeout(1):
                        await self.request("aside", f"cancel {token}")
                except Exception:
                    # Expiry or disconnect must not mask the original error/cancellation.
                    pass
