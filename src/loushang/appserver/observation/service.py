"""One manager and one independently admitted reader for each service share."""

from __future__ import annotations

import asyncio
from secrets import compare_digest, token_bytes

from ..framing import AsyncioStreamTransportV1, _SizedFramedStream
from ..handoff.service import serve as serve_handoff
from . import wire
from .authority import RecipientV1, ShareV1, SharingV1
from .service_wire import require


class Exchange:
    def __init__(
        self, authority: SharingV1, data: bytes, manager: asyncio.StreamWriter,
    ) -> None:
        self._manager = manager
        self._reader: asyncio.StreamWriter | None = None
        self._input: asyncio.StreamReader | None = None
        self._challenge = token_bytes(16)
        self._approved = asyncio.Event()
        self._stopping: ShareV1 | RecipientV1 | None = None
        self.closed = False
        self._share = authority.propose(
            data[44:].decode("ascii"), int.from_bytes(data[36:44], "big"),
            int.from_bytes(data[:4], "big"), data[4:20], data[20:36],
            self._challenge, self._revoked,
        )

    def _revoked(self) -> None:
        self.closed = True
        self._approved.set()
        if self._stopping is not self._share:
            self._manager.close()
        if self._reader is not None and self._stopping in (None, self._share):
            self._reader.close()

    def close(self) -> None:
        self._share.close()

    def bind(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, pid: int, registration: bytes,
    ) -> RecipientV1:
        require(not self.closed and not self._manager.is_closing() and self._reader is None)
        view = self._share.bind(writer, pid, registration)
        self._input, self._reader = reader, writer
        return view

    async def _command(
        self, data: bytes, stream: _SizedFramedStream, port: ShareV1 | RecipientV1,
    ) -> bool:
        if data == b"X":
            # Fence first. Keep only the requesting writer for its final acknowledgement.
            self._stopping = port
            self.close()
            await stream.send(b"K")
            return False
        require(len(data) == 17 and data[:1] == b"L")
        port.renew(data[1:])
        await stream.send(b"K")
        return True

    async def manage(self, stream: _SizedFramedStream, ticket: bytes) -> None:
        await stream.send(b"I" + ticket)
        data = await stream.receive()
        require(self._input is not None and not self._input.at_eof()
                and self._reader is not None and not self._reader.is_closing()
                and not self._manager.is_closing() and data[:1] == b"Y")
        self._share.approve(data[1:])
        await stream.send(b"K")
        self._approved.set()
        while not self.closed:
            if not await self._command(await stream.receive(), stream, self._share):
                return

    async def receive(
        self, stream: _SizedFramedStream, transport: AsyncioStreamTransportV1,
        view: RecipientV1,
    ) -> None:
        await stream.send(b"C" + self._challenge)
        # Until H is issued, even one incoming byte is out of sequence.
        # Detect an abandoned receiver without waiting out the consent window.
        assert self._input is not None
        watching = asyncio.create_task(self._input.read(1))
        consent = asyncio.create_task(self._approved.wait())
        try:
            await asyncio.wait({watching, consent}, return_when=asyncio.FIRST_COMPLETED)
            require(not watching.done())
        finally:
            watching.cancel()
            consent.cancel()
            await asyncio.gather(watching, consent, return_exceptions=True)
        require(not self.closed)
        receipt = token_bytes(16)
        await stream.send(wire.ready(receipt))
        loop = asyncio.get_running_loop()
        earliest = loop.time()
        deadline = earliest + 30
        previous: tuple[int, ...] | None = None
        while not self.closed:
            async with asyncio.timeout_at(deadline):
                data = await stream.receive()
            if data != wire.request(receipt):
                if not await self._command(data, stream, view):
                    return
                continue
            if earliest > loop.time():
                await asyncio.sleep(earliest - loop.time())
            require(not self.closed and not self._input.at_eof() and not self._manager.is_closing()
                    and self._reader is not None and not self._reader.is_closing())
            receipt = token_bytes(16)
            values = view.read()
            transport.write_nowait(stream.encode_frame(wire.data(receipt, values, previous)))
            previous = values
            earliest = loop.time() + 0.25
            deadline = loop.time() + 30
            async with asyncio.timeout(wire.TIMEOUT):
                await transport.drain()


class Admission:
    def __init__(self, authority: SharingV1, pid: int, key: bytes) -> None:
        self._authority, self._pid, self._key = authority, pid, key
        self._pending: dict[bytes, Exchange] = {}
        self._active: set[Exchange] = set()
        self._closed = False

    def fence(self) -> None:
        self._closed = True
        for share in tuple(self._active):
            share.close()

    async def serve(
        self, data: bytes, pid: int, reader: asyncio.StreamReader, writer: asyncio.StreamWriter,
        stream: _SizedFramedStream, pipe: AsyncioStreamTransportV1,
    ) -> None:
        require(not self._closed)
        if data.startswith((b"G1", b"J1")):
            require(pid == self._pid and compare_digest(data[2:34], self._key))
            giving = data.startswith(b"G1")

            def alive() -> bool:
                return not self._closed and (
                    not giving or (not reader.at_eof() and not writer.is_closing())
                )

            await serve_handoff(self._authority.handoff, data, pid, reader, stream, alive)
        elif data.startswith(b"M1"):
            require(78 < len(data) <= 206 and pid == self._pid
                    and compare_digest(data[2:34], self._key) and len(self._active) < 8)
            ticket = token_bytes(32)
            exchange = Exchange(self._authority, data[34:], writer)
            self._pending[ticket] = exchange
            self._active.add(exchange)
            try:
                await exchange.manage(stream, ticket)
            finally:
                self._pending.pop(ticket, None)
                self._active.discard(exchange)
                exchange.close()
        else:
            require(len(data) == 50 and data.startswith(b"O1"))
            ticket = data[2:34]
            exchange = self._pending[ticket]
            view = exchange.bind(reader, writer, pid, data[34:])
            del self._pending[ticket]
            try:
                await exchange.receive(stream, pipe, view)
            finally:
                view.close()
