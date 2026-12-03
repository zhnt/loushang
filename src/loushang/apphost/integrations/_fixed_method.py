"""Fixed Hosted Method selection and Work ownership on one original Session."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import fields, is_dataclass, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any

from loushang.appserver.method_work import method_identifier
from loushang.harnesswork.integrations.session import (
    PreparedSessionWorkTurn,
    SessionWorkTurn,
    project_prepared_session_work_turns,
)
from loushang.method import MethodLoader
from loushang.method.types import MethodApplicability, MethodDescriptor


def _freeze_descriptor(value: Any) -> Any:
    if type(value) in (MethodDescriptor, MethodApplicability):
        return replace(
            value, **{field.name: _freeze_descriptor(getattr(value, field.name)) for field in fields(value)},
        )
    if is_dataclass(value):
        raise ValueError("unsupported Method data class")
    if isinstance(value, Mapping):
        if any(type(key) is not str for key in value):
            raise ValueError("Method mappings require string keys")
        return MappingProxyType({key: _freeze_descriptor(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_descriptor(item) for item in value)
    if value is None or type(value) in (str, int, bool, float):
        return value
    raise ValueError("Method configuration must be data")


def _descriptor_document(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _descriptor_document(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, Mapping):
        return {key: _descriptor_document(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_descriptor_document(item) for item in value]
    return value


class _FrozenMethodLoader(MethodLoader):
    def __init__(self, descriptor: MethodDescriptor) -> None:
        self._descriptor = descriptor

    def discover_methods(self, cwd: str | Path) -> list[MethodDescriptor]:
        return [self._descriptor]


class _HostedFixedMethodSelection:
    """Verify a fixed descriptor and its projected plan before accepting Work."""

    __slots__ = ()
    descriptor: MethodDescriptor
    max_steps: int

    def __post_init__(self) -> None:
        if type(self.descriptor) is not MethodDescriptor:
            raise TypeError("hosted Method requires a descriptor")
        if type(self.max_steps) is not int or not 1 <= self.max_steps <= 64:
            raise ValueError("invalid hosted Method step limit")
        object.__setattr__(self, "descriptor", _freeze_descriptor(self.descriptor))
        metadata = self.descriptor.metadata
        frontmatter = metadata.get("frontmatter", {})
        if metadata.get("approval_gates") or (
            isinstance(frontmatter, Mapping) and frontmatter.get("approval_gates")
        ):
            raise ValueError("hosted Method does not implement approval gates")
        method_identifier(self.descriptor.id)
        self.prepare("validate fixed Method", Path.cwd())
        self.digest  # Validate the complete frozen input, including finite JSON numbers.

    @property
    def digest(self) -> str:
        body = json.dumps(
            _descriptor_document(self.descriptor), sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
        return hashlib.sha256(body.encode()).hexdigest()

    def _prepare_product_turns(self, text: str, cwd: Path) -> Sequence[PreparedSessionWorkTurn]:
        raise NotImplementedError

    def prepare(self, text: str, cwd: Path) -> tuple[SessionWorkTurn, ...]:
        turns = project_prepared_session_work_turns(
            self._prepare_product_turns(text, cwd), images=None, follow_up_messages=(),
        )
        if not turns or len(turns) > self.max_steps:
            raise ValueError("unsupported Method step count")
        seen: set[str] = set()
        for turn in turns:
            for identifier in (turn.method_id, turn.plan_id, turn.step_id):
                method_identifier(identifier)  # type: ignore[arg-type]
            assert turn.step_id is not None
            if turn.step_id in seen or turn.planned_constraint or turn.audit_policy:
                raise ValueError("unsupported Method contract")
            seen.add(turn.step_id)
        return turns

