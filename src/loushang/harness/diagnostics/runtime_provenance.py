"""Product-neutral runtime provenance composition.

The collector in :mod:`loushang.foundation.observability.identity` describes
the host process and imported package.  This module adds independently owned
component facts from the modules and contributors specified by the caller.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from importlib import import_module
from pathlib import Path
from types import MappingProxyType
from typing import Literal, Protocol, runtime_checkable

from loushang.foundation.json import JSONValue, require_json_mapping
from loushang.foundation.observability.identity import (
    RuntimeIdentityProfile,
    collect_profiled_runtime_identity,
    format_profiled_runtime_identity_text,
    module_file_path,
)

from .types import StartupCheckResult

RuntimeProvenanceScope = Literal["installation", "runtime"]
RUNTIME_PROVENANCE_SCHEMA_VERSION = 1


class RuntimeProvenanceError(ValueError):
    """Raised when independently contributed provenance cannot be composed."""


@dataclass(frozen=True, slots=True)
class RuntimeProvenanceComponent:
    """One immutable, JSON-safe component description."""

    component_id: str
    kind: str
    details: Mapping[str, JSONValue] = field(default_factory=dict)

    def __post_init__(self) -> None:
        component_id = self.component_id.strip()
        kind = self.kind.strip()
        if not component_id:
            raise RuntimeProvenanceError("provenance component id must be non-empty")
        if not kind:
            raise RuntimeProvenanceError(
                f"provenance component {component_id!r} kind must be non-empty"
            )
        details = require_json_mapping(
            dict(self.details),
            name=f"provenance component {component_id!r} details",
        )
        if "kind" in details:
            raise RuntimeProvenanceError(
                f"provenance component {component_id!r} details reserve 'kind'"
            )
        object.__setattr__(self, "component_id", component_id)
        object.__setattr__(self, "kind", kind)
        object.__setattr__(self, "details", MappingProxyType(details))

    def to_json(self) -> dict[str, JSONValue]:
        return {"kind": self.kind, **dict(self.details)}


@runtime_checkable
class RuntimeProvenanceContributor(Protocol):
    """Contribute installation or effective-runtime component facts."""

    def provenance_component(
        self,
        scope: RuntimeProvenanceScope,
    ) -> RuntimeProvenanceComponent | None: ...


@dataclass(frozen=True, slots=True)
class StaticRuntimeProvenanceContributor:
    """Describe a bundled component and, optionally, its active runtime state."""

    component_id: str
    kind: str
    installation_details: Mapping[str, JSONValue] = field(default_factory=dict)
    runtime_details: Mapping[str, JSONValue] | None = None

    def provenance_component(
        self,
        scope: RuntimeProvenanceScope,
    ) -> RuntimeProvenanceComponent | None:
        details = (
            self.installation_details
            if scope == "installation"
            else self.runtime_details
        )
        if details is None:
            return None
        return RuntimeProvenanceComponent(
            component_id=self.component_id,
            kind=self.kind,
            details=details,
        )


@dataclass(frozen=True, slots=True)
class BundledRuntimeModule:
    """Installation facts for a module supplied by the Product package."""

    component_id: str
    kind: str
    module: object
    contract_version: int


def collect_profiled_runtime_provenance(
    *,
    profile: RuntimeIdentityProfile,
    related_module_names: Mapping[str, str],
    load_bundled_module: Callable[[], BundledRuntimeModule],
    cwd: str | Path | None,
    argv0: str | None,
    env: Mapping[str, str] | None,
    scope: RuntimeProvenanceScope,
    contributors: Sequence[RuntimeProvenanceContributor],
    include_worktree_status: bool = True,
) -> dict[str, object]:
    """Observe installed modules lazily under one report scope."""
    package_module = import_module(profile.package_name)
    related_modules = {
        key: import_module(name) for key, name in related_module_names.items()
    }
    bundled_module = load_bundled_module()
    identity = collect_profiled_runtime_identity(
        profile=profile,
        package_module=package_module,
        related_modules=related_modules,
        cwd=cwd,
        argv0=argv0,
        env=env,
        include_worktree_status=include_worktree_status,
    )
    bundled = StaticRuntimeProvenanceContributor(
        component_id=bundled_module.component_id,
        kind=bundled_module.kind,
        installation_details={
            "availability": "bundled",
            "contract_version": bundled_module.contract_version,
            "module_file": module_file_path(bundled_module.module),
        },
    )
    return compose_runtime_provenance(
        identity, contributors=(bundled, *contributors), scope=scope,
    )


def compose_runtime_provenance(
    host_identity: Mapping[str, object],
    *,
    contributors: Sequence[RuntimeProvenanceContributor] = (),
    scope: RuntimeProvenanceScope = "installation",
) -> dict[str, object]:
    """Return a transportable host identity plus deterministic component facts."""

    if scope not in {"installation", "runtime"}:
        raise RuntimeProvenanceError(f"unsupported provenance scope: {scope!r}")
    components: dict[str, dict[str, JSONValue]] = {}
    for contributor in contributors:
        component = contributor.provenance_component(scope)
        if component is None:
            continue
        if component.component_id in components:
            raise RuntimeProvenanceError(
                f"duplicate provenance component id: {component.component_id!r}"
            )
        components[component.component_id] = component.to_json()

    identity = dict(host_identity)
    identity.update(
        {
            "provenance_schema_version": RUNTIME_PROVENANCE_SCHEMA_VERSION,
            "provenance_scope": scope,
            "components": {
                component_id: components[component_id]
                for component_id in sorted(components)
            },
        }
    )
    return identity


def observe_startup_runtime_identity(
    cwd: str,
    *,
    source_path: Path,
    collect_identity: Callable[[str], dict[str, object]],
) -> StartupCheckResult:
    """Capture the standard executable and import observation at startup."""
    return StartupCheckResult(
        name="executable_source_identity",
        ok=True,
        code="executable_source_identity",
        level="info",
        message="Executable and import source identity captured.",
        source_path=source_path.resolve(strict=False),
        details=collect_identity(cwd),
    )


def format_profiled_runtime_provenance_text(
    identity: Mapping[str, object], *, profile: RuntimeIdentityProfile,
) -> str:
    lines = [format_profiled_runtime_identity_text(identity, profile=profile)]
    module_fields = tuple((profile.related_module_file_fields or {}).values())
    if profile.module_file_field is not None:
        module_fields = (profile.module_file_field, *module_fields)
    return _format_provenance_lines(
        lines, identity, (*module_fields, "provenance_schema_version", "provenance_scope"),
    )


def format_runtime_provenance_text(identity: Mapping[str, object]) -> str:
    return _format_provenance_lines(
        ["Runtime provenance:"], identity,
        (
            "package_version",
            "entrypoint",
            "python_executable",
            "module_file",
            "install_mode",
            "launch_mode",
            "source_git_commit",
            "source_git_dirty",
            "provenance_scope",
        ),
    )


def _format_provenance_lines(
    lines: list[str], identity: Mapping[str, object], fields: tuple[str, ...],
) -> str:
    for key in fields:
        value = identity.get(key)
        lines.append(f"{key}: {'<unknown>' if value is None or value == '' else value}")
    lines.extend(_format_component_lines(identity))
    return "\n".join(lines)


def _format_component_lines(identity: Mapping[str, object]) -> list[str]:
    lines = ["components:"]
    components = identity.get("components")
    if not isinstance(components, Mapping) or not components:
        return [*lines, "  <none>"]
    for component_id in sorted(str(key) for key in components):
        component = components.get(component_id)
        if not isinstance(component, Mapping):
            continue
        lines.append(f"  {component_id}:")
        for key in sorted(str(key) for key in component):
            value = component.get(key)
            lines.append(
                f"    {key}: "
                f"{'<unknown>' if value is None or value == '' else value}"
            )
    return lines


__all__ = [
    "RUNTIME_PROVENANCE_SCHEMA_VERSION",
    "RuntimeProvenanceComponent",
    "RuntimeProvenanceContributor",
    "RuntimeProvenanceError",
    "RuntimeProvenanceScope",
    "StaticRuntimeProvenanceContributor",
    "compose_runtime_provenance",
    "format_profiled_runtime_provenance_text",
    "format_runtime_provenance_text",
]
