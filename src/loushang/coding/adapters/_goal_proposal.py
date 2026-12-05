"""Private calculator planning schema, never an execution or acceptance authority."""

from __future__ import annotations

import json as json
from collections.abc import Collection
from dataclasses import dataclass

from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.goal.proposal import (
    PlanningAction,
    PlanningProposal,
    PlanningProposalDecoder,
    canonical_action_targets,
)
from loushang.harnesswork.goal.records import canonical

POLICY_ID = "coding-calculator-model-planning/v1"
TARGETS = frozenset({"subtraction", "clamp"})
REQUIREMENT_IDS = frozenset({"R-SUB", "R-CLAMP", "R-FILES"})
_FOCUS_SCOPE = (TARGETS, "unknown or empty inspection/check targets", None)
_NO_SCOPE: tuple[Collection[str], str, int | None] = ((), "verify_all/stop do not take targets", 0)
_ACTION_SCOPES: dict[str, tuple[Collection[str], str, int | None]] = {
    "inspect": _FOCUS_SCOPE,
    "check": _FOCUS_SCOPE,
    "repair": (("calculator",), "repair requires whole-calculator scope", 1),
}
EXPECTED_EVIDENCE = {
    "inspect": frozenset({"goal_inspection_report"}),
    "check": frozenset({"report", "validation"}),
    "repair": frozenset({"method_execution"}),
    "verify_all": frozenset({"report", "validation"}),
    "stop": frozenset(),
}
LIMITS = {
    "work_intents": 20,
    "planning_intents": 10,
    "invalid_proposals": 3,
    "no_progress": 2,
    "planning_calls": 1,
    "repair_calls": 12,
    "provider_attempts": 3,
}


class ProposalRejected(GoalError):
    """A model candidate cannot be consumed; its text is still retained evidence."""


@dataclass(frozen=True)
class Action(PlanningAction):

    @classmethod
    def parse(cls, name: object, targets: object) -> Action:
        name = _text(name)
        if name not in EXPECTED_EVIDENCE:
            raise ProposalRejected("unknown planning action")
        scope = _ACTION_SCOPES.get(name, _NO_SCOPE)
        return cls(name, canonical_action_targets(_strings(targets), *scope, rejection=ProposalRejected))

    @property
    def required_requirements(self) -> frozenset[str]:
        if self.name in {"repair", "verify_all"}:
            return REQUIREMENT_IDS
        return frozenset(
            "R-SUB" if target == "subtraction" else "R-CLAMP" for target in self.targets
        )

    @property
    def effect(self) -> tuple[str, tuple[str, ...]]:
        """Comparison only: check focus and verification role aren't new execution."""
        if self.name in {"check", "verify_all"}:
            return "check_all", ()
        return super().effect


@dataclass(frozen=True)
class Proposal(PlanningProposal[Action]):
    action: Action
    remaining_route: tuple[Action, ...]


_DECODER = PlanningProposalDecoder(ProposalRejected, Proposal)


def _text(value: object, *, empty: bool = False) -> str:
    return _DECODER.text(value, empty=empty)


def _strings(value: object) -> tuple[str, ...]:
    return _DECODER.strings(value)


def parse_proposal(
    raw: bytes,
    *,
    known_evidence: Collection[str],
    action_type=Action,
    requirement_ids=REQUIREMENT_IDS,
    expected_evidence=EXPECTED_EVIDENCE,
) -> Proposal:
    """Decode only model-owned fields. Identity and authority come from the owner."""
    return _DECODER.decode(
        raw, known_evidence=known_evidence, action_type=action_type,
        requirement_ids=requirement_ids, expected_evidence=expected_evidence,
    )


def planning_instructions() -> str:
    """Describe choices, never prescribe the order of implementation actions."""
    return (
        "Choose the next action and a revisable remaining route from current evidence. "
        "Do not change the goal, tests, Method, permissions or limits. "
        "Return exactly one JSON object, no fences or commentary. Keys: next_action, "
        "targets, requirement_ids, rationale, expected_evidence, remaining_route, "
        "change_reason, evidence_refs. remaining_route is 1-6 objects with action and "
        "targets, beginning with the selected action; its tail is not authorized. "
        "rationale and change_reason are strings (each <=2048 UTF-8 bytes); "
        "other fields except next_action are arrays. evidence_refs must use supplied "
        "evidence IDs. Explain route changes using newly observed facts. "
        "inspect/check take nonempty targets from subtraction/clamp. check always "
        "runs all fixed tests and reveals the full result; targets are focus labels. "
        "repair targets must be [calculator], requires a current failing check or "
        "verify_all report, and runs the fixed Method over the whole calculator. "
        "verify_all/stop take []; stop explains its reason in rationale. "
        "repair/verify_all must cover R-SUB,R-CLAMP,R-FILES; inspect/check cover "
        "R-SUB for subtraction and R-CLAMP for clamp. Model claims never complete "
        "the Goal. expected_evidence must match this action table: "
        + canonical({key: sorted(value) for key, value in EXPECTED_EVIDENCE.items()})
        + ". method_execution means the original Work/Method execution facts, "
        "not a new artifact or proof that tests pass. Response limit: 16 KiB."
    )
