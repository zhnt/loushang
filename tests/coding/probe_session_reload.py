"""Inspect local Session replacement with an active transcript."""

import asyncio
import sys
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from loushang.coding.composition.bootstrap import (
    create_agent_session_runtime,
    create_services,
)
from loushang.coding.ui.mode import run_coding_tui
from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.harnesstui.conversation.intents import PromptIntent
from tests.coding.test_agent_session_runtime import _model, _user_message
from tests.coding.test_package_external_data_wheel import (
    _p2_cli,
    _p2_wheel_source,
    _p2_workspace,
)


@pytest.mark.skipif(sys.platform != "linux", reason="owned local transcript")
@pytest.mark.parametrize("screen", [False, True])
def test_local_skill_upgrade(monkeypatch, screen):
    with TemporaryDirectory() as root:
        trial(Path(root), monkeypatch, screen)


def trial(tmp_path, monkeypatch, screen):
    (tmp_path / "home").mkdir(mode=0o700)
    workspace, _, settings = _p2_workspace(tmp_path, monkeypatch)

    def build(v):
        return str(
            _p2_wheel_source(
                tmp_path, plugin_id="reviewpack", skill_name="review", version_id=v
            )
        )

    def cli(*args):
        result = _p2_cli(workspace, *args)
        assert result[0] == 0, result[2]

    cli("--install-package", build("1"), "--package-scope", "project")
    cli("--enable-plugin", "reviewpack")
    wheel = build("2")

    async def scenario():
        runtime = create_agent_session_runtime(
            session_dir=tmp_path / "separate" / "sessions",
            persist=True,
            model=_model(),
            services=create_services(settings_manager=settings),
        )
        try:
            first = await runtime.create_session(cwd=str(workspace))
            m = first.session_manager
            await m.append_message(_user_message("hello"))
            await first.prepare_model_call_runtime()
            assert (
                "Review v1"
                in (await first._preflight_user_input_async("/skill:review"))
                .loaded_skills[0]
                .content
            )
            await asyncio.to_thread(
                cli, "--update-package", wheel, "--package-scope", "project"
            )
            leaf = m.get_leaf_id()
            controller = build_coding_ui_controller(
                session=first, runtime=runtime, plugin_workspace=workspace,
            )
            info = PromptIntent("/plugins info reviewpack")
            before = (await controller.dispatch(info)).status_message
            assert before and "Workspace 2 · Session 1 · Update pending" in before, before
            request = PromptIntent("/reload session")
            reservation = first.runtime.execution_admission.reserve_candidate()
            refused = await controller.dispatch(request)
            assert refused.error_message and refused.exit_code is None
            assert runtime.current_session is first
            first.runtime.execution_admission.release(reservation)
            from loushang.harnesstui.conversation.control import ConversationTextAction
            from tests.coding.test_ui_mode import _TTYStringIO

            async def screen_input(*, action_host, app, handle_surface_intent, **kwargs):
                from loushang.tui import InputEvent, RenderConstraints

                async def browse():
                    await action_host.submit(ConversationTextAction("/plugins manage"))
                    view = app.active_surface
                    assert view is not None, app.state.status_message
                    view.handle_input(InputEvent(kind="text", text="reviewpack"))
                    rendered = view.render(RenderConstraints(width=92, max_height=17))
                    assert any("Update pending" in line.text for line in rendered.lines)
                    view.handle_input(InputEvent(kind="key", key="enter"))
                    assert "reviewpack" in view.title and "Update pending" in view.subtitle
                    return view

                enter = InputEvent(kind="key", key="enter")
                view = await browse()
                app.composer.set_text("new draft")
                view.handle_input(enter)
                assert app.composer.value == "new draft"
                await handle_surface_intent(view.handle_input(InputEvent(kind="key", key="escape")))
                app.composer.clear()
                view.handle_input(enter)
                assert not app.composer.value
                view = await browse()
                view.handle_input(InputEvent(kind="key", key="down"))
                view.handle_input(InputEvent(kind="key", key="down"))
                view.handle_input(enter)
                assert app.active_surface is None
                assert app.composer.value.strip() == "/reload session"
                assert runtime.current_session is first and m.get_leaf_id() == leaf
                command = app.composer.value
                app.composer.clear()
                assert (
                    await action_host.submit(ConversationTextAction(command))
                    is None
                )
                assert (
                    await action_host.submit(ConversationTextAction("/session")) is None
                )
                return 0

            output, errors = _TTYStringIO() if screen else StringIO(), StringIO()
            code = await run_coding_tui(
                session=first,
                runtime=runtime,
                prepared_screen_runner=screen_input if screen else None,
                stdin=_TTYStringIO()
                if screen
                else StringIO("/plugins manage\n/reload session\n/session\n/quit\n"),
                stdout=output,
                stderr=errors,
            )
            assert code == 0 and not errors.getvalue(), (
                output.getvalue(),
                errors.getvalue(),
            )
            if not screen:
                assert "Update pending" in output.getvalue(), output.getvalue()
            after = (await controller.dispatch(info)).status_message
            assert after and "Workspace 2 · Session 2 · Matched" in after, after
            second = runtime.current_session
            assert second is not None and second is not first
            n = second.session_manager
            assert n.get_session_file() == m.get_session_file()
            assert n.get_leaf_id() == leaf
            assert m.header.conversation_id == n.header.conversation_id
            await second.prepare_model_call_runtime()
            assert (
                "Review v2"
                in (await second._preflight_user_input_async("/skill:review"))
                .loaded_skills[0]
                .content
            )
            await n.append_message(_user_message("after"))
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "phase",
    [
        "veto",
        "pending",
        "release",
        "observer",
        "cancel",
        "close",
        "writer_busy",
        "mismatch",
        "activation",
        "rebind",
        "ok",
    ],
)
def test_release_boundary(phase):
    from types import SimpleNamespace

    from loushang.harness.session.lifecycle import (
        SessionLifecycleDecision,
        SessionLifecycleHooks,
        SessionLifecycleRuntime,
    )
    from loushang.harnesstui.conversation.session_reload import SessionReload

    prior = SimpleNamespace(
        list_commands=lambda: [SimpleNamespace(name="reload", source="builtin")]
    )
    candidate = object()
    events = []

    def dispose(session):
        if session is prior and phase == "close" and "failed" not in events:
            events.append("failed")
            raise RuntimeError("/private")
        events.append("old" if session is prior else "new")

    async def reopen(transition):
        assert events == ["closing", "old"]
        if phase == "writer_busy":
            raise RuntimeError("/private")
        return candidate

    def check(retiring):
        if phase == "pending" and not retiring:
            raise RuntimeError("pending")

    def observe():
        assert runtime.retiring_for_reload and runtime.current_session is prior
        if phase == "observer":
            raise RuntimeError("/private")
        if phase == "cancel":
            raise asyncio.CancelledError()

    def stop(at):
        if phase == at and runtime.retiring_for_reload:
            raise RuntimeError("/private")

    runtime = SessionLifecycleRuntime(
        current_session=prior,
        store=SimpleNamespace(get_session_ref=lambda _: "original"),
        hooks=SessionLifecycleHooks(
            before_transition=lambda *_: SessionLifecycleDecision(
                cancelled=phase == "veto"
            ),
            before_release=lambda *_: stop("release"),
            activate_session=lambda *_: stop("activation"),
            dispose_session=dispose,
        ),
    )
    unsubscribe = runtime.transition_host.subscribe_before_invalidate(observe)
    runtime.transition_host.set_rebind(lambda *_: stop("rebind"))

    async def replace(original):
        return await runtime.reload_current(
            original,
            reference="original",
            require_idle=check,
            close_input=lambda: events.append("closing"),
            reopen=reopen,
            validate=lambda session: stop("mismatch"),
        )

    async def run():
        handler = SessionReload(lambda: runtime.current_session, replace)
        result = await handler.submit("/reload session", attached=False)
        assert "/private" not in str(result)
        if phase in {"veto", "pending"}:
            assert not events and result.error_message and result.exit_code is None
            assert runtime.current_session is prior
        elif phase == "ok":
            assert result.status_message and runtime.current_session is candidate
        else:
            assert result.exit_code == 1 and "--resume" in result.error_message
            if phase in {"release", "observer", "cancel"}:
                assert runtime.current_session is prior
            if phase == "mismatch":
                assert events[-1] == "new" and runtime.current_session is None
        unsubscribe()
        await runtime.dispose()
        assert events.count("old") == 1

    asyncio.run(run())


def test_reload_dispatch():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from tests.coding.test_ui_controller import _Session

    session = _Session()
    command = SimpleNamespace(name="reload", source="builtin", description="Refresh")
    session.list_commands = lambda: [command]
    session.execute_command_async = AsyncMock(return_value={"message": "ordinary"})
    runtime = SimpleNamespace(
        get_current_session=lambda: session, reload_current_session=AsyncMock()
    )
    controller = build_coding_ui_controller(session=session, runtime=runtime)

    async def run():
        assert (
            await controller.dispatch(PromptIntent("/reload"))
        ).status_message == "ordinary"
        for invalid in (
            "/reload session extra",
            "/reload\tsession",
            "/reload session\n",
        ):
            assert (await controller.dispatch(PromptIntent(invalid))).error_message
        text = "/reload session"
        assert (
            await controller.dispatch(PromptIntent(text, images=(object(),)))
        ).error_message
        assert (await controller.steer(text)).error_message
        assert (await controller.follow_up("/follow " + text)).error_message
        command.source = "extension"
        assert (await controller.dispatch(PromptIntent(text))).error_message
        runtime.reload_current_session.assert_not_called()
        session.execute_command_async.assert_awaited_once()
        assert not session.prompts and not session.steers and not session.follow_ups

    asyncio.run(run())


def test_target_drift(tmp_path):
    from types import SimpleNamespace

    from loushang.harness.session._reload import ReloadTarget

    path = tmp_path / "sample.jsonl"
    path.write_text("one")
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    manager = SimpleNamespace(
        persist=True,
        get_session_file=lambda: path,
        get_cwd=lambda: str(workspace),
        get_header=lambda: SimpleNamespace(conversation_id="original"),
        get_leaf_id=lambda: "first",
    )
    target = ReloadTarget.capture(manager)
    target.validate(manager)
    manager.get_leaf_id = lambda: "different"
    with pytest.raises(RuntimeError):
        target.validate(manager)
    workspace.rename(tmp_path / "moved")
    workspace.mkdir()
    with pytest.raises(RuntimeError):
        target.require_paths()
    target = ReloadTarget.capture(manager)
    path.rename(tmp_path / "old")
    path.write_text("one")
    with pytest.raises(RuntimeError):
        target.require_paths()
    manager.persist = False
    with pytest.raises(ValueError):
        ReloadTarget.capture(manager)
