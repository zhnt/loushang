from __future__ import annotations

import asyncio
import errno
import inspect
import os
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Generic, Literal, Protocol, TypeVar, cast

from loushang.foundation._owned_tasks import (
    _observe_task_result,
)
from loushang.harness.runtime import (
    CancelledSessionOperation,
    FileCopy,
    SessionOperationCandidate,
    SessionOperationCoordinator,
    SessionOperationFailure,
    SessionOperationPhase,
    SessionOperationResult,
    SessionTransitionHost,
    VerifiedFileCopy,
    copy_file_exclusive,
    stage_file_import,
)

SessionT = TypeVar("SessionT")
PayloadT = TypeVar("PayloadT")
EntryT = TypeVar("EntryT")
SessionLifecycleReason = str
MissingCwdPolicy = Literal["error", "fallback"]

SessionCallback = Callable[[SessionT], Awaitable[None] | None]
TransitionCandidateCallback = Callable[
    [SessionT, SessionT | None, "SessionLifecycleTransition"],
    Awaitable[None] | None,
]
TransitionReleaseCallback = Callable[
    [SessionT, SessionT | None, "SessionLifecycleTransition"],
    Awaitable[None] | None,
]
LifecycleCallback = Callable[[], Awaitable[None] | None]
def _absolute_path_preserving_leaf(path: str | Path) -> Path:
    absolute = Path(os.path.abspath(Path(path).expanduser()))
    return absolute.parent.resolve(strict=False) / absolute.name


@dataclass(frozen=True)
class SessionLifecycleTransition:
    """A product-neutral active-session transition request."""

    reason: SessionLifecycleReason
    cwd: str | None = None
    target_session_ref: str | None = None
    parent_session_ref: str | None = None
    fork_entry_id: str | None = None
    fork_position: str | None = None
    metadata: Mapping[str, object] = field(default_factory=dict)


ImportCandidate = Callable[
    [SessionT | None, SessionLifecycleTransition], Awaitable[SessionT]
]
ImportCandidateFactory = Callable[
    [Path, Path, str | None, str | None], ImportCandidate[SessionT] | None
]


@dataclass(frozen=True)
class SessionLifecycleDecision:
    """A hook result that can cancel a pending lifecycle transition."""

    cancelled: bool = False


@dataclass(frozen=True)
class SessionCwdIssue:
    session_cwd: str
    session_ref: str | None = None
    fallback_cwd: str | None = None


class MissingSessionCwdError(RuntimeError):
    def __init__(self, issue: SessionCwdIssue) -> None:
        message = f"Session cwd is not available: {issue.session_cwd}"
        if issue.session_ref is not None:
            message = f"{message} ({issue.session_ref})"
        if issue.fallback_cwd is not None:
            message = f"{message}. Fallback cwd: {issue.fallback_cwd}"
        super().__init__(message)
        self.issue = issue


class PreparedSessionOperationStateError(RuntimeError):
    """Raised when a staged session operation is consumed more than once."""


class SessionLifecyclePreparationCancelledError(RuntimeError):
    """Raised when a lifecycle hook rejects a requested staged candidate."""


class _RetainedPreparationResult(Protocol):
    async def abort(self) -> None: ...


class _RetryablePreparationDebt(Protocol):
    async def retry_cleanup(self) -> None: ...


_RetainedResultT = TypeVar("_RetainedResultT", bound=_RetainedPreparationResult)


class PreparedSessionLifecycleOperation(Generic[SessionT, PayloadT]):
    """Own one unpublished session candidate until commit or abort."""

    def __init__(
        self,
        *,
        runtime: SessionLifecycleRuntime[SessionT, PayloadT],
        transition: SessionLifecycleTransition,
        previous: SessionT | None,
        candidate: SessionOperationCandidate[SessionT, PayloadT | None],
    ) -> None:
        self._runtime = runtime
        self._transition = transition
        self._previous = previous
        self._candidate = candidate
        self._state: Literal["prepared", "consuming", "consumed", "aborting", "closed"] = "prepared"
        self._abort_task: asyncio.Task[None] | None = None

    @property
    def consumed(self) -> bool:
        return self._state == "consumed"

    async def consume(self) -> SessionOperationResult[SessionT, PayloadT | None]:
        if self._state != "prepared":
            raise PreparedSessionOperationStateError(
                f"prepared session operation is {self._state}"
            )
        self._state = "consuming"
        try:
            result = await self._runtime._consume_prepared(
                transition=self._transition,
                previous=self._previous,
                candidate=replace(self._candidate, rollback=self._rollback_unpublished),
                on_delivered=self._mark_delivered,
            )
        except BaseException:
            if self._state == "consuming":
                self._state = "aborting"
            if self._state == "aborting":
                # The coordinator has released its transition lock. Product
                # cleanup may acquire that lock from the retained abort task.
                await self.abort()
            raise
        self._state = "consumed"
        return result

    def _mark_delivered(self) -> None:
        # Called before product activation, while the transition owns the slot.
        # Delivery remains true even if a later hook replaces the current slot.
        self._state = "consumed"

    async def _rollback_unpublished(self) -> None:
        # Called under the coordinator's transition lock: retain responsibility
        # in consuming (including during failure observers), then switch to
        # aborting and join cleanup after _consume_prepared has unwound.
        return None

    async def abort(self) -> None:
        if self._state not in {"prepared", "aborting"}:
            return
        self._state = "aborting"
        task = self._abort_task
        if task is None or (task.done() and (task.cancelled() or task.exception() is not None)):
            # Retain the cleanup independently of any individual close waiter.
            # A failed attempt stays aborting and retries the same candidate.
            task = asyncio.Task(self._abort_candidate(), loop=asyncio.get_running_loop())
            self._abort_task = task
            task.add_done_callback(self._observe_abort)
        await asyncio.shield(task)

    async def _abort_candidate(self) -> None:
        if self._candidate.rollback is not None:
            await _maybe_await(self._candidate.rollback())
        self._state = "closed"

    _observe_abort = staticmethod(_observe_task_result)

    async def close(self) -> None:
        await self.abort()


@dataclass(frozen=True)
class ForkProfile:
    """Product-configurable fork-position contract.

    Harness provides a conservative default that forks *at* the selected entry.
    Products can opt into additional positions, such as Coding's ``before``
    behavior, by adding the position and injecting a matching target resolver.
    """

    default_position: str = "at"
    supported_positions: frozenset[str] = frozenset({"at"})

    def __post_init__(self) -> None:
        if not self.default_position:
            raise ValueError("Fork profile default_position must not be blank")
        if not self.supported_positions:
            raise ValueError("Fork profile must support at least one position")
        if self.default_position not in self.supported_positions:
            raise ValueError(
                "Fork profile default_position must be one of supported_positions"
            )

    def resolve_position(self, position: str | None) -> str:
        resolved = self.default_position if position is None else position
        if resolved not in self.supported_positions:
            supported = ", ".join(sorted(self.supported_positions))
            raise ValueError(
                f"Unsupported fork position: {resolved}. Supported positions: {supported}"
            )
        return resolved


DEFAULT_FORK_PROFILE = ForkProfile()


@dataclass(frozen=True)
class ForkSelection(Generic[PayloadT]):
    """Resolved fork target plus optional product presentation payload."""

    target_entry_id: str | None
    payload: PayloadT | None = None


class SessionLifecycleStore(Protocol[SessionT]):
    """Product storage/session port used by the lifecycle runtime.

    ``restore`` may raise :class:`MissingSessionCwdError` before constructing a
    Product session. This lets a store validate restored metadata without
    starting Product resources that would immediately be discarded.
    """

    async def create(
        self,
        current_session: SessionT | None,
        transition: SessionLifecycleTransition,
        *,
        cwd: str,
        parent_session_ref: str | None,
    ) -> SessionT: ...

    async def restore(
        self,
        current_session: SessionT | None,
        transition: SessionLifecycleTransition,
        session_ref: str | Path,
        *,
        cwd_override: str | None = None,
    ) -> SessionT: ...

    async def fork(
        self,
        session: SessionT,
        transition: SessionLifecycleTransition,
        target_entry_id: str | None,
    ) -> SessionT: ...

    def get_cwd(self, session: SessionT) -> str: ...

    def get_session_ref(self, session: SessionT) -> str | None: ...

    def get_leaf_entry_id(self, session: SessionT) -> str | None: ...


ForkTargetResolver = Callable[[SessionT, str, str], ForkSelection[PayloadT]]
BeforeTransitionHook = Callable[
    [SessionT | None, SessionLifecycleTransition],
    Awaitable[SessionLifecycleDecision | None] | SessionLifecycleDecision | None,
]
FailureHook = Callable[
    [SessionOperationFailure[SessionT], SessionLifecycleTransition],
    Awaitable[None] | None,
]


@dataclass(frozen=True)
class SessionLifecycleHooks(Generic[SessionT, PayloadT]):
    """Product lifecycle effects around common transition transactions."""

    before_transition: BeforeTransitionHook[SessionT] | None = None
    prepare_session: TransitionCandidateCallback[SessionT] | None = None
    activate_session: TransitionCandidateCallback[SessionT] | None = None
    before_release: TransitionReleaseCallback[SessionT] | None = None
    dispose_session: SessionCallback[SessionT] | None = None
    after_commit: (
        Callable[
            [
                SessionOperationResult[SessionT, PayloadT | None],
                SessionLifecycleTransition,
            ],
            Awaitable[None] | None,
        ]
        | None
    ) = None
    on_failure: FailureHook[SessionT] | None = None


class SessionLifecycleRuntime(Generic[SessionT, PayloadT]):
    """Reusable active-session lifecycle coordinator.

    It coordinates storage operations and active-session replacement without
    knowing transcript formats, product hooks, extension event classes, UI, or
    fork-content semantics. Products implement those details through ports.
    """

    def __init__(
        self,
        *,
        store: SessionLifecycleStore[SessionT],
        hooks: SessionLifecycleHooks[SessionT, PayloadT],
        current_session: SessionT | None = None,
        fork_profile: ForkProfile = DEFAULT_FORK_PROFILE,
        fork_target_resolver: ForkTargetResolver[SessionT, PayloadT] | None = None,
        copy_file: FileCopy = copy_file_exclusive,
        verified_copy_file: VerifiedFileCopy | None = None,
        prepare_import_candidate: ImportCandidateFactory[SessionT] | None = None,
        mark_candidate_delivered: Callable[[SessionT], None] | None = None,
    ) -> None:
        if hooks.dispose_session is None:
            raise ValueError("Session lifecycle hooks require dispose_session.")
        self.store = store
        self._mark_candidate_delivered = mark_candidate_delivered
        self.hooks = hooks
        self._dispose_session = hooks.dispose_session
        self.fork_profile = fork_profile
        self._fork_target_resolver = fork_target_resolver or _default_fork_target
        self._copy_file = copy_file
        self._verified_copy_file = verified_copy_file
        self._prepare_import_candidate = prepare_import_candidate
        self._host = SessionTransitionHost(
            current_session,
            dispose=self._dispose_session,
        )
        self._operations = SessionOperationCoordinator(self._host)
        # Explicit retained-preparation users share this original runtime.
        # Ordinary prepare_restore/import/dispose keep their existing behavior.
        self._retained_preparation_tasks: set[asyncio.Task[_RetainedPreparationResult]] = set()
        self._retained_delivery_tasks: dict[
            PreparedSessionLifecycleOperation[SessionT, PayloadT],
            asyncio.Task[SessionOperationResult[SessionT, PayloadT | None]],
        ] = {}
        self._retained_prepared_operations: set[PreparedSessionLifecycleOperation[SessionT, PayloadT]] = set()
        self._retained_preparation_debts: list[_RetryablePreparationDebt] = []
        self._retained_preparation_loop: asyncio.AbstractEventLoop | None = None


    @property
    def current_session(self) -> SessionT | None:
        return self._host.current

    @property
    def transition_host(self) -> SessionTransitionHost[SessionT]:
        """Expose the shared host for product-only serialized operations."""

        return self._host

    @property
    def session(self) -> SessionT:
        current = self.current_session
        if current is None:
            raise RuntimeError("No active session")
        return current

    def set_rebind_session(self, callback: SessionCallback[SessionT] | None) -> None:
        self._host.set_rebind(callback)

    def set_before_session_invalidate(self, callback: LifecycleCallback | None) -> None:
        self._host.set_before_invalidate(callback)

    def subscribe_before_session_invalidate(
        self, callback: LifecycleCallback
    ) -> Callable[[], None]:
        return self._host.subscribe_before_invalidate(callback)

    def subscribe_after_session_invalidate(
        self, callback: LifecycleCallback
    ) -> Callable[[], None]:
        return self._host.subscribe_after_invalidate(callback)

    async def new(
        self,
        *,
        cwd: str | None = None,
        parent_session_ref: str | None = None,
        metadata: Mapping[str, object] | None = None,
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        async with self._host.transition():
            resolved_cwd = cwd
            if resolved_cwd is None:
                current = self.session
                resolved_cwd = self.store.get_cwd(current)
            transition = SessionLifecycleTransition(
                reason="new",
                cwd=resolved_cwd,
                parent_session_ref=parent_session_ref,
                metadata=metadata or {},
            )
            return await self._run(
                transition,
                lambda current: self.store.create(
                    current,
                    transition,
                    cwd=resolved_cwd,
                    parent_session_ref=parent_session_ref,
                ),
            )

    async def restore(
        self,
        session_ref: str | Path,
        *,
        fallback_cwd: str | None = None,
        missing_cwd: MissingCwdPolicy = "error",
        metadata: Mapping[str, object] | None = None,
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        transition = SessionLifecycleTransition(
            reason="resume",
            target_session_ref=str(session_ref),
            metadata=metadata or {},
        )

        return await self._run(
            transition,
            lambda current: self._restore_candidate(
                current,
                transition=transition,
                session_ref=session_ref,
                fallback_cwd=fallback_cwd,
                missing_cwd=missing_cwd,
            ),
        )

    def require_retained_preparation_idle(self, *, error_prefix: str = "session") -> None:
        """Bind the original loop, prune consumed operations, then require idle."""
        loop = asyncio.get_running_loop()
        if self._retained_preparation_loop is None:
            self._retained_preparation_loop = loop
        elif self._retained_preparation_loop is not loop:
            raise RuntimeError(f"{error_prefix}_activation_loop_changed")
        self._retained_prepared_operations = {
            operation for operation in self._retained_prepared_operations if not operation.consumed
        }
        if self._retained_preparation_tasks or self._retained_prepared_operations or self._retained_preparation_debts:
            raise RuntimeError(f"{error_prefix}_activation_pending")

    async def prepare_retained_candidate(
        self,
        transition: Callable[[], SessionLifecycleTransition],
        build: Callable[[SessionT | None], Awaitable[SessionT]],
        *,
        cleanup_error_type: type[BaseException],
        bind_operation: Callable[[PreparedSessionLifecycleOperation[SessionT, PayloadT]], None],
        result_factory: Callable[[PreparedSessionLifecycleOperation[SessionT, PayloadT]], _RetainedResultT],
    ) -> _RetainedResultT:
        """Retain preparation through cancellation and native candidate cleanup.

        The cleanup exception type must expose retry_cleanup(); its original
        object remains the debt. Binding and result construction are value-only
        adapters around the original operation insertion, not execution ports.
        The transition value factory runs at its original point inside the task.
        Domain admission/idle checks remain at their original caller boundary.
        """
        async def prepare() -> _RetainedResultT:
            try:
                operation = await self._prepare_candidate(transition(), build)
            except cleanup_error_type as debt:
                self._retained_preparation_debts.append(cast(_RetryablePreparationDebt, debt))
                raise
            bind_operation(operation)
            self._retained_prepared_operations.add(operation)
            return result_factory(operation)

        task = asyncio.create_task(prepare())
        retained = cast("asyncio.Task[_RetainedPreparationResult]", task)
        self._retained_preparation_tasks.add(retained)
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            task.cancel()
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    continue
                except BaseException:
                    break
            if not task.cancelled() and task.exception() is None:
                await task.result().abort()
            raise
        finally:
            self._retained_preparation_tasks.discard(retained)

    async def consume_retained_preparation(
        self,
        operation: PreparedSessionLifecycleOperation[SessionT, PayloadT],
        *,
        error_prefix: str = "session",
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        """Deliver an owned operation while retaining its original task."""
        if operation not in self._retained_prepared_operations:
            raise RuntimeError(f"{error_prefix}_preparation_not_owned")
        if operation in self._retained_delivery_tasks:
            raise RuntimeError(f"{error_prefix}_delivery_pending")
        task = asyncio.create_task(operation.consume())
        self._retained_delivery_tasks[operation] = task
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            task.cancel()
            await self._settle_cancelled_preparation_task(task)
            raise
        finally:
            self._retained_delivery_tasks.pop(operation, None)

    @staticmethod
    async def _settle_cancelled_preparation_task(task: asyncio.Task[object]) -> None:
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                continue
            except BaseException:
                break
        if not task.cancelled():
            task.exception()

    async def abort_retained_preparation(
        self, operation: PreparedSessionLifecycleOperation[SessionT, PayloadT],
    ) -> None:
        """Abort even during close; original operation owns state and retries."""
        task = self._retained_delivery_tasks.get(operation)
        if task is not None:
            task.cancel()
            await self._settle_cancelled_preparation_task(task)
        await operation.abort()
        self._retained_prepared_operations.discard(operation)

    async def drain_retained_preparations(self, *, error_prefix: str = "session") -> None:
        """Cancel all retained tasks, join, then abort candidates and retry debts.

        This is explicitly invoked by the dependent owner. It is not added to
        the ordinary lifecycle dispose path or operation state machine.
        """
        if self._retained_preparation_loop is not None and self._retained_preparation_loop is not asyncio.get_running_loop():
            raise RuntimeError(f"{error_prefix}_activation_loop_changed")
        tasks = tuple(self._retained_preparation_tasks)
        deliveries = tuple(self._retained_delivery_tasks.items())
        for task in tasks:
            task.cancel()
        for _, delivery in deliveries:
            delivery.cancel()
        for task in tasks:
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                if not task.done():
                    raise
            except Exception:
                pass  # Preparation caller and retained debt own the failure.
            self._retained_preparation_tasks.discard(task)
        for operation, delivery in deliveries:
            await self._settle_cancelled_preparation_task(delivery)
            self._retained_delivery_tasks.pop(operation, None)
        for operation in tuple(self._retained_prepared_operations):
            await operation.abort()
            self._retained_prepared_operations.discard(operation)
        for debt in tuple(self._retained_preparation_debts):
            await debt.retry_cleanup()
            self._retained_preparation_debts.remove(debt)

    _retiring_for_reload = False

    @property
    def retiring_for_reload(self) -> bool:
        return self._retiring_for_reload

    async def reload_current(
        self, expected: SessionT, *, reference: str,
        require_idle: Callable[[bool], None],
        close_input: Callable[[], None],
        reopen: Callable[[SessionLifecycleTransition], Awaitable[SessionT]],
        validate: Callable[[SessionT], None],
    ) -> SessionT | None:
        """Retire one writer before opening its successor under the same transition."""
        host = self._host
        if host.has_pending_transitions or host.current is not expected:
            return None
        transition = SessionLifecycleTransition(reason="resume", target_session_ref=reference)
        async with host.transition():
            generation = host.transition_generation
            opened: SessionT | None = None

            def check_current(previous: SessionT, *, retiring: bool = False) -> None:
                if (
                    previous is not expected or host.current is not expected
                    or generation != host.transition_generation
                ):
                    raise RuntimeError("Session selection changed")
                require_idle(retiring)

            async def release(previous: SessionT) -> None:
                check_current(previous)
                self._retiring_for_reload = True
                close_input()
                await self._before_release(previous, target_session=None, transition=transition)

            def check_candidate(session: SessionT) -> None:
                if host.current is not None or generation != host.transition_generation:
                    raise RuntimeError("Session replacement interrupted")
                validate(session)

            async def prepare(current: SessionT | None) -> SessionOperationCandidate[SessionT, PayloadT | None]:
                if current is not None:
                    raise RuntimeError("Session slot already occupied")
                nonlocal opened
                session = await reopen(transition)
                opened = session
                return SessionOperationCandidate(
                    session=session, payload=None, rollback=lambda: self._dispose_session(session),
                )

            try:
                check_current(expected)
                if await self._transition_cancelled(expected, transition):
                    return None
                check_current(expected)
                await host.dispose_current(
                    before_release=release,
                    validate_release=lambda prior: check_current(prior, retiring=True),
                )
                result = await self._coordinate(transition, prepare, validate_prepared=check_candidate)
                if (
                    result.current is None or result.current is not opened or host.current is not opened
                    or result.current is expected or generation != host.transition_generation
                ):
                    raise RuntimeError("Session reload was not delivered")
                return result.current
            except (Exception, asyncio.CancelledError):
                if not self._retiring_for_reload and host.current is expected:
                    return None
                raise RuntimeError("Session reload interrupted during retirement") from None
            finally:
                self._retiring_for_reload = False

    async def prepare_restore(
        self,
        session_ref: str | Path,
        *,
        fallback_cwd: str | None = None,
        missing_cwd: MissingCwdPolicy = "error",
        metadata: Mapping[str, object] | None = None,
    ) -> PreparedSessionLifecycleOperation[SessionT, PayloadT]:
        """Stage and validate a restore candidate without publishing it."""

        transition = SessionLifecycleTransition(
            reason="resume",
            target_session_ref=str(session_ref),
            metadata=metadata or {},
        )
        return await self._prepare_candidate(
            transition,
            lambda previous: self._restore_candidate(
                previous, transition=transition, session_ref=session_ref,
                fallback_cwd=fallback_cwd, missing_cwd=missing_cwd,
            ),
        )

    async def _prepare_candidate(
        self,
        transition: SessionLifecycleTransition,
        build: Callable[[SessionT | None], Awaitable[SessionT]],
    ) -> PreparedSessionLifecycleOperation[SessionT, PayloadT]:
        async with self._host.transition():
            previous = self._host.current
            if await self._transition_cancelled(previous, transition):
                raise SessionLifecyclePreparationCancelledError(
                    "session lifecycle preparation was cancelled"
                )
            session = await build(previous)

            async def _rollback() -> None:
                await _maybe_await(self._dispose_session(session))

            candidate = SessionOperationCandidate[
                SessionT,
                PayloadT | None,
            ](
                session=session,
                payload=None,
                rollback=_rollback,
            )
        return PreparedSessionLifecycleOperation(
            runtime=self,
            transition=transition,
            previous=previous,
            candidate=candidate,
        )

    async def prepare_import_file(
        self,
        input_path: str | Path,
        *,
        destination_dir: Path,
        cwd_override: str | None = None,
        expected_source_fingerprint: str | None = None,
        metadata: Mapping[str, object] | None = None,
    ) -> PreparedSessionLifecycleOperation[SessionT, PayloadT]:
        """Stage an external transcript as an abortable authority restore."""

        source = Path(input_path).expanduser()
        if self._prepare_import_candidate is not None:
            build = self._prepare_import_candidate(
                source, destination_dir, cwd_override, expected_source_fingerprint,
            )
            if build is not None:
                transition = SessionLifecycleTransition(
                    reason="resume", target_session_ref=str(source), metadata=metadata or {},
                )
                return await self._prepare_candidate(
                    transition, lambda previous: build(previous, transition),
                )
        staged = stage_file_import(
            source,
            destination_dir,
            copy_file=self._copy_file,
            verified_copy_file=self._verified_copy_file,
            expected_source_fingerprint=expected_source_fingerprint,
        )
        try:
            prepared = await self.prepare_restore(
                staged.destination,
                fallback_cwd=cwd_override,
                missing_cwd="fallback" if cwd_override is not None else "error",
                metadata=metadata,
            )
        except BaseException:
            staged.cleanup()
            raise
        original_rollback = prepared._candidate.rollback
        original_rollback_complete = False

        async def rollback() -> None:
            nonlocal original_rollback_complete
            if not original_rollback_complete:
                if original_rollback is not None:
                    await _maybe_await(original_rollback())
                original_rollback_complete = True
            staged.cleanup()

        prepared._candidate = replace(prepared._candidate, rollback=rollback)
        return prepared

    async def fork(
        self,
        entry_id: str | None = None,
        *,
        position: str | None = None,
        metadata: Mapping[str, object] | None = None,
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        async with self._host.transition():
            current = self.session
            resolved_entry_id = entry_id or self.store.get_leaf_entry_id(current)
            if not isinstance(resolved_entry_id, str) or not resolved_entry_id:
                raise ValueError("Cannot fork session: no current entry selected")
            resolved_position = self.fork_profile.resolve_position(position)
            selection = self._fork_target_resolver(
                current, resolved_entry_id, resolved_position
            )
            transition = SessionLifecycleTransition(
                reason="fork",
                cwd=self.store.get_cwd(current),
                parent_session_ref=self.store.get_session_ref(current),
                fork_entry_id=resolved_entry_id,
                fork_position=resolved_position,
                metadata=metadata or {},
            )
            return await self._run(
                transition,
                lambda _current: self.store.fork(
                    current, transition, selection.target_entry_id
                ),
                payload=selection.payload,
            )

    async def import_file(
        self,
        input_path: str | Path,
        *,
        destination_dir: Path,
        cwd_override: str | None = None,
        expected_source_fingerprint: str | None = None,
        metadata: Mapping[str, object] | None = None,
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        source = _absolute_path_preserving_leaf(input_path)
        preflight = SessionLifecycleTransition(
            reason="resume",
            target_session_ref=str(source),
            metadata=metadata or {},
        )
        if self._prepare_import_candidate is not None:
            build = self._prepare_import_candidate(
                source, destination_dir, cwd_override, expected_source_fingerprint,
            )
            if build is not None:
                return await self._run(preflight, lambda current: build(current, preflight))
        try:
            if not source.exists():
                raise FileNotFoundError(
                    errno.ENOENT, "No such file or directory", str(source)
                )
            staged = stage_file_import(
                source,
                destination_dir,
                copy_file=self._copy_file,
                verified_copy_file=self._verified_copy_file,
                expected_source_fingerprint=expected_source_fingerprint,
            )
        except Exception as exc:
            await self._notify_preflight_failure(preflight, exc)
            raise
        transition = SessionLifecycleTransition(
            reason="resume",
            target_session_ref=str(staged.destination),
            metadata=metadata or {},
        )

        async def _restore(current: SessionT | None) -> SessionT:
            session = await self.store.restore(
                current,
                transition,
                staged.destination,
                cwd_override=cwd_override,
            )
            issue = self._missing_cwd_issue(session, fallback_cwd=cwd_override)
            if issue is not None:
                raise MissingSessionCwdError(issue)
            return session

        try:
            return await self._run(
                transition,
                _restore,
                rollback=staged.cleanup,
            )
        except BaseException:
            staged.cleanup()
            raise

    async def replace(
        self,
        session: SessionT,
        *,
        reason: SessionLifecycleReason = "resume",
        metadata: Mapping[str, object] | None = None,
    ) -> None:
        transition = SessionLifecycleTransition(
            reason=reason,
            target_session_ref=self.store.get_session_ref(session),
            metadata=metadata or {},
        )
        await self._run(transition, lambda _current: _completed(session))

    async def dispose(
        self,
        *,
        reason: SessionLifecycleReason = "quit",
        metadata: Mapping[str, object] | None = None,
    ) -> None:
        current = self.current_session
        if current is None:
            await self._host.dispose_current()
            return
        transition = SessionLifecycleTransition(
            reason=reason,
            target_session_ref=self.store.get_session_ref(current),
            metadata=metadata or {},
        )
        await self._host.dispose_current(
            before_release=lambda session: self._before_release(
                session,
                target_session=None,
                transition=transition,
            )
        )

    async def _run(
        self,
        transition: SessionLifecycleTransition,
        create_session: Callable[[SessionT | None], Awaitable[SessionT] | SessionT],
        *,
        payload: PayloadT | None = None,
        rollback: LifecycleCallback | None = None,
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        async def _prepare(
            current: SessionT | None,
        ) -> (
            SessionOperationCandidate[SessionT, PayloadT | None]
            | CancelledSessionOperation[PayloadT | None]
        ):
            if await self._transition_cancelled(current, transition):
                return CancelledSessionOperation(payload, cleanup=rollback)
            session = await _maybe_await(create_session(current))

            async def _rollback() -> None:
                try:
                    await _maybe_await(self._dispose_session(session))
                finally:
                    if rollback is not None:
                        await _maybe_await(rollback())

            return SessionOperationCandidate(
                session=session,
                payload=payload,
                rollback=_rollback,
            )

        return await self._coordinate(
            transition,
            _prepare,
        )

    async def _consume_prepared(
        self,
        *,
        transition: SessionLifecycleTransition,
        previous: SessionT | None,
        candidate: SessionOperationCandidate[SessionT, PayloadT | None],
        on_delivered: Callable[[], None] | None = None,
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        async def _prepared(
            current: SessionT | None,
        ) -> SessionOperationCandidate[SessionT, PayloadT | None]:
            if current is not previous:
                if candidate.rollback is not None:
                    await _maybe_await(candidate.rollback())
                raise PreparedSessionOperationStateError(
                    "active session changed after the candidate was prepared"
                )
            return candidate

        return await self._coordinate(transition, _prepared, on_delivered=on_delivered)

    async def _coordinate(
        self,
        transition: SessionLifecycleTransition,
        prepare: Callable[
            [SessionT | None],
            Awaitable[
                SessionOperationCandidate[SessionT, PayloadT | None]
                | CancelledSessionOperation[PayloadT | None]
            ],
        ],
        *,
        on_delivered: Callable[[], None] | None = None,
        validate_prepared: Callable[[SessionT], None] | None = None,
    ) -> SessionOperationResult[SessionT, PayloadT | None]:
        async def _after_commit(
            result: SessionOperationResult[SessionT, PayloadT | None],
        ) -> None:
            if self.hooks.after_commit is not None:
                await _maybe_await(self.hooks.after_commit(result, transition))

        async def _on_failure(failure: SessionOperationFailure[SessionT]) -> None:
            if self.hooks.on_failure is not None:
                await _maybe_await(self.hooks.on_failure(failure, transition))

        prepare_session = self.hooks.prepare_session
        activate_session = self.hooks.activate_session

        async def _activate(
            candidate: SessionOperationCandidate[SessionT, PayloadT | None],
            previous: SessionT | None,
        ) -> None:
            if on_delivered is not None:
                on_delivered()
            if self._mark_candidate_delivered is not None:
                self._mark_candidate_delivered(candidate.session)
            if activate_session is not None:
                await _maybe_await(activate_session(candidate.session, previous, transition))

        async def prepare_owner(
            candidate: SessionOperationCandidate[SessionT, PayloadT | None], previous: SessionT | None,
        ) -> None:
            if prepare_session is not None:
                await _maybe_await(prepare_session(candidate.session, previous, transition))
            if validate_prepared is not None:
                validate_prepared(candidate.session)

        return await self._operations.run(
            prepare,
            prepare_session=prepare_owner if prepare_session is not None or validate_prepared is not None else None,
            before_release=lambda previous, candidate: self._before_release(
                previous,
                target_session=candidate.session,
                transition=transition,
            ),
            activate=(
                None
                if (activate_session is None and on_delivered is None
                    and self._mark_candidate_delivered is None)
                else _activate
            ),
            after_commit=_after_commit,
            on_failure=_on_failure,
        )

    async def _before_release(
        self,
        session: SessionT,
        *,
        target_session: SessionT | None,
        transition: SessionLifecycleTransition,
    ) -> None:
        if self.hooks.before_release is not None:
            await _maybe_await(
                self.hooks.before_release(session, target_session, transition)
            )

    async def _restore_candidate(
        self,
        current: SessionT | None,
        *,
        transition: SessionLifecycleTransition,
        session_ref: str | Path,
        fallback_cwd: str | None,
        missing_cwd: MissingCwdPolicy,
    ) -> SessionT:
        try:
            session = await self.store.restore(current, transition, session_ref)
        except MissingSessionCwdError as error:
            if missing_cwd != "fallback" or fallback_cwd is None:
                raise _with_fallback_cwd(error, fallback_cwd) from error
            return await self.store.restore(
                current,
                transition,
                session_ref,
                cwd_override=fallback_cwd,
            )

        issue = self._missing_cwd_issue(session, fallback_cwd=fallback_cwd)
        if issue is None:
            return session
        await _maybe_await(self._dispose_session(session))
        if missing_cwd != "fallback" or fallback_cwd is None:
            raise MissingSessionCwdError(issue)
        return await self.store.restore(
            current,
            transition,
            session_ref,
            cwd_override=fallback_cwd,
        )

    async def _transition_cancelled(
        self,
        session: SessionT | None,
        transition: SessionLifecycleTransition,
    ) -> bool:
        if self.hooks.before_transition is None:
            return False
        decision = await _maybe_await(self.hooks.before_transition(session, transition))
        return decision is not None and decision.cancelled

    def _missing_cwd_issue(
        self, session: SessionT, *, fallback_cwd: str | None
    ) -> SessionCwdIssue | None:
        cwd = self.store.get_cwd(session)
        candidate = Path(cwd).expanduser()
        if candidate.exists() and candidate.is_dir():
            return None
        return SessionCwdIssue(
            session_cwd=cwd,
            session_ref=self.store.get_session_ref(session),
            fallback_cwd=fallback_cwd,
        )

    async def _notify_preflight_failure(
        self,
        transition: SessionLifecycleTransition,
        error: Exception,
    ) -> None:
        if self.hooks.on_failure is None:
            return
        current = self.current_session
        await _maybe_await(
            self.hooks.on_failure(
                SessionOperationFailure(
                    phase=SessionOperationPhase.PREPARE,
                    error=error,
                    previous=current,
                    current=current,
                ),
                transition,
            )
        )


def _default_fork_target(
    _session: SessionT, entry_id: str, position: str
) -> ForkSelection[PayloadT]:
    if position != "at":
        raise ValueError(
            "The default Harness fork profile supports only the 'at' position."
        )
    return ForkSelection(target_entry_id=entry_id)


def resolve_fork_target(
    session: SessionT,
    entry_id: str,
    *,
    position: str,
    get_entry: Callable[[SessionT, str], EntryT | None],
    is_before_target: Callable[[EntryT], bool],
    get_parent_id: Callable[[EntryT], str | None],
    project_payload: Callable[[EntryT], PayloadT | None] | None = None,
    invalid_before_message: str = (
        "Fork position 'before' requires a valid boundary entry."
    ),
) -> ForkSelection[PayloadT]:
    """Resolve a Product's before/at fork strategy without payload knowledge."""

    if position == "at":
        return ForkSelection(target_entry_id=entry_id)
    if position != "before":
        raise ValueError(f"Unsupported fork position: {position}")
    entry = get_entry(session, entry_id)
    if entry is None or not is_before_target(entry):
        raise ValueError(invalid_before_message)
    payload = project_payload(entry) if project_payload is not None else None
    return ForkSelection(target_entry_id=get_parent_id(entry), payload=payload)


def _with_fallback_cwd(
    error: MissingSessionCwdError,
    fallback_cwd: str | None,
) -> MissingSessionCwdError:
    if error.issue.fallback_cwd == fallback_cwd:
        return error
    return MissingSessionCwdError(
        SessionCwdIssue(
            session_cwd=error.issue.session_cwd,
            session_ref=error.issue.session_ref,
            fallback_cwd=fallback_cwd,
        )
    )


async def _completed(value: SessionT) -> SessionT:
    return value


async def _maybe_await(value: Awaitable[PayloadT] | PayloadT) -> PayloadT:
    return await value if inspect.isawaitable(value) else value


__all__ = [
    "DEFAULT_FORK_PROFILE",
    "FileCopy",
    "ForkProfile",
    "ForkSelection",
    "resolve_fork_target",
    "ForkTargetResolver",
    "MissingCwdPolicy",
    "MissingSessionCwdError",
    "PreparedSessionLifecycleOperation",
    "PreparedSessionOperationStateError",
    "SessionCwdIssue",
    "SessionLifecycleDecision",
    "SessionLifecycleHooks",
    "SessionLifecyclePreparationCancelledError",
    "SessionLifecycleReason",
    "SessionLifecycleRuntime",
    "SessionLifecycleStore",
    "SessionLifecycleTransition",
    "VerifiedFileCopy",
    "TransitionCandidateCallback",
    "TransitionReleaseCallback",
]
