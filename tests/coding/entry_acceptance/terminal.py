"""Drive the original terminal editor and approval surface on one attachment."""

import asyncio

from loushang.appserver.local import LocalAppClientConnectionV1
from loushang.harnesstui.mux.launch import bind_mux_connection_shell
from loushang.tui import RenderConstraints
from loushang.tui.input import InputEvent

from .sample import PROMPTS, REPLIES


async def drive(sample, directory, selector, identity):
    connection = LocalAppClientConnectionV1(directory, "workspace", goal_recovery=True)
    try:
        await connection.start()
        shell = bind_mux_connection_shell(product_id="coding", enable_goals=True)(
            connection,
            selector,
            ((identity.scope, identity.scope_fingerprint),),
        )

        def key(value):
            shell.handle(InputEvent(kind="key", key=value))

        def send(text):
            shell.handle(InputEvent(kind="text", text=text))
            key("enter")

        try:
            await shell.start()
            sample.mark("open")
            for _ in range(5):
                await shell.poll()
                await asyncio.sleep(0.1)
            sample.mark("idle")
            sample.start_turn = True
            for index, prompt in enumerate(PROMPTS):
                send(prompt)
                while True:
                    await shell.poll()
                    window = shell.state.active_window
                    assert (
                        not shell.state.snapshot_required
                        and window.identity == identity
                    )
                    if window.pending_interaction_id and not sample.decisions:
                        assert not window.waiting_approvals
                        key("f2")
                        for _ in range(20):
                            shell.screen.render(
                                RenderConstraints(width=108, max_height=32)
                            )
                            if shell.screen.approval_presented():
                                break
                            key("pageDown")
                        assert shell.screen.approval_presented()
                        sample.check_approval(window.pending_interaction_text)
                        key("escape")
                        send("/approve" if sample.approve else "/deny")
                    rows = [row.text for row in window.records]
                    if (
                        not shell.pending_actions
                        and not window.running
                        and REPLIES[index] in rows
                    ):
                        assert rows.count(prompt) == rows.count(REPLIES[index]) == 1
                        break
                    await asyncio.sleep(0.02)
                sample.mark(index)
        finally:
            await shell.close()
    finally:
        await connection.close()
