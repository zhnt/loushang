"""Standalone read-only process. Test parent owns the private introduction pipes."""
import asyncio
import sys

from loushang.appserver.local import open_activity_stream
from loushang.appserver.observation.service_client import Receiver
from loushang.appserver.observation.service_wire import Introduction


async def main() -> None:
    invitation = Introduction.parse(sys.stdin.buffer.read(52))
    registration = sys.stdin.buffer.read(16)
    receiver = Receiver(await open_activity_stream(invitation.endpoint))
    try:
        challenge = await receiver.claim(invitation, registration)
        sys.stdout.buffer.write(challenge)
        sys.stdout.buffer.flush()
        await receiver.ready()
        assert await receiver.read() == (0,)
        sys.stdout.buffer.write(b"R")
        sys.stdout.buffer.flush()
        await receiver.stop()
    finally:
        await receiver.close()


if __name__ == "__main__":
    asyncio.run(main())
