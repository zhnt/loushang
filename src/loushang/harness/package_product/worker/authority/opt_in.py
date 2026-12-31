"""Explicit platform opt-in over existing Product evidence."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from functools import partial
from typing import (
    ClassVar,
    Generic,
    TypeVar,
    cast,
)

from loushang.harness.package_product._coding_worker_installed_native import (
    open_coding_product_installed_worker_release_reader,
)
from loushang.harness.package_product._coding_worker_windows_installed_backend import (
    CodingWindowsWorkerInstalledBackendV1,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_worker_candidate import (
    _capture_worker_opt_in_selection,
)
from loushang.harness.package_product.worker.authority.selection import (
    ProductNativeClosureReadPort,
)
from loushang.harness.package_product.worker.history.access import (
    WORKER_OPT_IN_JOURNAL_NAME,
    WindowsProductWorkerHistoryAccess,
    bind_posix_product_worker_opt_in_journal,
    bind_windows_product_worker_journal,
    is_posix_worker_candidate_product,
    require_windows_worker_candidate_product,
)
from loushang.harness.package_product.worker.windows.backend_release import (
    _WindowsBackendInstalledMethods,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelBindingV1,
    PackageProductLocalWorkerAdmissionV1,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker.contracts import (
    WorkerOperationError,
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInRetentionProjectionV1,
    _OptInDecisionMethods,
    _OptInValue,
)
from loushang.harness.worker.history._opt_in_store import (
    CodingWorkerOptInJournal,
    OptInJournal,
)
from loushang.harness.worker.history._windows_record_journals import (
    CodingWindowsWorkerOptInJournal,
    WindowsOptInRecords,
)
from loushang.harness.worker.product_facts import (
    CodingWorkerOptInV1,
    ProductWorkerNativeClosureFacts,
    ProductWorkerOptInFacts,
)

D = TypeVar("D", bound=_OptInDecisionMethods)
P = TypeVar("P", bound=_OptInValue)


OptInProjectionT = TypeVar("OptInProjectionT")


_OptInJournalCommands = tuple[Callable[[str], D | None], Callable[..., D]]


class _ProductWorkerOptInPlanning(Generic[D, P]):
    _opt_in_error: ClassVar[type[RuntimeError]]
    _error_prefix: ClassVar[str]
    _opt_in_type: ClassVar[type[_OptInValue]]
    _product_id: ClassVar[str]
    _selection_error_prefix: ClassVar[str]
    _requiredness_error: ClassVar[str]
    _product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner

    def _current_native_closure(self) -> ProductWorkerNativeClosureFacts:
        raise NotImplementedError("the installed native owner is required")

    def _capture_allowed_candidate(
        self, plugin_id: str,
    ) -> tuple[PackageProductLocalWheelBindingV1, PackageProductLocalWorkerAdmissionV1]:
        binding, admission = _capture_worker_opt_in_selection(
            self._product, plugin_id, product_id=self._product_id,
            error_type=self._opt_in_error, error_prefix=self._selection_error_prefix,
        )
        if self._current_native_closure().native_platform != admission.native_platform:
            raise self._opt_in_error(self._error_prefix + "opt_in_native_platform_changed")
        return binding, admission

    def _plan_allow(
        self,
        previous: _OptInDecisionMethods | None,
        *,
        binding: PackageProductLocalWheelBindingV1,
        admission: PackageProductLocalWorkerAdmissionV1,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
        require_worker: bool,
    ) -> P:
        """Validate a current allow or return the exact prior opt-in for replay."""
        generation = 0 if previous is None else previous.generation
        kill_generation = 0 if previous is None else previous.kill_switch_generation
        if (
            previous is not None
            and previous.operation_id == operation_id
            and (previous.action == "allow")
            and (previous.generation == expected_generation + 1)
        ):
            prior_opt_in = cast("ProductWorkerOptInFacts | None", previous.opt_in)
            if (
                prior_opt_in is None
                or prior_opt_in.plugin_id != plugin_id
                or prior_opt_in.contribution_id != admission.contribution_id
                or (prior_opt_in.owner_id != admission.owner_id)
                or (prior_opt_in.artifact_digest != binding.artifact_digest)
                or (prior_opt_in.native_platform != admission.native_platform)
                or (prior_opt_in.require_worker != require_worker)
            ):
                raise self._opt_in_error(
                    self._error_prefix + "opt_in_operation_conflict"
                )
            return cast(P, prior_opt_in)
        if generation != expected_generation:
            raise self._opt_in_error(self._error_prefix + "opt_in_stale")
        return cast(Callable[..., P], type(self)._opt_in_type)(
            plugin_id=plugin_id,
            contribution_id=admission.contribution_id,
            owner_id=admission.owner_id,
            artifact_digest=binding.artifact_digest,
            native_platform=admission.native_platform,
            owner_selection_generation=generation + 1,
            kill_switch_generation=kill_generation,
            require_worker=require_worker,
        )


    def _allow_commands(self) -> AbstractContextManager[_OptInJournalCommands[D]]:
        raise NotImplementedError("the native opt-in journal is required")

    def allow(
        self,
        *,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
        require_worker: bool,
    ) -> D:
        """Record the current candidate and approved native release in one transaction."""
        if type(require_worker) is not bool:
            raise TypeError(self._requiredness_error)
        with self._product.gc_gate.guard(require_write=True):
            binding, admission = self._capture_allowed_candidate(plugin_id)
            with self._allow_commands() as (current, change):
                opt_in = self._plan_allow(
                    current(plugin_id),
                    binding=binding,
                    admission=admission,
                    plugin_id=plugin_id,
                    operation_id=operation_id,
                    expected_generation=expected_generation,
                    require_worker=require_worker,
                )
                return change(
                    plugin_id=plugin_id,
                    operation_id=operation_id,
                    expected_generation=expected_generation,
                    action="allow",
                    opt_in=opt_in,
                )


class _PosixWorkerProductOptInAuthority(
    _ProductWorkerOptInPlanning[D, P], Generic[D, OptInProjectionT, P]
):
    _product: PosixLocalWheelProductSessionOwner
    _journal: OptInJournal[D, OptInProjectionT, P]

    _journal_type: type[OptInJournal[D, OptInProjectionT, P]]
    _open_native_reader: Callable[
        [PosixLocalWheelProductSessionOwner], ProductNativeClosureReadPort
    ]
    _candidate_required: ClassVar[str]

    def __init__(self, product_owner: PosixLocalWheelProductSessionOwner) -> None:
        if not is_posix_worker_candidate_product(product_owner, product_id=self._product_id):
            raise ValueError(self._candidate_required)
        self._product = product_owner
        self._journal = bind_posix_product_worker_opt_in_journal(self._journal_type, product_owner)

    def _current_native_closure(self) -> ProductWorkerNativeClosureFacts:
        return self._open_native_reader(self._product).current_closure()

    def current(self, plugin_id: str) -> D | None:
        return self._journal.current(plugin_id)

    def _allow_commands(self) -> AbstractContextManager[_OptInJournalCommands[D]]:
        return nullcontext((self._journal.current, self._journal.change))

    def revoke(
        self, *, plugin_id: str, operation_id: str, expected_generation: int
    ) -> D:
        """Revoke even when the selected candidate or native bytes disappeared."""
        with self._product.gc_gate.guard(require_write=True):
            self._product.assert_root_gc_authority_current()
            return self._journal.change(
                plugin_id=plugin_id,
                operation_id=operation_id,
                expected_generation=expected_generation,
                action="revoke",
                opt_in=None,
            )


class _WindowsWorkerProductOptInAuthority(
    _ProductWorkerOptInPlanning[D, P], Generic[D, P]
):
    _product: WindowsLocalWheelProductSessionOwner
    _journal: WindowsOptInRecords[D, P]

    _journal_type: type[WindowsOptInRecords[D, P]]

    _backend_type: ClassVar[type[_WindowsBackendInstalledMethods]]

    def __init__(self, product: WindowsLocalWheelProductSessionOwner) -> None:
        require_windows_worker_candidate_product(product, product_id=self._product_id)
        product.assert_root_gc_authority_current()
        self._product = product
        self._journal = bind_windows_product_worker_journal(
            self._journal_type, product, WORKER_OPT_IN_JOURNAL_NAME
        )

    def _current_native_closure(self) -> ProductWorkerNativeClosureFacts:
        return self._backend_type._read(self._product).native_closure()

    def current(self, plugin_id: str) -> D | None:
        with WindowsProductWorkerHistoryAccess(self._product).decision_root() as root:
            return self._journal.current(plugin_id, directory_fd=root)

    @contextmanager
    def _allow_commands(self) -> Iterator[_OptInJournalCommands[D]]:
        with self._product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            yield (
                partial(self._journal.current, directory_fd=root),
                partial(self._journal.change, directory_fd=root),
            )

    def revoke(
        self,
        *,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
    ) -> D:
        """Persist a kill generation even if the release has disappeared."""

        with WindowsProductWorkerHistoryAccess(self._product).decision_root(
            require_write=True
        ) as root:
            return self._journal.change(
                directory_fd=root,
                plugin_id=plugin_id,
                operation_id=operation_id,
                expected_generation=expected_generation,
                action="revoke",
                opt_in=None,
            )


class CodingWorkerProductOptInError(WorkerOperationError):
    pass


class _CodingWorkerOptInPolicy:
    _opt_in_error: ClassVar[type[RuntimeError]] = CodingWorkerProductOptInError
    _error_prefix: ClassVar[str] = "coding_worker_"
    _product_id: ClassVar[str] = "coding"
    _requiredness_error: ClassVar[str] = "Coding Worker requiredness must be boolean"
    _selection_error_prefix: ClassVar[str] = "coding_worker"
    _opt_in_type: ClassVar[type[_OptInValue]] = CodingWorkerOptInV1


class CodingWorkerProductOptInOwner(
    _CodingWorkerOptInPolicy,
    _PosixWorkerProductOptInAuthority[
        CodingWorkerOptInDecisionV1,
        CodingWorkerOptInRetentionProjectionV1,
        CodingWorkerOptInV1,
    ],
):
    """Derive an operator decision from current Product facts, without launching."""

    _candidate_required = "Coding Worker candidate Product owner is required"
    _journal_type = CodingWorkerOptInJournal
    _open_native_reader = staticmethod(open_coding_product_installed_worker_release_reader)


class CodingWindowsWorkerProductOptInOwner(
    _CodingWorkerOptInPolicy,
    _WindowsWorkerProductOptInAuthority[CodingWorkerOptInDecisionV1, CodingWorkerOptInV1],
):
    _journal_type = CodingWindowsWorkerOptInJournal
    _backend_type = CodingWindowsWorkerInstalledBackendV1


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._worker_product_authority"
)
