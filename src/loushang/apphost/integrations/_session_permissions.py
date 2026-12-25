"""Controller-only approval details and permission management for hosted Sessions."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from uuid import UUID

from loushang.appserver.execution.session_commands import SessionCommandResultV1
from loushang.harness.approval import InteractiveApprovalResolver
from loushang.harness.diagnostics.export import redact_text
from loushang.harness.permissions import PermissionProfileSnapshot


@dataclass(frozen=True)
class PendingApproval:
    """Keep the private action ID behind the host's transient interaction alias."""

    action_id: str
    details: dict[str, object]
    outcomes: frozenset[str]
    text: str

    @classmethod
    def from_request(
        cls, action_id: str, request: Mapping[str, object], text: str,
    ) -> PendingApproval:
        """Project only options offered by Policy, without exposing grant internals."""
        options = request.get("approval_options")
        choices = {
            option["outcome"]: redact_text(option["label"])
            for option in (options if isinstance(options, (tuple, list)) else ())
            if isinstance(option, dict) and isinstance(option.get("label"), str)
            and option.get("outcome") in {"allow_session", "allow_project", "allow_user"}
        }
        details: dict[str, object] = {
            key: redact_text(value) for key in ("action", "risk", "cwd", "environment")
            if isinstance(value := request.get(key), str) and value
        }
        details["actor"] = redact_text(str(request.get("actor_id", "root")))
        details["tool"] = redact_text(str(request.get("tool_name", "")))
        # The grant summary describes the effect, without the TUI's menu label.
        amendments = request.get("policy_amendments")
        if isinstance(amendments, (tuple, list)):
            for amendment in amendments:
                if isinstance(amendment, dict) and isinstance(amendment.get("summary"), str):
                    key = f"allow_{amendment.get('scope')}"
                    if key in choices:
                        choices[key] = redact_text(amendment["summary"])
        details["choices"] = choices
        return cls(action_id, details, frozenset(("allow_once", "deny", "abort", *choices)), text)


@dataclass(frozen=True)
class PermissionContext:
    """Use the same resolver and profile owner as the live or resumed turn."""

    resolver: InteractiveApprovalResolver
    pending: Mapping[str, PendingApproval]
    profile: Callable[[], PermissionProfileSnapshot]
    apply: Callable[[str], Awaitable[bool]]


@dataclass
class PermissionReceipt:
    """Remember the latest completed change on this live Session, even if delivery fails."""

    change_id: str = ""
    action: str = ""
    revoked: bool | None = None


def _label(value: str, limit: int = 48) -> str:
    """Bound display fields even when JSON escaping expands each character to six bytes."""
    text = redact_text(value)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _grant_page(owner: PermissionContext, index: str) -> SessionCommandResultV1:
    """Page the same retained rows as the TUI, clamping after concurrent removal."""
    if not index.isascii() or not index.isdecimal() or len(index) > 9:
        raise ValueError("invalid grant page")
    snapshot = owner.resolver.permissions_snapshot()
    grants = (*snapshot.grants, *snapshot.project_rules, *snapshot.user_rules)
    size = 10
    last = max(0, (len(grants) - 1) // size)
    page = min(int(index), last)
    start = page * size
    return SessionCommandResultV1.from_data({
        "grantPage": {
            "page": page, "pages": last + 1, "total": len(grants),
            "items": [
                {"scope": grant.kind, "id": grant.permission_id, "summary": _label(grant.summary, 128),
                 "actor": _label(grant.actor_id), "capability": _label(grant.capability)}
                for grant in grants[start:start + size]
            ],
        }
    })


async def permission_control(
    owner: PermissionContext, action: str, receipt: PermissionReceipt,
) -> SessionCommandResultV1:
    """Resolve pending aliases independently of grant paging and mutation delivery."""
    if action.startswith("inspect:grants:"):
        return _grant_page(owner, action.removeprefix("inspect:grants:"))
    if action.startswith("inspect:"):
        alias, separator, index = action.removeprefix("inspect:").partition(":")
        pending = owner.pending[alias]
        if not any(item.permission_id == pending.action_id
                   for item in owner.resolver.pending_permissions()):
            raise ValueError("approval is no longer pending")
        if separator:
            # Replay only the original public presentation. Even escaped control
            # characters must fit the 16 KiB command result limit.
            if len(index) != 1 or index not in "01234567":
                raise ValueError("invalid approval page")
            start = int(index) * 2048
            if start >= len(pending.text):
                raise ValueError("invalid approval page")
            return SessionCommandResultV1.from_data({
                "approvalText": pending.text[start:start + 2048],
                "more": len(pending.text) > start + 2048,
            })
        return SessionCommandResultV1.from_data({"approval": pending.details})

    scopes = ["session", *owner.resolver.policy_stores]
    change_id = ""
    if action.startswith("change:"):
        change_id, _, action = action.removeprefix("change:").partition(":")
        if not action or str(UUID(change_id)) != change_id:
            raise ValueError("invalid permission change")
        if change_id == receipt.change_id:
            if action != receipt.action:
                raise ValueError("permission change conflict")
            action = ""  # Read back the completed change without applying it twice.
    if action:
        kind, _, value = action.partition(":")
        if kind == "set-profile":
            scope, _, profile = value.partition(":")
            if scope not in scopes or not any(
                item.enabled and item.profile.profile_id == profile for item in owner.profile().options
            ):
                raise ValueError("unsupported permission profile")
        elif kind not in {"revoke", "revoke-policy"} or not value:
            raise ValueError("unsupported permission action")
        accepted = await owner.apply(action)
        if kind == "set-profile" and not accepted:
            raise ValueError("permission profile is no longer available")
        # Commit before serializing the reply. A stale revoke is a confirmed no-op.
        receipt.change_id = change_id
        receipt.action = action
        receipt.revoked = None if kind == "set-profile" else accepted

    profile_state = owner.profile()
    # Only expose aliases from this presentation that the broker still awaits.
    # The private action ID must never be accepted as a GUI decision target.
    aliases = {item.action_id: alias for alias, item in owner.pending.items()}
    return SessionCommandResultV1.from_data({
        "permissions": {
            "current": profile_state.effective_profile.profile_id,
            **({"changeId": receipt.change_id} if receipt.change_id else {}),
            **({"revoked": receipt.revoked} if receipt.revoked is not None else {}),
            "scopes": scopes,
            "profiles": [
                {"id": item.profile.profile_id, "enabled": item.enabled,
                 "reason": item.disabled_reason}
                for item in profile_state.options
            ],
            "pending": [
                {"id": aliases[item.permission_id], "actor": _label(item.actor_id),
                 "capability": _label(item.capability)}
                for item in owner.resolver.pending_permissions() if item.permission_id in aliases
            ],
        }
    })
