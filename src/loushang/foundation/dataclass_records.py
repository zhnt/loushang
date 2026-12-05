"""Helpers for immutable dataclass records with deployed field annotations."""

from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from typing import TypeVar, dataclass_transform

RecordT = TypeVar("RecordT")


@dataclass_transform(frozen_default=True, field_specifiers=(field,))
def compatibility_record(record_type: type[RecordT]) -> type[RecordT]:
    """Keep historical class-local field annotations when using a shared schema."""
    record = dataclass(frozen=True, slots=True)(record_type)
    assert is_dataclass(record)
    annotations = {field.name: field.type for field in fields(record)}
    annotations.update(record.__annotations__)
    record.__annotations__ = annotations
    return record
