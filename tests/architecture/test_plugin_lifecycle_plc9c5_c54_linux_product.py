from __future__ import annotations

import ast
import json
from pathlib import Path

from tests.architecture._source_imports import imported_modules, resolved_imports

CANARY = Path('src/loushang/coding/hosted/_worker_canary.py')
CANARY_LIFECYCLE = Path("src/loushang/harness/worker/_product_attempt_lifecycle.py")
APPHOST_PRODUCT = Path('src/loushang/apphost/integrations/_coding_explicit_product.py')
APPHOST_CANARY = Path('src/loushang/coding/hosted/canary.py')
CODING_ROOT = Path("src/loushang/coding")
WORKER_ROOT = Path("src/loushang/harness/worker")
HOSTING_ROOT = Path("src/loushang/hosting")
PRODUCT_WORKER_BOUNDED_IMPORTS = {
    CODING_ROOT / "package/product_worker_windows_payload_inventory.py": {
        "loushang.harness.worker.payload._windows_stage_io",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_windows_history_join.py": {
        "loushang.harness.worker.history._windows_history_join",
    },
    CODING_ROOT / "package/product_worker_windows_history_sources.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._windows_sources"
    },
    CODING_ROOT / "package/product_worker_windows_gc_history.py": {
        "loushang.harness.worker.history._windows_sources",
    },
    CODING_ROOT / "package/product_worker_windows_opt_in_base.py": {
        "loushang.harness.worker.history._windows_opt_in_base",
    },
    CODING_ROOT / "package/product_worker_windows_receipt_base.py": {
        "loushang.harness.worker.history._windows_receipt_base",
    },
    CODING_ROOT / "package/product_worker_windows_launch_intent_base.py": {
        "loushang.harness.worker.history._windows_launch_intent_base",
    },
    CODING_ROOT / "package/product_worker_windows_provisioning_base.py": {
        "loushang.harness.worker.history._windows_provisioning_base",
        "loushang.harness.worker._windows_provisioning_journal",
    },
    CODING_ROOT / "package/product_worker_windows_stage_retirement.py": {
        'loushang.harness.worker.history._windows_recovery',
        'loushang.harness.worker.contracts',
    },
    CODING_ROOT / "package/product_worker_windows_stage_review.py": {
        'loushang.harness.worker.history._windows_stage_review_wire',
        'loushang.harness.worker.contracts',
    },
    CODING_ROOT / "package/product_worker_policy.py": {
        "loushang.harness.worker.product_activation",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_receipt.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._receipt_store",
        "loushang.harness.worker.history._receipts",
        "loushang.harness.worker.product_activation",
        "loushang.harness.worker.contracts",
    },
    # Resume binds to the original C5 owner and reads its existing settlement;
    # neither consumer introduces a second Worker activation authority.
    CODING_ROOT / "package/product_worker_resume.py": {
        "loushang.harness.worker.product_activation",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / 'resume/continuation.py': {
        "loushang.harness.worker.activation_state_journal"
    },
    CODING_ROOT / "package/product_worker_activation_state_journal.py": {
        "loushang.harness.worker.activation_state_journal",
        "loushang.harness.worker.history._activation_store",
    },
    CODING_ROOT / "package/product_worker_activation_base_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.activation_state_journal",
        "loushang.harness.worker.history._activation_base",
    },
    CODING_ROOT / "package/product_worker_activation_history.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.activation_state_journal",
        "loushang.harness.worker.history._activation",
    },
    CODING_ROOT / "package/product_worker_windows_activation_state_journal.py": {
        "loushang.harness.worker.activation_state_journal",
        "loushang.harness.worker.history._windows_product_journals",
    },
    CODING_ROOT / "package/product_worker_windows_c5_base.py": {
        "loushang.harness.worker.activation_state_journal",
        "loushang.harness.worker.history._windows_c5_base",
    },
    CODING_ROOT / "package/product_worker_history_retention.py": {"loushang.harness.worker.history._retention", "loushang.harness.worker.journal"},
    CODING_ROOT / "package/product_worker_history_prepared_v2.py": {
        "loushang.harness.worker.history._prepared",
        "loushang.harness.worker._segmented_history",
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._preparation",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_registered_payload_repair.py": {"loushang.harness.worker.history._retention", "loushang.harness.worker.journal", "loushang.harness.worker.payload._records", "loushang.harness.worker.payload._storage"},
    CODING_ROOT / "package/product_worker_registered_recovery.py": {
        "loushang.harness.worker.history._retention",
        "loushang.harness.worker.journal",
    },
    CODING_ROOT / "package/product_worker_start_gate.py": {
        "loushang.harness.worker.contracts",
        "loushang.harness.worker.product_activation",
    },
    CODING_ROOT / "package/product_worker_start_gate_journal.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.gated_start",
        "loushang.harness.worker.history._start_gate",
        "loushang.harness.worker.history._start_gate_store",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_supervisor_journal.py": {
        "loushang.harness.worker.history._rooted_supervisor",
    },
    CODING_ROOT / "package/product_worker_supervisor_base_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._supervisor",
        "loushang.harness.worker.journal",
    },
    CODING_ROOT / "package/product_worker_windows_supervisor_base.py": {
        "loushang.harness.worker.history._windows_supervisor_base",
        "loushang.harness.worker.journal",
    },
    CODING_ROOT / "package/product_worker_start_gate_recovery.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.journal",
        "loushang.harness.worker.history._start_gate",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_native_release.py": {
        "loushang.harness.worker._linux_native_release"
    },
    CODING_ROOT / "package/product_worker_native_approval.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._native_approval",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_payload.py": {
        'loushang.harness.worker.contracts',
        'loushang.harness.worker.journal',
        'loushang.harness.worker.payload._records',
        'loushang.harness.worker.payload._selected_payload',
        'loushang.harness.worker.payload._storage',
    },
    CODING_ROOT / "package/product_worker_capability.py": {
        "loushang.harness.worker.capability_query",
        "loushang.harness.worker.contracts",
        "loushang.harness.worker.facet_owner",
        "loushang.harness.worker.product_activation",
    },
    CODING_ROOT / "package/product_worker_provider.py": {
        "loushang.harness.worker.product_activation",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_provider_host.py": {
        "loushang.harness.worker.facet_proxy",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_query_consumer.py": {
        "loushang.harness.worker.capability_query",
        "loushang.harness.worker.facet_owner",
        "loushang.harness.worker.facet_proxy",
    },
    CODING_ROOT / "package/product_worker_operator_query.py": {
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_pending_host.py": {
        'loushang.harness.worker._ordinary_prepare',
        'loushang.harness.worker.contracts',
    },
    CODING_ROOT / "package/product_worker_windows_pending_host.py": {
        'loushang.harness.worker._ordinary_prepare',
        'loushang.harness.worker.contracts',
    },
    CODING_ROOT / "package/product_worker_session_composition.py": {
        "loushang.harness.worker.capability_query",
        "loushang.harness.worker.product_activation",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_windows_provisioning.py": {
        "loushang.harness.worker._native_profile_bridge",
        "loushang.harness.worker.contracts",
        "loushang.harness.worker.product_activation",
        "loushang.harness.worker._windows_provisioning_journal",
    },
    CODING_ROOT / "package/product_worker_windows_launch_intent.py": {
        'loushang.harness.worker.contracts',
        'loushang.harness.worker.product_activation',
        "loushang.harness.worker.history._windows_launch_intent_base",
    },
    CODING_ROOT / "package/product_worker_windows_payload.py": {
        'loushang.harness.worker.contracts',
        'loushang.harness.worker.journal',
        'loushang.harness.worker.payload._selected_payload',
        'loushang.harness.worker._windows_provisioning_journal',
    },
    CODING_ROOT / "package/product_worker_windows_receipt_journal.py": {
        "loushang.harness.worker.history._windows_record_journals",
    },
    CODING_ROOT / "package/product_worker_windows_opt_in_journal.py": {
        "loushang.harness.worker.history._windows_record_journals",
    },
    CODING_ROOT / "package/product_worker_windows_native_approval_journal.py": {
        "loushang.harness.worker.history._windows_record_journals",
    },
    CODING_ROOT / "package/product_worker_windows_recovery_inventory.py": {
        "loushang.harness.worker.history._windows_recovery",
        "loushang.harness.worker.activation_state_journal",
        "loushang.harness.worker.journal",
        "loushang.harness.worker._windows_provisioning_journal",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_windows_supervisor_journal.py": {
        "loushang.harness.worker.history._windows_product_journals",
    },
    CODING_ROOT / "package/product_worker_windows_orphan_review.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._windows_recovery",
    },
    CODING_ROOT / "package/product_worker_windows_crash_stage_review.py": {
        'loushang.harness.worker.history._windows_stage_review_wire',
    },
    CODING_ROOT / "package/product_worker_history_checkpoint.py": {
        "loushang.harness.worker.history._checkpoint_commands",
        "loushang.harness.worker.history._checkpoint_history",
        "loushang.harness.worker.history._checkpoint",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_history_checkpoint_anchor.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._anchor",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_history_cutover_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._cutover",
        "loushang.harness.worker._segmented_history",
    },
    CODING_ROOT / "package/product_worker_history_deletion_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._deletion"
    },
    CODING_ROOT / "package/product_worker_history_read_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._read_v2",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_history_retirement_preview.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._preview",
        "loushang.harness.worker._segmented_history",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_history_stream_snapshot.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._snapshot",
        "loushang.harness.worker.history._snapshot_io",
        "loushang.harness.worker.history._read_v2",
    },
    CODING_ROOT / "package/product_worker_no_effect_archive_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._no_effect"
    },
    CODING_ROOT / "package/product_worker_opt_in.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._opt_in",
        "loushang.harness.worker.history._opt_in_store",
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_opt_in_base_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._opt_in"
    },
    CODING_ROOT / "package/product_worker_receipt_base_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._receipts"
    },
    CODING_ROOT / "package/product_worker_start_gate_base_v2.py": {
        "loushang.harness.worker.history._base_codec",
        "loushang.harness.worker.history._start_gate"
    },
    CODING_ROOT / 'package/product_worker_windows_checkpoint.py': {
        "loushang.harness.worker.history._base_codec",
        'loushang.harness.worker.history._windows_checkpoint',
    },
    CODING_ROOT / 'package/product_worker_windows_history_cutover_record.py': {
        "loushang.harness.worker.history._base_codec",
        'loushang.harness.worker.history._windows_base_names',
        'loushang.harness.worker.history._windows_persisted',
    },
    CODING_ROOT / 'package/product_worker_windows_history_preparation.py': {
        "loushang.harness.worker.history._base_codec",
        'loushang.harness.worker.history._windows_checkpoint',
    },
    CODING_ROOT / 'package/product_worker_windows_partial_stage_review.py': {
        'loushang.harness.worker.history._windows_stage_review_wire',
        'loushang.harness.worker.contracts',
    },
    CODING_ROOT / 'package/product_worker_windows_reserved_review.py': {
        'loushang.harness.worker.history._windows_stage_review_wire',
        'loushang.harness.worker.contracts',
    },
    CODING_ROOT / "package/product_worker_windows_persisted_bases.py": {
        "loushang.harness.worker.history._windows_persisted",
    },
    CODING_ROOT / "package/product_worker_history_preflight_v2.py": {
        "loushang.harness.worker.contracts",
        "loushang.harness.worker.history._publication",
    },
    CODING_ROOT / "package/product_worker_opt_in_owner.py": {
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_ordinary_error.py": {
        "loushang.harness.worker.contracts",
    },
    CODING_ROOT / "package/product_worker_windows_cleanup_evidence.py": {
        "loushang.harness.worker._windows_provisioning_journal",
    },
    CODING_ROOT / "package/product_worker_windows_crash_cleanup_review.py": {
        "loushang.harness.worker.contracts",
    },
}
BEHAVIOR = Path("tests/harness/worker/test_coding_product_worker_canary.py")
DOCUMENT = Path(
    "docs/internals/architecture/harness/plugin/"
    "plugin-lifecycle-plc9c5-c54-linux-product.md"
)
BASELINE = Path(
    "docs/internals/architecture/harness/plugin/plugin-lifecycle-plc9c5-c50-baseline.md"
)
INVENTORY = Path(
    "docs/internals/architecture/harness/plugin/"
    "plugin-lifecycle-plc9c5-c50-inventory.md"
)
INDEX = Path("docs/internals/architecture/harness/plugin/README.md")
MANIFEST = Path(
    "docs/internals/architecture/harness/plugin/"
    "plugin-lifecycle-plc9c5-evidence-manifest.json"
)
MAKEFILE = Path("Makefile")
WORKFLOW = Path(".github/workflows/harness-quality.yml")

C54_CASES = {
    "C54-PRODUCT-SELECTED",
    "C54-PRODUCT-MISSING",
    "C54-PRODUCT-WRONG",
    "C54-PRODUCT-DISABLED",
    "C54-SESSION-CANONICAL",
    "C54-SESSION-CWD",
    "C54-SESSION-HOME",
    "C54-SESSION-TAMPERED",
    "C54-SESSION-ALIAS",
    "C54-SESSION-CONFLICT",
    "C54-SESSION-CHANGED",
    "C54-REQUIRED-SUCCESS",
    "C54-REQUIRED-FAILURE",
    "C54-OPTIONAL-SUCCESS",
    "C54-OPTIONAL-DEGRADED",
    "C54-CLOSURE-FRESHNESS",
    "C54-HANDSHAKE-HEALTH-PUBLICATION",
    "C54-UNSUPPORTED-WINDOWS",
    "C54-UNSUPPORTED-WSL",
    "C54-UNSUPPORTED-NON-X86",
    "C54-UNSUPPORTED-MACOS",
    "C54-ORDERED-ROLLBACK",
    "C54-RECOVERY-MATRIX",
    "C54-SHARED-ENTRYPOINT-RECEIPT",
    "C54-SENTINEL-REDACTION",
}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _imports(path: Path) -> set[str]:
    return imported_modules(path)


def _literal_collection(path: Path, name: str) -> tuple[str, ...]:
    tree = ast.parse(_read(path), filename=str(path))
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else (node.target,)
        if any(
            isinstance(target, ast.Name) and target.id == name for target in targets
        ):
            assert node.value is not None
            value = ast.literal_eval(node.value)
            assert isinstance(value, (tuple, list))
            return tuple(value)
    raise AssertionError(f"{name} is absent from {path}")


def _function_source(path: Path, name: str) -> str:
    source = _read(path)
    for node in ast.parse(source, filename=str(path)).body:
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == name
        ):
            result = ast.get_source_segment(source, node)
            assert result is not None
            return result
    raise AssertionError(f"{name} is absent from {path}")


def _class_method_source(path: Path, class_name: str, method_name: str) -> str:
    source = _read(path)
    tree = ast.parse(source, filename=str(path))
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != class_name:
            continue
        for child in node.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
                child.name == method_name
            ):
                result = ast.get_source_segment(source, child)
                assert result is not None
                return result
    raise AssertionError(f"{class_name}.{method_name} is absent from {path}")


def test_c54_status_inventory_manifest_and_index_are_honest() -> None:
    document = " ".join(_read(DOCUMENT).split())
    baseline = " ".join(_read(BASELINE).split())
    inventory = " ".join(_read(INVENTORY).split())
    report = json.loads(_read(MANIFEST))["reports"]["PLC9C5-C5.4-LINUX-PRODUCT"]
    for token in (
        "ID: `PLC9C5-C5.4-LINUX-PRODUCT`",
        "Design status: accepted",
        "Implementation status: implemented",
        "Production default: Current",
        "G7 remains open",
        "zero skips, failures, and errors",
    ):
        assert token in document
    assert "implemented through C5.5c" in baseline
    assert "C5-C54-LINUX-PRODUCT" in inventory
    assert _read(INDEX).count("(plugin-lifecycle-plc9c5-c54-linux-product.md)") == 1
    assert report["status"] == "implemented"
    assert report["minimumTests"] == 25
    assert set(report["requiredCaseIds"]) == C54_CASES
    assert set(_literal_collection(BEHAVIOR, "PLC9C5_C54_CASES")) == C54_CASES


def test_c54_has_one_product_root_and_one_way_dependencies() -> None:
    source = _read(CANARY)
    assert source.count("def bind_coding_product_worker_canary(") == 1
    worker_consumers = {
        path
        for path in CODING_ROOT.rglob("*.py")
        if any(
            imported.startswith("loushang.harness.worker")
            for imported in _imports(path)
        )
    }
    optional_initial_seal = {
        path
        for path in worker_consumers
        if path == CODING_ROOT / "package/product_worker_history_rotate_v2.py"
        and {
            imported
            for imported in resolved_imports(path)
            if imported.startswith("loushang.harness.worker")
        }
        <= {
            "loushang.harness.worker.history._publication",
            "loushang.harness.worker.history._publication.HistoryPublication",
        }
    }
    history_proofs = "loushang.harness.worker.history._windows_semantic_contracts"
    fingerprints = {"native_matches_intent", "launch_matches_intent"}
    no_effect = fingerprints | {"no_effect_history_matches"}
    proof_members = {
        CODING_ROOT / "package/product_worker_windows_crash_stage_review.py": {"launch_matches_intent"},
        CODING_ROOT / "package/product_worker_windows_reserved_review.py": no_effect,
        CODING_ROOT / "package/product_worker_windows_stage_retirement.py": fingerprints,
    }
    optional_retirement_proofs = {
        path
        for path, names in proof_members.items()
        if path in worker_consumers
        and not any(
            isinstance(node, ast.Import)
            and any(alias.name == history_proofs for alias in node.names)
            for node in ast.walk(ast.parse(_read(path), filename=str(path)))
        )
        and {
            imported
            for imported in resolved_imports(path)
            if imported == history_proofs or imported.startswith(history_proofs + ".")
        }
        <= {history_proofs, *(history_proofs + "." + name for name in names)}
    }
    optional_retirement_consumers = {
        path for path in optional_retirement_proofs
        if path not in PRODUCT_WORKER_BOUNDED_IMPORTS
        and {
            imported for imported in _imports(path)
            if imported.startswith("loushang.harness.worker")
        } == {history_proofs}
    }
    # Older trees re-exported the journal through Resume without using it.
    retired_resume_consumer = {CODING_ROOT / "resume/continuation.py"}
    retired_package_consumers = {
        CODING_ROOT / "package/product_worker_supervisor_journal.py",
        CODING_ROOT / "package/product_worker_windows_gc_history.py",
        CODING_ROOT / "package/product_worker_windows_provisioning.py",
    }
    assert (
        worker_consumers | retired_package_consumers
    ) - optional_initial_seal - optional_retirement_consumers - retired_resume_consumer == {
        CANARY,
        *PRODUCT_WORKER_BOUNDED_IMPORTS,
    } - retired_resume_consumer
    # These adapters use the common wire codec for their existing nominal records.
    windows_wire_records = {
        "product_worker_windows_opt_in_base.py",
        "product_worker_windows_receipt_base.py",
        "product_worker_windows_launch_intent_base.py",
        "product_worker_windows_provisioning_base.py",
        "product_worker_windows_stage_retirement.py",
        "product_worker_windows_stage_review.py",
        "product_worker_windows_c5_base.py",
        "product_worker_windows_supervisor_base.py",
        "product_worker_windows_launch_intent.py",
        "product_worker_windows_crash_stage_review.py",
        "product_worker_windows_partial_stage_review.py",
        "product_worker_windows_reserved_review.py",
    }
    bounded_history_types = {
        "product_worker_start_gate_recovery.py": ("_retention", "GroupStatus"),
        "product_worker_windows_opt_in_base.py": ("_opt_in", "_OptInReplayFields"),
        "product_worker_windows_receipt_base.py": ("_receipts", "_ReceiptReplayFields"),
        "product_worker_windows_recovery_inventory.py": ("_windows_semantic_contracts", "_RecoveryFacts"),
    }
    # Released delegates may drop specific imports transferred to the original owners.
    retired_dependencies = {
        "product_worker_windows_activation_state_journal.py": {
            "loushang.harness.worker.activation_state_journal",
        },
        "continuation.py": {"loushang.harness.worker.activation_state_journal"},
        "product_worker_activation_base_v2.py": {
            "loushang.harness.worker.activation_state_journal",
        },
        "product_worker_activation_state_journal.py": {
            "loushang.harness.worker.activation_state_journal",
        },
        "product_worker_history_stream_snapshot.py": {
            "loushang.harness.worker.history._snapshot_io",
        },
        "product_worker_start_gate_journal.py": {
            "loushang.harness.worker.gated_start",
            "loushang.harness.worker.history._start_gate_store",
        },
        "product_worker_supervisor_journal.py": {
            "loushang.harness.worker.history._rooted_supervisor",
        },
        "product_worker_windows_gc_history.py": {
            "loushang.harness.worker.history._windows_sources",
        },
        "product_worker_windows_recovery_inventory.py": {
            "loushang.harness.worker._windows_provisioning_journal",
            "loushang.harness.worker.activation_state_journal",
            "loushang.harness.worker.journal",
        },
        "product_worker_windows_provisioning_base.py": {
            "loushang.harness.worker._windows_provisioning_journal",
        },
        "product_worker_start_gate_recovery.py": {"loushang.harness.worker.journal"},
        "product_worker_windows_provisioning.py": {
            "loushang.harness.worker._windows_provisioning_journal",
            "loushang.harness.worker._native_profile_bridge",
            "loushang.harness.worker.contracts",
            "loushang.harness.worker.product_activation",
        },
        "product_worker_windows_payload.py": {
            "loushang.harness.worker._windows_provisioning_journal",
            "loushang.harness.worker.journal",
        },
    }
    for path, allowed in PRODUCT_WORKER_BOUNDED_IMPORTS.items():
        actual = {
            imported
            for imported in _imports(path)
            if imported.startswith("loushang.harness.worker")
        }
        if path in optional_retirement_proofs:
            actual.discard(history_proofs)
        if path == CODING_ROOT / "package/product_worker_windows_payload.py":
            # The stage format lives behind the shared attempt owner now.
            actual.discard("loushang.harness.worker.payload._windows_stage_io")
        if path == CODING_ROOT / "package/product_worker_opt_in_owner.py":
            actual.discard("loushang.harness.worker.history._opt_in")
        record_helpers = {}
        if path.name in windows_wire_records:
            record_helpers["_base_codec"] = {"bind_history_schema", "history_record"}
        if path.name in bounded_history_types:
            module, symbol = bounded_history_types[path.name]
            record_helpers[module] = {symbol}
        if record_helpers:
            source = _read(path)
            loaded_modules = {
                alias.name
                for node in ast.walk(ast.parse(source, filename=str(path)))
                if isinstance(node, ast.Import)
                for alias in node.names
            }
            imported_symbols = resolved_imports(path, source)
            for module, symbols in record_helpers.items():
                full_module = f"loushang.harness.worker.history.{module}"
                allowed_symbols = {f"{full_module}.{symbol}" for symbol in symbols}
                actual_symbols = {
                    name for name in imported_symbols if name.startswith(full_module + ".")
                }
                if full_module not in loaded_modules and actual_symbols <= allowed_symbols:
                    actual.discard(full_module)
        assert allowed - retired_dependencies.get(path.name, set()) <= actual <= allowed
    assert not any(
        imported.startswith("loushang.hosting") for imported in _imports(CANARY)
    )
    assert {
        "loushang.harness.worker._native_profile_bridge",
        "loushang.harness.worker.product_activation",
    }.issubset(_imports(CANARY))
    private_profiles = {
        "loushang.hosting._posix_launch_preparation",
        "loushang.hosting._windows_launch_preparation",
    }
    private_consumers = {
        path
        for path in Path("src/loushang").rglob("*.py")
        if not path.is_relative_to(HOSTING_ROOT) and _imports(path) & private_profiles
    }
    assert private_consumers == {WORKER_ROOT / "_native_profile_bridge.py"}
    for forbidden in (
        "os.environ",
        "subprocess",
        "ctypes",
        "_PosixStaticContainedLaunchCaptureSpec",
        "_WindowsRestrictedLaunchCaptureSpec",
    ):
        assert forbidden not in source


def test_c54_default_is_current_and_selection_is_exact() -> None:
    binding = _function_source(CANARY, "bind_coding_product_worker_canary")
    route = _function_source(CANARY_LIFECYCLE, "_classify_worker_attempt_route")
    selected = _function_source(CANARY_LIFECYCLE, "_bind_product_worker_attempt")
    assert "policy: ProductWorkerActivationPolicyV1 | None = None" in binding
    assert "_bind_product_worker_attempt(" in binding
    assert "_classify_worker_attempt_route(" in selected
    assert 'return "worker_product_missing", "current"' in route
    assert "product_id=CODING_PRODUCT_ID" in binding and "policy.product_id != product_id" in route
    assert "policy.enabled" in route
    assert "receipt.policy != policy" in route
    assert "posix_profile_id=CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID" in binding
    assert "policy.native_profile_id not in (posix_profile_id, windows_profile_id)" in selected
    assert "ProductWorkerActivationCoordinator(" in selected
    assert "_bind_posix_static_contained_product_worker_profile(" in selected
    assert selected.index(
        "_bind_posix_static_contained_product_worker_profile("
    ) < selected.index("ProductWorkerActivationCoordinator(")
    assert 'WorkerHostingActivationV1(owner="hosting")' in selected
    assert "HostingManagedWorkerSessionAdapter(" in selected
    assert "os.environ" not in binding


def test_c54_session_and_entrypoint_evidence_are_pathless_and_shared() -> None:
    binding = _function_source(CANARY, "bind_coding_product_worker_canary")
    session = _function_source(CANARY_LIFECYCLE, "_validate_worker_attempt_session")
    locator_source = Path("src/loushang/harness/transcript/_attached_discovery.py")
    locator = _function_source(
        locator_source,
        "_require_session_locator",
    )
    fingerprint = _function_source(
        CODING_ROOT / "package/product_worker_policy.py",
        "coding_product_worker_session_fingerprint",
    )
    entrypoint = _class_method_source(
        CANARY,
        "CodingProductWorkerCanary",
        "receipt_for_entrypoint",
    )
    assert "validate_product_session" in session
    assert "session_fingerprint=coding_product_worker_session_fingerprint" in binding
    assert "fingerprint=session_fingerprint" in session
    assert "_read_worker_session_locator(" in session and "locator.revision" in (
        _function_source(locator_source, "_read_worker_session_locator")
    )
    for token in ("discovery.resumable", "discovery.conflicts", "locator.conversation_id"):
        assert token in locator
    assert "worker_session_discovery_fingerprint(" in fingerprint
    shared_fingerprint = _function_source(
        Path("src/loushang/harness/package_product/_worker_product_authority.py"),
        "worker_session_discovery_fingerprint",
    )
    assert "discovery.to_dict()" in shared_fingerprint
    assert "return self._receipt" in entrypoint
    assert "CODING_PRODUCT_WORKER_CANARY_ENTRYPOINTS" in entrypoint
    status_owner = WORKER_ROOT / "_coding_canary_status.py"
    assert "class CodingProductWorkerCanaryStatusV1(_WorkerReadinessStatus)" in _read(status_owner)
    status = _class_method_source(CANARY_LIFECYCLE, "_WorkerReadinessStatus", "to_dict")
    for forbidden in ("path", "cwd", "sessionFile", "environment", "handle"):
        assert forbidden not in status


def test_c54_health_precedes_domain_publication_and_ambiguity_is_reclaimed() -> None:
    start = _class_method_source(CANARY_LIFECYCLE, "_ProductWorkerAttemptLifecycle", "start")
    assert start.index("supervisor.start_session(") < start.index("adapter.admit()")
    assert start.index("adapter.admit()") < start.index("coordinator.publish(")
    assert start.index("coordinator.publish(") < start.index("domain.publish(")
    assert start.index("domain_publish_started = True") < start.index(
        "await domain.publish("
    )
    reclaim = _class_method_source(
        CANARY_LIFECYCLE,
        "_ProductWorkerAttemptLifecycle",
        "_reclaim_failed_attempt",
    )
    for token in (
        "domain.fence_attempt",
        "domain.revoke_and_drain",
        "coordinator.retire_exact",
        "supervisor.fence",
        "coordinator.record_protocol_terminal",
        "cleanup.settle",
    ):
        assert token in reclaim


def test_c54_rollback_recovery_and_no_fallback_are_fixed() -> None:
    assert _literal_collection(CANARY, "_ROLLBACK_STEPS") == (
        "R1-LATCH-FUTURE",
        "R2-FENCE-ATTEMPTS",
        "R3-REVOKE-DRAIN",
        "R4-TERMINATE-TREE",
        "R5-SETTLE-OR-DEBT",
        "R6-SETTLE-READINESS",
        "R7-ISSUE-CURRENT",
    )
    assert _literal_collection(CANARY, "_RECOVERY_STEPS") == (
        "V1-PRIOR-ABSENT",
        "V2-EXACT-REAPED",
        "V3-SAMEBOOT-UNKNOWN",
        "V4-CHANGEDBOOT-ABSENT",
        "V5-BUDGET-EXHAUSTED",
        "V6-HOST-RESTART",
    )
    rollback = _class_method_source(CANARY_LIFECYCLE, "_ProductWorkerAttemptLifecycle", "rollback")
    calls = (
        "coordinator.latch_kill_switch(",
        "domain.fence_attempt(",
        "domain.revoke_and_drain(",
        "coordinator.retire_exact(",
        "supervisor.fence(",
        "cleanup.settle(",
        "domain.settle_readiness(",
        "domain.issue_current(",
    )
    assert tuple(rollback.index(call) for call in calls) == tuple(
        sorted(rollback.index(call) for call in calls)
    )
    assert "current_owner.start" not in rollback
    recover = _class_method_source(CANARY_LIFECYCLE, "_ProductWorkerAttemptLifecycle", "recover")
    assert (
        "steps != self._expected_recovery_steps()" in recover
        and "return _RECOVERY_STEPS" in _class_method_source(
            CANARY, "CodingProductWorkerCanary", "_expected_recovery_steps"
        )
    )
    assert (
        'self._lifecycle_code("worker_recovery_incomplete")' in recover
        and 'return "coding_" + reason' in _class_method_source(
            CANARY, "CodingProductWorkerCanary", "_lifecycle_code"
        )
    )


def test_c54_required_report_is_mandatory_in_linux_gate() -> None:
    makefile = _read(MAKEFILE)
    workflow = _read(WORKFLOW)
    for token in (
        "test-plc9c5-c54-linux-product",
        "check-plc9c5-c54-linux-product",
        "plc9c5-c54-linux-product.xml",
        "PLC9C5-C5.4-LINUX-PRODUCT",
    ):
        assert token in makefile
    for token in (
        "PLC9C5 C5.4 Linux Coding Product canary",
        "tests/harness/worker/test_coding_product_worker_canary.py",
        "plc9c5-c54-linux-product.xml",
        "PLC9C5-C5.4-LINUX-PRODUCT",
        "if-no-files-found: error",
    ):
        assert token in workflow
