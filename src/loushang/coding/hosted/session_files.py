"""One short-lived, controller-scoped transcript transfer per Hosted Session."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from loushang.harness.session.export import (
    export_session_to_bundle,
    export_session_to_html,
    export_session_to_jsonl,
)

_LIMIT = 81 * 1024 * 1024
_EXPORT = {
    "html": export_session_to_html,
    "jsonl": export_session_to_jsonl,
    "zip": export_session_to_bundle,
}


class SessionFiles:
    """Clients exchange opaque handles, never Host filenames or arbitrary paths."""

    def __init__(self) -> None:
        self.directory: TemporaryDirectory[str] | None = None
        self.timer: asyncio.TimerHandle | None = None
        self.token = ""
        self.upload = False
        self.path: Path

    def clear(self) -> None:
        if self.timer:
            self.timer.cancel()
        if self.directory:
            self.directory.cleanup()
        self.directory = None
        self.token = ""

    def _renew(self) -> None:
        if self.timer:
            self.timer.cancel()
        self.timer = asyncio.get_running_loop().call_later(300, self.clear)

    def _begin(self, kind: str, *, upload: bool) -> None:
        if kind not in _EXPORT or (upload and kind == "html"):
            raise ValueError("invalid transcript format")
        self.clear()
        self.directory = TemporaryDirectory(prefix="loushang-session-")
        self.token = secrets.token_hex(16)
        self.path = Path(self.directory.name) / ("session." + kind)
        self.upload = upload
        self._renew()

    def _verify(self, token: str) -> None:
        if not self.token or not secrets.compare_digest(token, self.token):
            raise ValueError("expired transfer")
        self._renew()

    def digest(self) -> str:
        with self.path.open("rb") as source:
            return hashlib.file_digest(source, "sha256").hexdigest()

    def export(self, session: Any, kind: str) -> dict[str, object]:
        self._begin(kind, upload=False)
        try:
            _EXPORT[kind](session, str(self.path))
            size = self.path.stat().st_size
            if size > _LIMIT:
                raise ValueError("transcript too large")
            return {
                "token": self.token,
                "size": size,
                "sha256": self.digest(),
                "format": kind,
            }
        except BaseException:
            self.clear()
            raise

    def exchange(self, args: str) -> dict[str, object]:
        """Transfer ordered slices within the 8 KiB request / 16 KiB result bounds."""
        action, token, *fields = args.split()
        if action == "begin" and not fields:
            self._begin(token, upload=True)
            self.path.touch(mode=0o600, exist_ok=False)
            return {"token": self.token}
        self._verify(token)
        if action == "end":
            self.clear()
            return {"closed": True}
        if action == "get" and not self.upload and len(fields) == 1:
            with self.path.open("rb") as source:
                source.seek(int(fields[0]))
                return {"chunk": base64.b64encode(source.read(11264)).decode("ascii")}
        if action == "put" and self.upload and len(fields) == 2:
            chunk = base64.b64decode(fields[1], validate=True)
            offset = self.path.stat().st_size
            if int(fields[0]) != offset or offset + len(chunk) > _LIMIT:
                raise ValueError("invalid transcript offset")
            with self.path.open("ab") as target:
                target.write(chunk)
            return {"offset": offset + len(chunk)}
        raise ValueError("invalid transcript transfer")

    async def restore(self, manager: Any, args: str) -> Any:
        """Detach the complete upload before awaiting publication of a new writer."""
        token, digest = args.split()
        self._verify(token)
        if not self.upload or self.directory is None or self.digest() != digest:
            raise ValueError("invalid transcript checksum")
        directory, path = self.directory, self.path
        self.directory = None
        self.clear()
        with directory:
            create = getattr(manager, "create_sibling", manager.import_copy)
            return await create(path)
