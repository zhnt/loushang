"""Explicit retained release journeys. Run through the managed offline wrapper."""

import asyncio
import os
from unittest.mock import Mock

import pytest

from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.harness.plugin_management.package_gc_binding import (
    PluginPackageGcBindingJournal,
)
from tests.coding.probe_distribution import release, send, use
from tests.coding.test_package_external_data_wheel import _p2_session, _p2_workspace

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX Product")


@pytest.mark.parametrize("kind", ["skill", "prompt"])
def test_rollback(tmp_path, monkeypatch, kind):
    workspace, _, settings = _p2_workspace(tmp_path, monkeypatch)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=workspace)
    dist = tmp_path / "shared"
    sessions = []
    try:
        for version, action in (("1", "install"), ("2", "update")):
            wheel, digest = release(tmp_path / version, dist, kind, version, f"release {version}", lambda *_: None)
            send(controller, f'apply {action} "{wheel}" {digest}')
            wheel.unlink()
            if action == "install":
                send(controller, "enable reviewpack")
            session = _p2_session(workspace, settings, tmp_path / ("before" + version))
            sessions.append(session)
            assert f"release {version}" in use(session, kind)

        def choice():
            message = send(controller, "rollbacks reviewpack")
            rows = [line for line in message.splitlines() if line.startswith("/plugins rollback ")]
            assert len(rows) == 1, message
            return rows[0].removeprefix("/plugins ")

        read = PluginPackageGcBindingJournal.read_records
        observed = Mock()
        with monkeypatch.context() as context:
            def count(self):
                observed()
                return read(self)

            context.setattr(PluginPackageGcBindingJournal, "read_records", count)
            stale = choice()
            observed.assert_called_once()
        send(controller, "disable reviewpack")
        assert "stale" in send(controller, stale, error=True)
        send(controller, "enable reviewpack")
        target = choice()
        if kind == "skill":
            _check_refusals(controller, target, monkeypatch)
        assert "Updated reviewpack 1" in send(controller, target)
        assert "release 1" in use(sessions[0], kind)
        assert "release 2" in use(sessions[1], kind)
        restored = _p2_session(workspace, settings, tmp_path / "restored")
        sessions.append(restored)
        assert "release 1" in use(restored, kind)
        assert "stale" in send(controller, target, error=True)
        again = choice()
        assert "Updated reviewpack 2" in send(controller, again)
        assert "release 1" in use(restored, kind)
        assert choice() != target
    finally:
        for session in reversed(sessions):
            asyncio.run(session.dispose())


def _check_refusals(controller, token, monkeypatch):
    from contextlib import contextmanager

    from loushang.harness.package_product import _recovery as recovery
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )
    from loushang.harness.resources.packages.plugin_lifecycle.committed_sets import (
        PackageCommittedSetGcTombstoneV1,
        PackageCommittedSetJournal,
    )

    read = PackageCommittedSetJournal.read_events

    def deleted(self):
        records = read(self)
        release = next(item for item in records if item.committed_set.plugin_id == "reviewpack"
                       and item.committed_set.root_ref.version == "1")
        return (*records, PackageCommittedSetGcTombstoneV1.create(release, journal_revision=len(records) + 1))

    guard = PluginPackageGcReservationJournal.read_guard

    @contextmanager
    def reserve(self):
        with guard(self) as blocked:
            class Reserved:
                def __contains__(self, revision):
                    return revision.plugin_version == "1" or revision in blocked

            yield Reserved()

    for owner, attr, replacement, reason in (
        (PackageCommittedSetJournal, "read_events", deleted, "cleaned"),
        (PluginPackageGcReservationJournal, "read_guard", reserve, "reserved for cleanup"),
        (recovery, "LOCAL_DATA_WHEEL_TRUST_CLASS", "withdrawn", "unavailable under current policy"),
    ):
        with monkeypatch.context() as context:
            context.setattr(owner, attr, replacement)
            assert reason in send(controller, "rollbacks reviewpack")
            assert "unavailable" in send(controller, token, error=True)
    with monkeypatch.context() as context:
        context.setattr(recovery.PosixPackagePluginRootReadOnlyStore, "read_root_files", Mock(side_effect=OSError))
        assert "unavailable" in send(controller, token, error=True)
    assert "Selected version: 2" in send(controller, "versions reviewpack")


def test_legacy_and_custom(tmp_path):
    for kwargs in ({}, {"plugin_command": Mock()}):
        controller = build_coding_ui_controller(session=object(), plugin_workspace=tmp_path, **kwargs)
        send(controller, "rollbacks demo", error=True)
        send(controller, "rollback demo malformed", error=True)
        send(controller, "rollback demo", error=True)
        if kwargs:
            kwargs["plugin_command"].assert_not_called()
