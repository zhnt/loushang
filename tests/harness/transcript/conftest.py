from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@pytest.fixture
def tmp_path() -> Iterator[Path]:
    """Give native Transcript fixtures private ancestors on disk."""
    with TemporaryDirectory(prefix=".loushang-transcript-test-", dir=Path.home()) as directory:
        # Session blobs and writer leases are siblings of the transcript
        # directory. Keep those inside this test's cleanup boundary as well.
        root = Path(directory).resolve() / "transcripts"
        root.mkdir(mode=0o700)
        yield root
