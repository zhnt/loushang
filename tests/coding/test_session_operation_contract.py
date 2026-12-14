from __future__ import annotations

from types import SimpleNamespace

import pytest

from loushang.coding.ui.product_binding import (
    build_coding_ui_controller,
)
from tests.harness.session.operation_contract import (
    ContractControl,
    CurrentSessionSlot,
)


def test_coding_fixed_session_mode_does_not_require_a_runtime() -> None:
    control = ContractControl()
    controller = build_coding_ui_controller(
        session=SimpleNamespace(session_control=control),
    )

    assert controller.get_operations().session_id == "contract-session"


def test_coding_dynamic_mode_tracks_the_current_session() -> None:
    first = ContractControl()
    first.session_id = "first"
    second = ContractControl()
    second.session_id = "second"
    runtime = CurrentSessionSlot(first)
    controller = build_coding_ui_controller(session=runtime.current_session, runtime=runtime)

    assert controller.get_operations().session_id == "first"
    runtime.replace(second)
    assert controller.get_operations().session_id == "second"


def test_coding_dynamic_mode_never_falls_back_to_the_seed_session() -> None:
    seed = SimpleNamespace(session_control=ContractControl())
    runtime = SimpleNamespace(
        get_current_session=lambda: None,
        current_session=seed,
    )
    controller = build_coding_ui_controller(
        session=seed,
        runtime=runtime,
    )

    with pytest.raises(RuntimeError, match="requires an active session"):
        controller.get_operations()
