from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, replace
from functools import partial
from io import StringIO
from pathlib import Path
from threading import Barrier, Event, Thread, current_thread
from types import SimpleNamespace
from typing import cast

import pytest
from loushang.coding.plugin_manager.enablement_compatibility import (
    CodingPluginEnablementCompatibilityError,
    bind_coding_plugin_enablement_compatibility,
)

import loushang.coding.cli.application as application_module
import loushang.harness.cli._coding_plugin_management as cli_module
import loushang.harness.package_product._coding_plugin_enablement as _coding_plugin_enablement
import loushang.harness.session.plugin_lifecycle._coding_owner_generations as _coding_owner_generations
from loushang.coding.cli.application import run_cli
from loushang.coding.cli.args import (
    current_preview_option_requested,
    plugin_explanation_option_requested,
    plugin_repair_option_requested,
)
from loushang.coding.control import SettingsManager
from loushang.coding.plugin_manager.binding import (
    CODING_WORKSPACE_PLUGIN_MANAGEMENT,
    CodingPluginManagementCliError,
)
from loushang.coding.plugin_manager.explanation import (
    CodingPluginOperationExplanationError,
)
from loushang.coding.plugin_manager.preview import (
    CodingCurrentPreviewError,
    _capture_disabled_skills,
    bind_coding_current_preview_query,
)
from loushang.coding.plugin_manager.read_sdk import (
    CodingPluginManagementReadClientV1,
    open_coding_plugin_management_read_client,
)
from loushang.harness.cli.plugin_listing import list_plugin_records
from loushang.harness.cli.resource_toggles import (
    ResourceToggleError,
    ResourceToggleRequest,
    apply_resource_toggles,
)
from loushang.harness.config.agent.types import ControlConfig
from loushang.harness.journal import journal_file_lock, read_journal_file_at
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleError,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.plugin_management import (
    PluginDesiredStateLedger,
    PluginEnablementMigrationError,
    PluginEnablementMigrationJournal,
    PluginManagementApplicationCommandV1,
    PluginPackageRevisionRefV1,
    plugin_enablement_legacy_input_fingerprint,
)
from loushang.harness.plugin_management import _enablement_capture as capture_module
from loushang.harness.plugin_management.current_preview import (
    PluginCurrentPreviewRequestV1,
)
from loushang.harness.plugin_management.explanation import (
    PluginManagementExplanationProjector,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages import (
    _private_directory as private_state_module,
)
from loushang.harness.resources.packages.plugin_lifecycle import (
    windows_quarantine as windows_pin_module,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_lifecycle,
)

bind_plugin_management = partial(CODING_WORKSPACE_PLUGIN_MANAGEMENT.bind, read_only=False)
bind_plugin_management_read = partial(CODING_WORKSPACE_PLUGIN_MANAGEMENT.bind, read_only=True)


@dataclass(frozen=True)
class _Settings:
    plugin_sources: tuple[str, ...] = ()
    disabled_plugins: tuple[str, ...] = ()


class _SettingsManager:
    def __init__(self, settings: _Settings) -> None:
        self.settings = settings

    def get_settings(self) -> _Settings:
        return self.settings

    def set_disabled_plugins(
        self,
        names: tuple[str, ...],
        *,
        scope: str,
    ) -> None:
        assert scope == "project"
        self.settings = replace(self.settings, disabled_plugins=tuple(names))

    def bind_plugin_enablement_legacy_mutation_guard(self, authority, guard):
        assert authority is not None
        self.guard = guard

        def publish(projection):
            migrated = set(projection.migrated_plugin_ids)
            retained = {
                item for item in self.settings.disabled_plugins if item not in migrated
            }
            names = tuple(sorted(retained | set(projection.disabled_plugin_ids)))
            self.set_disabled_plugins(names, scope="project")

        return publish


class _FailingCompatibilitySettingsManager(_SettingsManager):
    def __init__(self, settings: _Settings) -> None:
        super().__init__(settings)
        self.fail_publication = True

    def bind_plugin_enablement_legacy_mutation_guard(self, authority, guard):
        assert authority is not None
        self.guard = guard

        def publish(projection):
            if self.fail_publication:
                raise OSError("compatibility sink unavailable")
            migrated = set(projection.migrated_plugin_ids)
            retained = {
                item for item in self.settings.disabled_plugins if item not in migrated
            }
            names = tuple(sorted(retained | set(projection.disabled_plugin_ids)))
            self.set_disabled_plugins(names, scope="project")

        return publish


@pytest.mark.parametrize(
    ("settings_manager", "error_code"),
    (
        (object(), "coding_plugin_sources_owner_invalid"),
        (
            SimpleNamespace(get_settings=lambda: SimpleNamespace()),
            "coding_plugin_sources_invalid",
        ),
    ),
)
def test_configured_source_projection_refuses_unknown_settings_owner_or_snapshot(
    tmp_path: Path, settings_manager: object, error_code: str
) -> None:
    client = open_coding_plugin_management_read_client(tmp_path)
    with pytest.raises(CodingPluginManagementCliError) as caught:
        client.management_snapshot(
            correlation_id="invalid-configured-sources",
            settings_manager=settings_manager,
        )
    assert caught.value.code == error_code
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("journal_name", "expected_error"),
    (
        ("desired_state", "Plugin lifecycle journal cannot be decoded"),
        (
            "management_operations",
            "Plugin management operation journal cannot be decoded",
        ),
    ),
)
def test_legacy_management_read_binding_preserves_partial_journal_tail(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    journal_name: str,
    expected_error: str,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    layout.root.mkdir(parents=True)
    journal_path = getattr(layout, journal_name)
    with journal_file_lock(journal_path, "exclusive"):
        journal_path.write_bytes(b'{"partial":')
        journal_path.chmod(0o600)
    lock_path = journal_path.with_name(f"{journal_path.name}.lock")
    before_lock = lock_path.read_bytes()

    with pytest.raises(RuntimeError, match=expected_error):
        list_plugin_records(
            bind_plugin_management_read(
                workspace, _SettingsManager(_Settings())
            )
        )

    assert journal_path.read_bytes() == b'{"partial":'
    assert lock_path.read_bytes() == before_lock


def test_management_read_binding_does_not_create_absent_workspace_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    before = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )

    binding = bind_plugin_management_read(
        workspace, _SettingsManager(_Settings())
    )
    assert list_plugin_records(binding) == []
    with pytest.raises(PermissionError, match="read binding"):
        binding.ports.commands.submit(
            cast(PluginManagementApplicationCommandV1, object())
        )

    after = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )
    assert after == before, (before, after)


@pytest.mark.parametrize(
    "argv",
    (
        ("--preview-current-plugins",),
        ("--explain-plugin-operation", "test:operation"),
        ("--repair-plugin-desired-operation", "test:operation"),
    ),
)
def test_cli_product_operation_refuses_replaced_original_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    argv: tuple[str, ...],
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    original = application_module.open_coding_plugin_management_read_client

    def replace_after_binding(
        path: str | Path, *, expected_workspace_identity: tuple[int, int] | None = None,
    ) -> CodingPluginManagementReadClientV1:
        client = original(path, expected_workspace_identity=expected_workspace_identity)
        workspace.rename(tmp_path / "retired")
        workspace.mkdir()
        return client

    monkeypatch.setattr(
        application_module, "open_coding_plugin_management_read_client", replace_after_binding
    )
    stdout = StringIO()
    stderr = StringIO()
    assert (
        asyncio.run(
            run_cli(argv, cwd=workspace, stdin=StringIO(), stdout=stdout, stderr=stderr)
        )
        == 1
    )
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == "Error: coding_management_workspace_changed\n"
    assert not (tmp_path / "home").exists()


@pytest.mark.parametrize("argv", (
    ("--preview-current-plugins",),
    ("--explain-plugin-operation", "test:operation"),
))
def test_cli_product_read_refuses_changed_product_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, argv: tuple[str, ...],
) -> None:
    original_home = tmp_path / "home"
    other_home = tmp_path / "other-home"
    monkeypatch.setenv("LOUSHANG_HOME", str(original_home))
    client = open_coding_plugin_management_read_client(tmp_path)
    original = application_module.open_coding_plugin_management_read_client

    def change_layout_after_admission(*args, **kwargs):
        admitted = original(*args, **kwargs)
        monkeypatch.setenv("LOUSHANG_HOME", str(other_home))
        return admitted

    monkeypatch.setattr(
        application_module, "open_coding_plugin_management_read_client", change_layout_after_admission,
    )
    stdout, stderr = StringIO(), StringIO()
    assert asyncio.run(
        run_cli(argv, cwd=tmp_path, stdin=StringIO(), stdout=stdout, stderr=stderr),
    ) == 1
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == "Error: coding_management_workspace_changed\n"
    with pytest.raises(RuntimeError) as changed:
        client.management_snapshot(correlation_id="test:changed-layout")
    assert changed.value.code == "coding_management_workspace_changed"
    assert not original_home.exists()
    assert not other_home.exists()


def test_cli_preview_refuses_workspace_replaced_during_read_client_bind(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    original = application_module.open_coding_plugin_management_read_client

    def replace_before_bind(*args: object, **kwargs: object):
        workspace.rename(tmp_path / "retired")
        workspace.mkdir()
        return original(*args, **kwargs)

    monkeypatch.setattr(
        application_module,
        "open_coding_plugin_management_read_client",
        replace_before_bind,
    )
    stdout = StringIO()
    stderr = StringIO()
    assert (
        asyncio.run(
            run_cli(
                ["--preview-current-plugins"],
                cwd=workspace,
                stdin=StringIO(),
                stdout=stdout,
                stderr=stderr,
            )
        )
        == 1
    )
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == "Error: coding_management_workspace_changed\n"
    assert not (tmp_path / "home").exists()


def test_current_preview_cli_refuses_unfenced_workspace_without_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    before = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )
    stdout = StringIO()
    stderr = StringIO()

    assert (
        asyncio.run(
            run_cli(
                ["--preview-current-plugins"],
                cwd=workspace,
                stdin=StringIO(),
                stdout=stdout,
                stderr=stderr,
            )
        )
        == 1
    )
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == "Error: plugin_preview_product_not_fenced\n"
    assert (
        tuple(sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*")))
        == before
    )

    stderr = StringIO()
    assert (
        asyncio.run(
            run_cli(
                ["--repair-plugin-desired-operation", "test:absent"],
                cwd=workspace,
                stdin=StringIO(),
                stdout=StringIO(),
                stderr=stderr,
            )
        )
        == 1
    )
    assert stderr.getvalue() == "Error: coding_product_not_fenced\n"
    assert (
        tuple(sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*")))
        == before
    )

    stderr = StringIO()
    assert (
        asyncio.run(
            run_cli(
                ["--preview-current-plugins", "--prompt", "run this"],
                cwd=workspace,
                stdin=StringIO(),
                stdout=StringIO(),
                stderr=stderr,
            )
        )
        == 2
    )
    assert stderr.getvalue() == "Error: plugin_preview_operation_conflict\n"
    assert (
        tuple(sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*")))
        == before
    )

    stderr = StringIO()
    assert (
        asyncio.run(
            run_cli(
                ["--explain-plugin-operation", "test:absent"],
                cwd=workspace,
                stdin=StringIO(),
                stdout=StringIO(),
                stderr=stderr,
            )
        )
        == 1
    )
    assert stderr.getvalue() == "Error: plugin_explanation_product_not_fenced\n"
    assert (
        tuple(sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*")))
        == before
    )

    stderr = StringIO()
    assert (
        asyncio.run(
            run_cli(
                ["--explain-plugin-operation", "test:absent", "--list-plugins"],
                cwd=workspace,
                stdin=StringIO(),
                stdout=StringIO(),
                stderr=stderr,
            )
        )
        == 2
    )
    assert stderr.getvalue() == "Error: plugin_explanation_operation_conflict\n"
    assert (
        tuple(sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*")))
        == before
    )

    query = bind_coding_current_preview_query(workspace)
    with pytest.raises(CodingCurrentPreviewError) as mismatch:
        query.preview_current(
            PluginCurrentPreviewRequestV1(
                correlation_id="test:foreign-scope",
                product_id="coding",
                scope_id="workspace:foreign",
                composition_set_id="coding-standard",
            )
        )
    assert mismatch.value.code == "plugin_preview_scope_mismatch"
    client = open_coding_plugin_management_read_client(workspace)
    with pytest.raises(CodingCurrentPreviewError) as missing_preview:
        client.preview_current(correlation_id="test:sdk-absent-preview")
    assert missing_preview.value.code == "plugin_preview_product_not_fenced"
    management = client.management_snapshot(correlation_id="test:sdk-absent-management")
    assert management["installations"] == []
    assert management["correlationId"] == "test:sdk-absent-management"
    with pytest.raises(CodingPluginOperationExplanationError) as missing_operation:
        client.explain_operation(
            "test:absent", correlation_id="test:sdk-absent-operation"
        )
    assert missing_operation.value.code == "plugin_explanation_product_not_fenced"
    assert (
        tuple(sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*")))
        == before
    )


def test_current_preview_dispatch_preserves_explicit_prompt_words() -> None:
    assert current_preview_option_requested(("--preview-current-plugins",))
    assert not current_preview_option_requested(("--prompt=--preview-current-plugins",))
    assert not current_preview_option_requested(("--", "--preview-current-plugins"))
    assert plugin_explanation_option_requested(("--explain-plugin-operation", "op:1"))
    assert not plugin_explanation_option_requested(
        ("--prompt", "--explain-plugin-operation")
    )
    assert not plugin_explanation_option_requested(("--", "--explain-plugin-operation"))
    assert plugin_repair_option_requested(("--repair-plugin-desired-operation", "op:1"))
    assert not plugin_repair_option_requested(
        ("--prompt=--repair-plugin-desired-operation",)
    )
    assert not plugin_repair_option_requested(
        ("--", "--repair-plugin-desired-operation")
    )


@pytest.mark.parametrize(
    ("query", "write_option", "error_code"),
    [
        (
            "--preview-current-plugins",
            ("--update-package", "example"),
            "plugin_preview_operation_conflict",
        ),
        (
            "--preview-current-plugins",
            ("--update-packages",),
            "plugin_preview_operation_conflict",
        ),
        (
            "--preview-current-plugins",
            ("--add-plugin-source", "example"),
            "plugin_preview_operation_conflict",
        ),
        (
            "--explain-plugin-operation",
            ("--update-package", "example"),
            "plugin_explanation_operation_conflict",
        ),
        (
            "--explain-plugin-operation",
            ("--update-packages",),
            "plugin_explanation_operation_conflict",
        ),
        (
            "--explain-plugin-operation",
            ("--add-plugin-source", "example"),
            "plugin_explanation_operation_conflict",
        ),
    ],
)
def test_plugin_read_only_cli_refuses_combined_writes(
    tmp_path: Path,
    query: str,
    write_option: tuple[str, ...],
    error_code: str,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    query_args = (
        (query, "test:operation") if query == "--explain-plugin-operation" else (query,)
    )
    stdout = StringIO()
    stderr = StringIO()
    result = asyncio.run(
        run_cli(
            [*query_args, *write_option],
            cwd=workspace,
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
        )
    )
    assert result == 2
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == f"Error: {error_code}\n"
    assert tuple(workspace.iterdir()) == ()


def test_current_preview_revision_excludes_unrelated_settings_content(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    settings_path = workspace / ".loushang" / "settings.json"
    settings_path.parent.mkdir(parents=True)
    settings_path.write_text(
        json.dumps(
            {
                "disabled_skills": ["review"],
                "system_prompt": "private-one",
            }
        )
    )
    skills, first_revision = _capture_disabled_skills(workspace)
    settings_path.write_text(
        json.dumps(
            {
                "disabled_skills": ["review"],
                "system_prompt": "private-two",
            }
        )
    )
    same_skills, second_revision = _capture_disabled_skills(workspace)
    settings_path.write_text(
        json.dumps(
            {
                "disabled_skills": ["audit"],
                "system_prompt": "private-two",
            }
        )
    )
    changed_skills, third_revision = _capture_disabled_skills(workspace)

    assert skills == same_skills == ("review",)
    assert changed_skills == ("audit",)
    assert first_revision == second_revision
    assert third_revision != second_revision
    assert not (tmp_path / "home").exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX FIFO open behavior")
def test_current_preview_refuses_settings_fifo_without_blocking(tmp_path: Path) -> None:
    settings_path = tmp_path / "settings.json"
    os.mkfifo(settings_path)
    child = subprocess.run(
        [
            sys.executable,
            "-c",
            "from pathlib import Path; "
            "from loushang.coding.plugin_manager.preview import _read_settings_bytes; "
            f"_read_settings_bytes(Path({str(settings_path)!r}))",
        ],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert child.returncode != 0
    assert "Plugin preview settings file is unsafe" in child.stderr


def test_management_explanation_of_absent_workspace_is_read_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    before = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )
    binding = bind_plugin_management_read(
        workspace, _SettingsManager(_Settings())
    )
    result = PluginManagementExplanationProjector(
        binding.ports.queries
    ).explain_installation(
        PluginInstallationKeyV1(
            product_id=binding.product_id,
            installation_scope=binding.installation_scope,
            scope_id=binding.scope_id,
            plugin_id="unavailable",
        ),
        correlation_id="test:absent-explanation",
    )

    assert result.management_status == "unknown"
    assert result.snapshot_status == "partial_evidence"
    after = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )
    assert after == before


def test_management_read_binding_does_not_create_missing_owner_locks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    layout.root.mkdir(parents=True)
    before = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )

    assert (
        list_plugin_records(
            bind_plugin_management_read(
                workspace, _SettingsManager(_Settings())
            )
        )
        == []
    )

    after = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )
    assert after == before

    layout.desired_state.write_bytes(b'{"partial":')
    before_existing = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )
    with pytest.raises(RuntimeError):
        list_plugin_records(
            bind_plugin_management_read(
                workspace, _SettingsManager(_Settings())
            )
        )
    after_existing = tuple(
        sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    )
    assert after_existing == before_existing
    assert layout.desired_state.read_bytes() == b'{"partial":'


def test_management_cli_failure_releases_its_process_registration(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.harness.package_product import _legacy_runtime

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    startup = _coding_owner_generations._MANAGEMENT_STARTUP
    lease_path = startup.lease_path(layout, startup.default_startup_id)

    def fail_compatibility(*_args: object) -> None:
        with _legacy_runtime._PROCESS_STARTUP_LEASES_LOCK:
            assert lease_path in _legacy_runtime._PROCESS_STARTUP_LEASES
        raise RuntimeError("injected compatibility failure")

    monkeypatch.setattr(
        cli_module, "bind_coding_plugin_enablement_compatibility", fail_compatibility
    )
    with pytest.raises(RuntimeError, match="injected compatibility failure"):
        bind_plugin_management(
            workspace, _SettingsManager(_Settings())
        )
    with _legacy_runtime._PROCESS_STARTUP_LEASES_LOCK:
        assert lease_path not in _legacy_runtime._PROCESS_STARTUP_LEASES


def test_coding_management_cli_projects_relative_sources_from_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    plugin_root = workspace / "plugins" / "debug-pack"
    plugin_root.mkdir(parents=True)
    (plugin_root / "plugin.json").write_text(
        json.dumps({"name": "debug-pack", "version": "1.2.3"}),
        encoding="utf-8",
    )
    binding = bind_plugin_management(
        workspace,
        _SettingsManager(_Settings(plugin_sources=("plugins/debug-pack",))),
    )

    [record] = list_plugin_records(binding)
    assert {key: value for key, value in record.items() if key != "management"} == {
        "name": "debug-pack",
        "version": "1.2.3",
        "path": str(plugin_root.resolve()),
        "source": str(plugin_root.resolve()),
        "kind": "local",
        "enabled": None,
        "desiredState": "unknown",
        "convergence": "unknown",
        "migrationStatus": None,
    }
    management = record["management"]
    assert isinstance(management, dict)
    assert management["installationKey"]["pluginId"] == "debug-pack"
    assert "instances" not in management["unknownDimensions"]
    assert management["ownerRevisions"]["instances"] == 0


def test_coding_management_read_binding_exposes_real_owner_skew(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    lifecycle = build_coding_plugin_lifecycle(
        resolve_coding_plugin_lifecycle_state_layout(workspace),
        startup_id="management-skew",
    )
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=False,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=False,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()

    [record] = list_plugin_records(
        bind_plugin_management_read(
            workspace, _SettingsManager(_Settings())
        )
    )

    management = record["management"]
    assert isinstance(management, dict)
    assert management["ownerRevisions"]["instances"] == 0
    assert management["ownerRevisions"]["packages"] == 0
    assert "instances" in management["unknownDimensions"]
    assert "packages" not in management["unknownDimensions"]
    assert {item["code"] for item in management["skew"]} == {
        "desired_selected_instance_not_observed",
    }


def test_management_binding_expands_tilde_before_workspace_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_home = tmp_path / "user-home"
    workspace = user_home / "workspace"
    workspace.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(user_home))
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "loushang-home"))

    binding = bind_plugin_management(
        "~/workspace",
        _SettingsManager(_Settings()),
    )

    assert (
        binding.scope_id
        == resolve_coding_plugin_lifecycle_state_layout(workspace).scope_id
    )


def test_coding_management_cli_writes_only_derived_legacy_compatibility(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    settings = _SettingsManager(
        _Settings(disabled_plugins=("managed-pack", "unmigrated-pack"))
    )
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="cli-migration")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()

    result = apply_resource_toggles(
        settings,
        ResourceToggleRequest(enable_plugins=("managed-pack",)),
        plugin_management=bind_plugin_management(
            workspace,
            settings,
        ),
    )

    assert result.messages == ("plugin desired state committed\tenabled\tmanaged-pack",)
    assert settings.get_settings().disabled_plugins == ("unmigrated-pack",)


def test_binding_repairs_compatibility_and_fences_all_legacy_mutators(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    settings_path = workspace / ".loushang" / "settings.json"
    settings = SettingsManager(
        initial=ControlConfig(disabled_plugins=("managed-pack",)),
        project_settings_path=settings_path,
    )
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="fence-test")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=False,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=False,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()

    bind_plugin_management(workspace, settings)

    assert settings.get_settings().disabled_plugins == ()
    assert "disabled_plugins" not in settings.get_session_settings()
    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    with ThreadPoolExecutor(max_workers=4) as pool:
        tuple(pool.map(lambda _index: writer.reconcile(), range(16)))
    assert settings.get_settings().disabled_plugins == ()
    with pytest.raises(RuntimeError, match="authority already bound"):
        settings.bind_plugin_enablement_legacy_mutation_guard(
            object(),
            lambda _plugin_id: None,
        )
    for mutate in (
        lambda: settings.enable_plugin("managed-pack"),
        lambda: settings.disable_plugin("managed-pack"),
        lambda: settings.set_disabled_plugins(("managed-pack",)),
        lambda: settings.update_settings(disabled_plugins=("managed-pack",)),
    ):
        with pytest.raises(PluginEnablementMigrationError) as rejected:
            mutate()
        assert rejected.value.code == "plugin_enablement_legacy_mutation_rejected"
    assert settings.get_settings().disabled_plugins == ()


def test_compatibility_settings_listener_reconcile_is_deferred_and_noop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    settings = SettingsManager(
        initial=ControlConfig(disabled_plugins=("managed-pack",)),
        project_settings_path=workspace / ".loushang" / "settings.json",
    )
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="reentrant-listener")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=False,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=False,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    notifications: list[tuple[str, ...]] = []
    errors: list[BaseException] = []

    def reconcile_again(value: ControlConfig) -> None:
        notifications.append(value.disabled_plugins)
        writer.reconcile()

    settings.subscribe(reconcile_again)

    def reconcile() -> None:
        try:
            writer.reconcile()
        except BaseException as exc:
            errors.append(exc)

    worker = Thread(target=reconcile, daemon=True)
    worker.start()
    worker.join(timeout=3)

    assert worker.is_alive() is False
    assert errors == []
    assert notifications == [()]
    assert settings.get_settings().disabled_plugins == ()


def test_compatibility_reconcile_never_creates_lock_after_root_replacement(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    external = tmp_path / "external"
    external.mkdir()
    external_lock = external / "lifecycle-coordination.lock"
    external_lock.write_bytes(b"sentinel")
    external_lock.chmod(0o600)
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="replace-root")
    lifecycle.release_owned_process_startup_lease()
    writer = bind_coding_plugin_enablement_compatibility(
        layout,
        _SettingsManager(_Settings()),
    )
    assert writer is not None
    read_private_state = capture_module._read_private_state_file
    calls = 0

    def replace_after_handle(directory_fd, name, **kwargs):  # type: ignore[no-untyped-def]
        nonlocal calls
        calls += 1
        if calls == 1:
            detached = tmp_path / "detached-state"
            layout.root.rename(detached)
            layout.root.symlink_to(external, target_is_directory=True)
        return read_private_state(directory_fd, name, **kwargs)

    monkeypatch.setattr(
        capture_module,
        "_read_private_state_file",
        replace_after_handle,
    )

    writer.reconcile()

    assert list(external.iterdir()) == [external_lock]
    assert external_lock.read_bytes() == b"sentinel"


@pytest.mark.parametrize(
    ("target_name", "lock_suffix"),
    (
        ("desired_state", ".lock"),
        ("enablement_migration", ".lock"),
        ("enablement_migration", ".migration.lock"),
    ),
)
def test_compatibility_capture_waits_for_every_owner_journal_lock(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    target_name: str,
    lock_suffix: str,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="capture-locks")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    writer = bind_coding_plugin_enablement_compatibility(
        layout,
        _SettingsManager(_Settings()),
    )
    assert writer is not None
    requested = Event()
    completed = Event()
    errors: list[BaseException] = []
    original_lock_at = capture_module.journal_file_lock_at
    expected_name = f"{getattr(layout, target_name).name}{lock_suffix}"
    target = getattr(layout, target_name)

    def observe_lock(directory_fd, name, mode, **kwargs):  # type: ignore[no-untyped-def]
        if name == expected_name:
            requested.set()
        return original_lock_at(directory_fd, name, mode, **kwargs)

    monkeypatch.setattr(capture_module, "journal_file_lock_at", observe_lock)

    def reconcile() -> None:
        try:
            writer.reconcile()
        except BaseException as exc:
            errors.append(exc)
        finally:
            completed.set()

    with journal_file_lock(target, "exclusive", lock_suffix=lock_suffix):
        worker = Thread(target=reconcile, daemon=True)
        worker.start()
        assert requested.wait(timeout=3)
        assert completed.wait(timeout=0.1) is False
    worker.join(timeout=3)

    assert worker.is_alive() is False
    assert errors == []


def test_portable_compatibility_capture_supports_existing_state_tree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="portable-capture")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    settings = _SettingsManager(_Settings())
    captured_chain = private_state_module._capture_existing_private_directory_chain(
        layout.root,
        layout.private_state_base,
        error_factory=_coding_plugin_enablement._private_state_read_error,
    )
    assert captured_chain is not None
    expected_paths = tuple(path for path, _metadata in captured_chain)
    active_pins: list[Path] = []

    @contextmanager
    def fake_windows_pin(path: Path, _expected, **_kwargs):  # type: ignore[no-untyped-def]
        assert tuple(active_pins) == expected_paths[: len(active_pins)]
        active_pins.append(path)
        try:
            yield len(active_pins)
        finally:
            assert active_pins.pop() == path

    def rooted_lock(_descriptor, name, mode, **kwargs):  # type: ignore[no-untyped-def]
        assert tuple(active_pins) == expected_paths
        return journal_file_lock(
            layout.root / name,
            mode,
            lock_suffix="",
            create=kwargs.get("create", False),
        )

    def rooted_read(_descriptor, name, **_kwargs):  # type: ignore[no-untyped-def]
        assert tuple(active_pins) == expected_paths
        path = layout.root / name
        return path.read_text(encoding="utf-8") if path.exists() else ""

    monkeypatch.setattr(
        capture_module,
        "_supports_descriptor_relative_private_state_io",
        lambda: False,
    )
    monkeypatch.setattr(
        capture_module,
        "_supports_portable_private_state_io",
        lambda: True,
    )
    monkeypatch.setattr(
        private_state_module,
        "_uses_windows_directory_pins",
        lambda: True,
    )
    monkeypatch.setattr(
        windows_pin_module,
        "_open_windows_private_directory_pin",
        fake_windows_pin,
    )
    monkeypatch.setattr(
        capture_module,
        "journal_file_lock_at",
        rooted_lock,
    )
    monkeypatch.setattr(
        capture_module,
        "read_journal_file_at",
        rooted_read,
    )

    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    writer.reconcile()

    assert settings.settings.disabled_plugins == ("managed-pack",)
    assert active_pins == []


@pytest.mark.skipif(
    os.name != "nt",
    reason="requires native Windows directory sharing semantics",
)
def test_windows_private_directory_handle_anchors_child_reads(
    tmp_path: Path,
) -> None:
    root = tmp_path / "private-state"
    root.mkdir()
    (root / "state.jsonl").write_text("trusted", encoding="utf-8")
    replacement = tmp_path / "replaced-state"
    expected = private_state_module._validate_existing_private_directory(
        root,
        error_factory=_coding_plugin_enablement._private_state_read_error,
    )

    with windows_pin_module._open_windows_private_directory_pin(
        root,
        expected,
        error_factory=_coding_plugin_enablement._private_state_read_error,
    ) as descriptor:
        try:
            root.rename(replacement)
        except OSError:
            pass
        else:
            root.mkdir()
            (root / "state.jsonl").write_text("attacker", encoding="utf-8")
        assert (
            read_journal_file_at(descriptor, "state.jsonl")
            == "trusted"
        )

    if root.exists() and not replacement.exists():
        root.rename(replacement)
    assert replacement.is_dir()


@pytest.mark.skipif(
    os.name != "nt",
    reason="requires native Windows reparse-point semantics",
)
def test_windows_descriptor_relative_read_rejects_reparse_child(
    tmp_path: Path,
) -> None:
    root = tmp_path / "private-state"
    root.mkdir()
    outside = tmp_path / "outside.jsonl"
    outside.write_text("attacker", encoding="utf-8")
    (root / "linked.jsonl").symlink_to(outside)
    expected = private_state_module._validate_existing_private_directory(
        root,
        error_factory=_coding_plugin_enablement._private_state_read_error,
    )

    with windows_pin_module._open_windows_private_directory_pin(
        root,
        expected,
        error_factory=_coding_plugin_enablement._private_state_read_error,
    ) as descriptor:
        with pytest.raises(OSError, match="direct regular file"):
            read_journal_file_at(descriptor, "linked.jsonl")


@pytest.mark.skipif(
    os.name != "nt",
    reason="requires native Windows rooted-handle ABA semantics",
)
def test_windows_compatibility_reconcile_survives_full_root_aba(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    trusted = build_coding_plugin_lifecycle(layout, startup_id="trusted-root")
    key = trusted.installation_key("managed-pack")
    try:
        trusted.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        trusted.release_owned_process_startup_lease()

    trusted_detached = tmp_path / "trusted-detached"
    attacker_detached = tmp_path / "attacker-detached"

    @contextmanager
    def replace_root_for_capture(_captured, **_kwargs):  # type: ignore[no-untyped-def]
        with _open_windows_delete_shared_directory(layout.root) as descriptor:
            layout.root.rename(trusted_detached)
            attacker = build_coding_plugin_lifecycle(
                layout,
                startup_id="attacker-root",
            )
            try:
                attacker.migrate_legacy_enablement(
                    key,
                    _package("managed-pack"),
                    legacy_disabled=False,
                    manifest_enabled_default=True,
                    legacy_input_fingerprint=(
                        plugin_enablement_legacy_input_fingerprint(
                            key,
                            legacy_disabled=False,
                            manifest_enabled_default=True,
                        )
                    ),
                )
            finally:
                attacker.release_owned_process_startup_lease()
            try:
                yield descriptor
            finally:
                layout.root.rename(attacker_detached)
                trusted_detached.rename(layout.root)

    monkeypatch.setattr(
        private_state_module,
        "_pin_portable_private_directory_chain",
        replace_root_for_capture,
    )
    monkeypatch.setattr(
        capture_module,
        "_assert_private_directory_chain_stable",
        lambda _captured, **_kwargs: None,
    )
    settings = _SettingsManager(_Settings())
    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None

    writer.reconcile()

    assert settings.settings.disabled_plugins == ("managed-pack",)
    assert layout.root.is_dir()
    assert attacker_detached.is_dir()


@pytest.mark.skipif(
    os.name != "nt",
    reason="requires native Windows rooted-handle I/O",
)
def test_windows_portable_compatibility_existing_root_uses_anchored_io(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="windows-rooted")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    settings = _SettingsManager(_Settings())

    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    writer.reconcile()

    assert settings.settings.disabled_plugins == ("managed-pack",)


@pytest.mark.skipif(
    os.name != "nt",
    reason="requires native Windows rooted-handle I/O",
)
def test_windows_portable_compatibility_absent_root_is_noop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    settings = _SettingsManager(_Settings())

    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    writer.reconcile()

    assert layout.root.exists() is False


@contextmanager
def _open_windows_delete_shared_directory(path: Path):  # type: ignore[no-untyped-def]
    import ctypes
    import msvcrt
    from ctypes import wintypes

    win_dll = getattr(ctypes, "WinDLL")
    kernel32 = win_dll("kernel32", use_last_error=True)
    create_file = kernel32.CreateFileW
    create_file.argtypes = (
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    )
    create_file.restype = wintypes.HANDLE
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = (wintypes.HANDLE,)
    close_handle.restype = wintypes.BOOL
    file_list_directory = 0x00000001
    file_read_attributes = 0x00000080
    share_read_write_delete = 0x00000001 | 0x00000002 | 0x00000004
    open_existing = 3
    file_flag_open_reparse_point = 0x00200000
    file_flag_backup_semantics = 0x02000000
    handle = create_file(
        str(path),
        file_list_directory | file_read_attributes,
        share_read_write_delete,
        None,
        open_existing,
        file_flag_open_reparse_point | file_flag_backup_semantics,
        None,
    )
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    descriptor: int | None = None
    try:
        descriptor = msvcrt.open_osfhandle(
            handle,
            os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOINHERIT", 0),
        )
        yield descriptor
    finally:
        if descriptor is None:
            close_handle(handle)
        else:
            os.close(descriptor)


def test_portable_compatibility_capture_leaves_absent_state_root_absent(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    settings = _SettingsManager(_Settings())
    monkeypatch.setattr(
        capture_module,
        "_supports_descriptor_relative_private_state_io",
        lambda: False,
    )
    monkeypatch.setattr(
        capture_module,
        "_supports_portable_private_state_io",
        lambda: True,
    )

    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    writer.reconcile()

    assert layout.root.exists() is False
    assert (
        layout.coordination_lock.with_name(
            f"{layout.coordination_lock.name}.lock"
        ).exists()
        is False
    )


@pytest.mark.skipif(
    os.name != "posix",
    reason="requires POSIX descriptor-relative private-state I/O",
)
def test_posix_compatibility_absent_root_does_not_claim_shared_home(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    home.chmod(0o755)
    monkeypatch.setenv("LOUSHANG_HOME", str(home))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    settings = _SettingsManager(_Settings())

    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    writer.reconcile()

    assert layout.root.exists() is False
    assert home.stat().st_mode & 0o777 == 0o755


def test_compatibility_projects_complete_prefix_before_owner_tail_repair(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="partial-tail")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    originals: dict[Path, str] = {}
    unterminated: dict[Path, str] = {}
    for path in (layout.desired_state, layout.enablement_migration):
        original = path.read_text(encoding="utf-8")
        tail = original.splitlines()[-1]
        originals[path] = original
        unterminated[path] = tail
        with path.open("a", encoding="utf-8") as handle:
            handle.write(tail)
    settings = _SettingsManager(_Settings())
    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None

    writer.reconcile()

    assert settings.settings.disabled_plugins == ("managed-pack",)
    for path in (layout.desired_state, layout.enablement_migration):
        assert path.read_text(encoding="utf-8") == originals[path] + unterminated[path]

    PluginDesiredStateLedger(layout.desired_state).snapshot()
    PluginEnablementMigrationJournal(layout.enablement_migration).snapshots()

    for path in (layout.desired_state, layout.enablement_migration):
        assert path.read_text(encoding="utf-8") == originals[path]


@pytest.mark.parametrize(
    ("target_name", "error_code"),
    (
        ("desired_state", "plugin_lifecycle_journal_corrupt"),
        (
            "enablement_migration",
            "plugin_enablement_migration_journal_corrupt",
        ),
    ),
)
def test_compatibility_rejects_malformed_complete_owner_records(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    target_name: str,
    error_code: str,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="corrupt-record")
    lifecycle.release_owned_process_startup_lease()
    target = getattr(layout, target_name)
    target.write_text("not-json\n", encoding="utf-8")
    target.chmod(0o600)
    writer = bind_coding_plugin_enablement_compatibility(
        layout,
        _SettingsManager(_Settings()),
    )
    assert writer is not None

    with pytest.raises(Exception) as caught:
        writer.reconcile()

    assert getattr(caught.value, "code", None) == error_code


def test_two_settings_owners_preserve_concurrent_unmigrated_ids(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    settings_path = workspace / ".loushang" / "settings.json"
    seed = SettingsManager(project_settings_path=settings_path)
    seed.set_disabled_plugins(("managed-pack",), scope="project")
    first = SettingsManager(project_settings_path=settings_path)
    second = SettingsManager(project_settings_path=settings_path)
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="multi-settings")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    first_writer = bind_coding_plugin_enablement_compatibility(layout, first)
    second_writer = bind_coding_plugin_enablement_compatibility(layout, second)
    assert first_writer is not None
    assert second_writer is not None
    first_writer.reconcile()
    second_writer.reconcile()

    second.set_disabled_plugins(
        ("managed-pack", "unmigrated-peer"),
        scope="project",
    )
    first_writer.reconcile()
    second.set_theme("night", scope="project")

    with pytest.raises(PluginEnablementMigrationError) as masked:
        second.update_settings(
            scope="global",
            disabled_plugins=("managed-pack",),
        )
    assert masked.value.code == "plugin_enablement_legacy_mutation_rejected"

    reloaded = SettingsManager(project_settings_path=settings_path)
    assert reloaded.get_settings().disabled_plugins == (
        "managed-pack",
        "unmigrated-peer",
    )
    assert reloaded.get_settings().theme == "night"


def test_compatibility_failure_preserves_canonical_commit_and_restart_repairs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    settings = _FailingCompatibilitySettingsManager(
        _Settings(disabled_plugins=("managed-pack",))
    )
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="partial-write")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    settings.fail_publication = False
    binding = bind_plugin_management(workspace, settings)
    settings.fail_publication = True

    with pytest.raises(ResourceToggleError) as raised:
        apply_resource_toggles(
            settings,
            ResourceToggleRequest(enable_plugins=("managed-pack",)),
            plugin_management=binding,
        )

    assert getattr(raised.value, "code", None) == (
        "plugin_enablement_compatibility_publish_failed"
    )
    assert lifecycle.desired.snapshot().installation(key).selection.desired_state == (
        "installed_enabled"
    )
    assert settings.get_settings().disabled_plugins == ("managed-pack",)

    settings.fail_publication = False
    bind_plugin_management(workspace, settings)
    assert settings.get_settings().disabled_plugins == ()


def test_existing_receipt_rejects_non_fence_settings_owner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="missing-fence")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    settings = SimpleNamespace(
        get_settings=lambda: SimpleNamespace(
            plugin_sources=(),
            disabled_plugins=("managed-pack",),
        )
    )

    with pytest.raises(CodingPluginEnablementCompatibilityError) as rejected:
        bind_plugin_management(workspace, settings)

    assert rejected.value.code == "coding_plugin_compatibility_fence_unavailable"


def test_compatibility_binding_is_atomic_for_one_settings_owner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    settings = SettingsManager(project_settings_path=tmp_path / "settings.json")
    first_layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path / "first")

    with ThreadPoolExecutor(max_workers=8) as pool:
        writers = tuple(
            pool.map(
                lambda _index: bind_coding_plugin_enablement_compatibility(
                    first_layout,
                    settings,
                ),
                range(24),
            )
        )

    assert writers[0] is not None
    assert all(writer is writers[0] for writer in writers)

    second_layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path / "second")
    second_writer = bind_coding_plugin_enablement_compatibility(
        second_layout,
        settings,
    )
    assert second_writer is not None
    assert second_writer is not writers[0]
    assert (
        bind_coding_plugin_enablement_compatibility(second_layout, settings)
        is second_writer
    )


def test_concurrent_compatibility_bind_retains_each_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    settings = SettingsManager(project_settings_path=tmp_path / "settings.json")
    layouts = (
        resolve_coding_plugin_lifecycle_state_layout(tmp_path / "first"),
        resolve_coding_plugin_lifecycle_state_layout(tmp_path / "second"),
    )
    barrier = Barrier(2)

    def attempt(layout):  # type: ignore[no-untyped-def]
        barrier.wait()
        return bind_coding_plugin_enablement_compatibility(layout, settings)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = tuple(pool.map(attempt, layouts))

    assert all(result is not None for result in results)
    assert results[0] is not results[1]
    assert tuple(result.layout for result in results if result is not None) == layouts


def test_product_registry_aggregates_workspace_projections(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    settings = SettingsManager(
        initial=ControlConfig(disabled_plugins=("first-pack", "second-pack")),
        project_settings_path=tmp_path / "settings.json",
    )
    layouts = (
        resolve_coding_plugin_lifecycle_state_layout(tmp_path / "first"),
        resolve_coding_plugin_lifecycle_state_layout(tmp_path / "second"),
    )
    plugin_ids = ("first-pack", "second-pack")
    writers = []

    for index, (layout, plugin_id) in enumerate(zip(layouts, plugin_ids, strict=True)):
        lifecycle = build_coding_plugin_lifecycle(
            layout,
            startup_id=f"aggregate-{index}",
        )
        key = lifecycle.installation_key(plugin_id)
        try:
            lifecycle.migrate_legacy_enablement(
                key,
                _package(plugin_id),
                legacy_disabled=True,
                manifest_enabled_default=True,
                legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                    key,
                    legacy_disabled=True,
                    manifest_enabled_default=True,
                ),
            )
        finally:
            lifecycle.release_owned_process_startup_lease()
        writer = bind_coding_plugin_enablement_compatibility(layout, settings)
        assert writer is not None
        writers.append(writer)

    for writer in writers:
        writer.reconcile()

    assert settings.get_settings().disabled_plugins == plugin_ids
    with pytest.raises(PluginEnablementMigrationError) as rejected:
        settings.enable_plugin("second-pack")
    assert rejected.value.code == "plugin_enablement_legacy_mutation_rejected"


def test_compatibility_publish_and_legacy_mutation_have_no_lock_inversion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="lock-order")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()

    settings = SettingsManager(project_settings_path=tmp_path / "settings.json")
    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None
    mutation_has_config = Event()
    publisher_requested_config = Event()
    original_transaction = settings._config.transaction
    errors: list[BaseException] = []
    monkeypatch.setattr(
        settings,
        "defer_plugin_enablement_compatibility_notifications",
        nullcontext,
    )

    def coordinated_transaction():  # type: ignore[no-untyped-def]
        thread_name = current_thread().name
        if thread_name == "compatibility-publisher":
            publisher_requested_config.set()
            if not mutation_has_config.wait(timeout=3):
                raise TimeoutError("legacy mutation did not acquire config")
        transaction = original_transaction()

        @contextmanager
        def coordinate():  # type: ignore[no-untyped-def]
            with transaction as result:
                if thread_name == "legacy-mutation":
                    mutation_has_config.set()
                    if not publisher_requested_config.wait(timeout=3):
                        raise TimeoutError("publisher did not request config")
                yield result

        return coordinate()

    monkeypatch.setattr(settings._config, "transaction", coordinated_transaction)

    def reconcile() -> None:
        try:
            writer.reconcile()
        except BaseException as exc:
            errors.append(exc)

    def mutate() -> None:
        try:
            settings.disable_plugin("unmigrated-pack", scope="project")
        except BaseException as exc:
            errors.append(exc)

    mutation = Thread(target=mutate, name="legacy-mutation", daemon=True)
    publisher = Thread(
        target=reconcile,
        name="compatibility-publisher",
        daemon=True,
    )
    mutation.start()
    assert mutation_has_config.wait(timeout=3)
    publisher.start()
    mutation.join(timeout=3)
    publisher.join(timeout=3)

    assert mutation.is_alive() is False
    assert publisher.is_alive() is False
    assert errors == []
    assert settings.get_settings().disabled_plugins == (
        "managed-pack",
        "unmigrated-pack",
    )


def test_compatibility_cache_failure_does_not_claim_the_settings_owner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    cache_attribute = "_loushang_coding_plugin_enablement_compatibility_writer"

    class CacheRejectingSettingsManager(_SettingsManager):
        reject_cache = True

        def __setattr__(self, name, value) -> None:  # type: ignore[no-untyped-def]
            if name == cache_attribute and self.reject_cache:
                raise AttributeError("cache unavailable")
            super().__setattr__(name, value)

    settings = CacheRejectingSettingsManager(_Settings())
    layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path / "workspace")

    with pytest.raises(CodingPluginEnablementCompatibilityError) as unavailable:
        bind_coding_plugin_enablement_compatibility(layout, settings)
    assert unavailable.value.code == (
        "coding_plugin_compatibility_authority_unavailable"
    )
    assert hasattr(settings, "guard") is False

    settings.reject_cache = False
    assert bind_coding_plugin_enablement_compatibility(layout, settings) is not None
    assert callable(settings.guard)


@pytest.mark.parametrize("broken", (False, True))
def test_compatibility_reconcile_rejects_symlinked_private_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    broken: bool,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="symlink-check")
    lifecycle.release_owned_process_startup_lease()
    shutil.rmtree(layout.root)
    external = tmp_path / "external-state"
    if not broken:
        external.mkdir(mode=0o700)
    layout.root.symlink_to(external, target_is_directory=True)
    settings = SettingsManager(project_settings_path=tmp_path / "settings.json")
    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None

    with pytest.raises(CodingPluginLifecycleError) as rejected:
        writer.reconcile()

    assert rejected.value.code == "coding_plugin_state_permissions_failed"
    if external.exists():
        assert tuple(external.iterdir()) == ()


def test_compatibility_reconcile_does_not_recreate_an_absent_state_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="absent-check")
    lifecycle.release_owned_process_startup_lease()
    shutil.rmtree(layout.root)
    settings = SettingsManager(project_settings_path=tmp_path / "settings.json")
    writer = bind_coding_plugin_enablement_compatibility(layout, settings)
    assert writer is not None

    writer.reconcile()

    assert layout.root.exists() is False


def test_management_binding_is_workspace_scoped_and_restart_stable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    first_layout = resolve_coding_plugin_lifecycle_state_layout(first)
    lifecycle = build_coding_plugin_lifecycle(first_layout, startup_id="scope-test")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()

    first_records = list_plugin_records(
        bind_plugin_management(
            first,
            _SettingsManager(_Settings()),
        )
    )
    second_records = list_plugin_records(
        bind_plugin_management(
            second,
            _SettingsManager(_Settings()),
        )
    )
    restarted_records = list_plugin_records(
        bind_plugin_management(
            first,
            _SettingsManager(_Settings()),
        )
    )

    assert first_layout != resolve_coding_plugin_lifecycle_state_layout(second)
    assert first_records == restarted_records
    assert [item["name"] for item in first_records] == ["managed-pack"]
    assert second_records == []


def test_management_binding_is_home_scoped_for_the_same_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    first_home = tmp_path / "first-home"
    second_home = tmp_path / "second-home"
    monkeypatch.setenv("LOUSHANG_HOME", str(first_home))
    first_layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(first_layout, startup_id="home-scope")
    key = lifecycle.installation_key("managed-pack")
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            _package("managed-pack"),
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    first_records = list_plugin_records(
        bind_plugin_management(
            workspace,
            _SettingsManager(_Settings()),
        )
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(second_home))
    second_layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    second_records = list_plugin_records(
        bind_plugin_management(
            workspace,
            _SettingsManager(_Settings()),
        )
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(first_home))
    restarted_records = list_plugin_records(
        bind_plugin_management(
            workspace,
            _SettingsManager(_Settings()),
        )
    )

    assert first_layout.root != second_layout.root
    assert first_records == restarted_records
    assert [item["name"] for item in first_records] == ["managed-pack"]
    assert second_records == []


def _package(plugin_id: str) -> PluginPackageRevisionRefV1:
    return PluginPackageRevisionRefV1(
        plugin_id=plugin_id,
        plugin_version="1.0.0",
        package_content_digest="1" * 64,
        dependency_lock_digest="2" * 64,
        package_source_identity=f"test:{plugin_id}",
    )
