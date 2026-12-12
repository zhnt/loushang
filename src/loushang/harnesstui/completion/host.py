from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from pathlib import Path

from loushang.harnesstui.commands.catalog import (
    snapshot_conversation_command_catalog,
)
from loushang.harnesstui.commands.presentation import command_completion_provider
from loushang.harnesstui.selection.binding import (
    available_session_model_completion_provider,
)
from loushang.tui import (
    CombinedCompletionProvider,
    CompletionItem,
    CompletionProvider,
    PathCompletionProvider,
    SlashCommand,
    SlashCommandCompletionProvider,
)

CompletionProviderSource = Callable[
    [], CompletionProvider | Awaitable[CompletionProvider]
]


@dataclass(frozen=True, slots=True)
class LocalCommandCompletion:
    reserved: CompletionItem
    conflict_description: str
    invalid_provider: str
    additional: tuple[CompletionItem, ...] = ()


@dataclass(frozen=True, slots=True)
class CatalogCompletionProfile:
    """Product policy and wording for prepared catalog completion."""

    model_command_value: str
    model_argument_group: str
    local_commands: LocalCommandCompletion | None = None


@dataclass(frozen=True, slots=True)
class PreparedCatalogCompletionHost:
    """Build slash and inline completion without access to product runtime data."""

    command_provider_source: CompletionProviderSource
    model_provider_source: CompletionProviderSource
    profile: CatalogCompletionProfile

    def with_local_commands(
        self,
        *,
        reserved: CompletionItem,
        read_session_command_provider: Callable[[], object],
        conflict_description: str,
        invalid_provider: str,
        additional: tuple[CompletionItem, ...] = (),
    ) -> PreparedCatalogCompletionHost:
        """Present a reserved local command and any additional local commands."""
        async def commands() -> CompletionProvider:
            provider = await _resolve_provider(self.command_provider_source)
            if not isinstance(provider, CompletionProvider):
                raise TypeError(invalid_provider)

            list_commands = read_session_command_provider()
            raw_commands = list_commands() if callable(list_commands) else ()
            if inspect.isawaitable(raw_commands):
                raw_commands = await raw_commands
            name = reserved.value.removeprefix("/")
            conflicts = any(getattr(command, "name", None) == name for command in raw_commands)
            local = replace(reserved, description=conflict_description) if conflicts else reserved
            items = tuple(item for item in provider.items if item.value != reserved.value)
            return CompletionProvider(items + (local,) + additional)

        return replace(self, command_provider_source=commands)

    async def complete(self, text: str) -> tuple[CompletionItem, ...]:
        provider = await self.input_provider(text)
        return tuple(provider.items)

    async def input_provider(self, text: str) -> CompletionProvider:
        if not text.strip().startswith("/"):
            return CompletionProvider(())
        provider = await self.slash_provider()
        return CompletionProvider(provider.complete(text.lstrip()))

    async def inline_provider(
        self,
        *,
        base_path: Path | None = None,
    ) -> SlashCommandCompletionProvider | CombinedCompletionProvider:
        provider = await self.slash_provider()
        if base_path is None:
            return provider
        return CombinedCompletionProvider(
            (
                provider,
                PathCompletionProvider(base_path=base_path, recursive=True),
            )
        )

    async def slash_provider(self) -> SlashCommandCompletionProvider:
        command_provider = await _resolve_provider(self.command_provider_source)
        model_provider = await _resolve_provider(self.model_provider_source)
        commands = [
            SlashCommand(
                name=item.value,
                label=item.display_label(),
                description=item.description,
                argument_provider=(
                    model_provider
                    if item.value == self.profile.model_command_value
                    else None
                ),
                argument_group=(
                    self.profile.model_argument_group
                    if item.value == self.profile.model_command_value
                    else ""
                ),
            )
            for item in command_provider.items
        ]
        return SlashCommandCompletionProvider(tuple(commands))


def build_session_catalog_completion_host(
    session: object,
    *,
    profile: CatalogCompletionProfile,
) -> PreparedCatalogCompletionHost:
    """Bind a standard session command/model catalog to the completion host."""

    host = PreparedCatalogCompletionHost(
        command_provider_source=lambda: _session_command_provider(session),
        model_provider_source=lambda: available_session_model_completion_provider(
            session
        ),
        profile=profile,
    )

    local = profile.local_commands
    if local is None:
        return host
    return host.with_local_commands(
        reserved=local.reserved,
        read_session_command_provider=lambda: getattr(session, "list_commands", None),
        conflict_description=local.conflict_description,
        invalid_provider=local.invalid_provider,
        additional=local.additional,
    )


async def session_inline_completion_provider(
    session: object, *, profile: CatalogCompletionProfile, base_path: Path | None,
) -> SlashCommandCompletionProvider | CombinedCompletionProvider:
    return await build_session_catalog_completion_host(session, profile=profile).inline_provider(
        base_path=base_path,
    )


async def _session_command_provider(session: object) -> CompletionProvider:
    getter = getattr(session, "list_commands", None)
    catalog = await snapshot_conversation_command_catalog(
        getter if callable(getter) else None
    )
    return command_completion_provider(catalog.commands())


async def _resolve_provider(source: CompletionProviderSource) -> CompletionProvider:
    provider = source()
    if inspect.isawaitable(provider):
        return await provider
    return provider


__all__ = [
    "CatalogCompletionProfile",
    "CompletionProviderSource",
    "LocalCommandCompletion",
    "PreparedCatalogCompletionHost",
    "build_session_catalog_completion_host",
    "session_inline_completion_provider",
]
