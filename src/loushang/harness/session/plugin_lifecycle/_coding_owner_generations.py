"""Retained Plugin Session ownership evidence and family settlement bindings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from secrets import token_hex
from typing import Literal
from typing import cast as cast

from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
)
from loushang.harness.package_product import _legacy_runtime
from loushang.harness.package_product._coding_package_layout import (
    _PRIVATE_TREE_POLICY,
    _lifecycle_error,
    resolve_coding_package_epoch_layout,
)
from loushang.harness.package_product._legacy_runtime import _LegacyStartupPolicy
from loushang.harness.plugin_management.assembly import _SettledHostRetirementPolicy
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.runtime.registration import (
    OwnerGenerationRetirementReceipt,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session._plugin_retirement import (
    OwnerRetirementReportPolicy,
    OwnerRetirementUnavailableReason,
)
from loushang.harness.session.plugin_lifecycle._owner_evidence import (
    _OwnerGenerationEvidenceEvent,
    _OwnerGenerationEvidenceLedger,
)

from . import _owner_lease
from ._membership import _MembershipPolicy

CodingOwnerGenerationEventKind = Literal["prepared", "published", "retired"]
CodingOwnerGenerationPublicationState = Literal[
    "prepared",
    "published",
    "retired",
]


class CodingOwnerGenerationEvidenceError(RuntimeError):
    """Fail-closed owner-generation publication/retirement evidence error."""

    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


@dataclass(frozen=True, slots=True)
class CodingOwnerGenerationEvidenceEventV1(_OwnerGenerationEvidenceEvent):
    journal_revision: int
    event_id: str
    event_kind: CodingOwnerGenerationEventKind
    family_id: str
    instance_revision_ref: PluginInstanceRevisionRef
    receipts: tuple[OwnerGenerationRetirementReceipt, ...]
    outcome_reference: str
    record_version: int = 1

    _product_label = "Coding"
    _event_digest_domain = b"loushang.coding-owner-generation-evidence/v1\x00"
    _invalid_event_code = "invalid_coding_owner_generation_evidence"


CODING_OWNER_GENERATION_EVIDENCE_CODEC = FunctionalJournalRecordCodec[
    CodingOwnerGenerationEvidenceEventV1
](
    encoder=CodingOwnerGenerationEvidenceEventV1.to_dict,
    decoder=CodingOwnerGenerationEvidenceEventV1.from_dict,
)


@dataclass(frozen=True, slots=True)
class CodingOwnerGenerationFamilyEvidence:
    family_id: str
    instance_revision_ref: PluginInstanceRevisionRef
    receipts: tuple[OwnerGenerationRetirementReceipt, ...]
    publication_state: CodingOwnerGenerationPublicationState
    retirement_outcome_reference: str | None

    @property
    def retired(self) -> bool:
        return self.publication_state == "retired"


class CodingOwnerGenerationEvidenceLedger(
    _OwnerGenerationEvidenceLedger[
        CodingOwnerGenerationEvidenceEventV1, CodingOwnerGenerationFamilyEvidence
    ]
):
    """Append and replay the established Plugin Session family evidence."""

    _event_type = CodingOwnerGenerationEvidenceEventV1
    _family_type = CodingOwnerGenerationFamilyEvidence
    _record_codec = CODING_OWNER_GENERATION_EVIDENCE_CODEC
    _error_type = CodingOwnerGenerationEvidenceError
    _error_code_prefix = "coding_owner_generation"
    _product_label = "Coding"


__all__ = [
    "CodingOwnerGenerationEvidenceError",
    "CodingOwnerGenerationEvidenceEventV1",
    "CodingOwnerGenerationEvidenceLedger",
    "CodingOwnerGenerationFamilyEvidence",
]


def bind_coding_plugin_membership(
    startup_policy: _LegacyStartupPolicy,
    make_error: Callable[[str, str], RuntimeError],
) -> _MembershipPolicy:
    def unavailable(
        reason: OwnerRetirementUnavailableReason,
    ) -> RuntimeError:
        message, code = {
            "set_unavailable": (
                "Coding retirement set is unavailable",
                "coding_plugin_retirement_set_unavailable",
            ),
            "plan_unavailable": (
                "Coding owner retirement plan was not committed",
                "coding_plugin_owner_retirement_plan_unavailable",
            ),
            "outcome_unavailable": (
                "Coding owner retirement lacks an exact cleanup outcome",
                "coding_plugin_owner_retirement_outcome_unavailable",
            ),
        }[reason]
        return make_error(message, code)

    retirement = OwnerRetirementReportPolicy(
        closure_namespace="coding-owner-closure",
        outcome_namespace="coding-owner-retired",
        success_result_code="coding.owner.exact_retired",
        unavailable_error=unavailable,
    )
    return _MembershipPolicy(
        product_label="Coding",
        identity_prefix="coding",
        error_code_prefix="coding_plugin",
        make_error=make_error,
        holder_prefix="coding-session-owner-family:v2:",
        startup_namespace=b"loushang.coding-plugin-startup/v1\0",
        session_owner_namespace=b"loushang.coding-plugin-session-owner/v1\0",
        startup_policy=startup_policy,
        retirement_policy=retirement,
    )


def bind_coding_settled_host_retirement(
    membership: _MembershipPolicy,
) -> _SettledHostRetirementPolicy:
    return _SettledHostRetirementPolicy(
        cleanup_kind="coding.product_host.shutdown",
        handoff_namespace="coding-host-cleanup",
        cleanup_reference_namespace="coding-host",
        attempt_namespace="coding-host-cleaned",
        success_result_code="coding.host.retired",
        outcome_namespace="coding-host-outcome",
        completion_namespace="coding-instance-retired",
        completion_reference_namespace="coding-instance",
        family_release=membership.family_release,
    )


_CODING_PLUGIN_RUNTIME_BOOT_ID = token_hex(16)


_STARTUP_POLICY = _legacy_runtime._LegacyStartupPolicy(
    product_label=_PRIVATE_TREE_POLICY.product_label,
    error_code_prefix=_PRIVATE_TREE_POLICY.error_code_prefix,
    make_error=_PRIVATE_TREE_POLICY.make_error,
    registration_identity=lambda startup_id: (
        "coding:" + sha256(startup_id.encode("utf-8")).hexdigest()
    ),
)


class _ProcessSessionOwnerLease(_owner_lease._SessionOwnerLease):
    __slots__ = ()
    _policy = _owner_lease._OwnerLeasePolicy(
        product_label="Coding",
        error_code_prefix="coding_plugin",
        make_error=_lifecycle_error,
    )


_MEMBERSHIP_POLICY = bind_coding_plugin_membership(_STARTUP_POLICY, _lifecycle_error)


_MANAGEMENT_STARTUP = _legacy_runtime.LegacyPluginManagementStartup(
    policy=_STARTUP_POLICY,
    lease_path=_MEMBERSHIP_POLICY.startup_path,
    resolve_epoch=resolve_coding_package_epoch_layout,
    default_startup_id=_CODING_PLUGIN_RUNTIME_BOOT_ID,
    runtime_version=lambda: version("loushang"),
)


_SETTLED_HOST_POLICY = bind_coding_settled_host_retirement(_MEMBERSHIP_POLICY)


# The private owner lease appears in the public Session lease's annotations.
_restore_identity(
    _ProcessSessionOwnerLease, __name__, "loushang.coding._plugin_lifecycle", set()
)


_legacy_seen: set[int] = set()
for _value in (
    CodingOwnerGenerationEvidenceError,
    CodingOwnerGenerationEvidenceEventV1,
    CodingOwnerGenerationFamilyEvidence,
    CodingOwnerGenerationEvidenceLedger,
):
    _restore_identity(
        _value, __name__, "loushang.coding._plugin_owner_generations", _legacy_seen
    )
