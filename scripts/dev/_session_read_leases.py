"""Linux-only helper for the offline handoff rehearsal, run in isolation."""

from __future__ import annotations

import errno
import fcntl
import signal
import sys


def check(descriptors: list[int]) -> None:
    # Lease-break notifications must never alter the host's signal handlers.
    # Reject the whole observation if a writer arrives during acquisition.
    interrupted = False

    def on_break(signum, frame):
        nonlocal interrupted
        interrupted = True

    signal.signal(signal.SIGIO, on_break)
    held = []
    try:
        for fd in descriptors:
            fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_RDLCK)
            held.append(fd)
            if interrupted:
                raise BlockingIOError(errno.EAGAIN, "Lease break requested")
        if (
            any(fcntl.fcntl(fd, fcntl.F_GETLEASE) != fcntl.F_RDLCK for fd in held)
            or interrupted
        ):
            raise BlockingIOError(errno.EAGAIN, "Read lease lost")
    finally:
        for fd in held:
            fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_UNLCK)


if __name__ == "__main__":
    descriptors = [int(line) for line in sys.stdin]
    try:
        check(descriptors)
    except BlockingIOError:
        sys.exit(75)
    except OSError as exc:
        sys.exit(f"Read lease unavailable (errno {exc.errno})")
    print(len(descriptors))
