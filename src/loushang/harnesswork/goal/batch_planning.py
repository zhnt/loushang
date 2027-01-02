"""Existing Goal batch selection over injected domain and source contracts.

No Session calls, action schema, model loop, Method implementation or storage
owner belongs here. The original controller still admits and executes Work.
"""
from __future__ import annotations

import hashlib
from dataclasses import replace

from loushang.harnesswork.run_projection import project_work_runs

from .contracts import GoalFacts, PolicyStop
from .records import GoalError, canonical, plain


class BatchPlanningPolicy:
    """Cooperative policy mixin; the configured domain owns the borrowed ports.

    The subclass supplies limits/rejection_error/parser; planning_context and
    bind_planned_action; source read/decode/verify ports; and the original
    _observations/_planning/history hooks and prepared bindings. The following
    domain confirmation method in the existing MRO must still run exactly once.
    """

    rejection_error: type[ValueError]

    @staticmethod
    def _goal_batches(basis, facts):
        return (batch for batch in facts.batches if batch.goal_id == basis.goal.id)

    def _observation_runs(self, basis, facts):
        for batch in self._goal_batches(basis, facts):
            yield batch, self._run(batch, facts), None

    def _planning_call_failure(self, batch, run):
        return None

    def _validate_observed_proposal(self, batch, proposal, evidence):
        pass

    def _observed_work(self, basis, batch, run, evidence, knowledge, context):
        raise NotImplementedError

    def _project_observations(self, basis, facts):
        """Project original Work in order and apply the domain's progress rules."""
        evidence, routes, rejections = [], [], []
        planning = invalid = stalled = 0
        knowledge = {}
        for batch, run, context in self._observation_runs(basis, facts):
            phase = batch.source.get("phase")
            planning += phase == "planning"
            if run is None:
                continue
            if phase == "planning":
                if run.status == "cancelled":
                    continue
                failure = self._planning_call_failure(batch, run)
                if failure is not None:
                    evidence.append({
                        "id": batch.operation_id,
                        "phase": "planning_call_failure",
                        "revision": batch.revision,
                        "epoch": batch.epoch,
                        "error_code": failure,
                    })
                    continue
                try:
                    proposal = self._proposal(batch, run)
                    self._validate_observed_proposal(batch, proposal, evidence)
                    routes.append(
                        {"proposal_id": batch.operation_id, "proposal": proposal.data()}
                    )
                except self.rejection_error as error:
                    invalid += 1
                    rejections.append(
                        {"proposal_id": batch.operation_id, "reason": str(error)}
                    )
                continue
            item, progress = self._observed_work(
                basis, batch, run, evidence, knowledge, context
            )
            if item is not None:
                invalid = 0
                evidence.append(item)
                if progress is not None:
                    stalled = 0 if progress else stalled + 1
        return evidence, routes, rejections, planning, invalid, stalled

    @staticmethod
    def _implementation_observation(batch, run):
        return {
            "id": batch.operation_id,
            "phase": batch.source.get("phase"),
            "status": run.status,
            "revision": batch.revision,
            "epoch": batch.epoch,
            "action": plain(batch.source.get("action")),
        }

    def _project_repository_work(
        self, batch, run, knowledge, context, *, read_verification, require_review,
    ):
        """Read the original Work reports and project repository phase progress."""
        phase = batch.source.get("phase")
        item = self._implementation_observation(batch, run)
        if phase in {"check", "verification"}:
            result = read_verification(batch, run)
            item["result"] = result
            key = canonical(
                {
                    "inventory": result["inventory"],
                    "check": result["check"],
                    "failures": [r["failed"] for r in result["results"]],
                }
            )
            progress = key not in knowledge
        elif phase in {"inspect", "repair"}:
            if context and run.status != "completed":
                item["result"] = {
                    "status": "partial",
                    "reason": "delegated_work_not_completed",
                }
                return item, False
            result = self._report(batch, run, "repository_report")
            if result["before"] != plain(batch.source["inventory"]):
                raise GoalError("repository execution input mismatch")
            item["result"] = result
            key = canonical({"inventory": result["after"], "phase": phase})
            progress = (
                result["before"] != result["after"]
                if phase == "repair"
                else key not in knowledge
            )
        elif phase == "review":
            if run.status != "completed":
                raise GoalError("review Work did not complete")
            result, record = self._report_with_record(batch, run, "repository_review")
            value = result["review"]
            require_review(value)
            item["result"] = value
            item["report_ref"] = {
                "run_id": record.run_id,
                "sequence": record.sequence,
                "event_id": record.event_id,
                "blob": record.blob.manifest_entry(),
            }
            key = canonical(
                {
                    "review_findings": value["findings"],
                    "inventory": value["identity"]["inventory"],
                }
            )
            progress = value["decision"] == "rejected" and key not in knowledge
        else:
            raise GoalError("unknown repository Work phase")
        knowledge[key] = True
        return item, progress

    def trace(self, basis, facts):
        """One read-only projection for live and detached original records."""
        if facts.busy or facts.unresolved:
            return {"status": "unknown", "reason": "work_busy_or_unresolved"}
        try:
            evidence, routes, rejections, count, invalid, stalled = self._observations(
                basis, facts
            )
            batches = []
            for batch in self._goal_batches(basis, facts):
                run = self._run(batch, facts)
                batches.append(
                    {
                        "operation_id": batch.operation_id,
                        "run_id": run.run_id if run else None,
                        "phase": batch.source.get("phase"),
                        "proposal_id": batch.source.get("proposal_id"),
                        "intent_sequence": batch.intent_sequence,
                        "admission": "not_submitted"
                        if batch.not_submitted
                        else "admitted",
                        "work_status": run.status if run else None,
                    }
                )
            for route in routes:
                batch = next(
                    b for b in facts.batches if b.operation_id == route["proposal_id"]
                )
                report = self._report(
                    batch, self._run(batch, facts), "goal_planning_report"
                )
                route["input_ref"] = plain(batch.source["input_ref"])
                route["response_ref"] = report["response_ref"]
                route["response_proof"] = report["response_proof"]
                route["consumed_by"] = [
                    item["operation_id"]
                    for item in batches
                    if item["proposal_id"] == route["proposal_id"]
                ]
            return {
                "status": "known",
                "evidence": evidence,
                "routes": routes,
                "batches": batches,
                "rejections": rejections,
                "planning_intents": count,
                "consecutive_invalid": invalid,
                "consecutive_no_progress": stalled,
            }
        except (ValueError, OSError, KeyError) as error:
            return {"status": "unknown", "reason": str(error)}

    def _run(self, batch, facts):
        found = [run for run in facts.runs if run.operation_id == batch.operation_id]
        if batch.not_submitted:
            if found:
                raise GoalError("not_submitted contradicts Work")
            return None
        if len(found) != 1:
            raise GoalError("planning Work association unknown")
        run = found[0]
        if (
            run.session_id != self.planning_session_id()
            or batch.run_receipt not in {None, run.run_id}
            or run.status not in {"completed", "failed", "cancelled"}
        ):
            raise GoalError("planning Work identity or outcome unresolved")
        return run

    def _report(self, batch, run, role):
        return self._report_with_record(batch, run, role)[0]

    def _report_with_record(self, batch, run, role):
        reports = self.planning_report_records(batch.operation_id, role)
        if len(reports) != 1 or reports[0].run_id != run.run_id:
            raise GoalError(f"{role}: required original evidence missing or ambiguous")
        value = self.decode_planning_document(self.read_planning_blob(reports[0].blob))
        if (
            not isinstance(value, dict)
            or type(value.get("version")) is not int
            or value["version"] != 1
            or value.get("operation_id") != batch.operation_id
            or value.get("run_id") != run.run_id
        ):
            raise GoalError("planning report identity/version mismatch")
        return value, reports[0]

    def _proposal(self, batch, run):
        report = self._report(batch, run, "goal_planning_report")
        if report.get("session_id") != self.planning_session_id() or report.get(
            "input_ref"
        ) != plain(batch.source.get("input_ref")):
            raise GoalError("planning input identity mismatch")
        if report.get("rejection") is not None:
            raise self.rejection_error(str(report["rejection"]))
        if run.status != "completed":
            raise GoalError("noncompleted planning Work cannot supply a proposal")
        content = self.read_planning_blob(batch.source["input_ref"])
        if hashlib.sha256(content).hexdigest() != batch.source["input_sha256"]:
            raise GoalError("planning input digest mismatch")
        inputs = self.decode_planning_document(content)
        raw = self.read_planning_blob(report["response_ref"])
        try:
            self.verify_planning_reply(batch, report, content, raw)
            proposal = self.parse_proposal(
                raw, known_evidence=[item["id"] for item in inputs["evidence"]]
            )
        except (ValueError, OSError, KeyError) as error:
            raise GoalError(
                "original planning response evidence unavailable or inconsistent"
            ) from error
        if proposal.data() != report["proposal"]:
            raise GoalError("planning parsed candidate mismatch")
        return proposal

    async def prepare(self, basis, work_facts):
        self.prepared.clear()
        if self.planning_input_pending():
            return PolicyStop("pending_input")
        try:
            snapshot, context = self.planning_context(basis)
            evidence, routes, rejections, count, invalid, stalled = self._observations(
                basis, work_facts
            )
            if invalid >= self.limits["invalid_proposals"]:
                return PolicyStop("planning_invalid_limit")
            if stalled >= self.limits["no_progress"]:
                return PolicyStop("planning_no_progress_limit")
            batches = list(self._goal_batches(basis, work_facts))
            latest = batches[-1] if batches else None
            if (
                latest is not None
                and latest.source.get("phase") == "planning"
                and not latest.not_submitted
                and latest.revision == basis.goal.revision
                and latest.epoch == basis.goal.epoch
                and plain(latest.source["inventory"]) == snapshot
            ):
                run = self._run(latest, work_facts)
                if run.status == "completed":
                    try:
                        proposal = self._proposal(latest, run)
                        candidate = self.bind_planned_action(
                            basis, proposal, snapshot, context, evidence
                        )
                        if isinstance(candidate, PolicyStop):
                            return candidate
                        return replace(
                            candidate,
                            source={
                                **candidate.source,
                                "proposal_id": latest.operation_id,
                                "planning_basis": latest.source["basis"],
                                "action": proposal.action.data(),
                                "parent_proposal_id": next(
                                    (
                                        b.source["proposal_id"]
                                        for b in reversed(batches)
                                        if "proposal_id" in b.source
                                        and not b.not_submitted
                                    ),
                                    None,
                                ),
                            },
                        )
                    except self.rejection_error as error:
                        # Final semantic rejection is retained in the next input.
                        if not any(
                            item["proposal_id"] == latest.operation_id
                            for item in rejections
                        ):
                            invalid += 1
                            rejections.append(
                                {
                                    "proposal_id": latest.operation_id,
                                    "reason": str(error),
                                }
                            )
                        if invalid >= self.limits["invalid_proposals"]:
                            return PolicyStop("planning_invalid_limit")
            if count >= self.limits["planning_intents"]:
                return PolicyStop("planning_intent_limit")
            return self._planning(basis, snapshot, evidence, routes, rejections)
        except (ValueError, OSError, KeyError) as error:
            return PolicyStop(f"planning_evidence_or_contract:{error}")

    def _planning_remaining(self, basis, batches):
        return {
            "work_intents_including_this_planning": basis.goal.limit - len(batches),
            "planning_intents_including_this_planning": self.limits["planning_intents"]
            - sum(b.source.get("phase") == "planning" for b in batches),
        }

    def confirm_candidate(self, candidate):
        if not super().confirm_candidate(candidate):
            return False
        history = self.history()
        if candidate.basis.goal != history.goal(candidate.basis.goal.id):
            return False
        proposal_id = candidate.source.get("proposal_id")
        if proposal_id is not None:
            original = [b for b in history.batches if b.operation_id == proposal_id]
            if len(original) != 1:
                return False
            batch = original[0]
            if (
                batch.not_submitted
                or batch.revision != candidate.basis.goal.revision
                or batch.epoch != candidate.basis.goal.epoch
            ):
                return False
            try:
                facts = GoalFacts(
                    history.batches, tuple(project_work_runs(self.log.query()))
                )
                proposal = self._proposal(batch, self._run(batch, facts))
                if proposal.action.data() != plain(candidate.source.get("action")):
                    return False
            except (ValueError, OSError, KeyError):
                return False
            if any(
                b.source.get("proposal_id") == proposal_id
                and b.operation_id != candidate.operation.operation_id
                for b in history.batches
            ):
                return False
        if history.sequence == candidate.basis.sequence:
            return not any(
                b.source.get("proposal_id") == candidate.source.get("proposal_id")
                for b in history.batches
                if candidate.source.get("proposal_id") is not None
            )
        if history.sequence != candidate.basis.sequence + 1 or not history.batches:
            return False
        own = history.batches[-1]
        return (
            own.operation_id == candidate.operation.operation_id
            and own.intent_sequence == history.sequence
            and own.source == candidate.source
            and history.records[-1].data.get("basis") == candidate.basis.identity
        )
