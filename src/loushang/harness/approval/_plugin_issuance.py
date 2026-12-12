"""Record a Product-approved Plugin subject with its original journal owner."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from typing import ClassVar, Protocol, Self

from loushang.harness.approval.plugin_activation import (
    ContributionActivationApprovalSubject,
    PluginActivationApprovalSubject,
    PluginActivationDecisionJournal,
    PluginActivationDecisionRecordV1,
    PluginActivationDecisionSnapshotV1,
)
from loushang.harness.approval.plugin_execution import (
    PluginApprovalAuthorizationV1,
    PluginApprovalDecisionRecordV1,
    PluginExecutionDecisionJournal,
)
from loushang.harness.resources.plugins.selection import (
    PluginExecutionApprovalSubject,
    PluginInstanceRevisionRef,
)


@dataclass(frozen=True, slots=True)
class PluginApprovalWindow:
    """Time and explicit authority supplied by the issuer after Product admission."""

    issued_at: int
    ttl_ms: int
    authorization: Callable[[], PluginApprovalAuthorizationV1]

    @staticmethod
    def read_session_clock(clock: Callable[[], int], *, label: str) -> int:
        """Read one Session approval timestamp before touching either journal."""
        value = clock()
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{label} Plugin clock must return an integer")
        if value < 0:
            raise ValueError(f"{label} Plugin time cannot be negative")
        return value

    def issue_definition(
        self,
        journal: PluginExecutionDecisionJournal,
        subject: PluginExecutionApprovalSubject,
        *,
        revocation_epoch: int,
    ) -> PluginApprovalDecisionRecordV1:
        return journal.issue_current_execution_approval(
            subject,
            authorization=self.authorization(),
            revocation_epoch=revocation_epoch,
            issued_at_unix_ms=self.issued_at,
            expires_at_unix_ms=self.issued_at + self.ttl_ms,
        )

    def issue_activation(
        self,
        journal: PluginActivationDecisionJournal,
        subject: PluginActivationApprovalSubject,
        *,
        observed: PluginActivationDecisionSnapshotV1 | None = None,
    ) -> PluginActivationDecisionRecordV1:
        return journal.issue_activation_decision(
            subject,
            disposition="approved",
            authorization=self.authorization(),
            issued_at_unix_ms=self.issued_at,
            expires_at_unix_ms=self.issued_at + self.ttl_ms,
            expected_journal_revision=(
                journal.snapshot() if observed is None else observed
            ).journal_revision,
        )

    def reuse_or_issue_activation(
        self,
        journal: PluginActivationDecisionJournal,
        subject: PluginActivationApprovalSubject,
    ) -> PluginActivationDecisionRecordV1:
        snapshot = journal.snapshot()
        for decision in snapshot.decisions:
            if (
                decision.subject_digest == subject.digest
                and decision.disposition == "approved"
                and decision.consumption_state == "AVAILABLE"
                and self.issued_at < decision.expires_at_unix_ms
            ):
                return decision
        return self.issue_activation(journal, subject, observed=snapshot)


def bind_selected_approval_instances(
    selected: frozenset[str],
    instance_revision_refs: Mapping[str, PluginInstanceRevisionRef],
    *,
    bound: Mapping[str, PluginInstanceRevisionRef] | None,
    label: str,
    error_prefix: str,
    reject: Callable[[str, str], RuntimeError],
) -> dict[str, PluginInstanceRevisionRef] | None:
    """Capture the issuer's permitted instances. Return None for an exact rebind."""
    if not selected:
        raise reject(
            f"{label} approval has no selected managed instance.",
            f"{error_prefix}_approval_selection_empty",
        )
    refs = {
        plugin_id: instance_revision_refs[plugin_id]
        for plugin_id in selected
        if plugin_id in instance_revision_refs
    }
    if frozenset(refs) != selected:
        raise reject(
            f"{label} approval lacks an exact managed instance.",
            f"{error_prefix}_approval_instance_missing",
        )
    if bound is None:
        return refs
    if dict(bound) != refs:
        raise reject(
            f"{label} approval instance changed after binding.",
            f"{error_prefix}_approval_instance_changed",
        )
    return None


class _CapabilityApprovalFacts(Protocol):
    @property
    def capability_id(self) -> str: ...
    @property
    def owner_id(self) -> str: ...
    @property
    def facets(self) -> tuple[str, ...]: ...
    @property
    def authority_ceiling(self) -> frozenset[str]: ...


class _CapabilityApprovalSpec(Protocol):
    @property
    def capability(self) -> _CapabilityApprovalFacts: ...
    @property
    def provider_id(self) -> str: ...
    @property
    def provider_contribution_id(self) -> str: ...
    @property
    def provider_owner_policy_revision(self) -> str: ...
    @property
    def requested_authorities(self) -> tuple[str, ...]: ...


@dataclass(frozen=True, slots=True)
class SessionCapabilityApprovalIssuer:
    """Bind selected instances and issue exact approvals for admitted Product policy."""

    clock: Callable[[], int] = field(repr=False, compare=False)
    plugin_ids: frozenset[str]
    instance_revision_refs: Mapping[str, PluginInstanceRevisionRef] | None = field(
        default=None, repr=False, compare=False,
    )
    approval_source: str = field(kw_only=True)
    product_policy_revision: str = field(kw_only=True)
    source_trust_policy_revision: str = field(kw_only=True)

    _specs: ClassVar[Mapping[str, _CapabilityApprovalSpec]]
    _product_id: ClassVar[str]
    _source_trust_class: ClassVar[str]
    _definition_entrypoint: ClassVar[str]
    _allowed_authority_ceiling: ClassVar[tuple[str, ...]]
    _label: ClassVar[str]
    _error_prefix: ClassVar[str]
    _ttl_ms: ClassVar[int]
    _actor_id: ClassVar[str]
    _make_error: ClassVar[Callable[[str, str], RuntimeError]]

    @staticmethod
    def require_issuer_ports(owner: object, *, label: str) -> None:
        """Require the two issuer ports before admitting a composition request."""
        if not all(callable(getattr(owner, name, None)) for name in (
            "approve_definition", "approve_activation",
        )):
            raise TypeError(f"{label} requires an Approval owner")

    @classmethod
    def for_selection(
        cls,
        *,
        clock: Callable[[], int],
        plugin_ids: frozenset[str],
        approval_source: str,
        product_policy_revision: str,
        source_trust_policy_revision: str,
    ) -> Self:
        """Admit the selected approval inputs before issuing any decisions."""
        if not callable(clock):
            raise TypeError(f"{cls._label} Plugin Approval clock is invalid")
        if not plugin_ids or not plugin_ids.issubset(cls._specs):
            raise ValueError(f"{cls._label} Plugin selection is invalid")
        for value, label in (
            (approval_source, "Plugin Approval source"),
            (product_policy_revision, "Product policy revision"),
            (source_trust_policy_revision, "Source trust policy revision"),
        ):
            if not isinstance(value, str) or not value:
                raise ValueError(f"{cls._label} {label} is invalid")
        return cls(
            clock=clock, plugin_ids=plugin_ids, approval_source=approval_source,
            product_policy_revision=product_policy_revision,
            source_trust_policy_revision=source_trust_policy_revision,
        )

    def _authorization(self) -> PluginApprovalAuthorizationV1:
        return PluginApprovalAuthorizationV1.direct(
            actor_id=self._actor_id, source=self.approval_source,
        )

    @classmethod
    def initial_recovery(
        cls, issuer: object, *, default_source: str,
    ) -> tuple[PluginApprovalAuthorizationV1, frozenset[str]] | None:
        """Recover only the original selected issuer and default authorization source."""
        if not isinstance(issuer, cls) or issuer.approval_source != default_source:
            return None
        return (
            PluginApprovalAuthorizationV1.direct(actor_id=cls._actor_id, source=default_source),
            issuer.plugin_ids,
        )

    def _reject(self, message: str, code: str) -> RuntimeError:
        return type(self)._make_error(message, code)

    def bind_selected_instances(
        self,
        *,
        selected_plugin_ids: frozenset[str],
        instance_revision_refs: Mapping[str, PluginInstanceRevisionRef],
    ) -> Self:
        selected_refs = bind_selected_approval_instances(
            selected_plugin_ids & self.plugin_ids,
            instance_revision_refs,
            bound=self.instance_revision_refs,
            label=self._label,
            error_prefix=self._error_prefix,
            reject=self._reject,
        )
        if selected_refs is None:
            return self
        return replace(self, plugin_ids=frozenset(selected_refs), instance_revision_refs=selected_refs)

    def _matches_context(
        self,
        subject: PluginExecutionApprovalSubject | ContributionActivationApprovalSubject,
    ) -> bool:
        revision = subject.instance_revision_ref
        return (
            subject.product_id == self._product_id
            and subject.scope_id.startswith("session:")
            and subject.scope_id != "session:"
            and subject.source_trust_class == self._source_trust_class
            and subject.source_trust_policy_revision == self.source_trust_policy_revision
            and revision.plugin_id == subject.plugin_id
            and revision.revision >= 1
            and (
                self.instance_revision_refs is None
                or revision == self.instance_revision_refs.get(subject.plugin_id)
            )
        )

    def _approval_window(self) -> PluginApprovalWindow:
        return PluginApprovalWindow(
            PluginApprovalWindow.read_session_clock(self.clock, label=self._label),
            self._ttl_ms, self._authorization,
        )

    def approve_definition(
        self,
        *,
        journal: PluginExecutionDecisionJournal,
        subject: PluginExecutionApprovalSubject,
    ) -> PluginApprovalDecisionRecordV1:
        spec = self._specs.get(subject.plugin_id)
        if (
            spec is None
            or subject.plugin_id not in self.plugin_ids
            or subject.policy_revision != self.product_policy_revision
            or subject.entrypoint != self._definition_entrypoint
            or subject.requested_authorities != spec.requested_authorities
            or subject.allowed_authority_ceiling != self._allowed_authority_ceiling
            or not self._matches_context(subject)
        ):
            raise self._reject(
                f"{self._label} Definition Subject is outside Product policy.",
                f"{self._error_prefix}_definition_subject_rejected",
            )
        return self._approval_window().issue_definition(journal, subject, revocation_epoch=0)

    def approve_activation(
        self,
        *,
        journal: PluginActivationDecisionJournal,
        subject: ContributionActivationApprovalSubject,
    ) -> PluginActivationDecisionRecordV1:
        spec = self._specs.get(subject.plugin_id)
        if (
            spec is None
            or subject.plugin_id not in self.plugin_ids
            or subject.capability_id != spec.capability.capability_id
            or subject.owner_id != spec.capability.owner_id
            or subject.provider_id != spec.provider_id
            or subject.contribution_id != spec.provider_contribution_id
            or subject.product_policy_revision != self.product_policy_revision
            or subject.owner_policy_revision != spec.provider_owner_policy_revision
            or subject.revocation_epoch != 0
            or subject.effective_facets != tuple(sorted(spec.capability.facets))
            or subject.effective_authorities != tuple(sorted(spec.capability.authority_ceiling))
            or subject.execution_model != "in_process"
            or not self._matches_context(subject)
        ):
            raise self._reject(
                f"{self._label} Activation Subject is outside Product policy.",
                f"{self._error_prefix}_activation_subject_rejected",
            )
        return self._approval_window().issue_activation(journal, subject)
