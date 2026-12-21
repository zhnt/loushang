"""Shared Agent-host capability constants for Product composition assembly."""

from loushang.harness.capabilities import (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)

_AGENT_HOST_DEFINITIONS = (
    MODEL_INPUT_CAPABILITY_DEFINITION,
    WORKSPACE_CAPABILITY_DEFINITION,
)
_AGENT_HOST_REQUIRED_ROOTS = (MODEL_INPUT_CAPABILITY_DEFINITION.capability_id,)
_AGENT_HOST_CAPABILITY_IDS = tuple(
    definition.capability_id for definition in _AGENT_HOST_DEFINITIONS
)
