from __future__ import annotations

from importlib.util import find_spec
from pathlib import Path


def test_coding_binds_product_vocabulary_to_shared_session_work_runtime() -> None:
    from loushang.coding.adapters.harnesswork import (
        CODING_WORK_PROFILE,
        create_coding_work_runtime,
    )
    from loushang.harnesswork.integrations.agent_session import (
        _create_profiled_agent_session_work_runtime,
    )
    from loushang.harnesswork.integrations.session import SessionWorkRuntime

    assert CODING_WORK_PROFILE.domain == "coding"
    assert CODING_WORK_PROFILE.operation_kind == "SubmitCodingTurn"
    assert create_coding_work_runtime.func is _create_profiled_agent_session_work_runtime
    assert create_coding_work_runtime.args == (CODING_WORK_PROFILE,)
    assert (
        SessionWorkRuntime.__module__
        == "loushang.harnesswork.integrations.session"
    )
    assert find_spec("loushang.coding.domain.work") is None
    assert not Path("src/loushang/coding/work_shell.py").exists()
    assert not Path("src/loushang/work/coding.py").exists()
