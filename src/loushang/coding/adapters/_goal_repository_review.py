"""Coding requirements and coverage for the Repository Goal review."""

from loushang.harnesswork.goal.tasks import TrustedReviewRecord

REPOSITORY_REVIEW = TrustedReviewRecord(
    requirements=frozenset(f"RC-0{i}" for i in range(1, 7)),
    approval_coverage=frozenset({"RC-05", "RC-06"}),
)
