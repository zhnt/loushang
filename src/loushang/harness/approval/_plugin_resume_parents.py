"""Native Plugin Resume parent coordination over the original two journals."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from hashlib import sha256
from pathlib import Path
from typing import ClassVar, Protocol, TypedDict, TypeVar

from loushang.harness.approval.plugin_activation import (
    PluginActivationDecisionJournal,
    PluginActivationJournalError,
)
from loushang.harness.approval.plugin_execution import (
    PluginExecutionDecisionJournal,
    PluginExecutionJournalError,
)
from loushang.harness.resources.packages._private_directory import (
    prepare_product_approval_state_root,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.resume_effects import (
    PLUGIN_ACTIVATION_RESUME_EFFECT_OWNER_ID,
    PLUGIN_ACTIVATION_RESUME_PHASES,
    PLUGIN_EXECUTION_RESUME_EFFECT_OWNER_ID,
    PLUGIN_EXECUTION_RESUME_PHASES,
    PLUGIN_RESUME_EFFECT_OWNER_IDS,
    ResumeEffectParentContextV1,
    _ResumeEffectOwnerFields,
    bind_native_plugin_resume_parents,
    require_exact_native_resume_effect_owners,
)
from loushang.harness.sdk_surface import _restore_identity

PLUGIN_DEFINITION_DECISIONS_FILENAME = "definition-decisions.jsonl"
PLUGIN_ACTIVATION_DECISIONS_FILENAME = "activation-decisions.jsonl"

_OwnerT = TypeVar("_OwnerT", bound=_ResumeEffectOwnerFields)


class _JournalOptions(TypedDict, total=False):
    clock: Callable[[], int]
    required_writer_capabilities: frozenset[str]


def coding_session_plugin_state_relative_path(session_id: str) -> Path:
    """Return the historical Product Plugin location without creating it."""
    state_id = sha256(
        b"loushang.coding-capability-plugin-state/v1\0" + session_id.encode("utf-8")
    ).hexdigest()
    return Path("plugin-state", "coding-capability-plugins", state_id)


def prepare_coding_product_approval_state_root(state_root: Path) -> Path:
    """Prepare the canonical native approval root on this host platform."""

    return prepare_product_approval_state_root(
        state_root, label="Coding Product approval state",
        windows_leaf="product-private", max_windows_missing=8,
    )


class _SessionDirectory(Protocol):
    def get_session_dir(self) -> Path: ...


def _coding_capability_plugin_state_root(
    session_manager: _SessionDirectory, *, session_id: str,
) -> Path:
    """Locate the original Session Plugin scope without opening its journals."""
    relative_path = coding_session_plugin_state_relative_path(session_id)
    return session_manager.get_session_dir() / relative_path


def prepare_coding_session_plugin_state_root(
    session_manager: _SessionDirectory, session_id: str,
) -> Path:
    """Prepare the native approval directory for the original Session."""
    return prepare_coding_product_approval_state_root(
        _coding_capability_plugin_state_root(session_manager, session_id=session_id)
    )


_restore_identity(
    _coding_capability_plugin_state_root, __name__, "loushang.coding.composition.bootstrap", set(),
)

_legacy_layout_module = "loushang.coding._product_capability_plugin_composition"
_legacy_layout_seen: set[int] = set()
for _layout_function in (
    coding_session_plugin_state_relative_path,
    prepare_coding_product_approval_state_root,
):
    _restore_identity(_layout_function, __name__, _legacy_layout_module, _legacy_layout_seen)


def plugin_resume_journals(
    session_id: str,
    state_root: Path,
    *,
    clock: Callable[[], int] | None = None,
    require_resume_context: bool = False,
) -> tuple[
    PluginExecutionDecisionJournal, PluginActivationDecisionJournal
]:
    """Bind both original journals under one Session state root."""
    scope_id = f"session:{session_id}"
    definition_options: _JournalOptions = {}
    activation_options: _JournalOptions = {}
    if clock is not None:
        definition_options["clock"] = activation_options["clock"] = clock
    if require_resume_context:
        definition_options["required_writer_capabilities"] = frozenset(
            {"harness.plugin-execution.resume-context/v1"}
        )
        activation_options["required_writer_capabilities"] = frozenset(
            {"harness.plugin-activation.resume-context/v1"}
        )
    return (
        PluginExecutionDecisionJournal(
            state_root / PLUGIN_DEFINITION_DECISIONS_FILENAME,
            scope_kind="workspace",
            scope_id=scope_id,
            **definition_options,
        ),
        PluginActivationDecisionJournal(
            state_root / PLUGIN_ACTIVATION_DECISIONS_FILENAME,
            scope_id=scope_id,
            **activation_options,
        ),
    )


def plugin_resume_effect_owners(
    *,
    session_id: str,
    state_root: Path,
    product_id: str,
    label: str,
    owner_type: Callable[[str, str, str, tuple[str, ...]], _OwnerT],
) -> tuple[_OwnerT, ...]:
    """Freeze the two original journal obligations without reading their state."""
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError(f"{label} owner Session id is invalid")
    if not isinstance(state_root, Path) or not state_root.is_absolute():
        raise ValueError(f"{label} owner state root is invalid")
    definition, activation = plugin_resume_journals(session_id, state_root)
    owners = (
        owner_type(
            PLUGIN_EXECUTION_RESUME_EFFECT_OWNER_ID,
            definition.resume_parent_scope_digest(product_id=product_id),
            definition.resume_parent_contract_digest,
            PLUGIN_EXECUTION_RESUME_PHASES,
        ),
        owner_type(
            PLUGIN_ACTIVATION_RESUME_EFFECT_OWNER_ID,
            activation.resume_parent_scope_digest(product_id=product_id),
            activation.resume_parent_contract_digest,
            PLUGIN_ACTIVATION_RESUME_PHASES,
        ),
    )
    return tuple(sorted(owners, key=lambda owner: owner.identity))


class _PluginResumeIntent(Protocol[_OwnerT]):
    @property
    def session_id(self) -> str: ...
    @property
    def effect_classes(self) -> tuple[str, ...]: ...
    @property
    def effect_owners(self) -> tuple[_OwnerT, ...]: ...
    def parent_context(self, owner: _OwnerT) -> ResumeEffectParentContextV1: ...


def require_absent_plugin_resume_effects(
    attempt: _PluginResumeIntent[_OwnerT], receipt: Mapping[str, object],
    *,
    expected_set_id: str,
    capability_plugin_ids: frozenset[str],
    allowed_owner_ids: frozenset[str],
    unsupported: Callable[[], Exception],
    unsettled: Callable[[], Exception],
) -> None:
    require_exact_native_resume_effect_owners(
        attempt.effect_owners, effect_classes=attempt.effect_classes,
        expected_owner_ids=allowed_owner_ids, unsupported=unsupported,
    )
    require_receipt_without_plugin_effects(
        receipt, expected_set_id=expected_set_id, capability_plugin_ids=capability_plugin_ids,
        unsettled=unsettled,
    )


def require_receipt_without_plugin_effects(
    receipt: Mapping[str, object],
    *,
    expected_set_id: str,
    capability_plugin_ids: frozenset[str],
    unsettled: Callable[[], Exception],
) -> None:
    revisions = receipt.get("selectedRevisions")
    if receipt.get("setId") != expected_set_id or not isinstance(revisions, list):
        raise unsettled()
    for raw in revisions:
        if not isinstance(raw, Mapping) or raw.get("pluginId") in capability_plugin_ids:
            raise unsettled()


class _PluginResumeParentMethods:
    """No state: operate on the caller's existing immutable parent pair.

    The Product supplies its state root and diagnostic values. Only the
    original journals persist membership or grant authority.
    """

    __slots__ = ()
    _resume_parent_label: ClassVar[str]
    _resume_parent_product_id: ClassVar[str]

    definition: ResumeEffectParentContextV1
    activation: ResumeEffectParentContextV1

    def __post_init__(self) -> None:
        definition, activation = self.definition, self.activation
        label = self._resume_parent_label
        if (
            type(definition) is not ResumeEffectParentContextV1
            or type(activation) is not ResumeEffectParentContextV1
        ):
            raise TypeError(f"{label} requires exact native parent contexts")
        if (
            definition.owner_id != PLUGIN_EXECUTION_RESUME_EFFECT_OWNER_ID
            or activation.owner_id != PLUGIN_ACTIVATION_RESUME_EFFECT_OWNER_ID
            or any(
                getattr(definition, name) != getattr(activation, name)
                for name in (
                    "product_id",
                    "session_id",
                    "attempt_id",
                    "request_id",
                    "intent_digest",
                )
            )
            or definition.product_id != self._resume_parent_product_id
        ):
            raise ValueError(f"{label} Plugin parents differ from one intent")

    def _journals(
        self, *, session_id: str, state_root: Path, clock: Callable[[], int]
    ) -> tuple[PluginExecutionDecisionJournal, PluginActivationDecisionJournal]:
        if self.definition.session_id != session_id:
            raise ValueError(
                f"{self._resume_parent_label} Plugin parents belong to another Session"
            )
        return plugin_resume_journals(
            session_id, state_root, clock=clock, require_resume_context=True
        )

    def _sealed_parent_error(self, *, definition: bool) -> Exception:
        raise NotImplementedError("the Product's original diagnostic value is required")

    def require_open(
        self, *, session_id: str, state_root: Path, clock: Callable[[], int]
    ) -> None:
        """Read original enrollment before Definition evaluation; never enroll."""

        definition, activation = self._journals(
            session_id=session_id, state_root=state_root, clock=clock
        )
        # Both obligations must already be enrolled in their original journals.
        # A missing Component enrollment cannot be discovered after Definition
        # code has started. Original owners validate scope and contract digests.
        if definition.resume_parent_snapshot(self.definition).sealed:
            raise self._sealed_parent_error(definition=True)
        if activation.resume_parent_snapshot(self.activation).sealed:
            raise self._sealed_parent_error(definition=False)

    def enroll(
        self, *, session_id: str, state_root: Path, clock: Callable[[], int]
    ) -> None:
        """Idempotently enroll both original owners after intent commit."""

        definition, activation = self._journals(
            session_id=session_id, state_root=state_root, clock=clock
        )
        for is_definition, journal, parent in (
            (True, definition, self.definition),
            (False, activation, self.activation),
        ):
            error_type, missing_code = (
                (PluginExecutionJournalError, "plugin_execution_resume_parent_unknown")
                if is_definition
                else (PluginActivationJournalError, "plugin_activation_resume_parent_unknown")
            )
            try:
                existing = journal.resume_parent_snapshot(parent)
            except error_type as error:
                if error.code != missing_code:
                    raise
                journal.enroll_resume_parent(
                    parent, expected_journal_revision=journal.snapshot().journal_revision
                )
            else:
                if existing.sealed:
                    raise self._sealed_parent_error(definition=is_definition)

    def seal(
        self, *, session_id: str, state_root: Path, clock: Callable[[], int]
    ) -> tuple[object, object]:
        """Fence exact Definition and Component membership after graph preparation."""

        definition, activation = self._journals(
            session_id=session_id, state_root=state_root, clock=clock
        )
        snapshots: list[object] = []
        for journal, parent in ((definition, self.definition), (activation, self.activation)):
            snapshot = journal.resume_parent_snapshot(parent)
            if not snapshot.sealed:
                snapshot = journal.seal_resume_parent(
                    parent, expected_journal_revision=snapshot.journal_revision
                )
            snapshots.append(snapshot)
        return snapshots[0], snapshots[1]

    @classmethod
    def bind_resume_effects(
        cls,
        *,
        label: str,
        owner_type: Callable[[str, str, str, tuple[str, ...]], _OwnerT],
        intent_type: type[_PluginResumeIntent[_OwnerT]],
        capability_plugin_ids: frozenset[str],
        recovery_error: Callable[[str], Exception],
    ) -> tuple[Callable[..., tuple[_OwnerT, ...]], Callable[..., None]]:
        """Bind both journal obligations to the same Product and intent contract."""
        def effect_owners(*, session_id: str, state_root: Path) -> tuple[_OwnerT, ...]:
            return plugin_resume_effect_owners(
                session_id=session_id, state_root=state_root,
                product_id=cls._resume_parent_product_id, label=label, owner_type=owner_type,
            )

        def require_settlement(
            attempt: _PluginResumeIntent[_OwnerT],
            receipt: Mapping[str, object],
            *,
            state_root: Path,
            clock: Callable[[], int],
            allowed_external_owner_ids: frozenset[str] = frozenset(),
        ) -> None:
            cls.require_settled_intent(
                attempt, receipt, intent_type=intent_type, label=label,
                state_root=state_root, clock=clock, allowed_external_owner_ids=allowed_external_owner_ids,
                capability_plugin_ids=capability_plugin_ids, recovery_error=recovery_error,
            )

        return effect_owners, require_settlement

    @classmethod
    def require_settled_intent(
        cls, attempt: _PluginResumeIntent[_OwnerT], receipt: Mapping[str, object], *,
        intent_type: type[_PluginResumeIntent[_OwnerT]], label: str,
        state_root: Path, clock: Callable[[], int], allowed_external_owner_ids: frozenset[str],
        capability_plugin_ids: frozenset[str], recovery_error: Callable[[str], Exception],
    ) -> None:
        """Resolve the exact native obligations before checking either journal."""
        if type(attempt) is not intent_type:
            raise TypeError(f"{label} settlement requires an exact v2 intent")
        if not isinstance(receipt, Mapping):
            raise TypeError(f"{label} settlement requires a current receipt")
        owners = require_exact_native_resume_effect_owners(
            attempt.effect_owners, effect_classes=attempt.effect_classes,
            expected_owner_ids=PLUGIN_RESUME_EFFECT_OWNER_IDS | allowed_external_owner_ids,
            unsupported=lambda: recovery_error("input.effect_owner_set_unsupported"),
        )
        construct: Callable[..., _PluginResumeParentMethods] = cls
        parents = construct(*bind_native_plugin_resume_parents(owners, attempt.parent_context))
        parents.require_settled_revisions(
            receipt, session_id=attempt.session_id, state_root=state_root, clock=clock,
            capability_plugin_ids=capability_plugin_ids,
            unsettled=lambda: recovery_error("input.effect_settlement_unknown"),
        )

    def require_settled_revisions(
        self,
        receipt: Mapping[str, object],
        *,
        session_id: str,
        state_root: Path,
        clock: Callable[[], int],
        capability_plugin_ids: frozenset[str],
        unsettled: Callable[[], Exception],
    ) -> None:
        """Match receipt revisions against both sealed native journal memberships."""
        try:
            definition, activation = self._journals(
                session_id=session_id,
                state_root=state_root,
                clock=clock,
            )
            definition_snapshot = definition.resume_parent_snapshot(self.definition)
            activation_snapshot = activation.resume_parent_snapshot(self.activation)
        except (
            PluginExecutionJournalError,
            PluginActivationJournalError,
        ) as error:
            raise unsettled() from error
        if (
            not definition_snapshot.sealed
            or definition_snapshot.membership_digest is None
            or not activation_snapshot.sealed
            or activation_snapshot.membership_digest is None
            or activation_snapshot.unfenced_recovered_use_ids
            or not definition_snapshot.execution_uses
            or not activation_snapshot.activation_uses
            or any(use.state != "EVALUATED" for use in definition_snapshot.execution_uses)
            or any(use.state != "COMMITTED" for use in activation_snapshot.activation_uses)
        ):
            raise unsettled()

        raw_revisions = receipt.get("selectedRevisions")
        if not isinstance(raw_revisions, list):
            raise unsettled()
        selected: dict[str, PluginInstanceRevisionRef] = {}
        try:
            for raw in raw_revisions:
                if not isinstance(raw, Mapping) or set(raw) != {
                    "pluginId",
                    "packageRevisionFingerprint",
                    "instanceRevisionRef",
                }:
                    raise ValueError("invalid current revision receipt")
                plugin_id = raw["pluginId"]
                revision_fingerprint = raw["packageRevisionFingerprint"]
                if not isinstance(plugin_id, str) or not isinstance(
                    revision_fingerprint, str
                ):
                    raise ValueError("invalid current revision identity")
                if plugin_id not in capability_plugin_ids:
                    continue
                revision = PluginInstanceRevisionRef.from_dict(raw["instanceRevisionRef"])
                if revision.plugin_id != plugin_id or plugin_id in selected:
                    raise ValueError("current revision receipt changed")
                selected[plugin_id] = revision
        except (TypeError, ValueError) as error:
            raise unsettled() from error

        def revision_order(ref: PluginInstanceRevisionRef) -> tuple[str, str, int]:
            return ref.plugin_id, ref.instance_id, ref.revision

        definition_refs = sorted(
            (use.instance_revision_ref for use in definition_snapshot.execution_uses),
            key=revision_order,
        )
        activation_refs = sorted(
            (use.instance_revision_ref for use in activation_snapshot.activation_uses),
            key=revision_order,
        )
        selected_refs = sorted(selected.values(), key=revision_order)
        if (
            not selected_refs
            or definition_refs != selected_refs
            or activation_refs != selected_refs
        ):
            raise unsettled()
