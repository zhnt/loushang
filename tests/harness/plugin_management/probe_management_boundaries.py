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


@pytest.mark.parametrize(
    ("legacy", "owner"),
    [
        ("records", "model.records"),
        ("operations", "model.operations"),
        ("updates", "model.updates"),
        ("journal_codecs", "model.journal_codecs"),
        ("gc_fence", "fencing.gate"),
        ("gc_writer_epoch", "fencing.epoch"),
        ("ledger", "state.ledger"),
        ("retirement", "state.retirement"),
        ("retirement_sets", "state.retirement_sets"),
        ("instance_records", "_instance.records"),
        ("_instance_page", "_instance.page"),
        ("instance_runtime", "_instance.runtime"),
        ("instance_guards", "_instance.guards"),
        ("instance_index_projection", "_instance.projection"),
        ("security_acceptance", "_instance.security"),
        ("package_lifecycle", "packages.lifecycle"),
        ("package_records", "packages.records"),
        ("package_gc", "gc.projection"),
        ("package_gc_binding", "gc.binding"),
        ("package_gc_claim_audit", "gc.claim_audit"),
        ("package_gc_dependencies", "gc.dependencies"),
        ("package_gc_dependency_journal", "gc.dependency_journal"),
        ("package_gc_dependency_review", "gc.dependency_review"),
        ("package_gc_dependency_repair", "gc.dependency_repair"),
        ("package_gc_reservation", "gc.reservation"),
        ("package_gc_results", "gc.results"),
        ("package_gc_target", "gc.target"),
        ("_arch_private_data_records", "private_data.arch_records"),
        ("_installation_root_windows", "private_data.root_windows"),
        ("_private_data_backup_windows", "private_data.backup_windows"),
        ("_private_data_deletion_windows", "private_data.deletion_windows"),
        ("_private_data_expiry", "private_data.expiry"),
        ("_private_data_expiry_windows", "private_data.expiry_windows"),
        ("_private_data_journal", "private_data.journal"),
        ("_private_data_records", "private_data.records"),
        ("_private_data_restore_windows", "private_data.restore_windows"),
        ("private_data_backup", "private_data.archive"),
        ("private_data_confirmation", "private_data.confirmation"),
        ("private_data_deletion", "private_data.deletion"),
        ("private_data_deletion_journal", "private_data.deletion_journal"),
        ("private_data_restore_journal", "private_data.restore_journal"),
        ("application", "boundary.application"),
        ("configured_sources", "boundary.configured_sources"),
        ("desired_command", "boundary.desired_command"),
        ("read_binding", "boundary.read_binding"),
        ("service", "execution.service"),
        ("enablement_migration", "execution.migration"),
        ("_enablement_capture", "execution.capture"),
        ("package_product", "adapters.package_product"),
        ("continuity_adapter", "adapters.continuity_adapter"),
        ("continuity_mutation", "adapters.continuity_mutation"),
        ("discovery_options", "queries.discovery_options"),
        ("current_preview", "queries.current_preview"),
        ("explanation", "queries.explanation"),
        ("operation_explanation", "queries.operation_explanation"),
        ("package_operation_explanation", "queries.package_operation_explanation"),
        ("operation_guidance", "queries.operation_guidance"),
        ("support_evidence", "queries.support_evidence"),
        ("assembly", "composition.binding"),
    ],
)
def test_legacy_module_uses_owner_objects(legacy, owner):
    from importlib import import_module

    original = import_module(f"{plugin_management.__name__}.{legacy}")
    component = import_module(f"{plugin_management.__name__}.{owner}")
    additional = {
        "private_data_backup": ("private_data.restore_posix", "private_data.expiry_posix"),
        "application": ("boundary.projection",),
        "service": ("execution.history",),
        "assembly": ("composition.lifecycle", "composition.preparation"),
    }
    owners = [component] + [
        import_module(f"{plugin_management.__name__}.{path}")
        for path in additional.get(legacy, ())
    ]
    if legacy not in {"application", "service"}:
        assert getattr(original, "__all__", None) == getattr(component, "__all__", None)
    for name in getattr(original, "__all__", ()):
        assert any(
            name in vars(module) and getattr(original, name) is getattr(module, name)
            for module in owners
        )
    for name, value in vars(original).items():
        if not name.startswith("__") and name != "_owner":
            if legacy in additional:
                assert any(
                    name in vars(module) and getattr(module, name) is value
                    for module in owners
                )
            elif legacy == "instance_runtime" and name in {
                "_empty_replay",
                "_desired_selection_at",
            }:
                assert value is getattr(component.history, name)
            elif legacy == "instance_runtime" and name == "PluginInstanceRuntimeState":
                assert (
                    value
                    is import_module(
                        f"{plugin_management.__name__}._instance.records"
                    ).PluginInstanceRuntimeState
                )
            else:
                assert value is getattr(component, name)


def test_legacy_annotation_and_recovery_context(tmp_path):
    from typing import get_type_hints

    from loushang.harness.plugin_management import gc_writer_epoch, ledger
    from loushang.harness.plugin_management.state import ledger as owner

    hints = get_type_hints(plugin_management.PluginDesiredStateSnapshotV1)
    assert (
        hints["installations"]
        == tuple[plugin_management.PluginInstallationStateV1, ...]
    )
    assert get_type_hints(gc_writer_epoch.PluginGcWriterEpochRecords)
    assert ledger._recovery is owner._recovery
    with ledger.desired_recovery_reads(tmp_path / "desired.jsonl"):
        reads = owner._recovery.get()
        assert reads is not None and reads.active
    assert not reads.active and owner._recovery.get() is None
