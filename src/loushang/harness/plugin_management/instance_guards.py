"""Selection, security-acceptance, and family guards for the Plugin Instance ledger."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from loushang.harness.journal._lookup import JournalIndex
from loushang.harness.plugin_management.instance_records import (
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRuntimeEventV1,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.plugin_management.records import (
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef

if TYPE_CHECKING:
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeLedger,
        PluginInstanceSecurityAcceptanceSourcePort,
        _ReplayedInstanceRuntime,
    )


class PluginInstanceGuards:
    """Validate desired selection, durable security acceptance, and family usability."""

    def __init__(self, ledger: PluginInstanceRuntimeLedger) -> None:
        self._ledger = ledger

    def validate_security_acceptance_source(
        self,
        source: PluginInstanceSecurityAcceptanceSourcePort,
    ) -> None:
        from loushang.harness.plugin_management.instance_runtime import (
            plugin_instance_security_acceptance_journal_path,
        )

        path = getattr(source, "path", None)
        if not isinstance(path, Path) or not callable(
            getattr(source, "accepted_revocations", None)
        ):
            raise TypeError("Plugin Instance security acceptance source is invalid")
        expected = plugin_instance_security_acceptance_journal_path(self._ledger._path)
        if path != path.resolve() or path != expected:
            raise ValueError(
                "Plugin Instance security acceptance source must use its canonical path"
            )

    def require_selection(
        self,
        desired: PluginDesiredStateSnapshotV1,
        key: PluginInstallationKeyV1,
        expected: PluginInstanceRevisionRef,
    ) -> None:
        """Validate the caller's observed generation under the operation lock."""
        from loushang.harness.plugin_management.instance_runtime import _unavailable

        selection = desired.installation(key).selection
        if (
            selection.desired_state != "installed_enabled"
            or selection.instance_revision_ref != expected
        ):
            raise _unavailable(
                self._ledger._path, "Plugin Instance selection changed before admission"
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
        from loushang.harness.plugin_management.instance_runtime import (
            _corrupt,
            _unavailable,
        )

        selection = desired_snapshot.installation(installation_key).selection
        instance_ref = selection.instance_revision_ref
        package_revision = selection.package_revision
        if (
            selection.desired_state != "installed_enabled"
            or instance_ref is None
            or package_revision is None
        ):
            raise _unavailable(
                self._ledger._path,
                "Plugin Installation has no current enabled Instance",
            )
        current = replayed.instances.get(instance_ref)
        self.require_not_security_accepted((instance_ref,))
        if current is None or current.state != "ACTIVE":
            raise _unavailable(
                self._ledger._path,
                "Current Plugin Instance cannot serve a new acquisition",
            )
        if current.activation.package_revision != package_revision:
            raise _corrupt(
                self._ledger._path,
                "Current Plugin Instance Package Revision is inconsistent",
            )
        return installation_key, instance_ref, package_revision

    def security_accepted(
        self,
        instance_revision_refs: tuple[PluginInstanceRevisionRef, ...],
    ) -> bool:
        source = self._ledger._security_acceptances
        check = getattr(source, "blocks_acquisition", None)
        if callable(check):
            return bool(check(instance_revision_refs))
        return any(
            item.instance_revision_ref in instance_revision_refs
            for item in source.accepted_revocations()
        )

    def require_usable_family(
        self,
        family: PluginInstanceLeaseFamilyV1,
        index: JournalIndex | None,
        replayed: _ReplayedInstanceRuntime | None,
    ) -> None:
        """An open family survives graceful drain, never direct revocation."""
        from loushang.harness.plugin_management.instance_runtime import (
            _ref_key,
            _transition_error,
        )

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
                    self._ledger._path,
                    "Plugin Instance cannot serve an existing membership in its current state",
                )

    def require_not_security_accepted(
        self,
        instance_revision_refs: tuple[PluginInstanceRevisionRef, ...],
    ) -> None:
        from loushang.harness.plugin_management.instance_runtime import _unavailable

        if self.security_accepted(instance_revision_refs):
            raise _unavailable(
                self._ledger._path,
                "Plugin Instance has a durable security acceptance",
            )

    def existing_operation(
        self,
        replayed: _ReplayedInstanceRuntime,
        *,
        operation_id: str,
        idempotency_key: str,
    ) -> PluginInstanceRuntimeEventV1 | None:
        from loushang.harness.plugin_management.instance_runtime import (
            _conflict,
            _indexed_operation,
        )

        if replayed.lookup is not None:
            return _indexed_operation(
                replayed.lookup, operation_id, idempotency_key, self._ledger._path
            )
        by_operation = replayed.operation_events.get(operation_id)
        by_idempotency = replayed.idempotency_events.get(idempotency_key)
        if by_operation is None and by_idempotency is None:
            return None
        if by_operation is None or by_idempotency is None:
            raise _conflict(
                self._ledger._path,
                "Plugin Instance operation identity was partially reused",
            )
        if by_operation is not by_idempotency:
            raise _conflict(
                self._ledger._path,
                "Plugin Instance operation and idempotency identities diverge",
            )
        return by_operation
