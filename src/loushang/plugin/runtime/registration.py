"""Diagnostic registration identity and the provider-facing collector port."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal, Protocol, TypeVar

from loushang.plugin.runtime._validation import _require_nonempty

RegistrationOwnerKind = Literal[
    "product",
    "oem",
    "extension",
    "capability",
    "session",
    "runtime",
]
_OWNER_KINDS = frozenset(
    {"product", "oem", "extension", "capability", "session", "runtime"}
)


@dataclass(frozen=True)
class RegistrationOwner:
    """Stable, pre-redacted diagnostic owner identity for one runtime generation."""

    owner_kind: RegistrationOwnerKind
    owner_id: str
    runtime_id: str
    generation: int

    def __post_init__(self) -> None:
        if self.owner_kind not in _OWNER_KINDS:
            raise ValueError(f"unsupported registration owner kind: {self.owner_kind}")
        _require_nonempty(self.owner_id, name="registration owner id")
        _require_nonempty(self.runtime_id, name="registration runtime id")
        if isinstance(self.generation, bool) or not isinstance(self.generation, int):
            raise TypeError("registration owner generation must be an integer")
        if self.generation < 0:
            raise ValueError("registration owner generation must not be negative")


class LeaseView(Protocol):
    @property
    def owner(self) -> RegistrationOwner: ...


LeaseT = TypeVar("LeaseT", bound=LeaseView)


class CapabilityRegistrationCollector(ABC):
    """The host binds this port to a single registration scope."""

    @property
    @abstractmethod
    def owner(self) -> RegistrationOwner: ...

    @abstractmethod
    def add(self, lease: LeaseT) -> LeaseT: ...
