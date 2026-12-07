"""Replay accepted old local removals into Product Desired State."""

from __future__ import annotations

from pathlib import Path
from typing import cast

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

from .legacy_local_adoption import _PRODUCT_REPLAY
from .product_runtime import (
    open_coding_fenced_product_application_owner as open_coding_fenced_product_application_owner,
)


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

    return cast(
        CodingLegacyRemovedAcceptanceV1,
        _PRODUCT_REPLAY.removed[1](
            lifecycle, settings_manager, workspace=workspace, accepted_review_id=accepted_review_id,
            runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        ),
    )


__all__ = ["adopt_coding_first_b_removed_local"]
