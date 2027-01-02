"""Coding SDK bindings for Work command verification and its original evidence."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harnesswork.integrations.verification import (
    StandaloneVerificationWork,
    VerificationExecutor,
    VerificationProfile,
)
from loushang.harnesswork.integrations.verification import (
    VerificationEvidence as _VerificationEvidence,
)

from ._work_evidence import EVIDENCE_CODEC

_OPERATION = "VerifyCodingCommand"
_PROFILE = VerificationProfile(
    operation=_OPERATION,
    domain="coding",
    output_kind="coding-sdk-output",
    output_source="coding-sdk:command-result",
    evidence_kind_prefix="coding-",
    evidence_source="coding-sdk:verification",
    wrong_run="run is not a Coding verification",
    invalid_document="invalid Coding verification document",
)
prepare_coding_verification_command = _PROFILE.prepare_command
prepare_coding_python_verification = _PROFILE.prepare_python_script
prepare_coding_repository_check = _PROFILE.prepare_repository_check


class CodingVerificationFailed(RuntimeError):
    """The command or its required evidence failed verification."""


@dataclass(frozen=True)
class VerificationEvidence(_VerificationEvidence):
    pass


class CodingVerificationExecutor(VerificationExecutor):
    """Coding's command and artifact identity over the shared executor."""

    _profile = _PROFILE
    _evidence = EVIDENCE_CODEC
    _failure = CodingVerificationFailed


class CodingVerificationWork(StandaloneVerificationWork, CodingVerificationExecutor):
    """Standalone convenience wrapper; shared compositions borrow only executor."""

    _operation_id_prefix = "coding-verification-"


inspect_verification = CodingVerificationExecutor.bind_inspection(VerificationEvidence)
