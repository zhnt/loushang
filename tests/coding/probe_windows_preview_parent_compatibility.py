"""Original public Windows previews with inert Product/native custody.

Concrete plan DTOs and their fingerprints are observed, but the synthetic
native facts and Product port do not establish authority or native validation.
"""

import importlib
import json
from contextlib import contextmanager
from dataclasses import replace
from inspect import signature
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from loushang.harness.plugin_management.records import PluginInstallationKeyV1

KINDS = ("restore", "expiry")
CASES = (
    "success",
    "invalid_id",
    "unremoved",
    "inspect",
    "open",
    "parent_acl",
    "identity",
    "listdir",
    "stage",
    "manifest",
    "binding",
    "deletion_missing",
    "verify",
    "close",
    "post",
    "manifest_post",
    "manifest_close",
    "identity_post",
    "acl_exit",
    "manifest_acl_exit",
    "root_present",
    "archive_missing",
)


def observe(kind, case, patch):
    suffix = "restore_preview" if kind == "restore" else "backup_expiry_preview"
    code = importlib.import_module(
        "loushang.coding.package_private_data_windows_" + suffix
    )
    core = importlib.import_module(
        "loushang.harness.plugin_management.private_data.backup_windows"
    )
    restore_core = importlib.import_module(
        "loushang.harness.plugin_management.private_data.restore_windows"
    )
    native = importlib.import_module(
        "loushang.harness.resources.packages._private_tree_windows"
    )
    trace = []
    opened = set()
    inspect_count = 0
    base = Path.cwd() / "inert"
    parent = base / "backups"
    root = base / "target"
    key = PluginInstallationKeyV1("coding", "workspace", "scope", "coding.arch.default")
    backup = "a" * 64
    identifier = "bad" if case == "invalid_id" else backup
    receipt = NS(
        installation_key=key,
        backup_id=("b" * 64 if case == "binding" else backup),
        source_target_id="present:source",
        receipt_id="arch-backup:" + backup,
    )
    source = NS(target_id="present:source")
    deleted = NS(receipt_id="deleted:receipt")
    confirmation = NS(confirmation_id="arch-restore-confirm:" + ("c" * 64))

    def effect(label):
        trace.append(label)
        if case == label or (
            case.startswith("manifest_") and label in {"manifest", case[9:]}
        ):
            raise RuntimeError(label)

    @contextmanager
    def offline():
        trace.append("offline:enter")
        try:
            yield
        finally:
            trace.append("offline:exit")

    @contextmanager
    def state():
        trace.append("state:enter")
        opened.add(20)
        try:
            yield 20
        finally:
            opened.remove(20)
            trace.append("state:exit")

    class ACL:
        def __enter__(self):
            trace.append("acl:enter")
            return self

        def validate(self, fd):
            trace.append(f"acl:{fd}")
            if fd == 10 and case == "parent_acl":
                raise RuntimeError("parent_acl")

        def __exit__(self, *args):
            effect("acl_exit")

    def inspect(path):
        nonlocal inspect_count
        assert path == parent
        inspect_count += 1
        effect("inspect" if inspect_count == 1 else "inspect_post")
        return (
            (9, 9)
            if inspect_count == 2 and case in {"post", "manifest_post", "identity_post"}
            else (1, 2)
        )

    def open_directory(path, **kwargs):
        assert path == parent and kwargs == dict(share_delete=False, read_control=True)
        effect("open")
        opened.add(10)
        return 10

    def identity(fd):
        assert fd == 10 and fd in opened
        trace.append("identity")
        return (9, 9) if case in {"identity", "identity_post"} else (1, 2)

    def close(fd):
        assert fd == 10 and fd in opened
        trace.append("close")
        if case in {"close", "manifest_close"}:
            raise OSError("close")
        opened.remove(fd)

    def names(fd):
        assert fd == 10 and fd in opened
        effect("listdir")
        return ("left.staging",) if case == "stage" else ()

    def manifest(fd, name, acl):
        assert fd in opened and name == backup
        effect("manifest")
        return receipt, source

    def verify(*args):
        assert 10 in opened
        effect("verify")

    def latest(*args):
        trace.append("latest_deletion")
        return None if case == "deletion_missing" else deleted

    class Deletion:
        def __init__(self, *args):
            trace.append("deletion:init")

        def events(self):
            trace.append("deletion:events")
            return (NS(phase="completed"),)

        def _close(self):
            trace.append("deletion:close")

    class Transaction:
        state_fd = 20
        _label = "Windows Coding Arch"

        def _backup_parent(self, key):
            return parent

        def _deletion_history(self):
            deletion = Deletion()
            try:
                return deletion.events()
            finally:
                deletion._close()

        def completed_plan_revision_for(self, plan):
            trace.append("restore:revision")
            return 5

        def verify_confirmation(self, plan, identifier):
            trace.append("restore:confirmation")
            return confirmation

        def _completed_restore(self, plan):
            trace.append("restore:completed")
            return NS(record_digest="d" * 64), NS(target_id="present:restored")

    @contextmanager
    def transaction():
        trace.append("restore_tx:enter")
        try:
            yield Transaction()
        finally:
            trace.append("restore_tx:exit")

    def archive(*args):
        trace.append("capture_archive")
        return NS(
            root_identity=None if case == "archive_missing" else (1, 2, 3, 4, 5),
            target_id="present:archive",
        )

    shared_restore_evidence = kind == "restore" and hasattr(
        code, "_CodingWindowsRestoreEvidence"
    )
    expiry_scope = getattr(code, "_windows_arch_expiry_transaction", None)
    restore_history = getattr(code, "_hold_restore_history", None)
    expiry_preview_type = getattr(code, "CodingWindowsArchPrivateDataBackupExpiryPreview", None)
    bound_history = hasattr(expiry_preview_type, "_restore_history_reader")
    read_expiry = kind == "expiry" and (
        restore_history is not None or hasattr(code, "_CodingWindowsRestoreReader") or bound_history
    )
    if shared_restore_evidence:
        bindings = importlib.import_module(
            "loushang.harness.package_product._coding_windows_private_restore_journal"
        )
    elif read_expiry:
        bindings = importlib.import_module(code._CodingWindowsExpiryEvidence.__module__)
    elif expiry_scope is not None:
        bindings = importlib.import_module(expiry_scope.__module__)
    elif kind == "expiry" and hasattr(code, "CodingWindowsArchBackupExpiryTransaction"):
        bindings = importlib.import_module(
            "loushang.harness.package_product._coding_windows_private_expiry_journal"
        )
    else:
        bindings = code
    expiry_type = (
        getattr(bindings, "CodingWindowsArchBackupExpiryTransaction", None)
        if kind == "expiry"
        else None
    )
    shared_expiry = expiry_type is not None
    expiry_owns_preview = shared_expiry and "_preview_plan" not in vars(expiry_type)
    restore_type = getattr(code, "CodingWindowsArchPrivateDataRestorePreview", None)
    targets = getattr(restore_type, "_targets", None) if kind == "restore" else None
    if targets is not None:
        patch.setattr(type(targets.roots), "installation_root", lambda *a: root)
        patch.setattr(restore_type, "_archive_parent_for", staticmethod(lambda *a: parent))
        patch.setattr(restore_type, "_deletion_journal", staticmethod(Deletion))
    elif expiry_owns_preview:
        if not read_expiry:
            patch.setattr(bindings, "backup_parent", lambda *a: parent)
    else:
        patch.setattr(bindings, "coding_arch_installation_private_data_root", lambda *a: root)
        if not shared_expiry:
            patch.setattr(bindings, "backup_parent", lambda *a: parent)
            patch.setattr(bindings, "CodingWindowsArchPrivateDataDeletionTransaction", Deletion)
    shared_archive = not hasattr(code, "_read_archive_manifest")
    shared_restore = kind == "restore" and shared_archive
    if shared_restore:
        history = importlib.import_module(
            "loushang.harness.plugin_management.private_data.archive"
        )
        patch.setattr(history, "latest_deleted_target_receipt", latest)
        patch.setattr(
            type(bindings._archive_io), "verify_archive", lambda self, *args: verify(*args)
        )
    elif shared_expiry:
        if read_expiry:
            plan_owner = importlib.import_module(expiry_preview_type._preview_expiry_from_history.__module__)
        elif not expiry_owns_preview:
            plan_owner = restore_core
        else:
            plan_owner = importlib.import_module(expiry_type._preview_plan.__module__)
        if plan_owner.__name__ == "loushang.harness.plugin_management._private_data_expiry_windows":
            from loushang.harness.plugin_management.private_data import (
                expiry_windows as plan_owner,
            )
        patch.setattr(plan_owner, "latest_deleted_target_receipt", latest)
        restore_type = bindings.CodingWindowsArchPrivateDataRestoreTransaction
        Transaction._plan_type = restore_type._plan_type
        Transaction._confirmation_type = restore_type._confirmation_type
    else:
        patch.setattr(code, "latest_deleted_target_receipt", latest)
    if shared_archive:
        patch.setattr(
            type(bindings._archive_io), "read_manifest", lambda self, *args: manifest(*args)
        )
    else:
        patch.setattr(code, "_read_archive_manifest", manifest)
    for module in (code, core):
        if hasattr(module, "WindowsPrivateDirectoryAcl"):
            patch.setattr(module, "WindowsPrivateDirectoryAcl", ACL)
        if hasattr(module, "open_windows_directory"):
            patch.setattr(module, "open_windows_directory", open_directory)
        if hasattr(module, "inspect_windows_product_private_directory_identity"):
            patch.setattr(
                module, "inspect_windows_product_private_directory_identity", inspect
            )
        if hasattr(module, "os"):
            patch.setattr(module, "os", NS(close=close))
    patch.setattr(core if shared_archive else code, "windows_listdir_at", names)
    if hasattr(code, "_directory_identity"):
        patch.setattr(code, "_directory_identity", identity)
    patch.setattr(
        native.PrivateWindowsTreeIO, "directory_identity", lambda self, fd: identity(fd)
    )
    if kind == "restore":
        cls = code.CodingWindowsArchPrivateDataRestorePreview
        if shared_restore_evidence or hasattr(code, "preview_windows_restore"):
            patch.setattr(restore_core, "WindowsPrivateDirectoryAcl", ACL)
        if targets is not None:
            patch.setattr(type(targets), "hold_read", lambda *_, **_options: offline())
        else:
            patch.setattr(
                code,
                "CodingWindowsArchPrivateDataReadPreview",
                lambda *a: NS(_offline=offline),
            )
        if not shared_restore:
            patch.setattr(code, "_verify_archive", verify)
        def inspect_root(*args, **kwargs):
            return (1, 2) if case == "root_present" else None

        if targets is not None:
            patch.setattr(cls, "_targets", replace(targets, inspect_root=inspect_root))
        else:
            patch.setattr(bindings, "inspect_coding_windows_arch_installation_root", inspect_root)
        if shared_restore_evidence:
            def inspect_restore_parent(path):
                assert path == root.parent and not opened
                return 1, 2

            def require_absent(self, target, parent_identity, acl, *, stage_prefix, **errors):
                assert target == root and parent_identity == (1, 2)
                assert stage_prefix == ".arch-restore-"
                assert isinstance(acl, ACL)
                trace.append("target_stage")

            patch.setattr(
                restore_core, "inspect_windows_product_private_directory_identity",
                inspect_restore_parent,
            )
            patch.setattr(
                native.PrivateWindowsTreeIO, "require_restore_target_absent",
                require_absent,
            )
        else:
            patch.setattr(
                code, "_require_no_restore_stage", lambda *a: trace.append("target_stage")
            )
    else:
        cls = code.CodingWindowsArchPrivateDataBackupExpiryPreview
        if read_expiry:
            patch.setattr(
                type(cls._targets if bound_history else code._ARCH_TARGET_ACCESS), "hold_read",
                lambda *a, read_only: transaction() if read_only else pytest.fail("write fence"),
            )
            def bind_restore(_layout, _product, descriptor):
                assert descriptor == 20
                return Transaction()
            if bound_history:
                patch.setattr(cls, "_restore_history_reader", staticmethod(bind_restore))
            else:
                reader_module = (
                    importlib.import_module(restore_history.__module__) if restore_history else code
                )
                patch.setattr(reader_module, "_CodingWindowsRestoreReader", bind_restore)
        else:
            patch.setattr(
                code if expiry_scope is None else bindings,
                "CodingWindowsArchPrivateDataRestoreJournal",
                lambda *a: NS(transaction=transaction),
            )
        if expiry_owns_preview:
            def capture(_io, parent_path, name, installation, captured, record, *, snapshot_type):
                assert (parent_path, name, installation) == (parent, backup, key)
                assert captured is source and record is receipt
                assert snapshot_type is bindings.CodingWindowsArchBackupArchiveSnapshotV1
                return archive()
            patch.setattr(type(bindings._archive_io), "capture_archive", capture)
        else:
            patch.setattr(bindings, "capture_windows_arch_backup_archive", archive)
    def snapshot():
        return NS(
            inventory_revision=7,
            installation=lambda k: NS(
                latest_instance_revision_ref="selected",
                selection=NS(
                    desired_state="installed_enabled" if case == "unremoved" else "absent"
                ),
            ),
        )

    product = NS(
        epoch_runtime=NS(
            control_root=base,
            borrow_product_state_root_descriptor=state,
            borrow_existing_product_state_root_descriptor=state,
        ),
        desired_state=NS(capture_read_only=lambda: (snapshot(), ())),
    )
    legacy_restore = kind == "restore" and (
        not shared_restore_evidence or "state_root" not in signature(cls._preview_restore).parameters
    )
    if legacy_restore or (kind == "expiry" and not read_expiry):
        product.state_root = base / "state"
        product.desired_state.snapshot = snapshot
    if shared_expiry:
        Transaction._desired_state = product.desired_state
    if read_expiry:
        @contextmanager
        def borrow_expiry_state():
            yield 20
        product.epoch_runtime.borrow_existing_product_state_root_descriptor = borrow_expiry_state
        Transaction._capture_desired = lambda self: product.desired_state.capture_read_only()
        Transaction._close = lambda self: None
    owner = object.__new__(cls)
    object.__setattr__(owner, "layout", NS())
    object.__setattr__(owner, "product", product)
    value, error = None, None
    try:
        result = (
            owner.preview(key, identifier)
            if kind == "restore"
            else owner.preview(key, identifier, confirmation.confirmation_id)
        )
        value = {"plan": result.to_dict(), "fingerprint": result.fingerprint}
    except Exception as exc:
        error = []
        while exc is not None:
            error.append([type(exc).__name__, str(exc), exc.__suppress_context__])
            exc = exc.__context__
    return dict(trace=trace, value=value, error=error, unclosed=sorted(opened))


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("case", CASES)
def test_original_windows_previews(kind, case, monkeypatch):
    expected = json.loads(
        (
            Path(__file__).parent / "fixtures" / "windows_preview_parent_v1.json"
        ).read_text()
    )
    assert observe(kind, case, monkeypatch) == expected[f"{kind}:{case}"]
