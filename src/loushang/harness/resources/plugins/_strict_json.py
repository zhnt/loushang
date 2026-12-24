"""Compatibility imports for the shared Plugin protocol."""

from __future__ import annotations

from loushang.plugin.protocol.strict_json import (
    PluginJsonCodecError as PluginJsonCodecError,
)
from loushang.plugin.protocol.strict_json import (
    StrictPluginJsonCodec as StrictPluginJsonCodec,
)

__all__: list[str] = []
