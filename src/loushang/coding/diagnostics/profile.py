"""Coding policy injected into shared diagnostics and observability runtimes."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from loushang.foundation.observability.identity import RuntimeIdentityProfile
from loushang.foundation.observability.records import ProblemRecord
from loushang.harness.diagnostics.observability_bridge import (
    diagnostic_source_for_problem,
)
from loushang.harness.diagnostics.runtime_provenance import (
    BundledRuntimeModule,
    RuntimeProvenanceContributor,
    RuntimeProvenanceScope,
    collect_profiled_runtime_provenance,
    format_profiled_runtime_provenance_text,
)
from loushang.harness.diagnostics.runtime_provenance import (
    format_runtime_provenance_text as format_coding_runtime_provenance_text,
)

CODING_RUNTIME_IDENTITY_PROFILE = RuntimeIdentityProfile(
    package_name="loushang",
    executable_name="loushang",
    title="loushang source info",
    module_file_field="loushang_module_file",
    related_module_file_fields={"coding": "coding_module_file"},
)


def coding_diagnostic_source(record: ProblemRecord):
    if record.source == "config":
        return "model"
    return diagnostic_source_for_problem(record)


def _load_bundled_renderer() -> BundledRuntimeModule:
    import loushang.tui as renderer
    from loushang.tui.renderer_contract import (
        TUI_RENDERER_CONTRACT_VERSION,
        TUI_RENDERER_ID,
    )

    return BundledRuntimeModule(TUI_RENDERER_ID, "renderer", renderer, TUI_RENDERER_CONTRACT_VERSION)


def coding_runtime_identity(
    *,
    cwd: str | Path | None = None,
    argv0: str | None = None,
    env: Mapping[str, str] | None = None,
    provenance_scope: RuntimeProvenanceScope = "installation",
    include_worktree_status: bool = True,
    contributors: Sequence[RuntimeProvenanceContributor] = (),
) -> dict[str, object]:
    return collect_profiled_runtime_provenance(
        profile=CODING_RUNTIME_IDENTITY_PROFILE,
        related_module_names={"coding": "loushang.coding"},
        load_bundled_module=_load_bundled_renderer,
        cwd=cwd, argv0=argv0, env=env, scope=provenance_scope, contributors=contributors,
        include_worktree_status=include_worktree_status,
    )


def format_coding_runtime_identity_text(identity: Mapping[str, object]) -> str:
    return format_profiled_runtime_provenance_text(identity, profile=CODING_RUNTIME_IDENTITY_PROFILE)


__all__ = [
    "CODING_RUNTIME_IDENTITY_PROFILE",
    "coding_diagnostic_source",
    "coding_runtime_identity",
    "format_coding_runtime_identity_text",
    "format_coding_runtime_provenance_text",
]
