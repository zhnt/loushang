"""Explicit, offline ARD-049 effect and cost comparison. Run from the repository root."""

import asyncio
import sys

import pytest

from .entry_acceptance.embedded import embedded
from .probe_harness_consumers import _private_home


@pytest.mark.skipif(
    sys.platform != "linux", reason="Linux local transport and workspace fixture"
)
@pytest.mark.parametrize("approve", [True, False], ids=["approve", "deny"])
@pytest.mark.parametrize("entry", ["embedded", "lmux", "rust"])
def test_entry(standalone_workspace, monkeypatch, entry, approve):
    _private_home(standalone_workspace, monkeypatch)

    async def run():
        async with asyncio.timeout(90):
            if entry == "embedded":
                return await embedded(standalone_workspace, approve)
            from .entry_acceptance.hosted import hosted

            return await hosted(standalone_workspace, approve, entry, monkeypatch)

    sample = asyncio.run(run())
    print(entry, approve, "listeners", sorted(sample.listeners), sample.times)
