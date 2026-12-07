"""Replayable Product Desired adoption for a reviewed old builtin-only state."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._coding_legacy_builtin_acceptance import (
    CodingLegacyBuiltinOnlyAcceptanceV1,
)
from loushang.harness.package_product._coding_legacy_builtin_acceptance import (
    accept_coding_first_b_builtin_only as accept_coding_first_b_builtin_only,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)

from .legacy_local_adoption import _PRODUCT_REPLAY
from .product_runtime import (
    open_coding_fenced_product_application_owner as open_coding_fenced_product_application_owner,
)


def adopt_coding_first_b_builtin_only(
    lifecycle: CodingPluginLifecycleStateLayout,
    settings_manager: SettingsManager,
    *,
    workspace: Path,
    accepted_review_id: str,
    runtime_version: str,
    runtime_protocol_epoch: int,
    windows_candidate: bool = False,
) -> CodingLegacyBuiltinOnlyAcceptanceV1:
    """Accept the old review once and seed only its builtin Product choices."""

    return cast(
        CodingLegacyBuiltinOnlyAcceptanceV1,
        _PRODUCT_REPLAY.builtin[1](
            lifecycle, settings_manager, workspace=workspace, accepted_review_id=accepted_review_id,
            runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
            windows_candidate=windows_candidate,
        ),
    )


__all__ = ["adopt_coding_first_b_builtin_only"]
