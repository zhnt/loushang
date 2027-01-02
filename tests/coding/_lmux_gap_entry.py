"""Opt-in installed terminal probe that injects one cursor gap at turn completion."""

from dataclasses import replace
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

from loushang.appserver.protocol import SessionEventKindV1
from loushang.appserver.remote_client import RemoteAppClientV1


def main():
    entry = run_path(str(Path(__file__).with_name("_lmux_product_entry.py")))["main"]
    read = RemoteAppClientV1.read_events
    injected = False

    async def with_gap(client, **kwargs):
        nonlocal injected
        events = await read(client, **kwargs)
        for index, item in enumerate(events):
            if not injected and item.event.kind is SessionEventKindV1.TURN_COMPLETED:
                # Simulate a skipped cursor at the terminal boundary only.
                injected = True
                gap = replace(item, event=replace(item.event, cursor=item.event.cursor + 1))
                return (*events[:index], gap, *events[index + 1:])
        return events

    with patch.object(RemoteAppClientV1, "read_events", with_gap):
        return entry(["new", "-s", "perf"])


if __name__ == "__main__":
    raise SystemExit(main())
