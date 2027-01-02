"""Ownership-proven cleanup for the machine-resource maintenance control plane."""

from __future__ import annotations

import os
import stat
import time
from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

from loushang.foundation.runtime_scope import (
    RuntimeScope,
    RuntimeSweepPolicy,
    sweep_runtime_runs,
)
from loushang.harness.artifacts import (
    ArtifactRetentionPolicy,
    SessionBlobStore,
    require_portable_artifact_id,
    resolve_session_blob_data_root,
    session_blob_authority_id,
    sweep_managed_artifacts,
)
from loushang.harness.conversation import (
    StoreDataError,
    load_conversation_deletion_receipt,
)
from loushang.harness.maintenance._files import managed_file_candidates
from loushang.harness.maintenance._shared import (
    _DIAGNOSTIC_PREFIX,
    _DIAGNOSTIC_SUFFIX,
    _SESSION_SUFFIX,
    is_reparse_point,
    owned_by_current_user,
)
from loushang.harness.maintenance.inspect import status_for
from loushang.harness.maintenance.types import (
    DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
    MachineResourceCleanReport,
    MachineResourceCleanRequest,
    MachineResourceCleanResult,
    MachineResourceLayout,
)
from loushang.harness.transcript.jsonl_file import (
    AgentTranscriptFileLayout,
    load_agent_transcript_header,
)


def clean_machine_resources(
    layout: MachineResourceLayout,
    request: MachineResourceCleanRequest,
    *,
    now: Callable[[], float] = time.time,
) -> MachineResourceCleanResult:
    """Preview or apply only cleanup operations with explicit ownership proofs."""

    reports: list[MachineResourceCleanReport] = []
    for target in request.targets:
        if target == "runtime":
            reports.append(_clean_runtime(layout, apply=request.apply, now=now))
        elif target == "diagnostics":
            reports.append(_clean_diagnostics(layout, apply=request.apply, now=now))
        else:
            reports.append(_clean_orphan_session_assets(layout, apply=request.apply))
    return MachineResourceCleanResult(request.apply, tuple(reports))


def _clean_runtime(
    layout: MachineResourceLayout,
    *,
    apply: bool,
    now: Callable[[], float],
) -> MachineResourceCleanReport:
    if not apply:
        status = status_for(layout, "runtime.runs")
        return MachineResourceCleanReport(
            "runtime",
            candidates=max(0, status.directories - 1),
            detail="preview is conservative; apply rechecks every RunLease and preserves active runs",
        )
    report = sweep_runtime_runs(
        RuntimeScope(layout.platform_paths, uuid4().hex),
        policy=RuntimeSweepPolicy(
            stale_after_seconds=0,
            max_inactive_runs=0,
            max_inactive_bytes=0,
            max_scan_entries=DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
        ),
        now=now,
    )
    return MachineResourceCleanReport(
        "runtime",
        candidates=max(
            0, report.inspected - report.active - report.skipped - report.failed
        ),
        removed=report.removed,
        removed_bytes=report.removed_bytes,
        active=report.active,
        skipped=report.skipped,
        failed=report.failed,
    )


def _clean_diagnostics(
    layout: MachineResourceLayout,
    *,
    apply: bool,
    now: Callable[[], float],
) -> MachineResourceCleanReport:
    directory = layout.platform_paths.state / "diagnostics"
    candidates, candidate_bytes, skipped, complete = managed_file_candidates(
        directory,
        prefix=_DIAGNOSTIC_PREFIX,
        suffix=_DIAGNOSTIC_SUFFIX,
    )
    if not apply:
        return MachineResourceCleanReport(
            "diagnostics",
            candidates=candidates,
            removed_bytes=0,
            skipped=skipped,
            failed=0 if complete else 1,
            detail=(
                f"preview would remove {candidate_bytes} bytes"
                if complete
                else "diagnostic scan exceeded its bound; cleanup would be refused"
            ),
        )
    report = sweep_managed_artifacts(
        directory,
        name_prefix=_DIAGNOSTIC_PREFIX,
        suffix=_DIAGNOSTIC_SUFFIX,
        policy=ArtifactRetentionPolicy(
            max_files=0,
            max_total_bytes=0,
            max_age_seconds=0,
            max_scan_entries=DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES,
        ),
        now=now,
    )
    return MachineResourceCleanReport(
        "diagnostics",
        candidates=candidates,
        removed=report.removed,
        removed_bytes=report.removed_bytes,
        skipped=report.skipped,
        failed=report.failed,
    )


def _clean_orphan_session_assets(
    layout: MachineResourceLayout,
    *,
    apply: bool,
) -> MachineResourceCleanReport:
    owners, authority_scan_complete = _known_session_authorities(layout)
    if not authority_scan_complete:
        return MachineResourceCleanReport(
            "orphan_session_assets",
            failed=1,
            detail="transcript authority scan was incomplete; cleanup refused",
        )
    candidates: list[tuple[SessionBlobStore, tuple[int, int]]] = []
    skipped = failed = 0
    root = layout.session_assets
    try:
        root_metadata = root.lstat()
    except FileNotFoundError:
        return MachineResourceCleanReport("orphan_session_assets")
    except OSError:
        return MachineResourceCleanReport("orphan_session_assets", failed=1)
    if (
        not stat.S_ISDIR(root_metadata.st_mode)
        or is_reparse_point(root_metadata)
        or not owned_by_current_user(root_metadata)
    ):
        return MachineResourceCleanReport(
            "orphan_session_assets",
            failed=1,
            detail="session asset root is not a safe owned directory",
        )
    truncated = False
    try:
        with os.scandir(root) as entries:
            for index, entry in enumerate(entries):
                if index >= DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES:
                    truncated = True
                    break
                if entry.name.startswith("."):
                    skipped += 1
                    continue
                try:
                    metadata = Path(entry.path).lstat()
                    require_portable_artifact_id(
                        entry.name,
                        name="session asset authority",
                    )
                    if (
                        entry.name in owners
                        or not _has_canonical_deletion_tombstone(layout, entry.name)
                        or not stat.S_ISDIR(metadata.st_mode)
                        or is_reparse_point(metadata)
                        or not owned_by_current_user(metadata)
                    ):
                        skipped += 1
                        continue
                    candidates.append(
                        (
                            SessionBlobStore(
                                resolve_session_blob_data_root(layout.sessions),
                                entry.name,
                            ),
                            (metadata.st_dev, metadata.st_ino),
                        )
                    )
                except (OSError, ValueError):
                    failed += 1
    except OSError:
        failed += 1
    if truncated:
        return MachineResourceCleanReport(
            "orphan_session_assets",
            skipped=skipped,
            failed=failed + 1,
            detail="session asset scan exceeded its bound; cleanup refused",
        )
    candidate_bytes = sum(store.total_bytes for store, _identity in candidates)
    if not apply:
        return MachineResourceCleanReport(
            "orphan_session_assets",
            candidates=len(candidates),
            skipped=skipped,
            failed=failed,
            detail=f"preview would remove {candidate_bytes} bytes",
        )
    removed = removed_bytes = 0
    for store, expected_identity in candidates:
        size = store.total_bytes
        try:
            current_owners, complete = _known_session_authorities(layout)
            if (
                not complete
                or store.session_id in current_owners
                or not _has_canonical_deletion_tombstone(layout, store.session_id)
            ):
                skipped += 1
                continue
            if store.delete(expected_root_identity=expected_identity):
                removed += 1
                removed_bytes += size
        except (OSError, ValueError):
            failed += 1
    return MachineResourceCleanReport(
        "orphan_session_assets",
        candidates=len(candidates),
        removed=removed,
        removed_bytes=removed_bytes,
        skipped=skipped,
        failed=failed,
    )


def _known_session_authorities(
    layout: MachineResourceLayout,
) -> tuple[set[str], bool]:
    result: set[str] = set()
    roots = (layout.sessions, *layout.compatibility_session_dirs)
    for root in roots:
        try:
            root_metadata = root.lstat()
        except FileNotFoundError:
            continue
        except OSError:
            return result, False
        if (
            not stat.S_ISDIR(root_metadata.st_mode)
            or is_reparse_point(root_metadata)
            or not owned_by_current_user(root_metadata)
        ):
            return result, False
        try:
            with os.scandir(root) as entries:
                for index, entry in enumerate(entries):
                    if index >= DEFAULT_MACHINE_RESOURCE_SCAN_ENTRIES:
                        return result, False
                    if not entry.name.endswith(_SESSION_SUFFIX):
                        continue
                    metadata = entry.stat(follow_symlinks=False)
                    if (
                        not stat.S_ISREG(metadata.st_mode)
                        or is_reparse_point(metadata)
                        or not owned_by_current_user(metadata)
                    ):
                        return result, False
                    header = load_agent_transcript_header(Path(entry.path))
                    result.add(session_blob_authority_id(header.conversation_id))
        except Exception:
            return result, False
    return result, True


def _has_canonical_deletion_tombstone(
    layout: MachineResourceLayout,
    authority_id: str,
) -> bool:
    """Require a valid positive deletion receipt before reclaiming assets."""

    try:
        require_portable_artifact_id(authority_id, name="session asset authority")
        file_layout = AgentTranscriptFileLayout(layout.sessions)
        tombstone = file_layout.tombstone_path(file_layout.key(authority_id))
        parent_metadata = tombstone.parent.lstat()
        metadata = tombstone.lstat()
        if (
            not stat.S_ISDIR(parent_metadata.st_mode)
            or is_reparse_point(parent_metadata)
            or not owned_by_current_user(parent_metadata)
            or not stat.S_ISREG(metadata.st_mode)
            or is_reparse_point(metadata)
            or not owned_by_current_user(metadata)
            or metadata.st_size > 16 * 1024
        ):
            return False
        receipt = load_conversation_deletion_receipt(tombstone)
    except (OSError, StoreDataError, UnicodeError, ValueError):
        return False
    return receipt is not None


__all__ = ["clean_machine_resources"]
