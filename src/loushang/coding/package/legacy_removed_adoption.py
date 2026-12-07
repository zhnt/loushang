"""Replay accepted old local removals into Product Desired State."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._coding_legacy_removed_acceptance import (
    CodingLegacyRemovedAcceptanceV1,
)
from loushang.harness.package_product._coding_legacy_removed_acceptance import (
    accept_coding_first_b_removed_local as accept_coding_first_b_removed_local,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)

from .product_runtime import (
    _FRESH_BOOTSTRAP,
)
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

    return _FRESH_BOOTSTRAP.adopt_reviewed(
        lifecycle, settings_manager, workspace=workspace, accepted_review_id=accepted_review_id,
        runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        accept_review=accept_coding_first_b_removed_local,
        removal_label=_REMOVAL_LABEL,
    )


__all__ = ["adopt_coding_first_b_removed_local"]
