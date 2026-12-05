"""Helpers for immutable dataclass records with deployed field annotations."""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import TYPE_CHECKING, TypeVar, cast, dataclass_transform

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

RecordT = TypeVar("RecordT")


@dataclass_transform(frozen_default=True, field_specifiers=(field,))
def compatibility_record(record_type: type[RecordT]) -> type[RecordT]:
    """Keep historical class-local field annotations when using a shared schema."""
    record = dataclass(frozen=True, slots=True)(record_type)
    record_fields = fields(cast("type[DataclassInstance]", record))
    annotations = {field.name: field.type for field in record_fields}
    annotations.update(record.__annotations__)
    record.__annotations__ = annotations
    return record
