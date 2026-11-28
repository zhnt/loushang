"""Optional foreground AppHost/AppService composition for G12."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Protocol, TypeVar

from loushang.appserver.client import AppServicePortV1, SessionDiscoveryPortV1
from loushang.appservice import (
    AppServiceV1,
    HostedSessionResolverV1,
    InProcessAppClientV1,
)
from loushang.appservice.continuity import require_application_id
from loushang.appservice.discovery_ports import (
    HostedSessionDiscoveryBindingV1,
    require_discovery_context,
)
from loushang.appservice.execution_service import HostedExecutionServiceBindingV1
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.appservice.ports import HostedWorkspacePort
from loushang.foundation._owned_tasks import (
    _join_failure_first,
)
from loushang.foundation._owned_tasks import (
    _observe_task_result as _observe_background_result,
)
from loushang.foundation._owned_tasks import (
    _task_failed_or_cancelled as _phase_task_failed,
)

from ._ownership import _report_task_needs_retry, _require_async_method
from .contracts import AppHostShutdownBudgetV1, AppHostShutdownReportV1

if TYPE_CHECKING:
    from loushang.appservice import client_scope

HOSTED_APPLICATION_CONTRACT_VERSION = "loushang.apphost.application/v1"

_STABLE_ID = re.compile(r"[a-z0-9](?:[a-z0-9._-]{0,127})\Z")
_OPAQUE_TOKEN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._~-]{0,511})\Z")
_CONSTRUCTION_TOKEN = object()


def _validate_application_launch_roots(
    application_id: str,
    host_root: Path,
    application_root: Path,
    *session_roots: Path,
    canonical_error: str,
    missing_error: str,
) -> None:
    """Check application identity and canonical deployment roots before admission."""
    require_application_id(application_id)
    for path in (host_root, application_root, *session_roots):
        if not isinstance(path, Path) or not path.is_absolute() or path != path.resolve():
            raise ValueError(canonical_error)
    if not host_root.is_dir() or not application_root.parent.is_dir():
        raise ValueError(missing_error)


class HostedApplicationShutdownPhase(str, Enum):
    """Dependency-ordered G12 application shutdown phases."""

    SERVICE = "service"
    APPHOST = "apphost"
    PRODUCT = "product"


class HostedApplicationError(RuntimeError):
    """Stable optional-composition failure without nested exception text."""

    def __init__(self, code: str) -> None:
        if _STABLE_ID.fullmatch(code) is None:
            raise ValueError("invalid hosted application error code")
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class HostedApplicationActivationV1:
    """Unforgeable-by-omission typed activation selected by trusted composition."""

    contract_version: str = HOSTED_APPLICATION_CONTRACT_VERSION

    def __post_init__(self) -> None:
        if self.contract_version != HOSTED_APPLICATION_CONTRACT_VERSION:
            raise ValueError("unsupported hosted application activation")


class HostedApplicationAppHostPortV1(Protocol):
    """The exact AppHost shutdown capability owned by the composition."""

    async def shutdown(
        self,
        budget: AppHostShutdownBudgetV1,
    ) -> AppHostShutdownReportV1: ...


class HostedApplicationProductOwnerV1(Protocol):
    """Product construction-debt owner settled after AppHost."""

    async def close(self) -> None: ...


@dataclass(frozen=True, slots=True)
class HostedApplicationRequestV1:
    """Complete explicit input for one foreground hosted application."""

    activation: HostedApplicationActivationV1
    product_id: str
    generation_id: str
    apphost: HostedApplicationAppHostPortV1
    resolver: HostedSessionResolverV1
    product_owner: HostedApplicationProductOwnerV1
    shutdown_budget: AppHostShutdownBudgetV1
    phase_timeout_seconds: float = 10.0
    service_close_timeout_seconds: float = 10.0
    service_id_factory: Callable[[], str] | None = None
    discovery: HostedSessionDiscoveryBindingV1 | None = None
    execution: HostedExecutionServiceBindingV1 | None = None
    workspaces: HostedWorkspacePort | None = None
    managed_mux: ManagedMuxServiceBindingV1 | None = None

    def __post_init__(self) -> None:
        require_discovery_context(self.discovery, self.product_id, self.generation_id)
        if self.execution is not None and type(self.execution) is not HostedExecutionServiceBindingV1:
            raise TypeError("invalid execution activation")
        if self.managed_mux is not None and type(self.managed_mux) is not ManagedMuxServiceBindingV1:
            raise TypeError("invalid managed Mux activation")
        if type(self.activation) is not HostedApplicationActivationV1:
            raise TypeError("hosted application requires explicit activation")
        if _STABLE_ID.fullmatch(self.product_id) is None:
            raise ValueError("invalid hosted application Product identity")
        if _OPAQUE_TOKEN.fullmatch(self.generation_id) is None:
            raise ValueError("invalid hosted application generation identity")
        _require_async_method(self.apphost, "shutdown", label="hosted application")
        _require_async_method(self.resolver, "open_session", label="hosted application")
        _require_async_method(self.product_owner, "close", label="hosted application")
        if type(self.shutdown_budget) is not AppHostShutdownBudgetV1:
            raise TypeError("invalid hosted application shutdown budget")
        for value in (
            self.phase_timeout_seconds,
            self.service_close_timeout_seconds,
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 < value <= 60
            ):
                raise ValueError("invalid hosted application timeout")
        if self.service_id_factory is not None and not callable(
            self.service_id_factory
        ):
            raise TypeError("invalid hosted application ID factory")


@dataclass(frozen=True, slots=True)
class HostedApplicationShutdownReportV1:
    """Bounded owner-specific G12 settlement facts."""

    completed: bool
    timed_out_phases: tuple[HostedApplicationShutdownPhase, ...]
    failed_phases: tuple[HostedApplicationShutdownPhase, ...]
    apphost_shutdown: AppHostShutdownReportV1 | None
    product_cleanup_complete: bool
    contract_version: str = HOSTED_APPLICATION_CONTRACT_VERSION

    def __post_init__(self) -> None:
        if (
            type(self.completed) is not bool
            or type(self.product_cleanup_complete) is not bool
        ):
            raise TypeError("invalid hosted application shutdown report")
        if self.contract_version != HOSTED_APPLICATION_CONTRACT_VERSION:
            raise ValueError("unsupported hosted application shutdown report")
        for values in (self.timed_out_phases, self.failed_phases):
            if (
                not isinstance(values, tuple)
                or any(
                    type(item) is not HostedApplicationShutdownPhase for item in values
                )
                or len(values) != len(set(values))
            ):
                raise ValueError("invalid hosted application shutdown phases")
        if set(self.timed_out_phases).intersection(self.failed_phases):
            raise ValueError("duplicate hosted application shutdown phase")
        if self.apphost_shutdown is not None and type(self.apphost_shutdown) is not (
            AppHostShutdownReportV1
        ):
            raise TypeError("invalid nested AppHost shutdown report")
        expected = (
            not self.timed_out_phases
            and not self.failed_phases
            and self.apphost_shutdown is not None
            and self.apphost_shutdown.completed
            and self.product_cleanup_complete
        )
        if self.completed != expected:
            raise ValueError("inconsistent hosted application shutdown report")


class HostedApplicationRuntimeV1:
    """Sole owner of one foreground AppService/AppHost lifecycle."""

    __slots__ = (
        "_accepting",
        "_apphost",
        "_client",
        "_client_borrowed",
        "_control_lock",
        "_phase_tasks",
        "_phase_timeout_seconds",
        "_product_owner",
        "_scoped_clients",
        "_scope_close_timeout",
        "_service",
        "_shutdown_budget",
        "_shutdown_task",
        "generation_id",
        "product_id",
    )

    def __init__(
        self,
        request: HostedApplicationRequestV1,
        service: AppServiceV1 | None,
        *,
        _construction_token: object,
    ) -> None:
        if _construction_token is not _CONSTRUCTION_TOKEN:
            raise TypeError("hosted application requires its factory")
        self.product_id = request.product_id
        self.generation_id = request.generation_id
        self._apphost = request.apphost
        self._product_owner = request.product_owner
        self._shutdown_budget = request.shutdown_budget
        self._phase_timeout_seconds = float(request.phase_timeout_seconds)
        self._service = service
        self._client = None if service is None else InProcessAppClientV1(service)
        self._client_borrowed = False
        self._scoped_clients: client_scope.ScopedAppServiceV1 | None = None
        self._scope_close_timeout = float(request.service_close_timeout_seconds)
        self._accepting = True
        self._control_lock = asyncio.Lock()
        self._shutdown_task: asyncio.Task[HostedApplicationShutdownReportV1] | None = (
            None
        )
        self._phase_tasks: dict[
            HostedApplicationShutdownPhase, asyncio.Task[object]
        ] = {}

    @property
    def client(self) -> AppServicePortV1:
        """Return the non-owning transport-neutral client view."""

        if self._scoped_clients is not None:
            raise HostedApplicationError("hosted_application_client_mode_conflict")
        client = self._client
        if client is None:
            raise HostedApplicationError("hosted_application_not_ready")
        self._client_borrowed = True
        return client

    @property
    def discovery_client(self) -> SessionDiscoveryPortV1 | None:
        if not self._accepting:
            raise HostedApplicationError("hosted_application_not_ready")
        self.client  # Shares the legacy borrow/mode fence, even before first query.
        assert self._service is not None
        return self._service.discovery_client

    @property
    def execution_enabled(self) -> bool:
        return self._service is not None and self._service._execution_registry is not None

    @property
    def managed_mux_instance(self) -> str | None:
        binding = None if self._service is None else self._service._managed_mux
        return None if binding is None else binding.instance_id

    @property
    def managed_mux_close_enabled(self) -> bool:
        binding = None if self._service is None else self._service._managed_mux
        return binding is not None and binding.closing is not None

    def enable_client_scopes(self) -> None:
        """Select scoped authority after recovery and before borrowing any client.

        An already borrowed legacy capability cannot be revoked by changing
        this getter, so activation fails even when that client was never used.
        Repeating the same explicit activation does not create another owner.
        """
        if (
            not self._accepting
            or self._service is None
            or self._shutdown_task is not None
        ):
            raise HostedApplicationError("hosted_application_not_ready")
        if self._client_borrowed:
            raise HostedApplicationError("hosted_application_client_mode_conflict")
        if self._scoped_clients is None:
            from loushang.appservice.client_scope import ScopedAppServiceV1

            self._scoped_clients = ScopedAppServiceV1(
                self._service, close_timeout=self._scope_close_timeout
            )
            self._client = None

    async def _publish_client_scopes(self, prepare: Callable[[], None]) -> None:
        """Settle an unpublished application if preparation or activation fails."""
        try:
            prepare()
            self.enable_client_scopes()
        except BaseException:
            await self.close()
            raise

    def open_client_scope(self) -> client_scope.ScopedAppServicePortV1:
        """Create one owned client through the explicitly selected mode."""
        if not self._accepting or self._shutdown_task is not None:
            raise HostedApplicationError("hosted_application_not_ready")
        if self._scoped_clients is None:
            raise HostedApplicationError("hosted_application_client_scopes_not_enabled")
        return self._scoped_clients.open_client_scope()

    def fence_client_scopes(self) -> None:
        """Stop admission before asynchronous connection/application settlement."""
        if self._scoped_clients is None:
            raise HostedApplicationError("hosted_application_client_scopes_not_enabled")
        self._accepting = False
        self._scoped_clients.fence()

    @property
    def accepting(self) -> bool:
        return self._accepting

    @property
    def continuity_revision(self) -> int | None:
        service = self._service
        return None if service is None else service.continuity_revision

    def _adopt_service(self, service: AppServiceV1, *, _token: object) -> None:
        if _token is not _CONSTRUCTION_TOKEN:
            raise TypeError("hosted application requires its factory")
        if (
            type(service) is not AppServiceV1
            or self._service is not None
            or not self._accepting
            or self._shutdown_task is not None
        ):
            raise HostedApplicationError("hosted_application_not_ready")
        self._service = service
        self._client = InProcessAppClientV1(service)

    async def shutdown(self) -> HostedApplicationShutdownReportV1:
        """Fence and settle every owner; an incomplete report is retryable."""

        async with self._control_lock:
            task = self._shutdown_task
            if task is None or _report_task_needs_retry(task):
                task = asyncio.create_task(self._shutdown_once())
                task.add_done_callback(_observe_background_result)
                self._shutdown_task = task
        return await _join_owned(task)

    async def close(self) -> None:
        report = await self.shutdown()
        if not report.completed:
            raise HostedApplicationError("hosted_application_cleanup_incomplete")

    async def _shutdown_once(self) -> HostedApplicationShutdownReportV1:
        self._accepting = False
        timed_out: list[HostedApplicationShutdownPhase] = []
        failed: list[HostedApplicationShutdownPhase] = []

        service = self._service
        service_result = "completed"
        if service is not None:
            service_result, _ = await _run_owned_shutdown_phase(
                self._phase_tasks,
                HostedApplicationShutdownPhase.SERVICE,
                service.close,
                timeout_seconds=self._phase_timeout_seconds,
            )
        if service_result == "timed_out":
            timed_out.append(HostedApplicationShutdownPhase.SERVICE)
        elif service_result == "failed":
            failed.append(HostedApplicationShutdownPhase.SERVICE)
        if service_result != "completed":
            return _shutdown_report(timed_out, failed, None, False)

        apphost_report: AppHostShutdownReportV1 | None = None
        apphost_result, raw_report = await self._run_apphost_phase()
        if apphost_result == "timed_out":
            timed_out.append(HostedApplicationShutdownPhase.APPHOST)
        elif apphost_result == "failed":
            failed.append(HostedApplicationShutdownPhase.APPHOST)
        else:
            apphost_report = raw_report
            if apphost_report is None or not apphost_report.completed:
                failed.append(HostedApplicationShutdownPhase.APPHOST)
        if timed_out or failed:
            return _shutdown_report(timed_out, failed, apphost_report, False)

        product_result, _ = await _run_owned_shutdown_phase(
            self._phase_tasks,
            HostedApplicationShutdownPhase.PRODUCT,
            self._product_owner.close,
            timeout_seconds=self._phase_timeout_seconds,
        )
        if product_result == "timed_out":
            timed_out.append(HostedApplicationShutdownPhase.PRODUCT)
        elif product_result == "failed":
            failed.append(HostedApplicationShutdownPhase.PRODUCT)
        return _shutdown_report(
            timed_out,
            failed,
            apphost_report,
            product_result == "completed",
        )

    async def _run_apphost_phase(
        self,
    ) -> tuple[str, AppHostShutdownReportV1 | None]:
        outcome, raw = await _run_owned_shutdown_phase(
            self._phase_tasks,
            HostedApplicationShutdownPhase.APPHOST,
            lambda: self._apphost.shutdown(self._shutdown_budget),
            timeout_seconds=self._phase_timeout_seconds,
            needs_retry=_apphost_phase_needs_retry,
        )
        if outcome != "completed":
            return outcome, None
        if type(raw) is not AppHostShutdownReportV1:
            return "failed", None
        return "completed", raw


def create_hosted_application_runtime(
    request: HostedApplicationRequestV1,
) -> HostedApplicationRuntimeV1:
    """Construct the explicit G12 lifecycle owner without installed activation."""

    if type(request) is not HostedApplicationRequestV1:
        raise TypeError("invalid hosted application request")
    if request.managed_mux is not None:
        raise ValueError("managed Mux requires application continuity")
    service = AppServiceV1(
        product_id=request.product_id,
        resolver=request.resolver,
        workspaces=request.workspaces,
        id_factory=request.service_id_factory,
        close_timeout_seconds=request.service_close_timeout_seconds,
        discovery=request.discovery,
        execution=request.execution,
    )
    return HostedApplicationRuntimeV1(
        request,
        service,
        _construction_token=_CONSTRUCTION_TOKEN,
    )


def _create_unpublished_hosted_application_runtime(
    request: HostedApplicationRequestV1,
) -> HostedApplicationRuntimeV1:
    """Own G12 dependencies before a recovered AppService can be published."""

    if type(request) is not HostedApplicationRequestV1:
        raise TypeError("invalid hosted application request")
    return HostedApplicationRuntimeV1(
        request,
        None,
        _construction_token=_CONSTRUCTION_TOKEN,
    )


def _adopt_recovered_appservice(
    runtime: HostedApplicationRuntimeV1,
    service: AppServiceV1,
) -> None:
    runtime._adopt_service(service, _token=_CONSTRUCTION_TOKEN)


def _shutdown_report(
    timed_out: list[HostedApplicationShutdownPhase],
    failed: list[HostedApplicationShutdownPhase],
    apphost: AppHostShutdownReportV1 | None,
    product_complete: bool,
) -> HostedApplicationShutdownReportV1:
    timed_out_tuple = tuple(timed_out)
    failed_tuple = tuple(failed)
    return HostedApplicationShutdownReportV1(
        completed=(
            not timed_out_tuple
            and not failed_tuple
            and apphost is not None
            and apphost.completed
            and product_complete
        ),
        timed_out_phases=timed_out_tuple,
        failed_phases=failed_tuple,
        apphost_shutdown=apphost,
        product_cleanup_complete=product_complete,
    )


_join_owned = _join_failure_first


_PhaseT = TypeVar("_PhaseT")


async def _run_owned_shutdown_phase(
    tasks: dict[_PhaseT, asyncio.Task[object]],
    phase: _PhaseT,
    callback: Callable[[], Coroutine[Any, Any, object]],
    *,
    timeout_seconds: float,
    needs_retry: Callable[[asyncio.Task[object]], bool] = _phase_task_failed,
) -> tuple[Literal["completed", "failed", "timed_out"], object | None]:
    """Keep a timed-out phase owned, and retry only a terminal failure."""
    task = tasks.get(phase)
    if task is None or needs_retry(task):
        task = asyncio.create_task(callback())
        task.add_done_callback(_observe_background_result)
        tasks[phase] = task
    try:
        async with asyncio.timeout(timeout_seconds):
            return "completed", await asyncio.shield(task)
    except TimeoutError:
        return "timed_out", None
    except asyncio.CancelledError:
        raise
    except BaseException:
        return "failed", None


def _apphost_phase_needs_retry(task: asyncio.Task[object]) -> bool:
    if not task.done():
        return False
    if task.cancelled() or task.exception() is not None:
        return True
    result = task.result()
    return type(result) is not AppHostShutdownReportV1 or not result.completed


__all__ = [
    "HOSTED_APPLICATION_CONTRACT_VERSION",
    "HostedApplicationActivationV1",
    "HostedApplicationAppHostPortV1",
    "HostedApplicationError",
    "HostedApplicationProductOwnerV1",
    "HostedApplicationRequestV1",
    "HostedApplicationRuntimeV1",
    "HostedApplicationShutdownPhase",
    "HostedApplicationShutdownReportV1",
    "create_hosted_application_runtime",
]
