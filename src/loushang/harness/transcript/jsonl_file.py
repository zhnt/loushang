"""Agent transcript composition over the Conversation JSONL format.

Product code chooses a root directory and a storage provider; it does not own
JSONL codecs, locking, or file discovery.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import stat as stat_module
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager, nullcontext
from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, NoReturn, TypeVar, cast

from loushang.foundation.file_identity import file_status_fingerprint
from loushang.foundation.file_identity import (
    regular_file_status_no_follow as _status_is_regular_no_follow,
)
from loushang.foundation.file_identity import same_file_status as _same_file_status
from loushang.foundation.json import validate_json_value
from loushang.harness.conversation import (
    ConversationHeader,
    ConversationJsonlHeaderCodec,
    ConversationJsonlRecordCodec,
    ConversationKey,
    ConversationRepository,
    FileConversationStore,
    IndexedProjection,
)
from loushang.harness.conversation.indexes.json_file import JsonConversationIndex
from loushang.harness.conversation.store import ConversationOperationScope
from loushang.harness.journal import (
    DEFAULT_JSONL_FORMAT,
    DURABLE_LOCKED_JOURNAL,
    JournalFileError,
    JournalLoadPolicy,
    JournalRecordCodec,
    JsonlJournal,
    JsonlSnapshot,
    LockMode,
    decode_jsonl,
    journal_file_lock,
    load_jsonl,
)
from loushang.harness.private_directory import create_private_directory_chain
from loushang.harness.transcript.model_input_v2_index_file import (
    delete_agent_transcript_index,
    load_agent_transcript_snapshot_with_index,
)
from loushang.harness.transcript.model_input_v2_types import (
    MODEL_INPUT_V2_PROJECTION_VERSION,
    MODEL_INPUT_V2_SCHEMA_VERSION,
)
from loushang.harness.transcript.profile import (
    AgentTranscriptProfile,
    create_transcript_branch_repository,
)
from loushang.harness.transcript.types import AgentTranscriptRecord

if TYPE_CHECKING:
    from loushang.harness.journal._rooted_io import RootedFileIO

_Projection = TypeVar("_Projection")
_Query = TypeVar("_Query")


def publish_owned_transcript_projection(
    index_path: Path,
    index: JsonConversationIndex[_Projection, _Query],
    project: Callable[[str], IndexedProjection[_Projection]],
    *, file_io: RootedFileIO, root: Path, key: ConversationKey,
    source_path: Path, header: ConversationHeader,
    records: tuple[AgentTranscriptRecord, ...], max_bytes: int,
    fingerprint: Callable[[os.stat_result], str],
) -> bool:
    """Borrow the original writer IO for one synchronous publication.

    The source stays bound through index publication. This creates no owner,
    scans no directory and never creates an absent projection cache.
    """
    if root != file_io.root or key.namespace != str(file_io.root):
        raise ValueError("owned summary belongs to another transcript root")
    if header.conversation_id != key.conversation_id:
        raise ValueError("owned summary identity differs from its writer")
    if source_path.parent != file_io.root or index_path.parent != file_io.root:
        raise ValueError("owned summary must select direct transcript children")
    try:
        file_io.stat(index_path)
    except FileNotFoundError:
        return False
    with file_io.bind(source_path) as source:
        before = fingerprint(source.stat())
        content = source.read_bytes(max_bytes=max_bytes)
        disk_header, disk_records = decode_agent_transcript_bytes(content, source_path=source_path)
        if disk_header != header or tuple(disk_records) != records:
            return False
        if fingerprint(source.stat()) != before:
            return False
        item = project(before)
        with file_io.bind(index_path) as target:
            return index.stage_rooted(item, target)


class AgentTranscriptFileError(ValueError):
    """An Agent transcript JSONL file could not be read safely."""

    def __init__(self, message: str, *, path: Path, code: str) -> None:
        super().__init__(message)
        self.path = path
        self.code = code


_PROFILE = AgentTranscriptProfile.default()
_HEADER_CODEC = ConversationJsonlHeaderCodec()
_RECORD_CODEC = cast(
    JournalRecordCodec[AgentTranscriptRecord],
    ConversationJsonlRecordCodec(_PROFILE.payload_codecs),
)


def snapshot_transcript_records(
    records: Sequence[AgentTranscriptRecord],
) -> tuple[AgentTranscriptRecord, ...]:
    """Detach writable payloads while retaining immutable model evidence.

    The canonical codec reconstructs read-only mappings which cannot themselves
    be deep-copied. Copy only the encoded values before decoding the snapshot.
    """
    return tuple(
        _RECORD_CODEC.decode_record(deepcopy(_RECORD_CODEC.encode_record(record)))
        for record in records
    )


_READ_LOAD_POLICY = JournalLoadPolicy(
    header="required",
    invalid_record="raise",
    partial_tail="skip",
)
_WRITABLE_LOAD_POLICY = JournalLoadPolicy(
    header="required",
    invalid_record="raise",
    partial_tail="repair",
)
# Bump whenever writable header/record validation, payload decoding, load policy,
# or record-id projection changes in a way that can alter replay semantics.
_STORE_HEAD_COMPATIBILITY_TOKEN = (
    "agent-transcript-jsonl-v1:payload-codecs-v1:record-id-field-v1:repair-tail-v1"
)
_LOAD_INDEX_COMPATIBILITY_TOKEN = (
    f"{_STORE_HEAD_COMPATIBILITY_TOKEN}:strict-json-v1:"
    f"{MODEL_INPUT_V2_PROJECTION_VERSION}:schema-{MODEL_INPUT_V2_SCHEMA_VERSION}:"
    "deferred-node-index-v1"
)
_MAX_HEADER_BYTES = 64 * 1024
_MAX_DISCOVERY_DIRECTORY_ENTRIES = 8192
_MAX_DISCOVERY_CANDIDATES = 4096


@contextmanager
def agent_transcript_file_lock(
    path: Path, mode: LockMode, *, blocking: bool = True, create_lock: bool = True,
) -> Iterator[None]:
    """Lock one transcript file with the current platform implementation."""

    with journal_file_lock(
        path,
        mode,
        blocking=blocking,
        create=create_lock,
        is_windows=_is_windows,
        load_fcntl=_load_fcntl,
        load_msvcrt=_load_msvcrt,
    ):
        yield


def agent_transcript_journal(
    path: Path,
    *,
    repair_partial_tail: bool = False,
    file_io: RootedFileIO | None = None,
) -> JsonlJournal[ConversationHeader, AgentTranscriptRecord]:
    """Open one Conversation JSONL transcript journal."""

    return JsonlJournal(
        path,
        record_codec=_RECORD_CODEC,
        header_codec=_HEADER_CODEC,
        format_profile=DEFAULT_JSONL_FORMAT,
        durability=DURABLE_LOCKED_JOURNAL,
        load_policy=(
            _WRITABLE_LOAD_POLICY if repair_partial_tail else _READ_LOAD_POLICY
        ),
        lock_factory=agent_transcript_file_lock if file_io is None else None,
        file_io=file_io,
    )


def write_agent_transcript_export(
    path: Path,
    header: ConversationHeader,
    records: list[AgentTranscriptRecord],
) -> None:
    """Write a derived Conversation JSONL artifact, never an active Store stream."""

    agent_transcript_journal(path).rewrite(records, header=header)


def create_agent_transcript_repository(
    *,
    header: ConversationHeader,
    records: Sequence[AgentTranscriptRecord],
) -> ConversationRepository[ConversationHeader, AgentTranscriptRecord]:
    return create_transcript_branch_repository(
        header=header, records=records, mode="compatible"
    )


def load_agent_transcript_repository(
    path: Path,
) -> ConversationRepository[ConversationHeader, AgentTranscriptRecord]:
    """Load a detached Conversation JSONL transcript without mutating its source."""

    try:
        snapshot = agent_transcript_journal(path).load()
        if snapshot.header is None:
            raise AgentTranscriptFileError(
                "Transcript file must start with a conversation header",
                path=path,
                code="missing_conversation_header",
            )
        return create_agent_transcript_repository(
            header=snapshot.header,
            records=snapshot.records,
        )
    except JournalFileError as exc:
        raise _agent_transcript_file_error(exc) from exc


def load_agent_transcript_file(
    path: Path,
    *,
    max_bytes: int | None = None,
    read_only: bool = False,
    expected_source_fingerprint: str | None = None,
) -> tuple[ConversationHeader, list[AgentTranscriptRecord]]:
    content = _read_agent_transcript_file_content(
        path, max_bytes=max_bytes, read_only=read_only,
        expected_source_fingerprint=expected_source_fingerprint,
    )
    return decode_agent_transcript_bytes(content, source_path=path)


def load_agent_transcript_file_with_content_digest(
    path: Path,
    *,
    max_bytes: int,
    read_only: bool = True,
) -> tuple[ConversationHeader, list[AgentTranscriptRecord], str]:
    """Decode one stable read and report its exact raw byte digest."""

    content = _read_agent_transcript_file_content(
        path, max_bytes=max_bytes, read_only=read_only,
    )
    header, records = decode_agent_transcript_bytes(content, source_path=path)
    return header, records, hashlib.sha256(content).hexdigest()


def _read_agent_transcript_file_content(
    path: Path,
    *,
    max_bytes: int | None,
    read_only: bool,
    expected_source_fingerprint: str | None = None,
) -> bytes:
    target = Path(path)
    if type(read_only) is not bool:
        raise TypeError("read_only must be a built-in bool")
    if max_bytes is not None and (type(max_bytes) is not int or max_bytes < 1):
        raise ValueError("transcript read limit must be positive")
    try:
        with nullcontext() if read_only else agent_transcript_file_lock(target, "shared"):
            content = _read_stable_regular_file(
                target, max_bytes=max_bytes,
                expected_source_fingerprint=expected_source_fingerprint,
            )
    except OSError as exc:
        raise AgentTranscriptFileError(
            "Transcript file could not be read safely",
            path=target,
            code="session_file_read_failed",
        ) from exc
    return content


def decode_agent_transcript_bytes(
    content: bytes,
    *,
    source_path: str | Path,
) -> tuple[ConversationHeader, list[AgentTranscriptRecord]]:
    """Decode the exact bytes authorized by a caller's stable file read."""

    target = Path(source_path)
    try:
        raw = bytes(content).decode(DEFAULT_JSONL_FORMAT.encoding)
    except UnicodeDecodeError as exc:
        raise AgentTranscriptFileError(
            "Transcript file is not valid UTF-8",
            path=target,
            code="invalid_session_encoding",
        ) from exc
    try:
        snapshot = decode_jsonl(
            raw,
            target=target,
            record_codec=_RECORD_CODEC,
            header_codec=_HEADER_CODEC,
            load_policy=_READ_LOAD_POLICY,
        )
    except JournalFileError as exc:
        raise _agent_transcript_file_error(exc) from exc
    if snapshot.header is None:
        raise AgentTranscriptFileError(
            "Transcript file must start with a conversation header",
            path=target,
            code="missing_conversation_header",
        )
    return snapshot.header, list(snapshot.records)


def load_agent_transcript_header(
    path: Path, *, blocking: bool = True, create_lock: bool = True,
    read_only: bool = False,
    file_io: RootedFileIO | None = None,
    expected_source_fingerprint: str | None = None,
) -> ConversationHeader:
    """Read a header; read_only uses a stable snapshot without creating locks."""

    if type(read_only) is not bool:
        raise TypeError("read_only must be a built-in bool")
    if file_io is not None and not read_only:
        raise ValueError("managed header reads require the read-only projection")
    if file_io is not None and expected_source_fingerprint is not None:
        raise ValueError("Local fingerprint checks require a direct file")
    target = Path(path)
    try:
        lock: AbstractContextManager[None]
        if read_only:
            lock = nullcontext()
        elif blocking is True and create_lock is True:
            lock = agent_transcript_file_lock(target, "shared")
        else:
            lock = agent_transcript_file_lock(
                target, "shared", blocking=blocking, create_lock=create_lock,
            )
        with lock:
            prefix = (
                file_io.read_prefix(target, _MAX_HEADER_BYTES)
                if file_io is not None
                else _read_stable_regular_prefix(
                    target,
                    max_bytes=_MAX_HEADER_BYTES,
                    expected_source_fingerprint=expected_source_fingerprint,
                )
            )
            line_bytes = next(
                (line for line in prefix.splitlines() if line.strip()),
                b"",
            )
            line = line_bytes.decode(DEFAULT_JSONL_FORMAT.encoding)
    except OSError as exc:
        raise AgentTranscriptFileError(
            "Transcript file could not be read",
            path=target,
            code="session_file_read_failed",
        ) from exc
    if not line:
        raise AgentTranscriptFileError(
            "Transcript file is empty",
            path=target,
            code="empty_session_file",
        )
    try:
        value = json.loads(
            line,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise AgentTranscriptFileError(
            "Transcript file header is not valid JSON",
            path=target,
            code="invalid_session_header_json",
        ) from exc
    try:
        if not isinstance(value, dict):
            raise TypeError("conversation header must be a JSON object")
        # This path bypasses the journal boundary, so validate here to keep
        # the decode-side single-pass contract intact.
        validate_json_value(value, name="conversation header")
        return _HEADER_CODEC.decode_header(value)
    except Exception as exc:
        code = getattr(exc, "code", "invalid_session_header")
        mapped = {
            "invalid_envelope_type": "unsupported_session_format",
            "unsupported_conversation_format_version": "unsupported_session_format",
        }.get(code, code)
        raise AgentTranscriptFileError(
            "Transcript file format is not supported"
            if mapped == "unsupported_session_format"
            else "Transcript file header is invalid",
            path=target,
            code=mapped,
        ) from exc


FilenameForKey = Callable[[ConversationKey], str]


@dataclass(frozen=True)
class AgentTranscriptCandidateScan:
    paths: tuple[Path, ...]
    complete: bool


@dataclass
class AgentTranscriptFileLayout:
    """Map transcript identities to Conversation JSONL paths.

    Products own the root they select. OEMs can provide a filename function
    without replacing the codec or storage semantics.
    """

    root: Path
    filename_for_key: FilenameForKey | None = None
    _known_paths: dict[ConversationKey, Path] = field(default_factory=dict)
    file_io: RootedFileIO | None = None
    excluded_candidate_name: Callable[[str], bool] | None = None

    def __post_init__(self) -> None:
        if self.file_io is None:
            self.root = _absolute_path_preserving_leaf(self.root)
        elif self.root != self.file_io.root:
            raise ValueError("managed transcript layout must use its borrowed root")

    @property
    def namespace(self) -> str:
        return str(self.root)

    def key(self, conversation_id: str) -> ConversationKey:
        return ConversationKey(
            namespace=self.namespace,
            conversation_id=conversation_id,
        )

    def bind_path(self, key: ConversationKey, path: str | Path) -> None:
        self._require_namespace(key)
        self._known_paths[key] = self._layout_path(path)

    def _layout_path(self, path: str | Path) -> Path:
        if self.file_io is None:
            return _absolute_path_preserving_leaf(path)
        result = Path(path)
        if result.parent != self.root or result.name in {".", ".."}:
            raise ValueError("managed transcript path must be a direct child")
        return result

    def _is_file(self, path: Path) -> bool:
        if self.file_io is None:
            return _is_regular_file_no_follow(path)
        try:
            self.file_io.stat(path)
        except OSError:
            return False
        return True

    def create_path(self, key: ConversationKey) -> Path:
        self._require_namespace(key)
        if self.file_io is None:
            create_private_directory_chain(self.root)
        known = self._known_paths.get(key)
        if known is not None:
            return known
        filename = (
            self.filename_for_key(key)
            if self.filename_for_key is not None
            else _default_filename(key)
        )
        path = self._layout_path(self.root / filename)
        self._known_paths[key] = path
        return path

    def resolve_path(self, key: ConversationKey) -> Path | None:
        self._require_namespace(key)
        known = self._known_paths.get(key)
        if known is not None and self._is_file(known):
            return known
        for path in self.scan_paths(key.namespace):
            try:
                candidate = self.key_for_path(key.namespace, path)
            except Exception:
                continue
            if candidate == key:
                return path
        return None

    def scan_paths(self, namespace: str) -> tuple[Path, ...]:
        return tuple(
            path
            for path in self.scan_candidate_paths(namespace)
            if _is_conversation_jsonl_candidate(path, file_io=self.file_io)
        )

    def scan_candidate_paths(self, namespace: str) -> tuple[Path, ...]:
        """Discover possible transcripts without opening their contents."""

        return self.scan_candidate_path_snapshot(namespace).paths

    def _is_candidate_name(self, path: Path) -> bool:
        return self._accept_candidate_name(path.name)

    def _accept_candidate_name(self, name: str) -> bool:
        return (
            name.endswith(".jsonl") and name != ".jsonl"
            and not name.endswith("-export.jsonl")
            and (self.excluded_candidate_name is None or not self.excluded_candidate_name(name))
        )

    def scan_candidate_path_snapshot(
        self,
        namespace: str,
        *,
        max_candidates: int | None = None,
        should_stop: Callable[[], bool] | None = None,
        raise_on_error: bool = False,
        _observations: dict[Path, os.stat_result] | None = None,
    ) -> AgentTranscriptCandidateScan:
        """Return bounded candidates and whether the directory was exhausted."""

        if should_stop is not None and should_stop():
            return AgentTranscriptCandidateScan((), complete=False)
        if namespace != self.namespace or (self.file_io is None and not _is_directory_no_follow(self.root)):
            return AgentTranscriptCandidateScan((), complete=True)
        if max_candidates is not None and (
            type(max_candidates) is not int or max_candidates < 0
        ):
            raise ValueError("candidate scan limit must be a non-negative integer")
        candidate_limit = min(
            _MAX_DISCOVERY_CANDIDATES,
            max_candidates
            if max_candidates is not None
            else _MAX_DISCOVERY_CANDIDATES,
        )
        if candidate_limit == 0:
            return AgentTranscriptCandidateScan((), complete=False)
        candidates: list[Path] = []
        complete = True
        if self.file_io is not None:
            names, complete = self.file_io.scan_names(limit=_MAX_DISCOVERY_DIRECTORY_ENTRIES)
            for name in names:
                if should_stop is not None and should_stop():
                    complete = False
                    break
                path = self.root / name
                if self._is_candidate_name(path) and self._is_file(path):
                    if len(candidates) == candidate_limit:
                        complete = False
                        break
                    candidates.append(path)
            return AgentTranscriptCandidateScan(tuple(sorted(candidates)), complete)
        try:
            with os.scandir(self.root) as entries:
                for inspected, entry in enumerate(entries, start=1):
                    if inspected > _MAX_DISCOVERY_DIRECTORY_ENTRIES or (
                        should_stop is not None and should_stop()
                    ):
                        complete = False
                        break
                    path = Path(entry.path)
                    if self._is_candidate_name(path):
                        if len(candidates) >= candidate_limit:
                            complete = False
                            break
                        try:
                            status = path.lstat()
                        except OSError:
                            if raise_on_error:
                                raise
                            complete = False
                            continue
                        if _status_is_regular_no_follow(status):
                            candidates.append(path)
                            if _observations is not None:
                                _observations[path] = status
        except OSError:
            if raise_on_error:
                raise
            return AgentTranscriptCandidateScan((), complete=False)
        return AgentTranscriptCandidateScan(tuple(sorted(candidates)), complete)

    def has_transcript_modified_after(self, modified_at_ns: int) -> bool:
        """Check local authority freshness without decoding transcript bodies."""

        return bool(self.transcript_paths_modified_after(modified_at_ns))

    def transcript_paths_modified_after(
        self,
        modified_at_ns: int,
    ) -> tuple[Path, ...]:
        """List changed authority candidates using directory metadata only."""

        changed: list[Path] = []
        scan = self.scan_candidate_path_snapshot(self.namespace)
        for path in scan.paths:
            try:
                status = path.lstat() if self.file_io is None else self.file_io.stat(path)
                if (
                    _status_is_regular_no_follow(status)
                    and (
                        status.st_mtime_ns > modified_at_ns
                        or status.st_ctime_ns > modified_at_ns
                    )
                ):
                    changed.append(path)
            except OSError:
                continue
        return tuple(sorted(changed))

    def key_for_path(self, namespace: str, path: Path) -> ConversationKey:
        if namespace != self.namespace:
            raise ValueError("conversation key does not belong to this layout")
        key = self.key(load_agent_transcript_header(path, read_only=True, file_io=self.file_io).conversation_id)
        self.bind_path(key, path)
        return key

    def bind_existing_path(self, path: str | Path) -> ConversationKey:
        resolved = self._layout_path(path)
        return self.key_for_path(self.namespace, resolved)

    def bind_create_path(self, key: ConversationKey, path: str | Path) -> None:
        """Bind a product-selected filename before ``ConversationStore.create``."""

        self.bind_path(key, path)

    def tombstone_path(self, key: ConversationKey) -> Path:
        self._require_namespace(key)
        digest = hashlib.sha256(
            f"{key.namespace}\0{key.conversation_id}".encode()
        ).hexdigest()
        return self.root / ".conversation-identities" / f"{digest}.deleted.json"

    def _require_namespace(self, key: ConversationKey) -> None:
        if key.namespace != self.namespace:
            raise ValueError("conversation key does not belong to this layout")


def create_agent_transcript_file_store(
    layout: AgentTranscriptFileLayout,
    *,
    read_only: bool = False,
    operation_scope: ConversationOperationScope | None = None,
) -> FileConversationStore[ConversationHeader, AgentTranscriptRecord]:
    """Build the Conversation JSONL provider for an Agent transcript profile."""

    snapshot_loader: Callable[[Path], JsonlSnapshot[ConversationHeader, AgentTranscriptRecord]]
    snapshot_loader = partial(_load_agent_transcript_store_snapshot, file_io=layout.file_io)
    if read_only:
        snapshot_loader = partial(_load_agent_transcript_readonly_snapshot, file_io=layout.file_io)
    elif operation_scope is not None:
        snapshot_loader = partial(_load_agent_transcript_store_snapshot, retain_raw=True, file_io=layout.file_io)

    return FileConversationStore(
        create_path=layout.create_path,
        resolve_path=layout.resolve_path,
        scan_paths=layout.scan_paths,
        key_for_path=layout.key_for_path,
        journal_factory=partial(agent_transcript_journal, file_io=layout.file_io),
        write_journal_factory=lambda path: agent_transcript_journal(
            path,
            repair_partial_tail=True,
            file_io=layout.file_io,
        ),
        record_id=lambda record: record.record_id,
        tombstone_path=layout.tombstone_path,
        head_compatibility_token=_STORE_HEAD_COMPATIBILITY_TOKEN,
        snapshot_loader=snapshot_loader,
        scan_snapshot_loader=partial(_load_agent_transcript_readonly_snapshot, file_io=layout.file_io),
        delete_artifacts=partial(delete_agent_transcript_index, file_io=layout.file_io),
        read_only=read_only,
        operation_scope=operation_scope,
        file_io=layout.file_io,
        background_head_updates=not read_only,
    )


def _load_agent_transcript_store_snapshot(
    path: Path,
    *,
    retain_raw: bool = False,
    file_io: RootedFileIO | None = None,
) -> JsonlSnapshot[ConversationHeader, AgentTranscriptRecord]:
    if file_io is not None:
        with file_io.bind(path) as rooted:
            rooted.acquire_lock(exclusive=False, suffix=DURABLE_LOCKED_JOURNAL.lock_suffix)
            return load_agent_transcript_snapshot_with_index(
                path,
                strict_loader=lambda: load_jsonl(
                    path, record_codec=_RECORD_CODEC, header_codec=_HEADER_CODEC,
                    durability=replace(DURABLE_LOCKED_JOURNAL, locking=False),
                    load_policy=_READ_LOAD_POLICY, bound_file=rooted,
                ),
                header_codec=_HEADER_CODEC,
                record_codec=cast(ConversationJsonlRecordCodec, _RECORD_CODEC),
                lock_factory=lambda _path, _mode: nullcontext(),
                compatibility_token=_LOAD_INDEX_COMPATIBILITY_TOKEN,
                retain_raw=True, read_bytes=rooted.read_bytes,
                read_cache=lambda cache: rooted.sibling(cache.name).read_bytes(),
                write_cache=lambda cache, payload: rooted.sibling(cache.name).atomic_write(payload),
            )
    return load_agent_transcript_snapshot_with_index(
        path,
        strict_loader=lambda: agent_transcript_journal(path, file_io=file_io).load(),
        header_codec=_HEADER_CODEC,
        record_codec=cast(ConversationJsonlRecordCodec, _RECORD_CODEC),
        lock_factory=agent_transcript_file_lock,
        compatibility_token=_LOAD_INDEX_COMPATIBILITY_TOKEN,
        retain_raw=retain_raw,
    )


def _load_agent_transcript_readonly_snapshot(
    path: Path, *, file_io: RootedFileIO | None = None,
) -> JsonlSnapshot[ConversationHeader, AgentTranscriptRecord]:
    reader = _read_stable_regular_file if file_io is None else file_io.read_bytes
    def strict() -> JsonlSnapshot[ConversationHeader, AgentTranscriptRecord]:
        raw = reader(path).decode(DEFAULT_JSONL_FORMAT.encoding)
        return decode_jsonl(
            raw, target=path, record_codec=_RECORD_CODEC,
            header_codec=_HEADER_CODEC, load_policy=_READ_LOAD_POLICY,
        )

    return load_agent_transcript_snapshot_with_index(
        path, strict_loader=strict, header_codec=_HEADER_CODEC,
        record_codec=cast(ConversationJsonlRecordCodec, _RECORD_CODEC),
        lock_factory=lambda _path, _mode: nullcontext(),
        compatibility_token=_LOAD_INDEX_COMPATIBILITY_TOKEN,
        write_index=False, read_bytes=lambda: reader(path),
        read_cache=reader,
    )


def _agent_transcript_file_error(error: JournalFileError) -> AgentTranscriptFileError:
    code = {
        "empty_journal": "empty_session_file",
        "invalid_header_json": "invalid_session_header_json",
        "invalid_header_shape": "invalid_session_header",
        "invalid_envelope_type": "unsupported_session_format",
        "unsupported_conversation_format_version": "unsupported_session_format",
    }.get(error.code, error.code)
    message = {
        "empty_session_file": "Transcript file is empty",
        "invalid_session_header_json": "Transcript file header is not valid JSON",
        "missing_conversation_header": (
            "Transcript file must start with a conversation header"
        ),
        "invalid_session_header": "Transcript file header is invalid",
        "unsupported_session_format": "Transcript file format is not supported",
    }.get(code, "Transcript file is invalid")
    return AgentTranscriptFileError(message, path=error.path, code=code)


def _is_conversation_jsonl_candidate(path: Path, *, file_io: RootedFileIO | None = None) -> bool:
    """Exclude other JSONL families; malformed Conversation files stay visible."""

    if file_io is None and not _is_regular_file_no_follow(path):
        return False
    try:
        prefix = (file_io.read_prefix(path, _MAX_HEADER_BYTES) if file_io is not None
                  else _read_stable_regular_prefix(path, max_bytes=_MAX_HEADER_BYTES))
        line = next((line for line in prefix.splitlines() if line.strip()), b"")
        value = json.loads(line.decode(DEFAULT_JSONL_FORMAT.encoding))
    except Exception:
        return True
    return not isinstance(value, dict) or value.get("type") == "conversation"


def _is_regular_file_no_follow(path: Path) -> bool:
    try:
        return _status_is_regular_no_follow(path.lstat())
    except OSError:
        return False


def _is_directory_no_follow(path: Path) -> bool:
    try:
        status = path.lstat()
    except OSError:
        return False
    return stat_module.S_ISDIR(status.st_mode) and not (
        stat_module.S_ISLNK(status.st_mode)
        or bool(
            getattr(status, "st_file_attributes", 0)
            & getattr(stat_module, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        )
    )


def _absolute_path_preserving_leaf(path: str | Path) -> Path:
    absolute = Path(os.path.abspath(Path(path).expanduser()))
    return absolute.parent.resolve(strict=False) / absolute.name


def _read_stable_regular_file(
    path: Path,
    *,
    max_bytes: int | None = None,
    expected_source_fingerprint: str | None = None,
) -> bytes:
    before = path.lstat()
    fingerprint = file_status_fingerprint(before)
    if expected_source_fingerprint is not None and fingerprint != expected_source_fingerprint:
        raise OSError("transcript source identity changed before import")
    if not _status_is_regular_no_follow(before):
        raise OSError("transcript source must be a regular file")
    if max_bytes is not None and before.st_size > max_bytes:
        raise AgentTranscriptFileError(
            "Transcript file exceeds the selected read budget",
            path=path,
            code="session_file_too_large",
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    descriptor, parent_descriptor = _open_file_no_follow(path, flags=flags)
    read_error: BaseException | None = None
    try:
        opened = os.fstat(descriptor)
        if not _same_file_status(before, opened):
            raise OSError("transcript source identity changed")
        remaining = opened.st_size
        chunks: list[bytes] = []
        while remaining:
            chunk = os.read(descriptor, min(remaining, 1024 * 1024))
            if not chunk:
                raise OSError("transcript source was truncated while reading")
            chunks.append(chunk)
            remaining -= len(chunk)
        after = os.fstat(descriptor)
    except BaseException as exc:
        read_error = exc
        raise
    finally:
        _close_read_descriptors(descriptor, parent_descriptor, primary=read_error)
    current = path.lstat()
    if not _same_file_status(before, after) or not _same_file_status(before, current):
        raise OSError("transcript source changed while reading")
    return b"".join(chunks)


def _read_stable_regular_prefix(
    path: Path, *, max_bytes: int, expected_source_fingerprint: str | None = None,
) -> bytes:
    before = path.lstat()
    if (
        expected_source_fingerprint is not None
        and file_status_fingerprint(before) != expected_source_fingerprint
    ):
        raise OSError("transcript source changed before opening")
    if not _status_is_regular_no_follow(before):
        raise OSError("transcript source must be a regular file")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    descriptor, parent_descriptor = _open_file_no_follow(path, flags=flags)
    read_error: BaseException | None = None
    try:
        opened = os.fstat(descriptor)
        if not _same_file_status(before, opened):
            raise OSError("transcript source identity changed")
        chunks: list[bytes] = []
        consumed = 0
        while consumed < max_bytes:
            chunk = os.read(descriptor, min(4096, max_bytes - consumed))
            if not chunk:
                break
            chunks.append(chunk)
            consumed += len(chunk)
            content = b"".join(chunks)
            if _has_complete_nonblank_line(content):
                break
        content = b"".join(chunks)
        if (
            consumed == max_bytes
            and opened.st_size > consumed
            and not _has_complete_nonblank_line(content)
        ):
            raise OSError("transcript header exceeds the read limit")
        after = os.fstat(descriptor)
        current = path.lstat()
        if not _same_file_status(before, after) or not _same_file_status(
            before, current
        ):
            raise OSError("transcript source changed while reading")
        return content
    except BaseException as exc:
        read_error = exc
        raise
    finally:
        _close_read_descriptors(descriptor, parent_descriptor, primary=read_error)


def _close_read_descriptors(descriptor: int, parent_descriptor: int, *, primary: BaseException | None = None) -> None:
    """Attempt both closes once, preserving a pre-existing read exception."""
    errors: list[BaseException] = []
    for candidate in (descriptor, parent_descriptor):
        if candidate < 0:
            continue
        try:
            os.close(candidate)
        except BaseException as exc:
            errors.append(exc)
    if errors:
        if primary is not None:
            primary.add_note("transcript reader descriptor cleanup failed")
        else:
            if len(errors) > 1:
                errors[0].add_note("another transcript reader descriptor cleanup failed")
            raise errors[0]


def _has_complete_nonblank_line(content: bytes) -> bool:
    return any(
        line.strip() and line.endswith((b"\n", b"\r"))
        for line in content.splitlines(keepends=True)
    )


def _open_file_no_follow(path: Path, *, flags: int) -> tuple[int, int]:
    # A regular-file lstat can race a FIFO replacement before open.
    flags |= getattr(os, "O_NONBLOCK", 0)
    directory_flag = getattr(os, "O_DIRECTORY", 0)
    if os.name != "nt" and directory_flag:
        parent_flags = os.O_RDONLY | directory_flag
        parent_flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        parent = os.open(path.parent, parent_flags)
        try:
            return os.open(path.name, flags, dir_fd=parent), parent
        except BaseException as exc:
            _close_read_descriptors(-1, parent, primary=exc)
            raise
    return os.open(path, flags), -1


def _reject_json_constant(token: str) -> NoReturn:
    raise ValueError(f"invalid JSON constant {token!r}")


def _default_filename(key: ConversationKey) -> str:
    timestamp = (
        datetime.now(UTC)
        .isoformat()
        .replace("+00:00", "Z")
        .replace(":", "-")
        .replace(".", "-")
    )
    return f"{timestamp}_{key.conversation_id}.jsonl"


def _is_windows() -> bool:
    return os.name == "nt"


def _load_fcntl() -> Any:
    return importlib.import_module("fcntl")


def _load_msvcrt() -> Any:
    return importlib.import_module("msvcrt")


__all__ = [
    "AgentTranscriptFileError",
    "AgentTranscriptCandidateScan",
    "AgentTranscriptFileLayout",
    "FilenameForKey",
    "LockMode",
    "agent_transcript_file_lock",
    "agent_transcript_journal",
    "create_agent_transcript_file_store",
    "create_agent_transcript_repository",
    "decode_agent_transcript_bytes",
    "load_agent_transcript_file",
    "load_agent_transcript_repository",
    "load_agent_transcript_header",
    "write_agent_transcript_export",
]
