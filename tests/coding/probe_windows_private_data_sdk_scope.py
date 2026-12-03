"""Portable observations of the Windows restore SDK, using inert native owners."""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from loushang.coding.package import private_data_windows_backup_client as clients
from loushang.coding.package import private_data_windows_restore_owner as restores
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)


@pytest.mark.parametrize(
    ("fault", "expected"),
    (
        ("success", "workspace fence open backup bind root journal enter execute leave workspace close"),
        ("foreign", ""),
        ("fence", "workspace fence"),
        ("backup", "workspace fence open backup close"),
        ("root", "workspace fence open backup bind root close"),
        ("cancel", "workspace fence open backup bind root journal enter execute leave close"),
        ("leave", "workspace fence open backup bind root journal enter execute leave close"),
    ),
)
def test_restore_keeps_original_sdk_scope(fault, expected, monkeypatch, tmp_path):
    events = []

    def step(name):
        events.append(name)
        if name == fault:
            raise OSError(name)

    client_type = clients.CodingWindowsArchBackupCandidateClientV1
    client = object.__new__(client_type)
    layout = SimpleNamespace(scope_id="workspace:" + "a" * 64)
    for field, value in (
        ("layout", layout), ("workspace", tmp_path),
        ("runtime_version", "1"), ("runtime_protocol_epoch", 1),
    ):
        object.__setattr__(client, field, value)
    monkeypatch.setattr(client_type, "_assert_workspace_identity", lambda self: step("workspace"))

    def fence(selected):
        assert selected is layout
        step("fence")
        return True

    product = object.__new__(WindowsLocalWheelProductSessionOwner)

    def open_application(selected, **kwargs):
        assert selected is layout and kwargs["windows_candidate"] is True
        step("open")
        return SimpleNamespace(
            runtime_owner=SimpleNamespace(product_owner=product),
            epoch_runtime=object.__new__(PackageProductWindowsFencedRuntimeOwner),
            close=lambda: step("close"),
        )

    def backup(selected, actual):
        assert selected is layout and actual is product
        step("backup")

    def execute_restore(submitted):
        assert submitted is plan
        step("execute")
        if fault == "cancel":
            raise asyncio.CancelledError()
        return "restored", "restore-id"

    @contextmanager
    def transaction(self):
        assert self.layout is layout and self.product is product
        step("enter")
        try:
            yield SimpleNamespace(execute_restore=execute_restore)
        finally:
            step("leave")

    monkeypatch.setattr(clients, "coding_fenced_product_exists", fence)
    monkeypatch.setattr(clients, "open_coding_fenced_product_application_owner", open_application)
    monkeypatch.setattr(clients, "CodingWindowsArchPrivateDataBackupOwner", backup)
    owner = restores.CodingWindowsArchPrivateDataRestoreOwner
    if hasattr(owner, "_bind_product"):
        monkeypatch.setattr(owner, "_bind_product", staticmethod(lambda *_: step("bind")))
        monkeypatch.setattr(owner, "_root_for", staticmethod(lambda *_: step("root")))
    else:
        monkeypatch.setattr(restores, "_bind_arch_private_data_product", lambda *_: step("bind"))
        monkeypatch.setattr(restores, "coding_arch_installation_private_data_root", lambda *_: step("root"))
    journal = restores.CodingWindowsArchPrivateDataRestoreJournal
    monkeypatch.setattr(journal, "__post_init__", lambda self: step("journal"))
    monkeypatch.setattr(journal, "transaction", transaction)

    key = client.installation_key
    if fault == "foreign":
        key = type(key).workspace("coding", "workspace:" + "b" * 64, key.plugin_id)
    plan = restores.CodingArchPrivateDataRestorePlanV1(
        key, "b" * 64, "deletion:original", "present:" + "c" * 64, 1, "absent",
    )
    if fault == "success":
        assert client.restore(plan) == restores.CodingArchPrivateDataRestoreResultV1(
            plan.backup_id, "restored", "restore-id",
        )
    elif fault == "foreign":
        with pytest.raises(ValueError, match="Windows Coding Arch restore plan is foreign"):
            client.restore(plan)
    elif fault == "cancel":
        with pytest.raises(asyncio.CancelledError):
            client.restore(plan)
    else:
        with pytest.raises(OSError, match=fault):
            client.restore(plan)
    assert events == expected.split()
