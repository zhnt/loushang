"""Linux-only live lock holders for the private CLI benchmark."""

from __future__ import annotations

import json
import os
import sys
import traceback
from contextlib import contextmanager
from pathlib import Path


def check_capacity(remaining):
    """Leave headroom for foreground CLI and other users of this Linux host."""
    cgroups = Path("/sys/fs/cgroup")
    for line in Path("/proc/self/cgroup").read_text().splitlines():
        if not line.startswith("0::/"):
            continue
        group = cgroups / line[4:]
        while group.is_relative_to(cgroups):
            maximum = group / "pids.max"
            if maximum.exists() and (value := maximum.read_text().strip()) != "max":
                current = int((group / "pids.current").read_text())
                if int(value) - current < remaining + 256:
                    raise RuntimeError("Insufficient process capacity for fixture")
            group = group.parent
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:") and int(line.split()[1]) < 512 * 1024:
            raise RuntimeError("Insufficient available memory for fixture")


def leases(pid):
    result = {}
    for fd in Path(f"/proc/{pid}/fd").iterdir():
        try:
            path = fd.readlink()
        except FileNotFoundError:
            continue
        if path.suffix == ".lease":
            result[int(fd.name)] = path
    return result


def hold(root, layout, number, reader, ready):
    from benchmark_session_lifecycle import fixture

    try:
        inherited = leases("self")
        with fixture(
            root, 0, 1, installed=layout, offset=number, startup_id=f"holder-{number}"
        ):
            own = leases("self").items() - inherited.items()
            if len(own) != 3 or any(not p.is_relative_to(root) for _, p in own):
                raise RuntimeError(f"Unexpected holder leases {own}")
            # Keep only this process's locks across exec. The shared input
            # reaches EOF when the parent closes its writer or exits.
            for fd, _ in own:
                os.set_inheritable(fd, True)
            os.dup2(reader, 0)
            os.write(ready, b"1")
            os.execv("/bin/dash", ["dash", "-c", "read -r line || exit 0"])
    except BaseException:
        traceback.print_exc()
    os._exit(1)


def verify(pids):
    names = set()
    for pid in pids:
        files = leases(pid)
        if len(files) != 3:
            raise RuntimeError("Missing holder locks")
        for fd, path in files.items():
            info = Path(f"/proc/{pid}/fdinfo/{fd}").read_text()
            if "FLOCK" not in info or path.name in names:
                raise RuntimeError(f"Missing or duplicate lock {path}")
            names.add(path.name)
    return names


@contextmanager
def independent_holders(root, project, layout, offset, count):
    if len(list(Path("/proc/self/task").iterdir())) != 1:
        raise RuntimeError("Fixture setup requires a single-threaded parent")
    pids = []
    reader, writer = os.pipe()
    try:
        for n in range(count):
            if n % 25 == 0:
                check_capacity(count - n)
            ack, ready = os.pipe()
            try:
                pid = os.fork()
                if not pid:
                    hold(root, layout, offset + n, reader, ready)
                pids.append(pid)
            except OSError:
                os.close(ack)
                raise
            finally:
                os.close(ready)
            with os.fdopen(ack, "rb") as pipe:
                # The write descriptor closes at exec. Verify the new image
                # too, since an exec failure also closes it on child exit.
                if pipe.read() != b"1" or not Path(f"/proc/{pid}/exe").samefile(
                    "/bin/dash"
                ):
                    raise RuntimeError("Failed to establish independent holder")
        names = verify(pids)
        (project / "live-leases").write_text(json.dumps(sorted(names)))
        yield
        if verify(pids) != names:
            raise RuntimeError("Live holder identities changed")
    finally:
        os.close(reader)
        os.close(writer)
        statuses = [os.waitpid(pid, 0)[1] for pid in pids]
    if any(statuses):
        raise RuntimeError("Holder exited abnormally")
    print(json.dumps(dict(holders=count, locks=len(names))), file=sys.stderr)
