"""Stable least-authority ABI for in-process Plugin provider symbols."""

from loushang.plugin.runtime.bundle import CapabilityBundleValue, CapabilityFacetBinding
from loushang.plugin.runtime.provider import (
    CapabilityDependencyBinding,
    CapabilityProviderContext,
    CapabilityProviderDisposer,
    CapabilityProviderFactory,
)

__all__ = [
    "CapabilityBundleValue",
    "CapabilityDependencyBinding",
    "CapabilityFacetBinding",
    "CapabilityProviderContext",
    "CapabilityProviderDisposer",
    "CapabilityProviderFactory",
]
