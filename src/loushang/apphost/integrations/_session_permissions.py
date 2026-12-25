"""Controller-only approval details and permission management for hosted Sessions."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass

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


async def permission_control(owner: PermissionContext, action: str) -> SessionCommandResultV1:
    """Inspect one pending alias or manage existing grants and profile defaults."""
    if action.startswith("inspect:"):
        alias, separator, index = action.removeprefix("inspect:").partition(":")
        pending = owner.pending[alias]
        if not any(item.permission_id == pending.action_id
                   for item in owner.resolver.permissions_snapshot().pending):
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
    revoked: bool | None = None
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
        if kind == "set-profile":
            if not accepted:
                raise ValueError("permission profile is no longer available")
        else:
            # Another session can revoke a persistent rule while this view is
            # open. Return the current list without claiming a second removal.
            revoked = accepted

    profile_state = owner.profile()
    permissions = owner.resolver.permissions_snapshot()
    # Only expose aliases from this presentation that the broker still awaits.
    # The private action ID must never be accepted as a GUI decision target.
    aliases = {item.action_id: alias for alias, item in owner.pending.items()}
    grants = (*permissions.grants, *permissions.project_rules, *permissions.user_rules)
    return SessionCommandResultV1.from_data({
        "permissions": {
            "current": profile_state.effective_profile.profile_id,
            **({"revoked": revoked} if revoked is not None else {}),
            "scopes": scopes,
            "profiles": [
                {"id": item.profile.profile_id, "enabled": item.enabled,
                 "reason": item.disabled_reason}
                for item in profile_state.options
            ],
            "pending": [
                {"id": aliases[item.permission_id], "actor": redact_text(item.actor_id),
                 "capability": redact_text(item.capability)}
                for item in permissions.pending if item.permission_id in aliases
            ],
            "grants": [
                {"scope": grant.kind, "id": grant.permission_id, "summary": redact_text(grant.summary),
                 "actor": redact_text(grant.actor_id), "capability": redact_text(grant.capability)}
                for grant in grants
            ],
        }
    })
