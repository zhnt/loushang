"""Pure path-layout resolution for the machine-resource maintenance control plane."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from loushang.foundation.platform_paths import PlatformPaths, resolve_platform_paths
from loushang.harness.maintenance._shared import authority_path
from loushang.harness.maintenance.types import (
    MachineResourceLayout,
    MachineResourcePath,
)


def resolve_machine_resource_layout(
    *,
    platform_paths: PlatformPaths | None = None,
    cwd: str | Path | None = None,
    additional_session_dirs: Sequence[str | Path] = (),
) -> MachineResourceLayout:
    """Resolve canonical and compatibility resources without filesystem I/O."""

    paths = platform_paths or resolve_platform_paths()
    resolved_cwd = (Path.cwd() if cwd is None else Path(cwd).expanduser()).resolve(
        strict=False
    )
    resources = [
        MachineResourcePath(
            "sessions.global",
            paths.data / "sessions",
            "durable_user_data",
            "canonical",
            "never; delete through the Session authority",
        ),
        MachineResourcePath(
            "session_assets.global",
            paths.data / "session-assets",
            "durable_user_data",
            "canonical",
            "orphan-only after transcript authority scan",
        ),
        MachineResourcePath(
            "logs.debug",
            paths.state / "debug",
            "durable_machine_state",
            "canonical",
            "producer retention",
        ),
        MachineResourcePath(
            "logs.traces",
            paths.state / "traces",
            "durable_machine_state",
            "canonical",
            "producer retention",
        ),
        MachineResourcePath(
            "diagnostics.archives",
            paths.state / "diagnostics",
            "durable_machine_state",
            "canonical",
            "managed archive retention",
        ),
        MachineResourcePath(
            "plugins.state",
            paths.state / "plugins",
            "durable_machine_state",
            "canonical",
            "Plugin lifecycle authority only; never generic cleanup",
        ),
        MachineResourcePath(
            "coding.apphost_canary.control",
            paths.state
            / "products"
            / "coding"
            / "apphost-explicit-canary-control.jsonl",
            "durable_machine_state",
            "canonical",
            "Coding Product canary control only; never generic cleanup",
        ),
        MachineResourcePath(
            "cache.global",
            paths.cache,
            "reproducible_cache",
            "canonical",
            "evictable by an owning cache implementation",
        ),
        MachineResourcePath(
            "runtime.runs",
            paths.runtime / "runs",
            "live_process",
            "canonical",
            "lease-proven inactive runs only",
        ),
        MachineResourcePath(
            "temporary.global",
            paths.temporary,
            "disposable_scratch",
            "canonical",
            "creating owner only; no blind recursive cleanup",
        ),
        MachineResourcePath(
            "sessions.cwd_compatibility",
            resolved_cwd / ".loushang" / "sessions",
            "durable_user_data",
            "compatibility",
            "read-only discovery; copy-first migration",
        ),
        MachineResourcePath(
            "sessions.home_compatibility",
            paths.home / "sessions",
            "durable_user_data",
            "compatibility",
            "read-only discovery; copy-first migration",
        ),
        MachineResourcePath(
            "logs.debug_home_compatibility",
            paths.home / "debug",
            "durable_machine_state",
            "compatibility",
            "read-only status",
        ),
        MachineResourcePath(
            "logs.traces_home_compatibility",
            paths.home / "traces",
            "durable_machine_state",
            "compatibility",
            "read-only status",
        ),
    ]
    resources.extend(
        MachineResourcePath(
            f"sessions.configured_compatibility.{index}",
            authority_path(Path(directory)),
            "durable_user_data",
            "compatibility",
            "read-only discovery; copy-first migration",
        )
        for index, directory in enumerate(additional_session_dirs, start=1)
    )
    deduplicated: list[MachineResourcePath] = []
    seen: set[tuple[str, Path]] = set()
    for resource in resources:
        normalized = authority_path(resource.path)
        key = (resource.resource_id.split(".", 1)[0], normalized)
        if key in seen:
            continue
        seen.add(key)
        deduplicated.append(
            MachineResourcePath(
                resource.resource_id,
                normalized,
                resource.lifetime,
                resource.mode,
                resource.cleanup,
            )
        )
    return MachineResourceLayout(paths, resolved_cwd, tuple(deduplicated))


__all__ = ["resolve_machine_resource_layout"]
