"""Numbered receipt names; owners keep IO, codecs, phase validation and locks."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Protocol, TypeVar


class _RevisionedRecord(Protocol):
    @property
    def revision(self) -> int: ...


_RecordT = TypeVar("_RecordT", bound=_RevisionedRecord)


def read_numbered_records(
    names: Iterable[str],
    *,
    prefix: str,
    max_records: int,
    label: str,
    read_record: Callable[[int], bytes | None],
    decode_record: Callable[[bytes], _RecordT],
    validate_record: Callable[[bytes, _RecordT], None] | None = None,
    record_changed: str = "revision changed",
    invalid_revision: str = "is invalid",
    invalid_sequence: str = "event sequence is invalid",
    missing_record: str = "event disappeared",
) -> tuple[tuple[_RecordT, ...], int | None]:
    """Read published records in order, leaving any stage for its writer."""
    pattern = re.compile(rf"{re.escape(prefix)}([0-9]{{8}})\.json(\.stage)?\Z")
    published: set[int] = set()
    staged: set[int] = set()
    for name in names:
        if not name.startswith(prefix):
            continue
        match = pattern.fullmatch(name)
        if match is None:
            raise ValueError(f"{label} member is unexpected")
        revision = int(match.group(1))
        if revision < 1:
            raise ValueError(f"{label} revision {invalid_revision}")
        (staged if match.group(2) else published).add(revision)
    if (
        len(published) > max_records
        or len(staged) > 1
        or published != set(range(1, len(published) + 1))
        or (staged and staged != {len(published) + 1})
    ):
        raise ValueError(f"{label} {invalid_sequence}")
    records: list[_RecordT] = []
    for revision in range(1, len(published) + 1):
        raw = read_record(revision)
        if raw is None:
            raise ValueError(f"{label} {missing_record}")
        record = decode_record(raw)
        if record.revision != revision:
            raise ValueError(f"{label} {record_changed}")
        if validate_record is not None:
            validate_record(raw, record)
        records.append(record)
    return tuple(records), next(iter(staged), None)
