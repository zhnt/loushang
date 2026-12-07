"""Borrow existing Product authority through the narrow Worker history ports."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, TypeVar

from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelPolicy,
    has_worker_candidate_binding,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.history._activation_store import (
    CodingProductWorkerActivationStateJournal,
    SegmentedActivationJournal,
)
from loushang.harness.worker.history._read_v2 import _CODING_HISTORY_READER
from loushang.harness.worker.history._receipt_store import ReceiptHistory
from loushang.harness.worker.history._receipts import (
    _CODING_RECEIPT_CODEC,
    WORKER_RECEIPT_JOURNAL_NAME,
    CodingWorkerReceiptError,
    CodingWorkerReceiptRecordV1,
)
from loushang.harness.worker.history._windows_product_journals import (
    WindowsActivationStateJournal,
    WindowsHistoryAccess,
)
from loushang.harness.worker.product_activation import _ActivationStateStore

from .product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)

WORKER_OPT_IN_JOURNAL_NAME = "worker-opt-in.jsonl"
_JournalT = TypeVar("_JournalT")
_JournalContra = TypeVar("_JournalContra", contravariant=True)
_DecisionT = TypeVar("_DecisionT")
_DecisionCo = TypeVar("_DecisionCo", covariant=True)


class _ReadOnlyOptIn(Protocol[_DecisionCo]):
    def current_read_only(self, plugin_id: str) -> _DecisionCo | None: ...


class _WindowsHistoryInitializer(Protocol[_JournalContra]):
    def __call__(self, owner: _JournalContra, /, *, access: WindowsHistoryAccess) -> None: ...


class _WindowsProductHistoryInitializer(Protocol[_JournalContra]):
    def __call__(self, owner: _JournalContra, /, product: WindowsLocalWheelProductSessionOwner) -> None: ...


def bind_windows_worker_history_initializer(
    initialize: _WindowsHistoryInitializer[_JournalT], *,
    product_id: str, unavailable: str,
) -> _WindowsProductHistoryInitializer[_JournalT]:
    """Admit the native Product before the journal takes its access binding."""
    def __init__(self, product: WindowsLocalWheelProductSessionOwner) -> None:
        access = WindowsProductWorkerHistoryAccess.for_journal(
            product, product_id=product_id, unavailable=unavailable,
        )
        initialize(self, access=access)

    return __init__


def bind_product_worker_opt_in_journal(
    create: Callable[..., _JournalT],
    state_root: Path,
    *,
    scope_id: str,
    gc_gate: PluginPackageGcReservationJournal,
    store_id: str,
) -> _JournalT:
    """Bind the existing codec to the selected state's original Store and GC gate."""
    return create(
        state_root / WORKER_OPT_IN_JOURNAL_NAME,
        scope_id=scope_id,
        gc_gate=gc_gate,
        store_id=store_id,
    )


def bind_windows_product_worker_journal(
    create: Callable[..., _JournalT],
    product: WindowsLocalWheelProductSessionOwner,
    name: str,
) -> _JournalT:
    """Bind a native journal to its exact Product state path and scope."""
    return create(
        product.state_root / name, scope_id=product.policy.project_scope_id
    )


def open_posix_product_worker_receipt_history(
    product: PosixLocalWheelProductSessionOwner,
    *,
    create: Callable[..., _JournalT],
    product_label: str,
) -> _JournalT:
    """Open the receipt reader against the original Product state and GC authority."""
    if not isinstance(product, PosixLocalWheelProductSessionOwner):
        raise TypeError(f"{product_label} Product owner is required")
    return create(
        product.state_root / WORKER_RECEIPT_JOURNAL_NAME,
        access=PosixProductWorkerHistoryAccess(product),
    )


def bind_posix_product_worker_opt_in_journal(
    create: Callable[..., _JournalT], product: PosixLocalWheelProductSessionOwner
) -> _JournalT:
    return bind_product_worker_opt_in_journal(
        create,
        product.state_root,
        scope_id=product.policy.project_scope_id,
        gc_gate=product.gc_gate,
        store_id=product.epoch_runtime.registry.store_id,
    )


def read_posix_product_worker_opt_in_decision(
    epoch: PackageProductPosixFencedRuntimeOwner,
    plugin_id: str,
    *,
    journal: Callable[..., _ReadOnlyOptIn[_DecisionT]],
    policy: PackageProductLocalWheelPolicy,
    gc_gate: PluginPackageGcReservationJournal,
) -> _DecisionT | None:
    """Read and recheck an existing opt-in without obtaining write authority."""
    epoch.assert_current()
    decision = bind_product_worker_opt_in_journal(
        journal, epoch.control_root / "product-state",
        scope_id=policy.project_scope_id, gc_gate=gc_gate, store_id=epoch.registry.store_id,
    ).current_read_only(plugin_id)
    epoch.assert_current()
    return decision


def posix_worker_activation_journal_path(product: PosixLocalWheelProductSessionOwner) -> Path:
    return product.state_root / "worker-activation-state.jsonl"


def bind_posix_product_worker_activation_journal(
    create: Callable[..., _JournalT],
    product: PosixLocalWheelProductSessionOwner,
    *,
    store_id: str,
) -> _JournalT:
    """Bind C5 state to its Product scope and the caller's registry witness."""
    return create(
        posix_worker_activation_journal_path(product),
        scope_id=product.policy.project_scope_id,
        store_id=store_id,
    )


def is_posix_worker_candidate_product(
    product: object, *, product_id: str
) -> bool:
    """Check eligibility to open a candidate decision or approval journal."""
    return (
        isinstance(product, PosixLocalWheelProductSessionOwner)
        and product.policy.product_id == product_id
        and has_worker_candidate_binding(product.policy)
    )


def is_exact_posix_worker_history_product(
    product: object, *, product_id: str, linux_only: bool = False
) -> bool:
    """Check the native Product at the original history operation boundary."""
    return (
        (not linux_only or sys.platform.startswith("linux"))
        and type(product) is PosixLocalWheelProductSessionOwner
        and product.policy.product_id == product_id
    )


def require_current_worker_activation_product(
    product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
    *,
    product_id: str,
    candidate_required: str,
) -> None:
    """Recheck the fenced root before reading the C5 activation policy."""
    product.assert_root_gc_authority_current()
    policy = product.policy
    if policy.product_id != product_id or not has_worker_candidate_binding(policy):
        raise ValueError(candidate_required)


class _ProductActivationStoreCommands:
    _journal: _ActivationStateStore

    def _activation_custody(self) -> AbstractContextManager[None]:
        return nullcontext()

    def load(self) -> Mapping[str, object] | None:
        with self._activation_custody():
            return self._journal.load()

    def compare_and_swap(
        self, *, expected_revision: int, document: Mapping[str, object]
    ) -> bool:
        with self._activation_custody():
            return self._journal.compare_and_swap(
                expected_revision=expected_revision, document=document
            )


class PosixProductActivationStateStore(_ProductActivationStoreCommands):
    """Product epoch/GC custody around the original C5 journal, with no new state."""

    _product_id: str
    _journal_type: type[SegmentedActivationJournal]
    _invalid_product: str
    _candidate_required: str
    _journal: SegmentedActivationJournal

    def __init__(self, product: PosixLocalWheelProductSessionOwner) -> None:
        if not isinstance(product, PosixLocalWheelProductSessionOwner):
            raise TypeError(self._invalid_product)
        require_current_worker_activation_product(
            product, product_id=self._product_id, candidate_required=self._candidate_required
        )
        self._product = product
        self._journal = bind_posix_product_worker_activation_journal(
            self._journal_type, product, store_id=product.epoch_runtime.registry.store_id
        )

    @property
    def path(self) -> Path:
        return self._journal.path

    @contextmanager
    def _activation_custody(self) -> Iterator[None]:
        with self._product.gc_gate.guard(require_write=True):
            self._product.assert_root_gc_authority_current()
            yield
            self._product.assert_root_gc_authority_current()


class WindowsProductActivationStateStore(_ProductActivationStoreCommands):
    """Bind C5 to the pinned Product journal that already holds native custody."""

    _product_id: str
    _journal_type: Callable[[WindowsLocalWheelProductSessionOwner], WindowsActivationStateJournal]
    _invalid_product: str
    _candidate_required: str

    def __init__(self, product: WindowsLocalWheelProductSessionOwner) -> None:
        if type(product) is not WindowsLocalWheelProductSessionOwner:
            raise TypeError(self._invalid_product)
        require_current_worker_activation_product(
            product, product_id=self._product_id, candidate_required=self._candidate_required
        )
        self._journal = self._journal_type(product)

    @classmethod
    def require_recovered(
        cls, product: WindowsLocalWheelProductSessionOwner, *, failure: Callable[[], RuntimeError],
    ) -> None:
        """Check pending launch eligibility through the original pinned C5 journal."""
        WindowsActivationStateJournal.require_recovered(
            lambda: cls._journal_type(product), failure=failure,
        )


@dataclass(frozen=True, slots=True)
class PosixProductWorkerHistoryAccess:
    _product: PosixLocalWheelProductSessionOwner

    @classmethod
    def require(
        cls, product: PosixLocalWheelProductSessionOwner, *, product_id: str, unavailable: str,
        allow_subclasses: bool = False, error_type: type[Exception] = ValueError,
    ) -> PosixProductWorkerHistoryAccess:
        admitted_type = (
            isinstance(product, PosixLocalWheelProductSessionOwner)
            if allow_subclasses else type(product) is PosixLocalWheelProductSessionOwner
        )
        if not admitted_type or product.policy.product_id != product_id:
            raise error_type(unavailable)
        return cls(product)

    @property
    def scope_id(self) -> str:
        return self._product.policy.project_scope_id

    @property
    def store_id(self) -> str:
        return self._product.epoch_runtime.registry.store_id

    def guard(self, *, require_write: bool) -> AbstractContextManager[object]:
        return self._product.gc_gate.guard(require_write=require_write)

    def assert_current(self) -> None:
        self._product.assert_root_gc_authority_current()

    @property
    def state_root(self) -> Path:
        return self._product.state_root

    def pin_state_read(self) -> AbstractContextManager[int]:
        return self._product.pinned_state_root_gc_read()


def is_windows_product(
    product: WindowsLocalWheelProductSessionOwner,
    product_id: str,
    platform: str,
    owner_type: type[WindowsLocalWheelProductSessionOwner] = (
        WindowsLocalWheelProductSessionOwner
    ),
    *,
    check_product: bool = True,
) -> bool:
    return (
        platform == "nt"
        and type(product) is owner_type
        and (not check_product or product.policy.product_id == product_id)
    )


def require_windows_worker_candidate_product(
    product: WindowsLocalWheelProductSessionOwner, *, product_id: str
) -> None:
    """Require an exact Windows Product with an admitted Worker candidate."""
    if not is_windows_product(product, product_id, os.name) or not has_worker_candidate_binding(product.policy):
        raise ValueError("Windows Worker candidate Product owner is required")


@dataclass(frozen=True, slots=True)
class WindowsProductWorkerHistoryAccess:
    _product: WindowsLocalWheelProductSessionOwner

    @classmethod
    def for_journal(
        cls, product: WindowsLocalWheelProductSessionOwner, *, product_id: str, unavailable: str
    ) -> WindowsProductWorkerHistoryAccess:
        """Bind an exact native Product after rechecking its state-root authority."""
        if not is_windows_product(product, product_id, os.name, WindowsLocalWheelProductSessionOwner):
            raise ValueError(unavailable)
        product.assert_root_gc_authority_current()
        return cls(product)

    @property
    def state_root(self) -> Path:
        return self._product.state_root

    def guard(self, *, require_write: bool = False) -> AbstractContextManager[object]:
        if require_write:
            return self._product.gc_gate.guard(require_write=True)
        return self._product.gc_gate.guard()

    def assert_current(self) -> None:
        self._product.assert_root_gc_authority_current()

    def borrow_state_root(self) -> AbstractContextManager[int]:
        return self._product.epoch_runtime.borrow_product_state_root_descriptor()

    @contextmanager
    def decision_root(self, *, require_write: bool = False) -> Iterator[int]:
        """Hold Product GC admission while reading or settling private decisions."""
        with self.guard(require_write=require_write):
            self.assert_current()
            with self.borrow_state_root() as root:
                yield root
            self.assert_current()


class _CodingReceiptHistory(ReceiptHistory[CodingWorkerReceiptRecordV1]):
    _record_type = CodingWorkerReceiptRecordV1
    _record_codec = _CODING_RECEIPT_CODEC

    def __init__(self, path: Path, *, access: PosixProductWorkerHistoryAccess) -> None:
        super().__init__(
            path,
            access=access,
            history_reader=_CODING_HISTORY_READER,
            error_type=CodingWorkerReceiptError,
        )


_restore_identity(
    _CodingReceiptHistory, __name__, "loushang.coding.package_product_worker_receipt", set(),
)


class CodingProductWorkerActivationStateStore(PosixProductActivationStateStore):
    """Epoch-checked Product binding around one private durable C5 journal."""

    _product_id = "coding"
    _journal_type = CodingProductWorkerActivationStateJournal
    _invalid_product = "Coding Worker activation state requires a Product owner"
    _candidate_required = "Coding Worker candidate owner is required"


def open_coding_product_worker_activation_state_store(
    product: PosixLocalWheelProductSessionOwner,
) -> CodingProductWorkerActivationStateStore:
    """Bind one explicit Worker candidate to its Product-fixed state root."""

    return CodingProductWorkerActivationStateStore(product)


for _store_export in (
    CodingProductWorkerActivationStateStore,
    open_coding_product_worker_activation_state_store,
):
    _restore_identity(
        _store_export, __name__, "loushang.coding.package_product_worker_activation_state", set(),
    )
