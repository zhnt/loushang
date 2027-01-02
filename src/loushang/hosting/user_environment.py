"""Supplement the environment of a dedicated application process at startup."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from contextlib import suppress
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryFile

_CAPTURE_EXECUTABLE = "LOUSHANG_ENV_CAPTURE_EXECUTABLE"
_SHELL_TIMEOUT_SECONDS = 3
_MAX_ENVIRONMENT_BYTES = 2 * 1024 * 1024


def load_user_environment() -> None:
    """Fill missing exported values. An explicitly supplied value takes precedence."""
    if os.name == "posix":
        values = _posix_user_environment()
    elif os.name == "nt":
        values = _windows_user_environment()
    else:
        return
    for name, value in values.items():
        if name and "=" not in name and "\0" not in name and "\0" not in value:
            os.environ.setdefault(name, value)


def _login_shell() -> str:
    import pwd

    if os.getuid() != os.geteuid() or os.getgid() != os.getegid():
        return ""
    return pwd.getpwuid(os.getuid()).pw_shell


def _posix_user_environment() -> dict[str, str]:
    try:
        shell = _login_shell()
        if not os.path.isabs(shell):
            return {}
        with TemporaryFile() as capture:
            # Keep the capture separate from anything the startup files print.
            fd = capture.fileno()
            script = (
                f'import json, os; os.environ.pop("{_CAPTURE_EXECUTABLE}", None); '
                f'capture = os.fdopen({fd}, "w"); json.dump(dict(os.environ), capture); capture.close()'
            )
            command = f"""exec "${_CAPTURE_EXECUTABLE}" -I -S -c '{script}'"""
            with subprocess.Popen(
                [shell, "-lic", command],
                cwd=Path.home(),
                env={**os.environ, _CAPTURE_EXECUTABLE: sys.executable},
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                pass_fds=(fd,),
            ) as child:
                try:
                    if child.wait(timeout=_SHELL_TIMEOUT_SECONDS) != 0:
                        return {}
                except subprocess.TimeoutExpired:
                    return {}
                finally:
                    if child.poll() is None:
                        with suppress(ProcessLookupError):
                            os.killpg(child.pid, signal.SIGKILL)
            if capture.tell() > _MAX_ENVIRONMENT_BYTES:
                return {}
            capture.seek(0)
            return _decode_environment(capture.read(_MAX_ENVIRONMENT_BYTES))
    except (ImportError, KeyError, OSError, ValueError):
        return {}


def _decode_environment(raw: bytes) -> dict[str, str]:
    decoded = json.loads(raw)
    if not isinstance(decoded, dict):
        return {}
    return {
        name: value
        for name, value in decoded.items()
        if isinstance(value, str)
    }


def _windows_user_environment() -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        winreg = import_module("winreg")
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            for index in range(winreg.QueryInfoKey(key)[1]):
                name, value, kind = winreg.EnumValue(key, index)
                if kind == winreg.REG_EXPAND_SZ:
                    values[name] = winreg.ExpandEnvironmentStrings(value)
                elif kind == winreg.REG_SZ:
                    values[name] = value
    except (ImportError, OSError):
        return {}
    return values
