"""Copy-first migration for the machine-resource maintenance control plane."""

from __future__ import annotations

import asyncio
import hashlib
import re
import stat
from collections.abc import Sequence
from pathlib import Path

from loushang.harness.artifacts import session_blob_authority_id
from loushang.harness.conversation import ConversationKey, StoreCommitOutcomeUnknown
from loushang.harness.maintenance._files import (
    compatibility_session_sources,
    read_stable_regular_file,
    require_migration_blob_budget,
    same_file_content,
)
from loushang.harness.maintenance._shared import (
    _SESSION_SUFFIX,
    is_reparse_point,
    owned_by_current_user,
)
from loushang.harness.maintenance.types import (
    DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES,
    MachineResourceLayout,
    MachineResourceMigrationCandidate,
    MachineResourceMigrationDiagnostic,
    MachineResourceMigrationDisposition,
    MachineResourceMigrationPlan,
    MachineResourceMigrationResult,
)
from loushang.harness.transcript.jsonl_file import (
    AgentTranscriptFileLayout,
    create_agent_transcript_file_store,
    decode_agent_transcript_bytes,
)
from loushang.harness.transcript.session_artifacts import (
    clone_agent_transcript_session_blobs,
    collect_agent_transcript_session_blobs,
)

_SHA256 = re.compile(r"[0-9a-f]{64}")


def plan_machine_resource_migration(
    layout: MachineResourceLayout,
) -> MachineResourceMigrationPlan:
    """Plan safe compatibility-session copies into the canonical global root."""

    candidates: list[MachineResourceMigrationCandidate] = []
    diagnostics: list[MachineResourceMigrationDiagnostic] = []
    claimed_destinations: dict[Path, Path] = {}
    for source_root in layout.compatibility_session_dirs:
        try:
            sources, truncated = compatibility_session_sources(source_root)
        except (OSError, ValueError) as error:
            diagnostics.append(
                MachineResourceMigrationDiagnostic(
                    source_root,
                    "source_rejected",
                    str(error) or error.__class__.__name__,
                )
            )
            continue
        if truncated:
            diagnostics.append(
                MachineResourceMigrationDiagnostic(
                    source_root,
                    "scan_truncated",
                    "compatibility directory exceeds the bounded scan limit",
                )
            )
            continue
        for source in sources:
            try:
                metadata = source.lstat()
                if not stat.S_ISREG(metadata.st_mode) or is_reparse_point(metadata):
                    raise ValueError("source is not a safe regular file")
                if not owned_by_current_user(metadata):
                    raise PermissionError("migration source is not owned by this user")
                if (
                    metadata.st_size
                    > DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES
                ):
                    raise ValueError("migration transcript exceeds its size limit")
                content = read_stable_regular_file(source, metadata)
                header, records = decode_agent_transcript_bytes(
                    content,
                    source_path=source,
                )
                references = collect_agent_transcript_session_blobs(
                    records,
                    expected_session_id=header.conversation_id,
                )
                require_migration_blob_budget(references)
                destination = layout.sessions / _migration_filename(
                    header.created_at,
                    header.conversation_id,
                )
                if destination.exists():
                    if same_file_content(destination, content):
                        diagnostics.append(
                            MachineResourceMigrationDiagnostic(
                                source,
                                "already_present",
                                "canonical transcript already has identical bytes",
                            )
                        )
                    else:
                        diagnostics.append(
                            MachineResourceMigrationDiagnostic(
                                source,
                                "destination_conflict",
                                f"canonical destination already exists: {destination}",
                            )
                        )
                    continue
                prior = claimed_destinations.setdefault(destination, source)
                if prior != source:
                    diagnostics.append(
                        MachineResourceMigrationDiagnostic(
                            source,
                            "duplicate_identity",
                            f"another source already claims this conversation: {prior}",
                        )
                    )
                    continue
                candidates.append(
                    MachineResourceMigrationCandidate(
                        source=source.resolve(strict=False),
                        destination=destination.resolve(strict=False),
                        conversation_id=header.conversation_id,
                        source_sha256=hashlib.sha256(content).hexdigest(),
                        source_size=len(content),
                        blob_count=len(references),
                    )
                )
            except Exception as error:
                diagnostics.append(
                    MachineResourceMigrationDiagnostic(
                        source,
                        "source_rejected",
                        str(error) or error.__class__.__name__,
                    )
                )
    return MachineResourceMigrationPlan(tuple(candidates), tuple(diagnostics))


async def migrate_machine_resources(
    layout: MachineResourceLayout,
    plan: MachineResourceMigrationPlan,
) -> tuple[MachineResourceMigrationResult, ...]:
    """Apply a migration plan transactionally while retaining every source."""

    results: list[MachineResourceMigrationResult] = []
    for candidate in plan.candidates:
        publication = None
        committed = False
        try:
            _require_migration_candidate_scope(layout, candidate)
            source_metadata = candidate.source.lstat()
            source_content = read_stable_regular_file(
                candidate.source,
                source_metadata,
            )
            if (
                len(source_content) != candidate.source_size
                or hashlib.sha256(source_content).hexdigest() != candidate.source_sha256
            ):
                raise ValueError("migration source changed after planning")
            header, records = decode_agent_transcript_bytes(
                source_content,
                source_path=candidate.source,
            )
            if header.conversation_id != candidate.conversation_id:
                raise ValueError("migration source identity changed after planning")
            expected_destination = (
                layout.sessions
                / _migration_filename(header.created_at, header.conversation_id)
            ).resolve(strict=False)
            if candidate.destination != expected_destination:
                raise ValueError(
                    "migration destination is outside its canonical authority"
                )
            references = collect_agent_transcript_session_blobs(
                records,
                expected_session_id=header.conversation_id,
            )
            if len(references) != candidate.blob_count:
                raise ValueError("migration blob inventory changed after planning")
            require_migration_blob_budget(references)
            if candidate.destination.exists():
                disposition: MachineResourceMigrationDisposition = (
                    "already_present"
                    if same_file_content(candidate.destination, source_content)
                    else "failed"
                )
                results.append(
                    MachineResourceMigrationResult(
                        candidate,
                        disposition,
                        None
                        if disposition == "already_present"
                        else "canonical destination appeared with different content",
                    )
                )
                continue
            prepared_records, publication = (
                clone_agent_transcript_session_blobs(
                    records,
                    source_session_dir=candidate.source.parent,
                    source_session_id=header.conversation_id,
                    target_session_dir=layout.sessions,
                    target_session_id=header.conversation_id,
                )
                if candidate.blob_count
                else (tuple(records), None)
            )
            file_layout = AgentTranscriptFileLayout(layout.sessions)
            key = ConversationKey(
                namespace=file_layout.namespace,
                conversation_id=header.conversation_id,
            )
            file_layout.bind_create_path(key, candidate.destination)
            store = create_agent_transcript_file_store(file_layout)
            create_task = asyncio.create_task(
                store.create(
                    key,
                    header,
                    prepared_records,
                    operation_id=(
                        "machine-resource-migrate:"
                        + hashlib.sha256(
                            f"{candidate.source}\0{candidate.source_sha256}".encode()
                        ).hexdigest()
                    ),
                )
            )
            try:
                await asyncio.shield(create_task)
                committed = True
            except asyncio.CancelledError as cancellation:
                try:
                    await create_task
                except StoreCommitOutcomeUnknown:
                    committed = _migration_target_matches(
                        candidate.destination,
                        header,
                        prepared_records,
                    )
                except BaseException as create_error:
                    cancellation.add_note(
                        "migration create failed while cancellation was coordinated: "
                        f"{create_error.__class__.__name__}: {create_error}"
                    )
                else:
                    committed = True
                raise
            except StoreCommitOutcomeUnknown:
                committed = _migration_target_matches(
                    candidate.destination,
                    header,
                    prepared_records,
                )
                if not committed:
                    raise
            if committed:
                publication = None
        except BaseException as error:
            if publication is not None and not committed:
                try:
                    publication.rollback()
                except BaseException as cleanup_error:
                    error.add_note(
                        "Session blob rollback also failed: "
                        f"{cleanup_error.__class__.__name__}: {cleanup_error}"
                    )
            if not isinstance(error, Exception):
                raise
            results.append(
                MachineResourceMigrationResult(
                    candidate,
                    "failed",
                    str(error) or error.__class__.__name__,
                )
            )
        else:
            results.append(MachineResourceMigrationResult(candidate, "migrated"))
    return tuple(results)


def _migration_filename(created_at: str, conversation_id: str) -> str:
    timestamp = re.sub(r"[^A-Za-z0-9._-]", "-", created_at)[:64].strip(".-")
    if not timestamp:
        timestamp = "imported"
    return f"{timestamp}_{session_blob_authority_id(conversation_id)}.jsonl"


def _require_migration_candidate_scope(
    layout: MachineResourceLayout,
    candidate: MachineResourceMigrationCandidate,
) -> None:
    if not isinstance(candidate.source, Path) or not isinstance(
        candidate.destination,
        Path,
    ):
        raise TypeError("migration candidate paths must be Path values")
    source = candidate.source.resolve(strict=False)
    destination = candidate.destination.resolve(strict=False)
    if (
        source != candidate.source
        or source.suffix != _SESSION_SUFFIX
        or source.parent not in layout.compatibility_session_dirs
    ):
        raise ValueError("migration source is outside compatibility authority")
    if destination != candidate.destination or destination.parent != layout.sessions:
        raise ValueError("migration destination is outside canonical authority")
    if (
        not isinstance(candidate.source_sha256, str)
        or _SHA256.fullmatch(candidate.source_sha256) is None
    ):
        raise ValueError("migration source digest is invalid")
    if (
        isinstance(candidate.source_size, bool)
        or not isinstance(candidate.source_size, int)
        or candidate.source_size < 0
        or candidate.source_size > DEFAULT_MACHINE_RESOURCE_MIGRATION_TRANSCRIPT_BYTES
    ):
        raise ValueError("migration source size is invalid")
    if (
        isinstance(candidate.blob_count, bool)
        or not isinstance(candidate.blob_count, int)
        or candidate.blob_count < 0
    ):
        raise ValueError("migration blob count is invalid")


def _migration_target_matches(
    path: Path,
    expected_header: object,
    expected_records: Sequence[object],
) -> bool:
    try:
        metadata = path.lstat()
        content = read_stable_regular_file(path, metadata)
        header, records = decode_agent_transcript_bytes(content, source_path=path)
    except (OSError, ValueError):
        return False
    return header == expected_header and tuple(records) == tuple(expected_records)


__all__ = ["migrate_machine_resources", "plan_machine_resource_migration"]
