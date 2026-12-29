"""Selection, security-acceptance, and family guards for the Plugin Instance ledger."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from loushang.harness.journal._lookup import JournalIndex
from loushang.harness.plugin_management._instance.errors import (
    _conflict,
    _corrupt,
    _transition_error,
    _unavailable,
)
from loushang.harness.plugin_management._instance.identity import (
    _indexed_operation,
    _ref_key,
)
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRuntimeEventV1,
)
from loushang.harness.plugin_management._instance.replay import _ReplayedInstanceRuntime
from loushang.harness.plugin_management.model.records import (
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.state.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.sdk_surface import _restore_module_identities


class _GuardSource(Protocol):
    @property
    def path(self) -> Path: ...

    def _security_accepted(
        self, instance_revision_refs: tuple[PluginInstanceRevisionRef, ...]
    ) -> bool: ...


class PluginInstanceGuards:
    """Validate desired selection, durable security acceptance, and family usability."""

    def __init__(self, ledger: _GuardSource) -> None:
        self._ledger = ledger

    def require_selection(
        self,
        desired: PluginDesiredStateSnapshotV1,
        key: PluginInstallationKeyV1,
        expected: PluginInstanceRevisionRef,
    ) -> None:
        """Validate the caller's observed generation under the operation lock."""
        selection = desired.installation(key).selection
        if (
            selection.desired_state != "installed_enabled"
            or selection.instance_revision_ref != expected
        ):
            raise _unavailable(
                self._ledger.path, "Plugin Instance selection changed before admission"
            )

    def current_active_subject(
        self,
        replayed: _ReplayedInstanceRuntime,
        desired_snapshot: PluginDesiredStateSnapshotV1,
        installation_key: PluginInstallationKeyV1,
    ) -> tuple[
        PluginInstallationKeyV1,
        PluginInstanceRevisionRef,
        PluginPackageRevisionRefV1,
    ]:
        selection = desired_snapshot.installation(installation_key).selection
        instance_ref = selection.instance_revision_ref
        package_revision = selection.package_revision
        if (
            selection.desired_state != "installed_enabled"
            or instance_ref is None
            or package_revision is None
        ):
            raise _unavailable(
                self._ledger.path,
                "Plugin Installation has no current enabled Instance",
            )
        current = replayed.instances.get(instance_ref)
        self.require_not_security_accepted((instance_ref,))
        if current is None or current.state != "ACTIVE":
            raise _unavailable(
                self._ledger.path,
                "Current Plugin Instance cannot serve a new acquisition",
            )
        if current.activation.package_revision != package_revision:
            raise _corrupt(
                self._ledger.path,
                "Current Plugin Instance Package Revision is inconsistent",
            )
        return installation_key, instance_ref, package_revision

    def require_usable_family(
        self,
        family: PluginInstanceLeaseFamilyV1,
        index: JournalIndex | None,
        replayed: _ReplayedInstanceRuntime | None,
    ) -> None:
        """An open family survives graceful drain, never direct revocation."""
        refs = tuple(member.instance_revision_ref for member in family.members)
        self.require_not_security_accepted(refs)
        for ref in refs:
            if index is not None and index.current:
                key = _ref_key(ref)
                allowed = index.contains("active", key) or index.contains(
                    "draining", key
                )
            else:
                assert replayed is not None
                allowed = replayed.instances[ref].state in {"ACTIVE", "DRAINING"}
            if not allowed:
                raise _transition_error(
                    self._ledger.path,
                    "Plugin Instance cannot serve an existing membership in its current state",
                )

    def require_not_security_accepted(
        self,
        instance_revision_refs: tuple[PluginInstanceRevisionRef, ...],
    ) -> None:
        if self._ledger._security_accepted(instance_revision_refs):
            raise _unavailable(
                self._ledger.path,
                "Plugin Instance has a durable security acceptance",
            )

    def existing_operation(
        self,
        replayed: _ReplayedInstanceRuntime,
        *,
        operation_id: str,
        idempotency_key: str,
    ) -> PluginInstanceRuntimeEventV1 | None:
        if replayed.lookup is not None:
            return _indexed_operation(
                replayed.lookup, operation_id, idempotency_key, self._ledger.path
            )
        by_operation = replayed.operation_events.get(operation_id)
        by_idempotency = replayed.idempotency_events.get(idempotency_key)
        if by_operation is None and by_idempotency is None:
            return None
        if by_operation is None or by_idempotency is None:
            raise _conflict(
                self._ledger.path,
                "Plugin Instance operation identity was partially reused",
            )
        if by_operation is not by_idempotency:
            raise _conflict(
                self._ledger.path,
                "Plugin Instance operation and idempotency identities diverge",
            )
        return by_operation


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.instance_guards"
)
