"""Opt-in probes for Plugin Management binding identities and gate dispatch."""

from contextlib import nullcontext

import pytest

from loushang.harness import plugin_management
from loushang.harness.plugin_management import application, instance_runtime, service
from loushang.harness.plugin_management.gc_fence import (
    gc_reference_guard,
    gc_session_guard,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationError,
    PluginPackageGcReservationJournal,
)
from tests.harness.plugin_management.test_instance_runtime import _context


def test_existing_imports_share_one_identity():
    assert application.PluginManagementCommand is service.PluginManagementCommand
    error = instance_runtime.PluginInstanceRuntimeError
    assert plugin_management.PluginInstanceRuntimeError is error
    assert error.__module__ == instance_runtime.__name__


@pytest.mark.parametrize("guard", [gc_reference_guard, gc_session_guard])
def test_reference_fence_dispatch(guard, tmp_path, monkeypatch):
    seen = []

    class Foreign:
        def guard(self):
            seen.append("foreign")
            return nullcontext(frozenset())

        def _session_reference_guard(self):
            pytest.fail("A foreign gate cannot opt into reservation dispatch by name")

        def _session_guard(self):
            pytest.fail("A foreign gate cannot supply the indexed view")

    class Derived(PluginPackageGcReservationJournal):
        def guard(self, **kwargs):
            seen.append(kwargs)
            return super().guard(**kwargs)

        def _session_guard(self):
            pytest.fail("Subclasses require the full writer guard")

    path = tmp_path / "gc.jsonl"
    exact = PluginPackageGcReservationJournal(path)
    alias = Derived(path)
    with guard(None) as empty:
        assert empty == frozenset()
    with guard(Foreign()), guard(alias):
        assert seen == ["foreign", {"require_write": True}]

    original = exact._session_guard

    def observe():
        seen.append("indexed")
        return original()

    monkeypatch.setattr(exact, "_session_guard", observe)
    with guard(exact):
        assert ("indexed" in seen) == (guard is gc_session_guard)

    with exact.read_guard():
        for gate in exact, alias:
            with pytest.raises(PluginPackageGcReservationError) as exc, guard(gate):
                pytest.fail("Nested read guard allowed a write")
            assert exc.value.code == "plugin_package_gc_read_guard_nested"
    with guard(alias) as reserved:
        assert reserved == frozenset()


def test_sealed_source_and_import_eligibility(tmp_path, monkeypatch):
    context = _context(tmp_path)
    ledger = context.runtime
    source = context.security_acceptances
    ledger.bind_security_acceptance_source(type(source)(source.path))
    assert ledger._security_acceptances is source
    assert ledger._can_reuse_import()

    with monkeypatch.context() as patch:
        # An independent binding on the same file cannot share import controls.
        other = type(context.intents)(context.intents.path)
        patch.setattr(context.sets, "_retirement_intents", other)
        assert not ledger._can_reuse_import()

    class DerivedDesired(PluginDesiredStateLedger):
        pass

    monkeypatch.setattr(ledger, "_desired_state", DerivedDesired(context.desired.path))
    assert not ledger._can_reuse_import()
