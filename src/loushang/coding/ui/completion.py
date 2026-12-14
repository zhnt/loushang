from __future__ import annotations

from functools import partial

from loushang.harnesstui.completion.host import (
    CatalogCompletionProfile,
    LocalCommandCompletion,
    build_session_catalog_completion_host,
    session_inline_completion_provider,
)
from loushang.tui import CompletionItem

_CODING_COMPLETION_PROFILE = CatalogCompletionProfile(
    model_command_value="/model",
    model_argument_group="Models",
    local_commands=LocalCommandCompletion(
        reserved=CompletionItem(
            value="/plugins", label="/plugins", description="Preview and manage Plugins (local)",
        ),
        conflict_description="Unavailable: Session command conflicts; use CLI",
        invalid_provider="Coding command completion provider is invalid",
        additional=(CompletionItem(
            value="/goal", label="/goal", description="Create and operate a development Goal in this Session",
        ),),
    ),
)

coding_completion_host = partial(build_session_catalog_completion_host, profile=_CODING_COMPLETION_PROFILE)
coding_inline_completion_provider = partial(session_inline_completion_provider, profile=_CODING_COMPLETION_PROFILE)
