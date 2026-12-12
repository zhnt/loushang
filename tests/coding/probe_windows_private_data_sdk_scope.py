"""Portable observations of the Windows restore SDK, using inert native owners."""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from loushang.coding.package import private_data_windows_restore_owner as restores
from loushang.coding.package.product_runtime import _SOURCE_CATALOGS
from loushang.harness.package_product import _coding_windows_private_sdk as clients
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
    object.__setattr__(client, "_source_catalogs", _SOURCE_CATALOGS)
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
    object.__setattr__(client, "_open_application", open_application)
    monkeypatch.setattr(client_type, "_backup_owner", staticmethod(backup))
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


@pytest.mark.parametrize("action", ("restore-confirmation", "expiry-preview"))
@pytest.mark.parametrize("cancel", (False, True))
def test_archive_preview_releases_the_original_read_history(action, cancel, monkeypatch, tmp_path):
    from loushang.coding.package import (
        private_data_windows_backup_expiry_preview as expiry,
    )
    from loushang.coding.package import private_data_windows_restore_preview as restore
    from loushang.harness.package_product import _private_data_custody as custody

    trace = []
    result = object()
    layout = SimpleNamespace(scope_id="workspace:" + "a" * 64)
    client = object.__new__(clients.CodingWindowsArchBackupCandidateClientV1)
    for name, value in (("workspace", tmp_path), ("layout", layout)):
        object.__setattr__(client, name, value)

    object.__setattr__(client, "_source_catalogs", _SOURCE_CATALOGS)

    @contextmanager
    def scope(label):
        trace.append(f"{label}:enter")
        try:
            yield 19
        finally:
            trace.append(f"{label}:close")

    product = SimpleNamespace(
        epoch_runtime=SimpleNamespace(
            borrow_existing_product_state_root_descriptor=lambda: scope("descriptor"),
        ),
    )

    @contextmanager
    def open_product(selected, **options):
        assert selected is layout
        with scope("product"):
            yield product
            options["check_completed"]()

    def read(self, *args):
        trace.append("query")
        if cancel:
            raise asyncio.CancelledError()
        return result

    class History:
        def __init__(self, selected, admitted, descriptor):
            assert (selected, admitted, descriptor) == (layout, product, 19)
            trace.append("history:open")

        verify_confirmation = read

        def _close(self):
            trace.append("history:close")

    def require_bound(self, selected, admitted, *, read_only):
        assert selected is layout and admitted is product and read_only
        trace.append("validate")

    def hold_read(self, selected, admitted, *, read_only):
        assert selected is layout and admitted is product and read_only
        return scope("read-fence")

    client_type = type(client)
    monkeypatch.setattr(client_type, "_assert_workspace_identity", lambda _: trace.append("workspace"))
    monkeypatch.setattr(clients, "coding_fenced_product_exists", lambda _: True)
    monkeypatch.setattr(custody, "hold_windows_private_data_read_product", open_product)
    restore_type = restore.CodingWindowsArchPrivateDataRestorePreview
    expiry_type = expiry.CodingWindowsArchPrivateDataBackupExpiryPreview
    targets = type(restore_type._targets)
    monkeypatch.setattr(targets, "require_bound", require_bound)
    monkeypatch.setattr(targets, "hold_read", hold_read)
    for module, preview_type in ((restore, restore_type), (expiry, expiry_type)):
        if hasattr(preview_type, "_restore_history_reader"):
            monkeypatch.setattr(preview_type, "_restore_history_reader", staticmethod(History))
        else:
            monkeypatch.setattr(module, "_CodingWindowsRestoreReader", History)
    monkeypatch.setattr(expiry_type, "_preview_expiry_from_history", read)

    key = client.installation_key
    backup_id = "b" * 64
    confirmation_id = "arch-restore-confirm:" + "c" * 64
    plan = restores.CodingArchPrivateDataRestorePlanV1(
        key, backup_id, "deletion:original", "present:" + "d" * 64, 1, "absent",
    )
    def operation():
        if action == "restore-confirmation":
            return client.restore_confirm_verify(plan, confirmation_id)
        return client.backup_expiry_preview(backup_id, confirmation_id)

    if cancel:
        with pytest.raises(asyncio.CancelledError):
            operation()
    else:
        assert operation() is result

    expected = [
        "workspace", "product:enter", "validate", "read-fence:enter",
        "descriptor:enter", "history:open", "query", "history:close",
        "descriptor:close", "read-fence:close",
    ]
    if not cancel:
        expected.append("workspace")
    assert trace == [*expected, "product:close"]
