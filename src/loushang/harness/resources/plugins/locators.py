"""Compatibility imports for the shared Plugin protocol."""

from __future__ import annotations

from loushang.plugin.protocol.locators import (
    canonical_plugin_python_path as canonical_plugin_python_path,
)
from loushang.plugin.protocol.locators import (
    canonical_plugin_relative_path as canonical_plugin_relative_path,
)
from loushang.plugin.protocol.locators import (
    canonical_plugin_symbol as canonical_plugin_symbol,
)
from loushang.plugin.protocol.locators import (
    parse_plugin_entrypoint as parse_plugin_entrypoint,
)

__all__: list[str] = []
