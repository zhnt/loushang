"""Work-to-child-round coordination over the existing Session owners.

The original MultiAgent runtime owns child identities, rounds and cleanup;
this integration retains only their admitted Work association and tasks.
Products supply value policies and the existing child factory.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from functools import partial
from types import SimpleNamespace
from typing import ClassVar

from loushang.harness.multiagent import (
    AgentPath,
    AgentRef,
    AgentTypeRegistry,
    AgentTypeSpec,
    ControlLimits,
    ForkTier,
    HostCaller,
    MultiAgentControl,
    MultiAgentError,
)
from loushang.harness.policy import PolicyEvaluator, PolicyEvaluatorChain
from loushang.harness.session.delegated_history import (
    delegated_message_digest,
    detach_delegated_message,
    require_strict_delegated_history,
)
from loushang.harness.session.model_selection import model_identity_data
from loushang.harness.session.multiagent import (
    SessionMultiAgentRuntime,
    SessionSubagentFactory,
    build_agent_context_plan,
)
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
from loushang.harness.transcript.writer_lease import TranscriptWriterError
from loushang.harnesswork import WorkCancellationOutcome
from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.goal.records import canonical, goal_work_report_fields, plain
from loushang.harnesswork.plan_projection import project_work_plan_runs

from .evidence import WorkEvidenceCodec
from .session_goal import publish_goal_report


@dataclass(frozen=True, slots=True)
class DelegatedContextHistory:
    """Build the same strict history proof for admission and cold replay."""

    mapper: str
    allowed_tools: tuple[str, ...]

    def build(self, *, session, blobs, choice, system_prompt, source_identity, watermark=None):
        plan, watermark = build_agent_context_plan(
            session=session,
            blobs=blobs,
            choice=choice,
            watermark=watermark,
            system_prompt=system_prompt,
            allowed_tools=self.allowed_tools,
            error_type=GoalError,
            detach_message=partial(detach_delegated_message, canonical=canonical),
        )
        return plan, self.material(
            session_id=session.session_id, source_identity=source_identity,
            choice=choice, plan=plan, watermark=watermark,
        )

    def material(self, *, session_id, source_identity, choice, plan, watermark):
        history = plan.history
        if (
            choice.mode == "inherit"
            and history.effective_tier.mode == "none"
            and not choice.allow_empty
        ):
            raise GoalError("inherited history is empty; fallback was not authorized")
        require_strict_delegated_history(
            history.messages,
            repair_error=lambda: GoalError("inherited history needs tool/message repair"),
        )
        return {
            "mapper": self.mapper,
            "source_session_id": session_id if watermark else None,
            "source_store_identity": source_identity if watermark else None,
            "watermark": watermark,
            "requested_tier": choice.tier.mode,
            "turns": choice.tier.turns,
            "effective_tier": history.effective_tier.mode,
            "allow_empty": choice.allow_empty,
            "messages_sha256": delegated_message_digest(history.messages, canonical=canonical),
            "diagnostics": [diagnostic.code for diagnostic in history.diagnostics],
        }


@dataclass(frozen=True, slots=True)
class DelegatedWorkEvidence:
    """Rejoin the original Work, history, and child round during replay."""

    history: DelegatedContextHistory
    choice_type: type
    evidence: WorkEvidenceCodec
    payload_key: str
    operation_kind: str
    phase: str
    report_role: str
    domain_report_role: str

    def decode_selection(self, batch, run, entries):
        """Validate the private recording extension before reporting source absence."""
        originals = [
            e for e in entries if e.entry_type == "operation" and e.run_id == run.run_id
        ]
        if len(originals) != 1:
            raise GoalError("original Work operation missing or ambiguous")
        operation = originals[0].payload
        selected = plain(batch.source.get(self.payload_key))
        delegated = operation.get("kind") == self.operation_kind
        if not delegated:
            if selected is not None or self.payload_key in operation.get("payload", {}):
                raise GoalError("delegated choice bound to another operation kind")
            return None
        if batch.source.get("phase") != self.phase or selected != plain(
            operation.get("payload", {}).get(self.payload_key)
        ):
            raise GoalError("delegated choice differs from original operation")
        if (
            not isinstance(selected, dict)
            or set(selected)
            != {
                "version",
                "mode",
                "reason",
                "selection_revision",
                "basis",
                "operation_id",
                "method_id",
                "plan_id",
                "step_id",
                "model",
                "tools",
                "history",
                "reuse",
            }
            or type(selected["version"]) is not int
            or selected["version"] != 1
            or not isinstance(selected["mode"], str)
        ):
            raise GoalError("unsupported delegated context schema")
        if (
            selected["operation_id"] != batch.operation_id
            or selected["basis"] != plain(batch.source.get("basis"))
            or selected["method_id"] != run.method_id
            or selected["plan_id"] != run.plan_id
            or selected["step_id"] != self.phase
            or selected["tools"] != list(self.history.allowed_tools)
            or type(selected["selection_revision"]) is not int
            or selected["selection_revision"] < 0
            or not isinstance(selected["model"], dict)
            or set(selected["model"]) != {"label", "value"}
            or not isinstance(selected["model"]["value"], str)
            or not selected["model"]["value"]
            or not isinstance(selected["model"]["label"], str)
        ):
            raise GoalError("delegated context identity mismatch")
        history = selected["history"]
        if (
            not isinstance(history, dict)
            or set(history)
            != {
                "mapper",
                "source_session_id",
                "source_store_identity",
                "watermark",
                "requested_tier",
                "turns",
                "effective_tier",
                "allow_empty",
                "messages_sha256",
                "diagnostics",
            }
            or history["mapper"] != self.history.mapper
            or not isinstance(history["requested_tier"], str)
            or not isinstance(history["effective_tier"], str)
            or history["effective_tier"] not in {"none", "all", "last"}
            or not isinstance(history["messages_sha256"], str)
            or len(history["messages_sha256"]) != 64
            or any(c not in "0123456789abcdef" for c in history["messages_sha256"])
            or not isinstance(history["diagnostics"], list)
            or any(not isinstance(d, str) for d in history["diagnostics"])
        ):
            raise GoalError("delegated history missing or unsupported")
        reuse = selected["reuse"]
        target = None
        if selected["mode"] == "reuse":
            if not isinstance(reuse, dict) or set(reuse) != {
                "ref",
                "session_id",
                "origin_operation_id",
                "prior_operation_id",
                "prior_round",
            }:
                raise GoalError("invalid reuse binding")
            target = _ref(reuse["ref"])
        elif reuse is not None:
            raise GoalError("new Session contains a reuse binding")
        choice = self.choice_type(
            selected["mode"],
            target=target,
            tier=ForkTier(history.get("requested_tier"), history.get("turns")),
            allow_empty=history.get("allow_empty"),
            reason=selected["reason"],
        )
        if choice.mode == "inherit" and (
            history.get("source_session_id") != run.session_id
            or not isinstance(history.get("source_store_identity"), str)
            or not history["source_store_identity"]
            or not isinstance(history.get("watermark"), str)
            or not history["watermark"]
        ):
            raise GoalError("inherited source identity mismatch")
        if history["effective_tier"] != choice.tier.mode and not (
            history["effective_tier"] == "none" and choice.allow_empty
        ):
            raise GoalError("inherited effective tier was not authorized")
        if choice.mode != "inherit" and any(
            history[key] is not None
            for key in ("source_session_id", "source_store_identity", "watermark")
        ):
            raise GoalError("fresh/reuse cannot declare inherited history")
        return selected, choice


    def observe(self, policy, batch, run, previous):
        entries = policy.log.query(operation_id=batch.operation_id)
        decoded = self.decode_selection(batch, run, entries)
        if decoded is None:
            return False
        selected, choice = decoded
        history, reuse, target = selected["history"], selected["reuse"], choice.target
        if choice.mode == "inherit":
            if policy.source_reader is None:
                raise GoalError("inherited source reader unavailable")
            records = tuple(policy.session.session_manager.get_branch(history["watermark"]))
            try:
                observed = policy.source_reader.read_sync([r.record_id for r in records])
            except TranscriptWriterError as error:
                raise GoalError("inherited source authority unavailable") from error
            if (
                observed.store_identity != history["source_store_identity"]
                or tuple(r.record for r in observed.records) != records
            ):
                raise GoalError("inherited source identity or records changed")
        # Same original projection/mapper at live use and detached reading. Child raw
        # Transcript is intentionally not a declared source.
        _, rebuilt = self.history.build(
            session=SimpleNamespace(
                session_id=policy.session.session_id,
                session_manager=policy.session.session_manager,
            ),
            blobs=policy.blobs,
            choice=choice,
            system_prompt="Validate history material only.",
            source_identity=history.get("source_store_identity"),
            watermark=history.get("watermark"),
        )
        if rebuilt != history:
            raise GoalError("inherited material no longer matches admitted history")
        if run.status != "completed":
            return True
        plans = project_work_plan_runs(entries)
        if (
            len(plans) != 1
            or plans[0].plan_id != run.plan_id
            or plans[0].method_id != run.method_id
            or plans[0].status != "completed"
            or len(plans[0].steps) != 1
        ):
            raise GoalError("delegated Method execution missing or ambiguous")
        step = plans[0].steps[0]
        if (
            step.step_id != self.phase
            or step.run_id != run.run_id
            or step.status != "completed"
            or run.current_step_id != self.phase
        ):
            raise GoalError("delegated Method step mismatch")
        reports = self.evidence.project_work_evidence(entries)
        for role in (self.report_role, self.domain_report_role):
            refs = [r for r in reports if r.role == role]
            if (
                len(refs) != 1
                or refs[0].run_id != run.run_id
                or refs[0].reported_step_id != self.phase
            ):
                raise GoalError("delegated evidence step missing or ambiguous")
        report = policy._report(batch, run, self.report_role)
        if set(report) != {
            "version",
            "operation_id",
            "run_id",
            "session_id",
            "context",
            "child_ref",
            "child_session_id",
            "origin_operation_id",
            "round_id",
            "terminal",
        } or (
            report["context"] != selected
            or report["session_id"] != run.session_id
            or report["terminal"] != "completed"
            or type(report["round_id"]) is not int
            or not isinstance(report["child_session_id"], str)
            or not report["child_session_id"]
            or report["child_session_id"] == run.session_id
        ):
            raise GoalError("delegated report identity mismatch")
        ref = _ref(report["child_ref"])
        if choice.mode == "reuse":
            prior = previous.get(reuse["prior_operation_id"])
            if prior is None or (
                prior["child_ref"] != report["child_ref"]
                or ref != target
                or prior["child_session_id"] != report["child_session_id"]
                or report["child_session_id"] != reuse["session_id"]
                or prior["origin_operation_id"] != report["origin_operation_id"]
                or report["origin_operation_id"] != reuse["origin_operation_id"]
                or type(reuse["prior_round"]) is not int
                or prior["round_id"] != reuse["prior_round"]
                or report["round_id"] != prior["round_id"] + 1
                or any(
                    p["child_ref"] == report["child_ref"]
                    and p["round_id"] >= report["round_id"]
                    for p in previous.values()
                )
            ):
                raise GoalError("reused child origin or round mismatch")
        elif (
            report["origin_operation_id"] != batch.operation_id
            or report["round_id"] != 1
            or any(
                p["child_ref"] == report["child_ref"]
                or p["child_session_id"] == report["child_session_id"]
                for p in previous.values()
            )
        ):
            raise GoalError("new child identity reused")
        previous[batch.operation_id] = report
        return True


def _ref(value):
    if not isinstance(value, dict) or set(value) != {"path", "incarnation"}:
        raise GoalError("invalid exact child reference")
    ref = AgentRef(AgentPath.parse(value["path"]), value["incarnation"])
    if ref.path == AgentPath.root():
        raise GoalError("parent cannot be a delegated child")
    return ref


@dataclass(frozen=True)
class DelegatedSessionChoice:
    mode: str
    target: AgentRef | None = None
    tier: ForkTier = field(default_factory=ForkTier.none)
    allow_empty: bool = False
    reason: str = "host_policy"

    def __post_init__(self):
        if not isinstance(self.mode, str) or self.mode not in {
            "reuse",
            "fresh",
            "inherit",
        }:
            raise GoalError("unsupported Goal Session choice")
        if not isinstance(self.tier, ForkTier) or type(self.allow_empty) is not bool:
            raise GoalError("invalid Goal history selection")
        if (
            not isinstance(self.reason, str)
            or not self.reason
            or len(self.reason) > 2048
        ):
            raise GoalError("invalid Goal context selection reason")
        if self.mode == "reuse":
            if not isinstance(self.target, AgentRef):
                raise GoalError("reuse requires an exact AgentRef")
        elif self.target is not None:
            raise GoalError("new Session must not name an existing child")
        if (self.mode == "inherit") != (self.tier.mode != "none"):
            raise GoalError("only inherit selects nonempty history tiers")
        if self.mode != "inherit" and self.allow_empty:
            raise GoalError("empty-history fallback applies only to inherit")


def require_delegated_execution_policy(
    choice: object, limits: object, *, choice_type: type[DelegatedSessionChoice],
) -> None:
    """Admit an exact product choice and the existing child control limits."""
    if choice is not None and not isinstance(choice, choice_type):
        raise GoalError("invalid Goal execution policy")
    if not isinstance(limits, ControlLimits):
        raise GoalError("invalid child control limits")


@dataclass(frozen=True)
class DelegatedSessionView:
    ref: AgentRef
    session_id: str
    status: str
    round_id: int
    origin_operation_id: str | None


def ref_data(ref):
    return {"path": str(ref.path), "incarnation": ref.incarnation}


class DelegatedChildRuntime:
    """Retain the child runtime, Session and its last admitted Work."""

    def __init__(self, sdk, policy, family, ref):
        self.sdk, self.policy, self.family, self.ref = sdk, policy, family, ref
        self.session = None
        self.origin = self.last_operation = None
        self.last_round = 0

    async def create_session(self, *, cwd):
        self.session = await self.sdk.create_session(cwd=cwd)
        self.family._validate_child_session(self.session)
        if self.family.model_data(self.session) != self.family.model:
            raise GoalError("child model differs from admitted parent model")
        return self.session

    async def dispose_session_runtime(self):
        await self.sdk.dispose_session_runtime()
        self.policy.step = None


class SessionGoalDelegation:
    """Associate the original family with one admitted delegated Work at a time.

    The Product supplies the child factory and child Session policy.
    Private policy attributes declare choice/view/Work
    types, history format, ref codec, tool/phase/worker vocabulary, operation
    and report role. The admitted profile supplies the prompt and tool policy.
    _work_type retains its real compatibility class. These hooks do not
    own Task, Transcript, Blob or round operations; those stay in this bridge
    and the original owners it calls.
    """

    _worker_type: ClassVar[str]
    _tools: ClassVar[tuple[str, ...]]
    _context_history: ClassVar[DelegatedContextHistory]
    _choice_type: ClassVar[type]
    _evidence_codec: ClassVar[WorkEvidenceCodec]
    _payload_key: ClassVar[str]
    _operation_kind: ClassVar[str]
    _phase: ClassVar[str]
    _report_role: ClassVar[str]

    @classmethod
    def _evidence_for_reports(cls, *, domain_report_role: str) -> DelegatedWorkEvidence:
        """Use the admitted family's recording contract for cold replay."""
        return DelegatedWorkEvidence(
            history=cls._context_history, choice_type=cls._choice_type,
            evidence=cls._evidence_codec, payload_key=cls._payload_key,
            operation_kind=cls._operation_kind, phase=cls._phase,
            report_role=cls._report_role, domain_report_role=domain_report_role,
        )

    _create_factory: ClassVar[Callable[..., SessionSubagentFactory]]

    def __init__(
        self,
        owner,
        profile,
        blobs,
        reader,
        source_identity,
        approval_resolver,
        additional_tool_policy=None,
    ):
        self.owner, self.profile = owner, profile
        self.session, self.work, self.allowance = owner._session, owner._work, owner._allowance
        self.blobs, self.reader, self.source_identity = blobs, reader, source_identity
        self.selection = profile.execution_policy.choice
        self.revision = 0
        self.gate = asyncio.Lock()
        self.children: dict[AgentRef, DelegatedChildRuntime] = {}
        self.last_ref = None
        self.active = None
        self.closing = False
        self.fenced = False
        self.cleanup_pending: set[AgentRef] = set()
        self.model = self.model_data(self.session)
        self._bind_child_family(
            limits=profile.execution_policy.limits,
            create_factory=partial(
                self._create_factory, session_dir=owner.data_root / "sessions",
                cwd=owner.workspace, approval_resolver=approval_resolver,
            ),
            additional_tool_policy=additional_tool_policy,
        )

    def _bind_child_family(
        self, *, limits: ControlLimits,
        create_factory: Callable[..., SessionSubagentFactory],
        additional_tool_policy: PolicyEvaluator | None,
    ) -> None:
        self.additional_tool_policy = additional_tool_policy
        self.control = MultiAgentControl(
            limits=limits,
            agent_types=AgentTypeRegistry(
                (
                    AgentTypeSpec(
                        self._worker_type, allowed_tools=self._tools, can_spawn=False,
                        maximum_children=limits.max_open_agents,
                    ),
                )
            ),
        )
        self.runtime = SessionMultiAgentRuntime(
            control=self.control,
            child_factory=create_factory(
                tool_registry=WorkspaceToolRegistry(),
                runtime_builder=self._build,
                default_model_provider=lambda: self.session.agent.model,
                selected_exact_tool_names=self._tools,
            ),
            root_input=None, notice_wake_policy="discard",
        )

    def _build(self, **kwargs):
        if self.active is None or self.active.cancelled:
            raise GoalError("child creation no longer admitted")
        policy = self._new_child_tool_policy()
        policy.step = self._phase
        admitted_policy = policy
        if self.additional_tool_policy is not None:
            admitted_policy = PolicyEvaluatorChain(
                (policy, self.additional_tool_policy), strategy="most_restrictive"
            )
        sdk = self._create_child_sdk(
            stream_fn=self.allowance.stream, tool_policy_evaluator=admitted_policy, **kwargs
        )
        ref = kwargs["delegated_execution_profile"].actor_ref
        child = DelegatedChildRuntime(sdk, policy, self, ref)
        self.children[ref] = child
        return child

    def _new_child_tool_policy(self):
        return self.profile.tool_policy(self.owner.workspace)

    @property
    def _context_prompt(self):
        return self.profile.system_prompt

    def _create_child_sdk(self, **kwargs):
        raise NotImplementedError

    def _validate_child_session(self, session) -> None:
        raise NotImplementedError

    @staticmethod
    def model_data(session):
        return asdict(model_identity_data(session.agent.model))

    def _available(self):
        if self.closing or self.fenced or self.cleanup_pending or self.allowance.fenced:
            raise GoalError("delegated Session family unavailable")
        if self.model_data(self.session) != self.model:
            raise GoalError("parent model changed")

    def _reusable(self, ref, expected=None):
        child = self.children.get(ref)
        record = self.control.registry.get(ref)
        if child is None or child.session is None or record is None:
            raise GoalError("reuse target unavailable")
        run = (
            self.work.get_run_for_operation(child.last_operation)
            if child.last_operation
            else None
        )
        if (
            record.status != "completed"
            or record.round_id != child.last_round
            or child.session.pending_message_count
            or child.session.is_streaming
            or run is None
            or run.status != "completed"
            or self.model_data(child.session) != self.model
            or (expected is not None and expected != self._binding(child))
        ):
            raise GoalError("reuse target not idle with a confirmed handoff")
        return child

    def views(self):
        return tuple(
            self._view_type(
                ref,
                child.session.session_id if child.session else "",
                record.status,
                record.round_id,
                child.origin,
            )
            for ref, child in self.children.items()
            if (record := self.control.registry.get(ref)) is not None
        )

    def select(self, choice):
        self._available()
        if self.active is not None or self.gate.locked():
            raise GoalError("delegated execution busy")
        if choice is not None and not isinstance(choice, self._choice_type):
            raise GoalError("invalid Session choice")
        self.selection = choice
        self.revision += 1

    def prepare(self, basis, operation, spec, turn):
        self._available()
        if self.active is not None:
            raise GoalError("delegated execution busy")
        choice = self.selection
        if choice is None:
            choice = (
                self._choice_type("reuse", target=self.last_ref)
                if self.last_ref
                else self._choice_type("fresh")
            )
        child = self._reusable(choice.target) if choice.mode == "reuse" else None
        if choice.mode != "reuse":
            self._check_creation()
        plan, history = self._build_context(choice)
        frozen = self._freeze(basis, operation, spec, turn, choice, history, child)
        # Operation and Goal intent retain independent immutable snapshots.
        operation = replace(
            operation,
            kind=self._operation_kind,
            payload={**operation.payload, self._payload_key: plain(frozen)},
        )
        return (
            operation,
            self._work_type(self, choice, plan, plain(frozen), turn.text),
            frozen,
        )

    def _binding(self, child):
        return {
            "ref": self._ref_data(child.ref),
            "session_id": child.session.session_id,
            "origin_operation_id": child.origin,
            "prior_operation_id": child.last_operation,
            "prior_round": child.last_round,
        }

    def _freeze(self, basis, operation, spec, turn, choice, history, child):
        return {
            "version": 1,
            "mode": choice.mode,
            "reason": choice.reason,
            "selection_revision": self.revision,
            "basis": basis.identity,
            "operation_id": operation.operation_id,
            "method_id": spec.method_id,
            "plan_id": spec.plan_id,
            "step_id": turn.step_id,
            "model": self.model,
            "tools": list(self._tools),
            "history": history,
            "reuse": self._binding(child) if child else None,
        }

    def _check_creation(self):
        self.control.check_spawn(
            caller=HostCaller(),
            parent_path=self.control.root_ref.path,
            agent_type=self._worker_type,
        )

    def confirm(self, value):
        try:
            self._available()
            if self.active is not None or value["selection_revision"] != self.revision:
                return False
            if value["mode"] == "reuse":
                child = next(
                    c
                    for c in self.children.values()
                    if self._ref_data(c.ref) == value["reuse"]["ref"]
                )
                self._reusable(child.ref, value["reuse"])
            else:
                self._check_creation()
            return True
        except (ValueError, KeyError, StopIteration, MultiAgentError):
            return False

    async def release(self, ref):
        async with self.gate:
            if self.active is not None or self.closing:
                raise GoalError("delegated execution busy")
            record = self.control.registry.get(ref)
            if ref not in self.children:
                raise GoalError("unknown exact child identity")
            if record is None:
                # The original shielded close may have finished after its caller
                # was cancelled. Registry retirement is the authority for that.
                self.cleanup_pending.discard(ref)
                if self.last_ref == ref:
                    self.last_ref = None
                return
            if record.status == "running":
                raise GoalError("cannot release an active child")
            self.cleanup_pending.add(ref)
            result = await self.runtime.close_agent(
                caller=HostCaller(), target=ref.path
            )
            if result.dispose_errors:
                self.cleanup_pending.add(ref)
                raise GoalError("child cleanup pending")
            self.cleanup_pending.discard(ref)
            if self.last_ref == ref:
                self.last_ref = None

    async def close(self):
        self.closing = True
        await self.runtime.dispose()

    def _build_context(self, choice, watermark=None):
        return self._context_history.build(
            session=self.session, blobs=self.blobs, choice=choice, watermark=watermark,
            system_prompt=self._context_prompt, source_identity=self.source_identity,
        )

    def _publish_report(self, context, report, session_id):
        publish_goal_report(
            self.blobs, context, report, role=self._report_role, session_id=session_id,
            evidence=self._evidence_codec, write_blob=self._report_writer,
        )


class DelegatedSessionWork:
    def __init__(self, family, choice, plan, frozen, prompt):
        self.family, self.choice, self.plan = family, choice, plan
        self.frozen, self.prompt = frozen, prompt
        self.cancelled = False
        self.task = self.creation = None
        self.ref = None
        self.round = None

    async def execute(self, operation, context):
        async with self.family.gate:
            if self.cancelled:
                raise GoalError("delegated Work cancelled before dispatch")
            if self.task is not None:
                raise GoalError("duplicate delegated dispatch")
            self.task = asyncio.create_task(self._execute(operation, context))
        await asyncio.shield(self.task)

    async def _execute(self, operation, context):
        family = self.family
        allowance = family.allowance
        child = None
        entered = False
        try:
            async with family.gate:
                if self.cancelled or not family.confirm(self.frozen):
                    raise GoalError("delegated admission changed")
                if (
                    plain(operation.payload.get(family._payload_key)) != self.frozen
                    or context.step_id != family._phase
                ):
                    raise GoalError("delegated operation mismatch")
                family.active = self
                allowance.enter(operation.operation_id, family._phase)
                entered = True
            if self.choice.mode == "inherit":
                manager = family.session.session_manager
                watermark = self.frozen["history"]["watermark"]
                records = tuple(manager.get_branch(watermark))
                source = await family.reader.read([r.record_id for r in records])
                if (
                    source.store_identity != family.source_identity
                    or tuple(r.record for r in source.records) != records
                ):
                    raise GoalError("inherited source changed or unavailable")
                plan, material = family._build_context(self.choice, watermark)
                if material != self.frozen["history"]:
                    raise GoalError("inherited context changed")
                self.plan = plan
            async with family.gate:
                if self.cancelled:
                    raise GoalError("delegated Work cancelled before delivery")
                if self.choice.mode == "reuse":
                    child = family._reusable(self.choice.target, self.frozen["reuse"])
                    child.policy.step = family._phase
                    self.ref = child.ref
                    receipt = await family.runtime.send_message(
                        caller=HostCaller(),
                        target=self.ref.path,
                        text=self.prompt,
                    )
                    self.round = receipt.round_id
                    if (
                        not receipt.triggered_new_round
                        or receipt.recipient_ref != self.ref
                        or self.round != child.last_round + 1
                    ):
                        raise GoalError(
                            "child delivery did not start the admitted round"
                        )
                else:
                    self.creation = asyncio.create_task(
                        family.runtime.spawn_child(
                            caller=HostCaller(),
                            parent_path=family.control.root_ref.path,
                            name=operation.operation_id,
                            agent_type=family._worker_type,
                            initial_prompt=self.prompt,
                            context_plan=self.plan,
                        )
                    )
            if self.creation is not None:
                record = await asyncio.shield(self.creation)
                self.ref, self.round = record.ref, record.round_id
                child = family.children[self.ref]
                child.origin = operation.operation_id
            completion = await family.runtime.await_completion(
                caller=HostCaller(), target=self.ref.path
            )
            if (
                self.cancelled
                and completion.sender_ref == self.ref
                and completion.round_id == self.round
            ):
                # The domain cancellation port has stopped this exact child
                # round. Report interruption rather than a business failure;
                # identity mismatches and real cleanup errors remain failures.
                raise asyncio.CancelledError
            if (
                self.cancelled
                or completion.sender_ref != self.ref
                or completion.round_id != self.round
                or completion.terminal.status != "completed"
                or allowance.failed
            ):
                raise GoalError("child round did not complete successfully")
            family._publish_report(
                context,
                {
                    **goal_work_report_fields(operation.operation_id, context.run_id),
                    "session_id": operation.session_id,
                    "context": self.frozen,
                    "child_ref": family._ref_data(self.ref),
                    "child_session_id": child.session.session_id,
                    "origin_operation_id": child.origin,
                    "round_id": self.round,
                    "terminal": completion.terminal.status,
                },
                operation.session_id,
            )
            child.last_operation, child.last_round = operation.operation_id, self.round
            family.last_ref = self.ref
        except BaseException:
            # Settle the real round before releasing permissions/allowance. The
            # shared creation owner retains partially created resources on error.
            if self.ref is not None:
                try:
                    await family.runtime.interrupt_agent(
                        caller=HostCaller(), target=self.ref.path
                    )
                except BaseException:
                    family.fenced = allowance.fenced = True
            elif self.creation is not None and not self.creation.cancelled():
                error = self.creation.exception() if self.creation.done() else None
                if getattr(error, "owner", None) is not None:
                    family.cleanup_pending.add(error.ref)
            raise
        finally:
            if child is not None:
                try:
                    await child.session.wait_for_idle()
                except BaseException:
                    family.fenced = allowance.fenced = True
                    raise
                child.policy.step = None
            if entered:
                allowance.leave(operation.operation_id)
            if family.active is self:
                family.active = None

    async def cancel_and_wait(self, operation, context):
        family = self.family
        try:
            async with family.gate:
                self.cancelled = True
                creation = self.creation
                if creation is not None and not creation.done():
                    creation.cancel()
            if creation is not None:
                try:
                    record = await asyncio.shield(creation)
                    self.ref, self.round = record.ref, record.round_id
                except asyncio.CancelledError:
                    if not creation.done():
                        raise
                except BaseException as error:
                    if getattr(error, "owner", None) is not None:
                        raise
            if self.ref is not None:
                await family.runtime.interrupt_agent(
                    caller=HostCaller(), target=self.ref.path
                )
            if self.task is not None:
                try:
                    await asyncio.shield(self.task)
                except (GoalError, asyncio.CancelledError):
                    if not self.task.done():
                        raise
            if family.fenced or family.allowance.fenced:
                raise GoalError("delegated cancellation cleanup unresolved")
            return WorkCancellationOutcome.settled()
        except BaseException as error:
            family.fenced = True
            return WorkCancellationOutcome.failed(str(error))
