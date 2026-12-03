"""Immutable Coding Method selection backed by the shared Hosted contract."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from loushang.apphost.integrations._fixed_method import (
    _FrozenMethodLoader,
    _HostedFixedMethodSelection,
)
from loushang.coding.domain.app import CodingDomainApp
from loushang.harnesswork.integrations.session import PreparedSessionWorkTurn
from loushang.method import MethodDomainRequest, MethodPolicy
from loushang.method.types import MethodDescriptor


@dataclass(frozen=True)
class CodingHostedMethodV1(_HostedFixedMethodSelection):
    """Trusted fixed selection with Coding domain turn preparation."""

    descriptor: MethodDescriptor
    max_steps: int = 16

    def _prepare_product_turns(self, text: str, cwd: Path) -> Sequence[PreparedSessionWorkTurn]:
        prepared = CodingDomainApp(
            method_loader=_FrozenMethodLoader(self.descriptor),
        ).prepare_turns(
            MethodDomainRequest(text, cwd, method_policy=MethodPolicy.explicit(self.descriptor.id)),
        )
        return cast(Sequence[PreparedSessionWorkTurn], prepared)
