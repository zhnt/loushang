from __future__ import annotations

from functools import partial
from pathlib import Path

from loushang.foundation.platform_paths import (
    resolve_platform_home,
)
from loushang.harness.config.agent import SettingsManager


def default_global_settings_path() -> Path:
    return resolve_platform_home() / "coding" / "settings.json"


def default_project_settings_path(project_root: str | Path) -> Path:
    return Path(project_root) / ".loushang" / "settings.json"


def coding_workspace_settings_paths(workspace: Path) -> tuple[Path, Path]:
    return default_global_settings_path(), default_project_settings_path(workspace)


open_coding_workspace_settings = partial(
    SettingsManager.for_workspace,
    default_global_path=lambda: default_global_settings_path(),
    default_project_path=lambda workspace: default_project_settings_path(workspace),
)
