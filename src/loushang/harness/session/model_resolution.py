"""Product-neutral model resolution helpers for session bootstrap."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.ai.model import (
    Model,
    ModelSelection,
    model_selection_ref,
    normalize_model_selection,
)
from loushang.ai.model.selection import is_usable_model_selection
from loushang.foundation.reasoning import THINKING_LEVELS, ThinkingLevel
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.model_catalog import reload_workspace_model_layer

if TYPE_CHECKING:
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.model_catalog import ModelCatalog
    from loushang.harness.resources.loader import ResourceLoader
    from loushang.harness.session.bootstrap_services import BootstrapServices

ModelBuilder = Callable[[ModelSelection], Model]
ModelLookup = Callable[[str], ModelSelection | None]
EndpointLookup = Callable[[str, str], object | None]
UnavailableModelHandler = Callable[[ModelSelection, Exception, str], None]


@dataclass(frozen=True)
class DefaultModelResolution:
    """The result of resolving an optional configured default model."""

    model: Model | None
    reason: str | None = None
    error: Exception | None = None


@dataclass(frozen=True, slots=True)
class ResumeModelRecovery:
    """The model decision for the installed historical branch."""

    recorded: ModelSelection | None
    replacement: ModelSelection | None = None
    blocked_reason: str | None = None
    reasoning_reset: bool = False

    @property
    def message(self) -> str:
        if self.blocked_reason is not None:
            return self.blocked_reason
        assert self.recorded is not None and self.replacement is not None
        message = (
            f"Saved model {model_selection_ref(self.recorded)} is unavailable. "
            f"Using default model {model_selection_ref(self.replacement)}."
        )
        if self.reasoning_reset:
            message += " Reasoning uses the replacement model's default."
        return message


def get_resume_model_recovery(session: object) -> ResumeModelRecovery | None:
    recovery = getattr(session, "resume_model_recovery", None)
    return recovery if isinstance(recovery, ResumeModelRecovery) else None


def resolve_default_model(
    selection: ModelSelection | None,
    *,
    build_model: ModelBuilder,
    endpoint_lookup: EndpointLookup | None = None,
    on_unavailable: UnavailableModelHandler | None = None,
) -> DefaultModelResolution:
    """Build a configured model and return a fallback-safe resolution result.

    Products decide how an unavailable model is reported. The session layer
    owns only the common resolution and reason classification.
    """

    if selection is None:
        return DefaultModelResolution(model=None)
    try:
        return DefaultModelResolution(model=build_model(selection))
    except (KeyError, ValueError) as error:
        reason = classify_model_resolution_failure(
            selection,
            error=error,
            endpoint_lookup=endpoint_lookup,
        )
        if on_unavailable is not None:
            on_unavailable(selection, error, reason)
        return DefaultModelResolution(model=None, reason=reason, error=error)


def resolve_session_model(
    model: Model | ModelSelection | None,
    *,
    default_selection: ModelSelection | None,
    build_model: ModelBuilder,
    endpoint_lookup: EndpointLookup | None = None,
    on_default_unavailable: UnavailableModelHandler | None = None,
) -> Model | None:
    """Resolve an explicit model or a fallback-safe configured default."""

    if isinstance(model, Model):
        return model
    if isinstance(model, ModelSelection):
        try:
            return build_model(model)
        except KeyError as error:
            raise ValueError(
                f"Selected model is unavailable: {model_selection_ref(model)}"
            ) from error
    return resolve_default_model(
        default_selection,
        build_model=build_model,
        endpoint_lookup=endpoint_lookup,
        on_unavailable=on_default_unavailable,
    ).model


def load_models_from_workspace_preview(
    catalog: ModelCatalog, loader: ResourceLoader, workspace: Path,
) -> None:
    """Read model-layer placement from the existing Catalog input receipt."""
    inputs = loader.preview_catalog_input_receipt(workspace)
    context_roots = {fact.root for fact in inputs.context_file_facts if fact.status == "file"}
    roots = (*inputs.user_resource_roots, *inputs.project_context_roots)
    project_root = next((root for root in reversed(roots) if root in context_roots), workspace)
    reload_workspace_model_layer(catalog, project_root)


def preview_workspace_model_catalog(
    *,
    catalog: ModelCatalog,
    loader: ResourceLoader,
    settings_manager: SettingsManager,
    workspace: Path | None,
    explicit: Model | ModelSelection | None,
) -> tuple[Model | None, list[Model], ThinkingLevel | None]:
    """Resolve and list the selected workspace's models without a Session."""
    if workspace is not None:
        load_models_from_workspace_preview(catalog, loader, workspace)
    settings = settings_manager.get_settings()
    active = resolve_session_model(
        explicit, default_selection=settings.default_model, build_model=catalog.build_model,
    )
    choices = catalog.ai_registry.list_models()
    if active is not None:
        choices.append(active)
    return active, choices, settings.thinking_level


def preview_workspace_models_from_services(
    workspace: Path | None,
    explicit: Model | ModelSelection | None,
    *,
    open_services: Callable[[Path | None], BootstrapServices],
) -> tuple[Model | None, list[Model], ThinkingLevel | None]:
    """Resolve a workspace preview using the same services as Session startup."""
    services = open_services(workspace)
    return preview_workspace_model_catalog(
        catalog=services.model_registry, loader=services.resource_loader,
        settings_manager=services.settings_manager, workspace=workspace, explicit=explicit,
    )


def resolve_recorded_session_model(
    recorded: object,
    explicit: Model | ModelSelection | None,
    *,
    build_model: ModelBuilder,
) -> Model | None:
    """Restore the recorded route, reusing an exact explicitly supplied model."""
    selection = normalize_model_selection(recorded if recorded is not None else explicit)
    if not is_usable_model_selection(selection):
        return None
    if isinstance(explicit, Model) and normalize_model_selection(explicit) == selection:
        return explicit
    return resolve_default_model(selection, build_model=build_model).model


def record_default_model_unavailable(
    selection: ModelSelection,
    error: Exception,
    reason: str,
    *,
    diagnostics_service: DiagnosticsService,
    session_id: str,
) -> None:
    """Record the standard startup diagnostic for an unavailable model."""

    selection_ref = f"{selection.provider}:{selection.endpoint_id}:{selection.model_id}"
    message = f"Default model unavailable: {selection_ref}; using startup fallback."
    diagnostics_service.record(
        diagnostics_service.normalize_error(
            code="default_model_unavailable",
            error=message,
            phase="startup",
            source="model",
            level="warning",
            session_id=session_id,
            details={
                "provider": selection.provider,
                "model_id": selection.model_id,
                "endpoint_id": selection.endpoint_id,
                "reason": reason,
                "error": str(error),
            },
        )
    )


def classify_model_resolution_failure(
    selection: ModelSelection,
    *,
    error: Exception,
    endpoint_lookup: EndpointLookup | None = None,
) -> str:
    """Return the stable reason used by session diagnostics and hosts."""

    if endpoint_lookup is None:
        return "missing"
    endpoint = endpoint_lookup(selection.provider, selection.endpoint_id)
    return "missing" if endpoint is not None else "endpoint_unavailable"


def split_model_thinking_pattern(pattern: str) -> tuple[str, str | None]:
    """Split a supported thinking suffix from a model reference."""

    name, separator, suffix = pattern.rpartition(":")
    if (
        separator
        and suffix in THINKING_LEVELS
        and name
    ):
        return name, suffix
    return pattern, None


def scoped_models_from_patterns(
    patterns: Sequence[str] | None,
    *,
    resolve_model: ModelLookup,
    thinking_key: str = "thinkingLevel",
) -> list[dict[str, object]]:
    """Resolve configured model/thinking patterns into session scope payloads."""

    if not patterns:
        return []
    scoped_models: list[dict[str, object]] = []
    for pattern in patterns:
        model_name, thinking_level = split_model_thinking_pattern(pattern)
        selection = resolve_model(model_name)
        if selection is None:
            continue
        model_payload: dict[str, object] = {
            "provider": selection.provider,
            "endpoint_id": selection.endpoint_id,
            "model_id": selection.model_id,
        }
        scoped: dict[str, object] = {"model": model_payload}
        if thinking_level is not None:
            scoped[thinking_key] = thinking_level
        scoped_models.append(scoped)
    return scoped_models


__all__ = [
    "DefaultModelResolution",
    "classify_model_resolution_failure",
    "record_default_model_unavailable",
    "resolve_default_model",
    "resolve_session_model",
    "scoped_models_from_patterns",
    "split_model_thinking_pattern",
]
