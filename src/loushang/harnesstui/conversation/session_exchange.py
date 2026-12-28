"""Client-side files for Hosted TUI transcript exchange. Paths never leave this machine."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import os
import shlex
import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path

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


async def download(path: Path, data: dict[str, object], exchange: Exchange) -> None:
    """Verify before atomic publication. Never overwrite an existing file."""
    token, size = data["token"], data["size"]
    if not isinstance(size, int) or not 0 < size <= 81 * 1024 * 1024:
        raise ValueError("invalid download")
    digest = hashlib.sha256()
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
    await exchange(f"end {token}")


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

    async def stage(self, args: str, submit: Callable[[str], None]) -> None:
        receipt = await upload(archive_path(args), self.archive)
        if self.current():
            submit(receipt)

    async def save(self, data: dict[str, object]) -> str:
        if self.destination is None:
            raise ValueError("Missing destination")
        await download(self.destination, data, self.archive)
        return str(self.destination)

    async def answer(self, token: str) -> str:
        while self.current():
            reply = await self.request("aside", f"get {token}")
            if not reply.get("pending"):
                return str(reply.get("answer") or "Question failed")
            await asyncio.sleep(0.25)
        return ""
