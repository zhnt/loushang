"""Explicit Coding launch facts and optional managed application preparation.

Construction discovers no defaults and starts no Product or deployment. The
returned application attempt retains admission before its explicit open.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from secrets import token_hex

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost.integrations._foreground_launch import (
    _validate_application_launch_roots,
)
from loushang.apphost.managed.invocation import (
    ManagedChildInvocationV1,
    _require_managed_product_invocation,
)
from loushang.apphost.managed.paths import (
    _overlaps,
    _resolve_managed_invocation_paths,
    _session_storage_roots,
    require_separate_managed_session_storage,
)
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.coding.hosted.application import CODING_MANAGED_APPLICATION_PROFILE_ID
from loushang.coding.hosted.bootstrap import (
    CodingHostedLaunchV1,
    _create_coding_attempt,
)
from loushang.coding.hosted.continuity import CodingHostedContinuityAttemptV1
from loushang.coding.hosted.local import CodingLocalLaunchV1
from loushang.coding.hosted.session import CodingHostedProductRuntimeFactoryForSession
from loushang.harness.tools.core import ToolDefinition
from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory


@dataclass(frozen=True, slots=True)
class CodingManagedApplicationLaunchV1:
    """Explicit canonical Session launch, separate from legacy G16 roots."""

    host_root: Path = field(repr=False)
    application_root: Path = field(repr=False)
    application_id: str
    session_root: Path = field(repr=False)
    store_state_root: Path | None = field(default=None, repr=False, kw_only=True)

    def __post_init__(self) -> None:
        _validate_application_launch_roots(
            self.application_id, self.host_root, self.application_root, self.session_root,
            canonical_error="managed application requires canonical paths",
            missing_error="managed Host root and application parent must exist",
        )
        for data in _session_storage_roots(self.session_root):
            if _overlaps(self.application_root, data):
                raise ValueError("managed application state must be separate from Session storage")
        if self.store_state_root is not None:
            state = self.store_state_root
            if (not state.is_absolute() or state != state.resolve()
                    or _overlaps(state, self.session_root.parent)
                    or _overlaps(state, self.application_root)):
                raise ValueError("store admission state must be separate from writable application data")



def create_coding_managed_attempt(
    launch: CodingManagedApplicationLaunchV1, *, model: Model | ModelSelection | None = None,
    stream_fn: StreamFn | None = None, tools: list[ToolDefinition] | None = None,
    session_discovery: bool = False,
    managed_mux: ManagedMuxServiceBindingV1 | None = None,
    output_capture_factory: ExecCaptureFactory | None = None,
    package_product_runtime_factory_for_session: (
        CodingHostedProductRuntimeFactoryForSession | None
    ) = None,
) -> CodingHostedContinuityAttemptV1:
    """Prepare the owned Product application; no daemon/default-path effects."""
    if type(launch) is not CodingManagedApplicationLaunchV1 or type(session_discovery) is not bool:
        raise TypeError("invalid managed application launch")
    if managed_mux is not None and (type(managed_mux) is not ManagedMuxServiceBindingV1
                                    or managed_mux.application_id != launch.application_id):
        raise ValueError("managed Mux binding does not match application")
    from loushang.apphost.managed.workspaces import WorkspaceRegistry
    from loushang.coding.hosted.workspace_catalog import CodingWorkspaceCatalog

    catalog = CodingWorkspaceCatalog(
        WorkspaceRegistry(launch.application_root.parent / "workspaces"),
        launch.session_root,
        launch.store_state_root or launch.application_root.parent / "session-stores",
        model=model,
    )
    return _create_coding_attempt(
        application_root=launch.application_root, application_id=launch.application_id,
        catalog=catalog, generation=token_hex(16), model=model, stream_fn=stream_fn, tools=tools,
        session_discovery=session_discovery, owned_transcripts=True,
        profile_id=CODING_MANAGED_APPLICATION_PROFILE_ID, managed_selection=True,
        managed_mux=managed_mux,
        output_capture_factory=output_capture_factory,
        package_product_runtime_factory_for_session=(
            package_product_runtime_factory_for_session
        ),
    )


def create_coding_managed_launch(
    invocation: ManagedChildInvocationV1, *, application_id: str, endpoint: str,
    cwd_sessions: Path, home_sessions: Path, session_discovery: bool = False,
) -> CodingLocalLaunchV1:
    """Bind Coding to exactly the invocation workspace and managed layout.

    Session roots remain explicit and pass the existing G16 disjoint-root
    checks. They are not decoded from the neutral message or inferred from cwd;
    the canonical shared default catalog must be admitted separately before
    managed CLI activation. No factory or model selection comes from this value.
    """
    _require_managed_product_invocation(invocation, "coding")
    paths = _resolve_managed_invocation_paths(invocation)
    launch = CodingLocalLaunchV1(
        CodingHostedLaunchV1(
            Path(invocation.service.host_root), Path(paths.application), application_id,
            cwd_sessions, home_sessions,
        ),
        Path(paths.connection), endpoint, session_discovery=session_discovery,
    )
    require_separate_managed_session_storage(invocation, cwd_sessions, home_sessions)
    return launch


__all__ = ["CodingManagedApplicationLaunchV1", "create_coding_managed_attempt", "create_coding_managed_launch"]
