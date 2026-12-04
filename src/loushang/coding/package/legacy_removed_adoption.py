"""Replay accepted old local removals into Product Desired State."""

from __future__ import annotations

from pathlib import Path

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._plugin_bootstrap import (
    ReviewedPluginChoices,
)

from .legacy_removed_acceptance import (
    CodingLegacyRemovedAcceptanceV1,
)
from .legacy_removed_acceptance import (
    accept_coding_first_b_removed_local as accept_coding_first_b_removed_local,
)
from .product_runtime import _adopt_coding_reviewed_plugins
from .product_runtime import (
    open_coding_fenced_product_application_owner as open_coding_fenced_product_application_owner,
)

_REMOVAL_LABEL = "Coding removed local Product"


def adopt_coding_first_b_removed_local(
    lifecycle: CodingPluginLifecycleStateLayout,
    settings_manager: SettingsManager,
    *,
    workspace: Path,
    accepted_review_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
) -> CodingLegacyRemovedAcceptanceV1:
    """Write the accepted absent choices and bootstrap current builtin choices."""

    return _adopt_coding_reviewed_plugins(
        lifecycle, settings_manager, workspace=workspace, accepted_review_id=accepted_review_id,
        runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        accept_review=accept_coding_first_b_removed_local,
        removal_label=_REMOVAL_LABEL, reviewed_choices=_removed_choices,
    )


def _removed_choices(receipt: CodingLegacyRemovedAcceptanceV1) -> ReviewedPluginChoices:
    review = receipt.review
    return ReviewedPluginChoices.from_review(
        review,
        removed_local_ids=tuple(item.plugin_id for item in review.removed_local),
        operation_id_for=review.removed_operation_id,
    )


__all__ = ["adopt_coding_first_b_removed_local"]
