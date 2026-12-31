"""Compatibility exports for migration.local_migration."""

from .migration.acceptance import (
    _ACCEPTANCE_DESIRED_MAX_BYTES as _ACCEPTANCE_DESIRED_MAX_BYTES,
)
from .migration.acceptance import _ACCEPTANCE_FIELDS as _ACCEPTANCE_FIELDS
from .migration.acceptance import (
    _ACCEPTANCE_READ_MAX_BYTES as _ACCEPTANCE_READ_MAX_BYTES,
)
from .migration.acceptance import _RESOURCE_KIND_VERSION as _RESOURCE_KIND_VERSION
from .migration.acceptance import LegacyLocalAcceptance as LegacyLocalAcceptance
from .migration.acceptance import (
    LegacyLocalAcceptanceRecord as LegacyLocalAcceptanceRecord,
)
from .migration.acceptance import RecordT as RecordT
from .migration.acceptance import ReviewT as ReviewT
from .migration.acceptance import _AcceptanceLayoutT as _AcceptanceLayoutT
from .migration.acceptance import _AcceptanceRuntimeT as _AcceptanceRuntimeT
from .migration.acceptance import _ApprovedLocalReviewT as _ApprovedLocalReviewT
from .migration.acceptance import (
    _bind_legacy_posix_receipt as _bind_legacy_posix_receipt,
)
from .migration.acceptance import (
    _decode_acceptance_desired as _decode_acceptance_desired,
)
from .migration.acceptance import (
    _decode_acceptance_records as _decode_acceptance_records,
)
from .migration.acceptance import _encode_acceptance_record as _encode_acceptance_record
from .migration.acceptance import _FirstAcceptanceEnvelope as _FirstAcceptanceEnvelope
from .migration.acceptance import _FirstAcceptanceJournal as _FirstAcceptanceJournal
from .migration.acceptance import (
    _FirstAcceptancePosixDiagnostics as _FirstAcceptancePosixDiagnostics,
)
from .migration.acceptance import _FirstAcceptanceRecord as _FirstAcceptanceRecord
from .migration.acceptance import _FirstAcceptanceReview as _FirstAcceptanceReview
from .migration.acceptance import _FirstReceiptT as _FirstReceiptT
from .migration.acceptance import _FirstReviewT as _FirstReviewT
from .migration.acceptance import _legacy_resource_kind as _legacy_resource_kind
from .migration.acceptance import _LocalAcceptanceProtocol as _LocalAcceptanceProtocol
from .migration.acceptance import _LocalAcceptanceReview as _LocalAcceptanceReview
from .migration.acceptance import _LocalReceiptT as _LocalReceiptT
from .migration.acceptance import _LocalReviewT as _LocalReviewT
from .migration.acceptance import _ReadFirstReview as _ReadFirstReview
from .migration.acceptance import (
    _require_untouched_acceptance_desired as _require_untouched_acceptance_desired,
)
from .migration.acceptance import _ReviewLayoutT as _ReviewLayoutT
from .migration.acceptance import _ReviewResultT as _ReviewResultT
from .migration.acceptance import _ReviewRuntimeT as _ReviewRuntimeT
from .migration.acceptance import (
    require_legacy_local_resource_kind as require_legacy_local_resource_kind,
)
from .migration.consumption import LegacyLocalBindingRecord as LegacyLocalBindingRecord
from .migration.consumption import _FrozenSources as _FrozenSources
from .migration.consumption import (
    _source_consumption_receipt_bytes as _source_consumption_receipt_bytes,
)
from .migration.consumption import (
    _SourceConsumptionProtocol as _SourceConsumptionProtocol,
)
from .migration.consumption import (
    _SourceConsumptionSettings as _SourceConsumptionSettings,
)
from .migration.consumption import (
    project_frozen_legacy_sources as project_frozen_legacy_sources,
)
from .migration.local_migration import (
    _LEGACY_PACKAGE_FILTER_KEYS as _LEGACY_PACKAGE_FILTER_KEYS,
)
from .migration.local_migration import _LEGACY_SOURCE_SCOPES as _LEGACY_SOURCE_SCOPES
from .migration.local_migration import (
    _SOURCE_PROJECTION_DIGEST as _SOURCE_PROJECTION_DIGEST,
)
from .migration.local_migration import FreshProductInputs as FreshProductInputs
from .migration.local_migration import (
    LegacySourceEvidenceReader as LegacySourceEvidenceReader,
)
from .migration.local_migration import (
    PosixLegacyLocalAdoptions as PosixLegacyLocalAdoptions,
)
from .migration.local_migration import (
    PosixLegacyProductReplay as PosixLegacyProductReplay,
)
from .migration.local_migration import _AcceptedReview as _AcceptedReview
from .migration.local_migration import _AcceptedSource as _AcceptedSource
from .migration.local_migration import _AcceptedT as _AcceptedT
from .migration.local_migration import _AdoptionResultT as _AdoptionResultT
from .migration.local_migration import _BindingHead as _BindingHead
from .migration.local_migration import (
    _BoundLegacyLocalAdoption as _BoundLegacyLocalAdoption,
)
from .migration.local_migration import _ConfiguredSource as _ConfiguredSource
from .migration.local_migration import _FreshLayoutT as _FreshLayoutT
from .migration.local_migration import (
    _initial_legacy_enablement_matches as _initial_legacy_enablement_matches,
)
from .migration.local_migration import (
    _initial_legacy_install_event as _initial_legacy_install_event,
)
from .migration.local_migration import (
    _initial_legacy_install_matches as _initial_legacy_install_matches,
)
from .migration.local_migration import (
    _LegacyLocalEnablementReceipt as _LegacyLocalEnablementReceipt,
)
from .migration.local_migration import (
    _LegacyLocalInstallation as _LegacyLocalInstallation,
)
from .migration.local_migration import (
    _LegacyLocalInstallationResult as _LegacyLocalInstallationResult,
)
from .migration.local_migration import (
    _LegacyLocalInstallPolicy as _LegacyLocalInstallPolicy,
)
from .migration.local_migration import (
    _LegacyLocalInstallReceipt as _LegacyLocalInstallReceipt,
)
from .migration.local_migration import _LegacyResourceKind as _LegacyResourceKind
from .migration.local_migration import _LegacySourceAdmission as _LegacySourceAdmission
from .migration.local_migration import _LegacySourceEvidenceT as _LegacySourceEvidenceT
from .migration.local_migration import (
    _LegacySourceProjection as _LegacySourceProjection,
)
from .migration.local_migration import _ReplayRoute as _ReplayRoute
from .migration.local_migration import _SourceLayoutT as _SourceLayoutT
from .migration.local_migration import (
    _valid_snapshot_package_source as _valid_snapshot_package_source,
)
from .migration.local_migration import (
    _verify_settled_legacy_local_installation as _verify_settled_legacy_local_installation,
)
from .migration.local_migration import (
    match_legacy_replay_source as match_legacy_replay_source,
)
from .migration.local_migration import (
    verify_accepted_legacy_wheel as verify_accepted_legacy_wheel,
)
