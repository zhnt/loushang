"""Executable declaration and activation symbols for ``coding.arch.default``."""

from __future__ import annotations

from loushang.coding.arch._provider_api import (
    CodingArchPluginConfigV1,
    coding_arch_capability_provider,
    create_coding_arch_provider,
    dispose_coding_arch_provider,
)
from loushang.plugin import (
    CapabilityProviderSpec,
    PluginDefinitionBuilder,
    plugin_definition,
)

CONTRIBUTION_ID = "coding-arch-default"


# The Component Host resolves these names from the verified module.
create_provider = create_coding_arch_provider
dispose_provider = dispose_coding_arch_provider


@plugin_definition
def declare(plugin: PluginDefinitionBuilder) -> None:
    """Project the approved reservation to inert Provider declaration IR."""

    CodingArchPluginConfigV1.from_mapping(
        plugin.effective_configuration(contribution_id=CONTRIBUTION_ID)
    )
    plugin.add(
        CapabilityProviderSpec._from_provider(
            coding_arch_capability_provider(),
            contribution_id=CONTRIBUTION_ID,
            factory="definition.py:create_provider",
            disposer="definition.py:dispose_provider",
        ),
    )
