"""Fixed preparation for the existing Product continuity attempt object.

The attempt owns its state, dependent resources and settlement from preparation
through publication.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from secrets import token_hex
from typing import ClassVar, Generic, TypeVar

from loushang.appservice import (
    ApplicationContinuityError,
    ApplicationContinuityErrorCodeV1,
    ApplicationContinuityLeaseV1,
    ApplicationContinuityStoreV1,
)
from loushang.appservice.continuity_file import JsonFileApplicationContinuityStoreV1
from loushang.foundation._owned_tasks import _join_failure_first

from .._ownership import _settle_failed_product_construction
from ..application import HostedApplicationError, _require_hosted_timeouts
from ..catalog import AppHostCatalogV1
from ..continuity import (
    HostedApplicationContinuityActivationV1,
    HostedApplicationContinuityAttemptV1,
    HostedApplicationContinuityRequestV1,
    HostedApplicationContinuityRuntimeV1,
    _ContinuityAttemptLifecycle,
    _join_runtime,
    _require_continuity_identities,
    _require_continuity_store,
    create_hosted_application_continuity_attempt,
)
from ..runtime import AppHostRuntimeV1
from ._foreground_application import (
    _ForegroundApplicationBinding,
    _ForegroundApplicationInput,
    _ForegroundProductOwner,
)

ForegroundT = TypeVar("ForegroundT", bound=_ForegroundApplicationInput)
_ContinuityRequestT = TypeVar("_ContinuityRequestT")
_ContinuityAttemptT = TypeVar("_ContinuityAttemptT")


def _create_installed_continuity_attempt(
    *, application_id: str, application_root: Path, foreground: ForegroundT,
    make_request: Callable[..., _ContinuityRequestT],
    make_attempt: Callable[[_ContinuityRequestT], _ContinuityAttemptT],
) -> _ContinuityAttemptT:
    """Bind a new owner epoch to the stored application without opening the store."""
    return make_attempt(make_request(
        activation=HostedApplicationContinuityActivationV1(),
        foreground=foreground, application_id=application_id,
        owner_epoch=token_hex(16),
        store=JsonFileApplicationContinuityStoreV1(application_root),
    ))


@dataclass(frozen=True)
class _ProductContinuityRequest(Generic[ForegroundT]):
    __slots__ = ()

    activation: HostedApplicationContinuityActivationV1
    foreground: ForegroundT
    application_id: str
    owner_epoch: str
    store: ApplicationContinuityStoreV1 = field(repr=False)
    phase_timeout_seconds: float = 10.0

    _foreground_type: ClassVar[type[_ForegroundApplicationInput]]
    _continuity_label: ClassVar[str]
    _foreground_label: ClassVar[str]

    def __post_init__(self) -> None:
        label = self._continuity_label
        if type(self.activation) is not HostedApplicationContinuityActivationV1:
            raise TypeError(f"{label} requires explicit activation")
        if type(self.foreground) is not self._foreground_type:
            raise TypeError(f"invalid {self._foreground_label} request")
        _require_continuity_identities(
            self.application_id, self.owner_epoch, self.foreground.managed_mux, label=label,
        )
        _require_continuity_store(self.store, label=label)
        _require_hosted_timeouts(self.phase_timeout_seconds, label=label)


class _ProductContinuityAttempt(_ContinuityAttemptLifecycle, Generic[ForegroundT]):
    __slots__ = (
        "_catalog",
        "_close_lock",
        "_close_task",
        "_closed",
        "_continuity",
        "_continuity_runtime",
        "_lease",
        "_open_lock",
        "_open_task",
        "_product_factory",
        "_request",
        "_runtime",
        "_settled",
        "_transferred",
    )

    _request: _ProductContinuityRequest[ForegroundT]
    _product_factory: _ForegroundProductOwner
    _foreground_binding: _ForegroundApplicationBinding[ForegroundT]
    _prefix_cleanup_error: ClassVar[str]

    def _initialize_product_continuity_state(
        self, request: _ProductContinuityRequest[ForegroundT],
    ) -> None:
        self._request = request
        self._product_factory = self._foreground_binding.make_product_factory(request.foreground)
        self._catalog: AppHostCatalogV1 | None = None
        self._runtime: AppHostRuntimeV1 | None = None
        self._lease: ApplicationContinuityLeaseV1 | None = None
        self._continuity: HostedApplicationContinuityAttemptV1 | None = None
        self._continuity_runtime: HostedApplicationContinuityRuntimeV1 | None = None
        self._open_lock = asyncio.Lock()
        self._close_lock = asyncio.Lock()
        self._open_task: asyncio.Task[HostedApplicationContinuityRuntimeV1] | None = (
            None
        )
        self._close_task: asyncio.Task[None] | None = None
        self._transferred = False
        self._closed = False
        self._settled = False

    async def _open_once(self) -> HostedApplicationContinuityRuntimeV1:
        request = self._request.foreground
        binding = self._foreground_binding
        await binding.load_sessions(request.sessions)
        if self._lease is None:
            try:
                self._lease = await self._request.store.acquire(
                    application_id=self._request.application_id,
                    owner_epoch=self._request.owner_epoch,
                )
            except ApplicationContinuityError as error:
                code = (
                    "hosted_continuity_locked"
                    if error.code is ApplicationContinuityErrorCodeV1.LOCKED
                    else "hosted_continuity_unavailable"
                )
                raise HostedApplicationError(code) from None
            except BaseException:
                raise HostedApplicationError("hosted_continuity_unavailable") from None
        if self._runtime is None:
            self._catalog = await AppHostCatalogV1.admit(
                binding.catalog_input(request, self._product_factory)
            )
            self._runtime = AppHostRuntimeV1(self._catalog, request.sessions)
        if self._continuity is None:
            # Continuity binds the persisted route without creating new fixed Work.
            application = binding.application_request(
                request, self._product_factory, self._runtime, foreground_work=False,
            )
            self._continuity = create_hosted_application_continuity_attempt(
                HostedApplicationContinuityRequestV1(
                    activation=self._request.activation,
                    application=application,
                    application_id=self._request.application_id,
                    owner_epoch=self._request.owner_epoch,
                    continuity_lease=self._lease,
                    phase_timeout_seconds=self._request.phase_timeout_seconds,
                )
            )
        continuity_runtime = await self._continuity.open()
        self._continuity_runtime = continuity_runtime
        return continuity_runtime

    async def _close_once(self) -> None:
        open_task = self._open_task
        if open_task is not None and (not open_task.done()):
            with suppress(BaseException):
                await _join_runtime(open_task)
        if self._transferred:
            return
        if self._continuity_runtime is not None:
            report = await self._continuity_runtime.shutdown()
            if not report.completed:
                raise HostedApplicationError(self._prefix_cleanup_error)
        elif self._continuity is not None:
            await self._continuity.close()
        else:
            try:
                await _settle_failed_product_construction(
                    self._runtime,
                    self._catalog,
                    self._product_factory,
                    failure=RuntimeError(self._foreground_binding.cleanup_failure),
                    join_owned=_join_failure_first,
                )
            except BaseException:
                raise HostedApplicationError(self._prefix_cleanup_error) from None
            if self._lease is not None:
                try:
                    await self._lease.close()
                except BaseException:
                    raise HostedApplicationError(self._prefix_cleanup_error) from None
        self._settled = True
