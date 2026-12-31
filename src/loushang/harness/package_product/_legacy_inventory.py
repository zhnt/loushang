"""Compatibility exports for migration.inventory."""

from .migration.evidence import LEGACY_REVIEW_DIGEST as LEGACY_REVIEW_DIGEST
from .migration.evidence import LEGACY_REVIEW_ID as LEGACY_REVIEW_ID
from .migration.evidence import LegacyInventoryEvidence as LegacyInventoryEvidence
from .migration.evidence import LegacyInventoryFacts as LegacyInventoryFacts
from .migration.evidence import LegacyRemovedBinding as LegacyRemovedBinding
from .migration.evidence import LegacyReviewPreparation as LegacyReviewPreparation
from .migration.evidence import _BindingT as _BindingT
from .migration.evidence import _BuiltinIntentT as _BuiltinIntentT
from .migration.evidence import _InstalledState as _InstalledState
from .migration.evidence import _LegacyReviewConfiguration as _LegacyReviewConfiguration
from .migration.evidence import _LegacyReviewSource as _LegacyReviewSource
from .migration.evidence import (
    _LegacyReviewWorkspaceConfiguration as _LegacyReviewWorkspaceConfiguration,
)
from .migration.evidence import _LegacyScopedDisable as _LegacyScopedDisable
from .migration.inventory import LegacyBuiltinReviewRecord as LegacyBuiltinReviewRecord
from .migration.inventory import (
    LegacyDisabledReviewRecord as LegacyDisabledReviewRecord,
)
from .migration.inventory import LegacyInventoryReader as LegacyInventoryReader
from .migration.inventory import (
    LegacyReviewWireSelections as LegacyReviewWireSelections,
)
from .migration.inventory import LegacySnapshotReview as LegacySnapshotReview
from .migration.inventory import LegacySourceReviewRecord as LegacySourceReviewRecord
from .migration.inventory import _BindingHead as _BindingHead
from .migration.inventory import _builtin_snapshot_members as _builtin_snapshot_members
from .migration.inventory import _BuiltinReviewT as _BuiltinReviewT
from .migration.inventory import _DisabledReviewT as _DisabledReviewT
from .migration.inventory import _LegacyBuiltinIntent as _LegacyBuiltinIntent
from .migration.inventory import _LegacyFencedReviewRecord as _LegacyFencedReviewRecord
from .migration.inventory import _LegacyReviewSettings as _LegacyReviewSettings
from .migration.inventory import _LegacySourceT as _LegacySourceT
from .migration.inventory import _matches_binding as _matches_binding
from .migration.inventory import _review_wire_list as _review_wire_list
from .migration.inventory import (
    admit_legacy_builtin_snapshot as admit_legacy_builtin_snapshot,
)
from .migration.inventory import (
    classify_legacy_builtin_snapshot as classify_legacy_builtin_snapshot,
)
from .migration.inventory import (
    classify_legacy_installations as classify_legacy_installations,
)
from .migration.inventory import (
    legacy_disabled_plugins_wire as legacy_disabled_plugins_wire,
)
from .migration.inventory import (
    legacy_fence_removal_operation_id as legacy_fence_removal_operation_id,
)
from .migration.inventory import legacy_operation_digest as legacy_operation_digest
from .migration.inventory import legacy_record_digest as legacy_record_digest
from .migration.inventory import (
    legacy_review_scalar_schema as legacy_review_scalar_schema,
)
from .migration.inventory import (
    legacy_review_selection_wire as legacy_review_selection_wire,
)
from .migration.inventory import (
    prove_removed_legacy_bindings as prove_removed_legacy_bindings,
)
from .migration.inventory import (
    reacquire_legacy_bound_wheel as reacquire_legacy_bound_wheel,
)
from .migration.inventory import (
    reacquire_legacy_inventory_source as reacquire_legacy_inventory_source,
)
from .migration.inventory import (
    read_legacy_disabled_plugins as read_legacy_disabled_plugins,
)
from .migration.inventory import (
    read_legacy_lock_and_desired as read_legacy_lock_and_desired,
)
from .migration.inventory import (
    valid_legacy_builtin_intent as valid_legacy_builtin_intent,
)
from .migration.inventory import (
    valid_legacy_disable_selections as valid_legacy_disable_selections,
)
