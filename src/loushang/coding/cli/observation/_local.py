"""One local Linux rendezvous. Addresses alone never authorize reading."""

from __future__ import annotations

import asyncio
import os
import re
import socket
import struct
import sys
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from secrets import token_hex

_PREFIX = b"\0loushang.activity.v1."


def _verify(peer: socket.socket, expected: int | None) -> None:
    pid, uid, _ = struct.unpack("iII", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    if uid != os.geteuid() or pid <= 0 or pid == os.getpid() or expected not in (None, pid):
        raise PermissionError("unconfirmed peer")


@asynccontextmanager
async def channel(
    target: str | None, announce: Callable[[str], None], *, service: bool = False,
) -> AsyncIterator[tuple[asyncio.StreamReader, asyncio.StreamWriter]]:
    if sys.platform != "linux":
        raise OSError("requires Linux")
    prefix = b"\0loushang.activity.service.1." if service else _PREFIX
    loop = asyncio.get_running_loop()
    peer: socket.socket | None = None
    try:
        if target is None:
            code = f"{os.getpid()}-{token_hex(16)}"
            with socket.socket(socket.AF_UNIX) as listener:
                listener.setblocking(False)
                listener.bind(prefix + code.encode())
                listener.listen(1)
                announce(code)
                async with asyncio.timeout(120):
                    peer, _ = await loop.sock_accept(listener)
            _verify(peer, None)
        else:
            if not re.fullmatch(r"[1-9][0-9]{0,9}-[0-9a-f]{32}", target):
                raise ValueError("invalid pairing code")
            peer = socket.socket(socket.AF_UNIX)
            peer.setblocking(False)
            async with asyncio.timeout(4):
                await loop.sock_connect(peer, prefix + target.encode())
            _verify(peer, int(target.split("-")[0]))
        reader, writer = await asyncio.open_unix_connection(sock=peer, limit=1024)
        peer = None  # ownership passed to the stream
        try:
            yield reader, writer
        finally:
            writer.close()
    finally:
        if peer is not None:
            peer.close()


def peer_process(writer: asyncio.StreamWriter) -> int:
    native = writer.get_extra_info("socket")
    _verify(native, None)
    return int(struct.unpack("iII", native.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[0])
