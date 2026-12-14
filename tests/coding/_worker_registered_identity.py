"""Keep original behavior fingerprints comparable after retiring Python paths."""

from loushang.harness.package_product import _linux_worker_recovery as owner

_LEGACY_MODULES = {
    "registered_recovery": (
        "CodingWorkerRegisteredOrphanReviewV1",
        "CodingWorkerRegisteredRecoveryError",
        "recover_coding_product_worker_registered_no_effect",
        "repair_coding_product_worker_registered_orphan",
        "review_coding_product_worker_registered_orphan",
    ),
    "registered_payload_repair": (
        "CodingWorkerRegisteredPayloadRepairError",
        "CodingWorkerRegisteredPayloadRepairIntentV1",
        "read_coding_product_worker_registered_payload_repair_intent",
        "registered_payload_repair_matches_no_effect_closure",
        "repair_coding_product_worker_registered_payload_debt",
    ),
}

LEGACY_REGISTERED_EXPORTS = {
    f"loushang.coding.package_product_worker_{suffix}": names
    for suffix, names in _LEGACY_MODULES.items()
}
LEGACY_REGISTERED_IDENTITIES = {
    f"{getattr(owner, name).__module__}.{name}": f"{legacy}.{name}"
    for legacy, names in LEGACY_REGISTERED_EXPORTS.items()
    for name in names
}


def original_registered_module(module: str, name: str) -> str:
    identity = LEGACY_REGISTERED_IDENTITIES.get(f"{module}.{name}")
    return module if identity is None else identity.rpartition(".")[0]
