"""Optional cross-check of pagination under an authorized process lease."""

import asyncio
import sys
from pathlib import Path

from loushang.harness.workspace.process import (
    AuthorizedProcessLauncher,
    ProcessLaunchRequest,
)
from loushang.ppt.document import Outline
from loushang.ppt.document.layout import paginate

_PROGRAM = """import sys
counts = map(int, sys.stdin.buffer.read(64).split())
print(1 + sum((n + 3) // 4 for n in counts))
"""


def preflight_request(root: Path) -> ProcessLaunchRequest:
    return ProcessLaunchRequest(
        command=(sys.executable, "-I", "-S", "-c", _PROGRAM),
        cwd=str(root),
        effective_environment=(),
    )


async def check_pages(
    outline: Outline, root: Path, launcher: AuthorizedProcessLauncher
) -> int:
    expected = 1 + len(paginate(outline, repair=True))
    counts = " ".join(str(len(s.points)) for s in outline.sections).encode("ascii")
    async with asyncio.timeout(15):
        handle = await launcher.start(
            preflight_request(root), correlation_id="ppt-preflight"
        )
        try:
            await handle.write_stdin(counts)
            await handle.close_stdin()
            output = bytearray()
            while chunk := await handle.read_stdout(32):
                output.extend(chunk)
                if len(output) > 32:
                    raise ValueError("Preflight output too large")
            if (await handle.wait()).return_code or output.strip() != str(
                expected
            ).encode():
                raise ValueError("Preflight failed")
            return expected
        finally:
            await handle.close()
