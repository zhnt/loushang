"""Instance identity keys, index row updates and durable retry lookup."""

from __future__ import annotations

import json
from pathlib import Path

from loushang.harness.journal._lookup import (
    JournalIndex,
    decode_index_record,
    read_captured_record,
)
from loushang.harness.plugin_management._instance.errors import _conflict, _corrupt
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRuntimeEventV1,
)
from loushang.harness.plugin_management.model.records import PluginInstallationKeyV1
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef


def _event_operation_identity(
    event: PluginInstanceRuntimeEventV1,
) -> tuple[str, str] | None:
    if event.activation is not None:
        return event.activation.operation_id, event.activation.idempotency_key
    if event.family is not None:
        return event.family.operation_id, event.family.idempotency_key
    if event.revocation is not None:
        return event.revocation.operation_id, event.revocation.idempotency_key
    if event.release is not None:
        return event.release.operation_id, event.release.idempotency_key
    if event.completion is not None:
        return event.completion.operation_id, event.completion.idempotency_key
    return None


def _installation_key(installation: PluginInstallationKeyV1) -> str:
    return json.dumps(installation.to_dict(), sort_keys=True)


def _ref_key(ref: PluginInstanceRevisionRef) -> str:
    return json.dumps(ref.to_dict(), sort_keys=True)


def _known_family(index: JournalIndex, key: str) -> bool:
    return index.contains("family", key) or index.contains("released", key)


def _holder_key(family: PluginInstanceLeaseFamilyV1) -> str | None:
    # A lookup hint only. Product policy validates the complete epoch and
    # contribution evidence under the coordination lock before taking action.
    if family.lease_kind != "session_membership":
        return None
    prefix, brace, raw = family.holder_reference.partition("{")
    if not brace:
        return None
    try:
        identifier = decode_index_record(brace + raw).get("sessionId")
    except (ValueError, RecursionError):
        return None
    return json.dumps((prefix, identifier)) if isinstance(identifier, str) else None


def _index_operation(
    index: JournalIndex,
    event: PluginInstanceRuntimeEventV1,
    span: bytes | None,
    *,
    released: PluginInstanceLeaseFamilyV1 | None,
    closed_here: set[str] | None = None,
) -> None:
    if event.activation is not None:
        index.put("activated", _ref_key(event.activation.instance_revision_ref), "")
        index.put("activation-id", event.activation.activation_id, "")
    # Open families and control transitions already reconstruct the
    # staged prefix. Retry identities survive release independently.
    identity = _event_operation_identity(event)
    if identity is not None:
        operation, retry = identity
        record = span if span is not None else json.dumps(event.to_dict())
        if operation == retry:
            index.put("identity", operation, record, _BOTH_KEYS)
        else:
            index.put("identity", operation, record, _OPERATION_KEY)
            index.put("identity", retry, record, _RETRY_KEY)
    if event.family is None and (
        released is None or released.lease_kind == "direct_host"
    ):
        index.put("control", "", json.dumps(event.to_dict()), event.journal_revision)

    family = event.activation.direct_host_family if event.activation else event.family
    if family is not None:
        revision = event.journal_revision
        transient = closed_here is not None and family.family_id in closed_here
        if not transient:
            index.put(
                "family", family.family_id, json.dumps(family.to_dict()), revision
            )
        if family.lease_kind == "direct_host":
            return
        for member in family.members:
            ref = _ref_key(member.instance_revision_ref)
            if not transient:
                index.put("member", ref, family.family_id, revision)
            if family.lease_kind != "agent_membership":
                index.db.execute(
                    "INSERT OR IGNORE INTO entries VALUES('admission',?,?, '')",
                    (ref, family.source_inventory_revision),
                )
        if transient:
            return
        if family.lease_kind == "session_membership":
            index.put("open", family.family_id, "")
            holder = _holder_key(family)
            if holder is not None:
                index.put("holder", holder, family.family_id, revision)
        if family.parent_family_id is not None:
            index.put("child", family.parent_family_id, family.family_id, revision)

    if event.release is not None:
        # Admission and replay already verified this family under the same
        # lock. Its acquisition revision addresses every secondary edge.
        assert released is not None and released.family_id == event.release.family_id
        family_id = released.family_id
        # Only durable owner cleanup needs a historical release boundary.
        # Old writers store an empty tombstone. Never infer its revision.
        evidence: bytes | str = ""
        if released.lease_kind == "owner_generation":
            evidence = span if span is not None else json.dumps(event.to_dict())
        index.put("released", family_id, evidence)
        if closed_here is not None and family_id in closed_here:
            return
        [(acquired,)] = index.db.execute(
            "SELECT rev FROM entries WHERE kind='family' AND key=?", (family_id,)
        ).fetchall()
        index.remove("family", family_id, acquired)
        if released.lease_kind == "direct_host":
            return
        for member in released.members:
            index.remove("member", _ref_key(member.instance_revision_ref), acquired)
        if released.lease_kind == "session_membership":
            index.remove("open", family_id, 0)
            holder = _holder_key(released)
            if holder is not None:
                index.remove("holder", holder, acquired)
        if released.parent_family_id is not None:
            index.remove("child", released.parent_family_id, acquired)


# Within the identity projection the primary key's integer distinguishes
# the two independent namespaces. Equal keys name both in one physical row.
_OPERATION_KEY = 1
_RETRY_KEY = 2
_BOTH_KEYS = _OPERATION_KEY | _RETRY_KEY


def _identity_rows(
    index: JournalIndex, operation: str, retry: str
) -> tuple[bytes | str | None, bytes | str | None]:
    by_operation = by_retry = None
    for key in (operation,) if operation == retry else (operation, retry):
        for role, payload in index.db.execute(
            "SELECT rev,payload FROM entries WHERE kind='identity' AND key=?", (key,)
        ):
            if key == operation and role & _OPERATION_KEY:
                by_operation = payload
            if key == retry and role & _RETRY_KEY:
                by_retry = payload
    return by_operation, by_retry


def _indexed_operation(
    index: JournalIndex,
    operation: str,
    retry: str,
    path: Path,
) -> PluginInstanceRuntimeEventV1 | None:
    by_operation, by_retry = _identity_rows(index, operation, retry)
    if by_operation is None and by_retry is None:
        return None
    if by_operation is None or by_retry is None:
        raise _conflict(path, "Plugin Instance operation identity was partially reused")
    if by_operation != by_retry:
        raise _conflict(
            path, "Plugin Instance operation and idempotency identities diverge"
        )
    event = PluginInstanceRuntimeEventV1.from_dict(
        decode_index_record(read_captured_record(path, by_operation))
    )
    if _event_operation_identity(event) != (operation, retry):
        raise _corrupt(path, "Inconsistent operation index")
    return event
