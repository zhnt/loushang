"""Exclusive child endpoint used by the opt-in private-pipe acceptance probe."""

import asyncio
import sys

from loushang.appserver.framing import AppConnectionClosedError
from loushang.appserver.observation.client import ObservationClientV1
from loushang.appserver.stdio import InheritedStdioTransportV1


async def main() -> None:
    client = ObservationClientV1(
        InheritedStdioTransportV1(input_fd=sys.stdin.fileno(), output_fd=sys.stdout.fileno())
    )
    try:
        assert await client.read() == (0,)
        print("initial", file=sys.stderr, flush=True)
        for _ in range(10):
            if await client.read() == (1,):
                break
        else:
            raise AssertionError("missing activity")
        print("changed", file=sys.stderr, flush=True)
        for _ in range(10):
            try:
                await client.read()
            except AppConnectionClosedError:
                return
        raise AssertionError("expected revocation")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
