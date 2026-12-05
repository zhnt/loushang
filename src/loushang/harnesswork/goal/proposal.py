"""The version-one model proposal shared by live Goal planning and historical replay."""

from __future__ import annotations

import json
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import Generic, TypeVar

from loushang.foundation.json import _unique_json_object_hook

_ProposalT = TypeVar("_ProposalT")

PLANNING_PROPOSAL_V1_FIELDS = {
    "next_action",
    "targets",
    "requirement_ids",
    "rationale",
    "expected_evidence",
    "remaining_route",
    "change_reason",
    "evidence_refs",
}


@dataclass(frozen=True)
class PlanningAction:
    name: str
    targets: tuple[str, ...]

    @property
    def effect(self) -> tuple[str, tuple[str, ...]]:
        return self.name, self.targets

    def data(self) -> dict[str, object]:
        return {"action": self.name, "targets": list(self.targets)}


_ActionT = TypeVar("_ActionT", bound=PlanningAction)


@dataclass(frozen=True)
class PlanningProposal(Generic[_ActionT]):
    """Validated model choice carried by the live and replayed Goal report."""

    action: _ActionT
    requirement_ids: tuple[str, ...]
    rationale: str
    expected_evidence: tuple[str, ...]
    remaining_route: tuple[_ActionT, ...]
    change_reason: str
    evidence_refs: tuple[str, ...]

    def data(self) -> dict[str, object]:
        return planning_proposal_document(self)


class PlanningProposalDecoder(Generic[_ProposalT]):
    """Decode bounded model-owned fields using the profile's action and evidence contracts."""

    def __init__(self, rejection: type[ValueError], build: Callable[..., _ProposalT]) -> None:
        self.rejection = rejection
        self.build = build
        self.object_pairs = _unique_json_object_hook(
            lambda: "duplicate proposal key", error_type=rejection,
        )

    def reject_constant(self, value: str) -> None:
        raise self.rejection("nonfinite proposal value")

    def text(self, value: object, *, empty: bool = False) -> str:
        if type(value) is not str:
            raise self.rejection("expected proposal string")
        try:
            size = len(value.encode("utf-8"))
        except UnicodeError as error:
            raise self.rejection("invalid proposal Unicode") from error
        if size > 2048 or (not empty and not value.strip()):
            raise self.rejection("proposal string empty or too long")
        return value

    def strings(self, value: object) -> tuple[str, ...]:
        if not isinstance(value, list):
            raise self.rejection("expected proposal string array")
        result = tuple(self.text(item) for item in value)
        if len(result) != len(set(result)):
            raise self.rejection("duplicate proposal array entry")
        return result

    def action_targets(
        self, targets: tuple[str, ...], allowed: Collection[str], error: str,
        exact_count: int | None = None,
    ) -> tuple[str, ...]:
        """Validate a decoded target scope and return its canonical order."""
        if (
            bool(targets) != bool(allowed)
            or not set(targets).issubset(allowed)
            or (exact_count is not None and len(targets) != exact_count)
        ):
            raise self.rejection(error)
        return tuple(sorted(targets))

    def decode(
        self, raw: bytes, *, known_evidence: Collection[str], action_type,
        requirement_ids: set[str] | frozenset[str], expected_evidence: Mapping[str, Collection[str]],
    ) -> _ProposalT:
        if not raw or len(raw) > 16 * 1024:
            raise self.rejection("proposal exceeds response limit or is empty")
        try:
            value = json.loads(
                raw.decode("utf-8"), object_pairs_hook=self.object_pairs, parse_constant=self.reject_constant
            )
        except (ValueError, UnicodeError, RecursionError) as error:
            raise self.rejection("invalid single JSON proposal") from error
        if not isinstance(value, dict) or set(value) != PLANNING_PROPOSAL_V1_FIELDS:
            raise self.rejection("proposal fields do not match v1")
        action = action_type.parse(value["next_action"], value["targets"])
        requirements = self.strings(value["requirement_ids"])
        if not set(
            requirements
        ) <= requirement_ids or not action.required_requirements <= set(requirements):
            raise self.rejection("requirements do not cover action scope")
        expected = self.strings(value["expected_evidence"])
        # Templates fix evidence expectations; a model cannot create a new proof kind.
        if set(expected) != expected_evidence[action.name]:
            raise self.rejection("expected evidence does not match action contract")
        route = value["remaining_route"]
        if not isinstance(route, list) or not 1 <= len(route) <= 6:
            raise self.rejection("route must contain one to six actions")
        actions = []
        for entry in route:
            if not isinstance(entry, dict) or set(entry) != {"action", "targets"}:
                raise self.rejection("invalid route entry")
            actions.append(action_type.parse(entry["action"], entry["targets"]))
        if actions[0] != action:
            raise self.rejection("route does not begin with selected action")
        refs = self.strings(value["evidence_refs"])
        if not set(refs) <= set(known_evidence):
            raise self.rejection("proposal cites unknown evidence")
        return self.build(
            action,
            requirements,
            self.text(value["rationale"]),
            expected,
            tuple(actions),
            self.text(value["change_reason"], empty=True),
            refs,
        )


def planning_proposal_document(proposal) -> dict[str, object]:
    return {
        "next_action": proposal.action.name,
        "targets": list(proposal.action.targets),
        "requirement_ids": list(proposal.requirement_ids),
        "rationale": proposal.rationale,
        "expected_evidence": list(proposal.expected_evidence),
        "remaining_route": [item.data() for item in proposal.remaining_route],
        "change_reason": proposal.change_reason,
        "evidence_refs": list(proposal.evidence_refs),
    }
