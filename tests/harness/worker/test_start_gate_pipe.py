from __future__ import annotations

import errno
import os

import pytest

from loushang.harness.package_product._worker_product_authority import (
    _open_start_gate_pipe,
)


@pytest.mark.parametrize("missing", ["pipe2", "O_CLOEXEC"])
def test_start_gate_rejects_missing_atomic_pipe_support(monkeypatch, missing) -> None:
    def unexpected_pipe2(_flags):
        pytest.fail("unsupported platforms must not create a start-gate pipe")

    monkeypatch.setattr(os, "pipe2", unexpected_pipe2, raising=False)
    monkeypatch.setattr(os, "O_CLOEXEC", 1234, raising=False)
    monkeypatch.delattr(os, missing, raising=False)

    with pytest.raises(OSError, match="atomic close-on-exec pipes") as caught:
        _open_start_gate_pipe()

    assert caught.value.errno == errno.ENOSYS


def test_start_gate_requests_atomic_cloexec_pipe(monkeypatch) -> None:
    flags = []

    def pipe2(value):
        flags.append(value)
        return 101, 102

    monkeypatch.setattr(os, "pipe2", pipe2, raising=False)
    monkeypatch.setattr(os, "O_CLOEXEC", 1234, raising=False)

    assert _open_start_gate_pipe() == (101, 102)
    assert flags == [1234]
