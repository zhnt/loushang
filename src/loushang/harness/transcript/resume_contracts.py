"""Public Resume contract types for Product integrations.

These are the stable, inert historical intent and lookup types that a Product
runtime consumes when coordinating resume. Re-exporting them here avoids
coupling Product code to private ``_coding_*`` compatibility-anchor modules;
the underlying type identities and pickle paths remain unchanged.
"""

from __future__ import annotations

from loushang.harness.transcript._coding_resume_attempt import (
    CodingActivationAttemptV1,
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
    CodingResumeEffectOwnerV1,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
    CodingResumeInputLookupResultV1,
)
from loushang.harness.transcript._coding_resume_projection import (
    project_coding_activation_attempt_path_v2,
)

__all__ = [
    "CodingActivationAttemptV1",
    "CodingActivationAttemptV2",
    "CodingResumeEffectOwnerV1",
    "CodingResumeInputLookupQueryV1",
    "CodingResumeInputLookupResultV1",
    "CodingResumeRecoveryRequired",
    "project_coding_activation_attempt_path_v2",
]
