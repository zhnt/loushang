"""Index immutable Product bindings once and apply current offline policy."""

from __future__ import annotations

from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.statement import TrustError
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LOCAL_DATA_WHEEL_TRUST_CLASS,
    PackageProductLocalWheelBindingV1,
)


class ReleaseBindings:
    def __init__(self, bindings: tuple[PackageProductLocalWheelBindingV1, ...]) -> None:
        self.reader = release_trust.PolicyReader()
        self.sources = {item.source_identity: item for item in bindings}
        if len(self.sources) != len(bindings):
            raise ValueError("Ambiguous source identity")
        self.signed = frozenset(item.plugin_id for item in bindings if item.release_proof is not None)

    def require(self, item: PackageProductLocalWheelBindingV1, policy: release_trust.Policy | None = None) -> str:
        if item.source_trust_class != LOCAL_DATA_WHEEL_TRUST_CLASS:
            return "outside release profile"
        key, _, version = item.requested_package.partition("==")
        if key != item.plugin_id or not version:
            raise TrustError("release_identity_mismatch")
        return (policy or release_trust.observe(self.reader)).require(
            item.plugin_id, version, item.artifact_digest, item.release_proof,
            required=item.plugin_id in self.signed,
        )
