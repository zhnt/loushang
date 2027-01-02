"""Stable failures shared by instance replay and admission guards."""

from __future__ import annotations

from pathlib import Path


class PluginInstanceRuntimeError(RuntimeError):
    """Fail-closed Plugin Instance runtime failure with a stable code."""

    # Keep the public exception identity exposed by the runtime ledger.
    __module__ = "loushang.harness.plugin_management.instance_runtime"

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


def _conflict(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="plugin_instance_runtime_conflict",
        path=path,
    )


def _transition_error(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="invalid_plugin_instance_runtime_transition",
        path=path,
    )


def _unavailable(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="plugin_instance_acquisition_unavailable",
        path=path,
    )


def _corrupt(path: Path, message: str) -> PluginInstanceRuntimeError:
    return PluginInstanceRuntimeError(
        message,
        code="plugin_instance_runtime_journal_corrupt",
        path=path,
    )
