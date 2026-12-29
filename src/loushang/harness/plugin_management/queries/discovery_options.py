"""Local Plugin discovery filters shared by the grammar and read owner."""

from typing import Literal, get_args

from loushang.harness.sdk_surface import _restore_module_identities

LocalKind = Literal["all", "plugin", "skill", "prompt", "theme"]
LocalSource = Literal["all", "project_local", "user_global", "local", "builtin"]

LOCAL_DISCOVERY_KINDS = get_args(LocalKind)
LOCAL_DISCOVERY_SOURCES = get_args(LocalSource)
DEFAULT_LOCAL_DISCOVERY_LIMIT = 200


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.discovery_options"
)
