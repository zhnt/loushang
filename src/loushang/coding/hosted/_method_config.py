"""Immutable Coding Method selection backed by the shared Hosted contract."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.apphost.integrations._fixed_method import _HostedFixedMethodSelection
from loushang.coding.domain.app import CODING_METHOD_DOMAIN_PROFILE
from loushang.method.types import MethodDescriptor


@dataclass(frozen=True)
class CodingHostedMethodV1(_HostedFixedMethodSelection):
    """Trusted fixed selection with Coding domain turn preparation."""

    descriptor: MethodDescriptor
    max_steps: int = 16

    _method_profile = CODING_METHOD_DOMAIN_PROFILE
