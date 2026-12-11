"""Bounded, read-only local Plugin and native Resource discovery for Coding."""

from __future__ import annotations

from loushang.coding.plugin_manager.preview import (
    _capture_disabled_skills as _capture_disabled_skills,
)
from loushang.coding.plugin_manager.read_sdk import CodingPluginManagementReadClientV1
from loushang.coding.resources.catalog import (
    CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY as CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY,
)
from loushang.coding.resources.catalog import (
    CodingResourceCatalogAdmissionError as CodingResourceCatalogAdmissionError,
)
from loushang.coding.resources.catalog import prepare_coding_catalog_projection
from loushang.coding.resources.runtime import (
    CodingResourceLoader as CodingResourceLoader,
)
from loushang.harness.plugin_management.current_preview import (
    DEFAULT_LOCAL_DISCOVERY_LIMIT,
    LocalKind,
    LocalSource,
    discover_local_plugins,
)
from loushang.harness.plugin_management.current_preview import (
    MAX_LOCAL_DISCOVERY_ROWS as _MAX_ROWS,  # noqa: F401 (retained internal import)
)
from loushang.harness.plugin_management.current_preview import (
    _NativeFallbackAuthorityError as _NativeFallbackAuthorityError,
)
from loushang.harness.plugin_management.current_preview import (
    format_local_plugin_discovery as format_coding_local_discovery,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1 as PluginPackageRevisionRefV1,
)
from loushang.plugin._coding_data_wheel_validation import (
    validate_coding_data_wheel as validate_coding_data_wheel,
)

_PRODUCT_ID = "coding"
def discover_coding_local_plugins(
    client: CodingPluginManagementReadClientV1,
    *,
    query: str = "",
    kind: LocalKind = "all",
    source: LocalSource = "all",
    limit: int = DEFAULT_LOCAL_DISCOVERY_LIMIT,
) -> dict[str, object]:
    """Read Product-declared sources and Catalog metadata without startup or repair."""

    return discover_local_plugins(
        client, product_id=_PRODUCT_ID, query=query, kind=kind, source=source, limit=limit,
        artifact_kinds=frozenset({"skill", "prompt"}),
        validate_artifact=validate_coding_data_wheel,
        capture_settings=_capture_disabled_skills,
        create_catalog_loader=CodingResourceLoader,
        native_catalog_source_policy=CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY,
        prepare_catalog=prepare_coding_catalog_projection,
        catalog_admission_error=CodingResourceCatalogAdmissionError,
    )


__all__ = [
    "discover_coding_local_plugins",
    "format_coding_local_discovery",
]
