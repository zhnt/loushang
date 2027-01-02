"""Exercise environment capture across an actual shell process."""

import os
import shutil

import pytest

from loushang.hosting import user_environment


@pytest.fixture
def login_zsh(tmp_path, monkeypatch):
    shell = shutil.which("zsh")
    if os.name != "posix" or shell is None:
        pytest.skip("requires a POSIX zsh")
    monkeypatch.setattr(user_environment, "_login_shell", lambda: shell)
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("ZDOTDIR", str(tmp_path))
    return tmp_path / ".zshrc"


def test_apphost_environment_includes_shell_exports_and_prefers_launch_values(login_zsh, monkeypatch, capfd):
    login_zsh.write_text(
        "echo startup-noise\n"
        "export LOUSHANG_TEST_EXISTING=from-shell\n"
        "export LOUSHANG_TEST_PROVIDER_KEY=example-only\n"
        "export LOUSHANG_TEST_TOOL_INPUT='first line\nsecond line'\n"
        "LOUSHANG_TEST_LOCAL_ONLY=unexported\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LOUSHANG_TEST_EXISTING", "from-launcher")

    user_environment.load_user_environment()

    assert os.environ["LOUSHANG_TEST_EXISTING"] == "from-launcher"
    assert os.environ["LOUSHANG_TEST_PROVIDER_KEY"] == "example-only"
    assert os.environ["LOUSHANG_TEST_TOOL_INPUT"] == "first line\nsecond line"
    assert "LOUSHANG_TEST_LOCAL_ONLY" not in os.environ
    assert "LOUSHANG_ENV_CAPTURE_EXECUTABLE" not in os.environ
    assert capfd.readouterr() == ("", "")


def test_timed_out_shell_preserves_the_existing_environment(login_zsh, monkeypatch):
    login_zsh.write_text("sleep 60\nexport LOUSHANG_TEST_LATE=late\n", encoding="utf-8")
    monkeypatch.setattr(user_environment, "_SHELL_TIMEOUT_SECONDS", 0.1)
    inherited = os.environ.copy()

    user_environment.load_user_environment()

    assert os.environ == inherited


def test_windows_user_environment_uses_native_strings_and_expansion(monkeypatch):
    import sys
    from contextlib import nullcontext
    from types import SimpleNamespace

    entries = (
        ("EXAMPLE_API_KEY", "test-only", 1),
        ("EXAMPLE_TOOL_ROOT", r"%USERPROFILE%\tools", 2),
        ("IGNORED_BINARY", b"binary", 3),
    )
    monkeypatch.setitem(sys.modules, "winreg", SimpleNamespace(
        HKEY_CURRENT_USER=object(),
        OpenKey=lambda root, name: nullcontext(object()),
        QueryInfoKey=lambda key: (0, len(entries), 0),
        EnumValue=lambda key, index: entries[index],
        ExpandEnvironmentStrings=lambda value: value.replace("%USERPROFILE%", r"C:\test"),
        REG_SZ=1,
        REG_EXPAND_SZ=2,
    ))

    assert user_environment._windows_user_environment() == {
        "EXAMPLE_API_KEY": "test-only",
        "EXAMPLE_TOOL_ROOT": r"C:\test\tools",
    }
