"""Concrete Windows deletion phases over the existing private receipt and native owners.

No Product selection or quiescence is owned here. This is the existing deletion
component's Windows implementation, not a configurable phase graph.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generic, Protocol, TypeVar

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.journal._record_sequence import read_numbered_records
from loushang.harness.journal.codec import decode_json_record
from loushang.harness.resources.packages._file_consumption import closing_descriptor
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages._private_tree_windows import (
    PrivateWindowsTreeIO,
)
from loushang.harness.resources.packages._tree_observation import (
    metadata_identity,
    require_tree_subset,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    open_windows_deletion_entry_at,
    open_windows_directory,
    windows_delete_open_entry,
    windows_flush_directory,
    windows_listdir_at,
    windows_rename_open_directory_at,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    inspect_windows_product_private_directory_identity,
)

from ._installation_root_windows import (
    WindowsInstallationRootGeneration,
    _RootDeletionTarget,
    _WindowsInstallationRootLineage,
    read_windows_private_target,
    require_unchanged_windows_target,
)
from .private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
    PrivateDataDeletionDisposition,
    PrivateDataDeletionTarget,
    _find_deletion_completion,
    _same_deletion_operation,
    _validate_deletion_sequence,
)
from .records import PluginInstallationKeyV1

if TYPE_CHECKING:
    from .journal_codecs import PluginDesiredStateJournalTransition
    from .ledger import PluginDesiredStateSnapshotV1

_TargetT = TypeVar("_TargetT", bound=_RootDeletionTarget)
_EventT = TypeVar(
    "_EventT", bound=PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget]
)


def require_windows_private_data_removal(
    desired: PluginDesiredStateSnapshotV1,
    key: PluginInstallationKeyV1,
    *,
    error: str,
    expected_revision: int | None = None,
    transitions: tuple[PluginDesiredStateJournalTransition, ...] = (),
    exact_revision: bool = False,
) -> None:
    state = desired.installation(key)
    if (
        state.latest_instance_revision_ref is None
        or state.selection.desired_state != "absent"
        or (
            expected_revision is not None
            and (
                desired.inventory_revision < expected_revision
                or (exact_revision and desired.inventory_revision != expected_revision)
                or any(
                    item.inventory_revision > expected_revision
                    and item.mutation.installation_key == key
                    for item in transitions
                )
            )
        )
    ):
        raise ValueError(error)


class WindowsDeletionDomain(Protocol):
    @property
    def state_root(self) -> Path: ...
    @property
    def package_root(self) -> Path: ...
    def require_removed(self, key: PluginInstallationKeyV1) -> None: ...
    def root_for(self, key: PluginInstallationKeyV1) -> Path: ...
    def inspect_bound_root(self, key: PluginInstallationKeyV1) -> tuple[int, int] | None: ...


class WindowsPrivateDeletionTransaction(Generic[_TargetT, _EventT]):
    __slots__ = ()
    state_root: Path
    state_fd: int
    _active: bool
    _label: ClassVar[str]
    _owner_id: ClassVar[str]
    _event_prefix: ClassVar[str]
    _max_event_bytes: ClassVar[int]
    _max_events: ClassVar[int]
    _receipt_io: ClassVar[WindowsPrivateReceiptIO]
    _tree_io: ClassVar[PrivateWindowsTreeIO]
    _tombstone_name: Callable[[_EventT], str]
    _root_lineage: ClassVar[_WindowsInstallationRootLineage[WindowsInstallationRootGeneration]]

    @property
    def _event_type(self) -> type[_EventT]:
        raise NotImplementedError

    @property
    def _target_type(self) -> type[_TargetT]:
        raise NotImplementedError

    def _capture_tree(
        self, root: Path, *, expected_root: tuple[int, int]
    ) -> _TargetT:
        raise NotImplementedError

    def _absent_target(self, root: Path) -> _TargetT:
        raise NotImplementedError

    def _domain(self) -> WindowsDeletionDomain:
        raise NotImplementedError

    def _require_confirmation(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> None:
        raise NotImplementedError

    def _receipt_id(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> str:
        raise NotImplementedError

    def _close(self) -> None:
        object.__setattr__(self, "_active", False)

    def _require_active(self) -> None:
        if not self._active:
            raise ValueError(f"{self._label} deletion transaction is closed")

    def events(self) -> tuple[_EventT, ...]:
        """Reject every unpublished event before returning verified history."""

        events, staged = self._scan()
        if staged is not None:
            raise ValueError(f"{self._label} deletion event needs recovery")
        return events

    def current_start(self) -> _EventT | None:
        events = self.events()
        return _open_start(events)

    def receipt_for(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1 | None:
        event = _find_deletion_completion(self.events(), plan, confirmation)
        return None if event is None else event.receipt

    def execute(
        self,
        root: Path,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
    ) -> PluginPrivateDataDeletionReceiptV1:
        """Replay or finish one admitted deletion under the offline Product gate."""
        replay = self.receipt_for(plan, confirmation)
        if replay is not None:
            return replay
        pending = self.current_start()
        if pending is None:
            target = self._capture_current(plan.installation_key)
            if target.target_id != plan.target_id:
                raise ValueError(f"{self._label} deletion plan is stale")
            started = self.record_start(plan, confirmation, target)
        elif pending.plan == plan and pending.confirmation == confirmation:
            events = self.events()
            started = events[-2] if pending.phase == "renamed" else pending
            if started.phase != "started" or started.target != pending.target:
                raise ValueError(f"{self._label} deletion event changed")
        else:
            raise ValueError(f"Another {self._label} deletion is unfinished")
        disposition = self._remove_started(root, started)
        receipt = PluginPrivateDataDeletionReceiptV1._from_confirmed_plan(
            plan,
            confirmation,
            receipt_id=lambda: self._receipt_id(plan, confirmation),
            disposition=disposition,
        )
        self.record_completion(started, receipt)
        return receipt

    def _remove_started(
        self, root: Path, started: _EventT
    ) -> PrivateDataDeletionDisposition:
        target = started.target
        io = self._tree_io
        key = started.plan.installation_key
        if target.root_identity is None:
            if self._capture_current(key, allow_pending=True) != target:
                raise ValueError(f"{io.label} absent target changed")
            return "already_absent"

        parent_identity = inspect_windows_product_private_directory_identity(root.parent)
        tombstone_name = self._tombstone_name(started)
        with WindowsPrivateDirectoryAcl() as exact_acl:
            with closing_descriptor(
                open_windows_directory(root.parent, share_delete=False, read_control=True)
            ) as parent_fd:
                io.require_directory(parent_fd, parent_identity, exact_acl)
                names = set(windows_listdir_at(parent_fd))
                root_present = root.name in names
                tombstone_present = tombstone_name in names
                if root_present and tombstone_present:
                    raise ValueError(f"{io.label} root and tombstone coexist")
                if not root_present and not tombstone_present:
                    pending = self.current_start()
                    if pending is None or pending.phase != "renamed":
                        raise ValueError(f"{io.label} deletion is ambiguous")
                    return "deleted"
                if root_present:
                    if self.current_start() != started:
                        raise ValueError(f"{io.label} deletion root reappeared")
                    if self._capture_current(key, allow_pending=True) != target:
                        raise ValueError(f"{io.label} target changed before rename")
                    with closing_descriptor(
                        open_windows_deletion_entry_at(parent_fd, root.name, directory=True)
                    ) as source_fd:
                        exact_acl.validate(source_fd)
                        io.require_simple_metadata(os.fstat(source_fd), directory=True)
                        io.require_no_named_directory_streams(source_fd)
                        if (
                            metadata_identity(os.fstat(source_fd))[:3]
                            != target.root_identity[:3]
                        ):
                            raise ValueError(f"{io.label} root identity changed")
                        windows_rename_open_directory_at(
                            parent_fd,
                            source_fd,
                            tombstone_name,
                            expected_identity=target.root_identity,
                        )
                    windows_flush_directory(parent_fd)
                renamed = self.record_renamed(started)
                if renamed.phase != "renamed":
                    raise ValueError(f"{io.label} rename event changed")
                tombstone = root.parent / tombstone_name
                remaining = self._capture_tree(
                    tombstone, expected_root=target.root_identity[:2]
                )
                require_tree_subset(remaining, target, label=io.label)
                io.remove_members(tombstone, remaining.members, target)
                if root.name in windows_listdir_at(parent_fd):
                    raise ValueError(f"{io.label} root was recreated")
                with closing_descriptor(
                    open_windows_deletion_entry_at(
                        parent_fd, tombstone_name, directory=True
                    )
                ) as tombstone_fd:
                    io.require_directory(tombstone_fd, target.root_identity[:2], exact_acl)
                    if windows_listdir_at(tombstone_fd):
                        raise ValueError(f"{io.label} tombstone is not empty")
                    windows_delete_open_entry(
                        tombstone_fd,
                        expected_identity=target.root_identity,
                        directory=True,
                    )
                windows_flush_directory(parent_fd)
                if root.name in windows_listdir_at(parent_fd) or (
                    tombstone_name in windows_listdir_at(parent_fd)
                ):
                    raise ValueError(f"{io.label} deletion did not settle")
                io.require_directory(parent_fd, parent_identity, exact_acl)
                return "deleted"

    def record_start(
        self,
        plan: PluginPrivateDataDeletionPlanV1,
        confirmation: PluginPrivateDataDeletionConfirmationV1,
        target: _TargetT,
    ) -> _EventT:
        if (
            not isinstance(plan, PluginPrivateDataDeletionPlanV1)
            or not isinstance(confirmation, PluginPrivateDataDeletionConfirmationV1)
            or not isinstance(target, self._target_type)
            or plan.owner_id != self._owner_id
            or plan.target_id != target.target_id
            or confirmation.plan_fingerprint != plan.fingerprint
        ):
            raise ValueError(f"{self._label} deletion start is foreign")
        self._require_confirmation(plan, confirmation)
        domain = self._domain()
        domain.require_removed(plan.installation_key)
        events, staged = self._scan()
        pending = _open_start(events)
        if pending is not None:
            if staged is not None:
                raise ValueError(f"{self._label} deletion event needs recovery")
            if (
                pending.plan == plan
                and pending.confirmation == confirmation
                and pending.target == target
            ):
                return pending
            raise ValueError(f"Another {self._label} deletion is unfinished")
        if any(
            event.confirmation.confirmation_id == confirmation.confirmation_id
            for event in events
        ):
            raise ValueError(f"{self._label} confirmation was consumed")
        if staged is None:
            if self._capture_current(plan.installation_key, domain=domain) != target:
                raise ValueError(f"{self._label} deletion target changed")
        else:
            require_unchanged_windows_target(
                domain.root_for(plan.installation_key),
                target,
                capture=self._capture_tree,
                changed=f"{self._label} deletion target changed",
            )
        event = self._event_type(
            revision=len(events) + 1,
            phase="started",
            plan=plan,
            confirmation=confirmation,
            target=target,
        )
        return self._append(events, staged, event)

    def record_renamed(self, started: _EventT) -> _EventT:
        if not isinstance(started, self._event_type):
            raise ValueError(f"{self._label} deletion start is invalid")
        events, staged = self._scan()
        pending = _open_start(events)
        if (
            pending is None
            or started.phase != "started"
            or not _same_deletion_operation(pending, started)
        ):
            raise ValueError(f"{self._label} deletion start changed")
        if pending.phase == "renamed":
            if staged is not None or len(events) < 2 or events[-2] != started:
                raise ValueError(f"{self._label} deletion event needs recovery")
            return pending
        if pending != started:
            raise ValueError(f"{self._label} deletion start changed")
        if pending.target.root_identity is None:
            raise ValueError(f"Absent {self._label} target cannot be renamed")
        self._require_confirmation(pending.plan, pending.confirmation)
        self._require_tombstone(started, present=True)
        event = self._event_type(
            revision=len(events) + 1,
            phase="renamed",
            plan=pending.plan,
            confirmation=pending.confirmation,
            target=pending.target,
        )
        return self._append(events, staged, event)

    def record_completion(
        self,
        started: _EventT,
        receipt: PluginPrivateDataDeletionReceiptV1,
    ) -> _EventT:
        if not isinstance(started, self._event_type) or not isinstance(
            receipt, PluginPrivateDataDeletionReceiptV1
        ):
            raise ValueError(f"{self._label} deletion completion is invalid")
        events, staged = self._scan()
        pending = _open_start(events)
        if (
            pending is None
            or started.phase != "started"
            or not _same_deletion_operation(pending, started)
        ):
            prior = _find_deletion_completion(
                events, started.plan, started.confirmation
            )
            if (
                prior is not None
                and prior.target == started.target
                and prior.receipt == receipt
                and staged is None
            ):
                return prior
            raise ValueError(f"{self._label} deletion start changed")
        if (
            (pending.target.root_identity is None and pending.phase != "started")
            or (pending.target.root_identity is not None and pending.phase != "renamed")
            or (
                pending.target.root_identity is None
                and receipt.disposition != "already_absent"
            )
            or (
                pending.target.root_identity is not None
                and receipt.disposition != "deleted"
            )
            or receipt.receipt_id
            != self._receipt_id(pending.plan, pending.confirmation)
        ):
            raise ValueError(f"{self._label} deletion terminal phase is invalid")
        self._require_confirmation(pending.plan, pending.confirmation)
        domain = self._domain()
        root = domain.root_for(pending.plan.installation_key)
        try:
            root.lstat()
        except FileNotFoundError:
            pass
        else:
            raise ValueError(f"{self._label} deletion root remains present")
        if (
            pending.target.root_identity is None
            and self._capture_current(
                pending.plan.installation_key, allow_pending=True, domain=domain
            )
            != pending.target
        ):
            raise ValueError(f"{self._label} absent target changed")
        if pending.target.root_identity is not None:
            self._require_tombstone(pending, present=False, domain=domain)
        event = self._event_type(
            revision=len(events) + 1,
            phase="completed",
            plan=pending.plan,
            confirmation=pending.confirmation,
            target=pending.target,
            receipt=receipt,
        )
        return self._append(events, staged, event)

    def _capture_current(
        self,
        key: PluginInstallationKeyV1,
        *,
        allow_pending: bool = False,
        domain: WindowsDeletionDomain | None = None,
    ) -> _TargetT:
        bound = self._domain() if domain is None else domain
        root = bound.root_for(key)

        def observe_root() -> tuple[int, int] | None:
            if allow_pending:
                return self._root_lineage.current_generation(
                    key, root, bound.state_root, bound.package_root, allow_pending=True
                ).identity
            return bound.inspect_bound_root(key)

        return read_windows_private_target(
            root,
            observe_root=observe_root,
            capture=self._capture_tree,
            absent=self._absent_target,
            recheck_absent=allow_pending,
            changed=f"{self._label} deletion root changed",
            absent_changed=f"{self._label} absent target changed",
        )

    def _require_tombstone(
        self,
        event: _EventT,
        *,
        present: bool,
        domain: WindowsDeletionDomain | None = None,
    ) -> None:
        identity = event.target.root_identity
        if identity is None:
            raise ValueError(f"{self._label} tombstone requires a present target")
        domain = self._domain() if domain is None else domain
        key = event.plan.installation_key
        root = domain.root_for(key)
        parent = self._root_lineage.require_deletion_tombstone_parent(
            key, root, identity[:2],
            state_root=domain.state_root,
            package_root=domain.package_root,
            label=self._label,
        )
        self._tree_io.require_tombstone_view(
            root,
            expected_parent=parent,
            root_identity=identity,
            original=event.target,
            present=present,
            make_tombstone_name=lambda: self._tombstone_name(event),
            capture=lambda path: self._capture_tree(path, expected_root=identity[:2]),
        )

    def _append(
        self,
        before: tuple[_EventT, ...],
        staged: int | None,
        event: _EventT,
    ) -> _EventT:
        self._require_active()
        if len(before) >= self._max_events or staged not in {None, event.revision}:
            raise ValueError(f"{self._label} deletion event needs recovery")
        payload = canonical_json_bytes(event.to_dict()) + b"\n"
        if len(payload) > self._max_event_bytes:
            raise ValueError(f"{self._label} deletion event is too large")
        path = self._event_path(event.revision)
        self._receipt_io.write_private_receipt(
            path, payload, maximum_bytes=self._max_event_bytes
        )
        after, debt = self._scan()
        if after != (*before, event) or debt is not None:
            raise ValueError(f"{self._label} deletion event changed")
        return event

    def _scan(
        self,
    ) -> tuple[tuple[_EventT, ...], int | None]:
        self._require_active()

        events, staged_revision = read_numbered_records(
            windows_listdir_at(self.state_fd),
            prefix=self._event_prefix,
            max_records=self._max_events,
            label=f"{self._label} deletion",
            read_record=lambda revision: self._receipt_io.read_private_receipt(
                self._event_path(revision), maximum_bytes=self._max_event_bytes
            ),
            decode_record=self._decode_event,
        )
        self._validate_sequence(events)
        return events, staged_revision

    def _event_path(self, revision: int) -> Path:
        return self.state_root / f"{self._event_prefix}{revision:08d}.json"

    def _validate_sequence(self, events: tuple[_EventT, ...]) -> None:
        validate_windows_deletion_sequence(
            events,
            owner_id=self._owner_id,
            label=self._label,
            receipt_id=self._receipt_id,
        )

    def _decode_event(self, raw: bytes) -> _EventT:
        return decode_windows_deletion_event(raw, self._event_type, label=self._label)


def _open_start(
    events: tuple[_EventT, ...],
) -> _EventT | None:
    return events[-1] if events and events[-1].phase != "completed" else None


def validate_windows_deletion_sequence(
    events: tuple[_EventT, ...],
    *,
    owner_id: str,
    label: str,
    receipt_id: Callable[
        [PluginPrivateDataDeletionPlanV1, PluginPrivateDataDeletionConfirmationV1], str
    ],
) -> None:
    _validate_deletion_sequence(
        events,
        revision_error=f"{label} deletion event identity changed",
        start_error=f"{label} deletion starts conflict",
        rename_error=f"{label} deletion rename has no start",
        completion_error=f"{label} deletion completion has no start",
        owner_id=owner_id,
        receipt_id=receipt_id,
    )


def decode_windows_deletion_event(
    raw: bytes, event_type: type[_EventT], *, label: str
) -> _EventT:
    event = decode_json_record(
        raw, event_type.from_dict, label=f"{label} deletion event"
    )
    if raw != canonical_json_bytes(event.to_dict()) + b"\n":
        raise ValueError(f"{label} deletion event is noncanonical")
    return event


def require_finished_windows_deletion(
    events: tuple[PluginPrivateDataDeletionEventV1[PrivateDataDeletionTarget], ...],
    *,
    label: str,
) -> None:
    if events and events[-1].phase != "completed":
        raise ValueError(f"{label} deletion is unfinished")
