from __future__ import annotations

import os
from functools import partial
from pathlib import Path

import pytest

from loushang.coding.package.builtin_wheel import (
    _INSTALLED_WHEELS,
    CODING_BASE_PRODUCT_WHEEL_FILENAME,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    prepare_windows_product_control_root,
)

_prepare_base = partial(_INSTALLED_WHEELS.access_base, operation=_INSTALLED_WHEELS.files.publish_windows)
_prepare_capabilities = partial(_INSTALLED_WHEELS.access_capabilities, operation=_INSTALLED_WHEELS.files.publish_windows)
_inspect_base = partial(_INSTALLED_WHEELS.access_base, operation=_INSTALLED_WHEELS.files.inspect_windows)
_inspect_capabilities = partial(_INSTALLED_WHEELS.access_capabilities, operation=_INSTALLED_WHEELS.files.inspect_windows)


pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows-native contract")


def test_windows_builtin_product_wheels_publish_replay_and_refuse_tamper(
    tmp_path: Path,
) -> None:
    source = prepare_windows_product_control_root(tmp_path / "product-sources")
    base = _prepare_base(source)
    capabilities = _prepare_capabilities(source)

    assert base.path == source / CODING_BASE_PRODUCT_WHEEL_FILENAME
    assert _inspect_base(source) == base
    assert _prepare_base(source) == base
    assert _inspect_capabilities(source) == capabilities
    assert _prepare_capabilities(source) == capabilities

    base.path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed on disk"):
        _inspect_base(source)
    with pytest.raises(ValueError, match="changed on disk"):
        _prepare_base(source)
