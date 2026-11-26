"""Keep private-data operations inside their existing Product fences."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Protocol, TypeVar

from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.workspace.paths import assert_workspace_directory_identity

from ._application_runtime import handoff_product_open, private_product_state_identity
from ._legacy_runtime import (
    FencedRuntimeOpenKwargs,
    open_read_only_fenced_product,
    windows_fenced_runtime_quiescence,
)
from .product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    bind_read_only_product_desired_state,
)

if TYPE_CHECKING:
    from loushang.harness.plugin_management.ledger import (
        PluginDesiredStateLedger,
        PluginDesiredStateSnapshotV1,
    )
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )

    from ._application_runtime import FencedOrdinaryProductApplication
    from ._legacy_runtime import _FencedRuntime
    from .product_local_wheel_runtime import WindowsLocalWheelProductSessionOwner


NativeProductT = TypeVar(
    "NativeProductT",
    bound="PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner",
)


@contextmanager
def hold_private_data_product(
    application: FencedOrdinaryProductApplication,
    product_type: type[NativeProductT],
    epoch_type: type[_FencedRuntime],
    *,
    error: str,
    check_opened: Callable[[], None] | None = None,
    cleanup_note: str = "Private-data Product cleanup also failed",
) -> Iterator[NativeProductT]:
    """Recheck admission before transferring the Product to the operation."""
    if check_opened is not None:
        with handoff_product_open(application, cleanup_note=cleanup_note):
            check_opened()
    with closing(application):
        product = application.runtime_owner.product_owner
        if not isinstance(product, product_type) or not isinstance(
            application.epoch_runtime, epoch_type
        ):
            raise ValueError(error)
        yield product


hold_posix_private_data_product = partial(
    hold_private_data_product,
    product_type=PosixLocalWheelProductSessionOwner,
    epoch_type=PackageProductPosixFencedRuntimeOwner,
)


@contextmanager
def private_data_mutation_fence(
    product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
    *,
    active_message: str,
    require_write: bool,
) -> Iterator[None]:
    """Hold quiescence and the exclusive GC gate through a Product operation."""
    registry = product.epoch_runtime.registry
    with registry.exclusive_runtime_quiescence(
        store_id=registry.store_id
    ) as quiescence:
        if quiescence.active_runtime_lease_ids:
            raise ValueError(active_message)
        product.assert_root_gc_authority_current()
        with product.gc_gate.guard(require_write=require_write):
            yield
        product.assert_root_gc_authority_current()


class _NativePrivateDataTransaction(Protocol):
    def _close(self) -> None: ...


TransactionT = TypeVar("TransactionT", bound=_NativePrivateDataTransaction)


@contextmanager
def windows_private_data_mutation_transaction(
    product: WindowsLocalWheelProductSessionOwner,
    create: Callable[[int], TransactionT],
    *,
    active_message: str,
) -> Iterator[TransactionT]:
    """Keep the state descriptor and write fence until the transaction is closed."""
    with (
        private_data_mutation_fence(
            product, active_message=active_message, require_write=True
        ),
        product.epoch_runtime.borrow_product_state_root_descriptor() as fd,
    ):
        transaction = create(fd)
        try:
            yield transaction
        finally:
            transaction._close()


@contextmanager
def windows_private_data_read_fence(
    product: WindowsLocalWheelProductSessionOwner, *, label: str
) -> Iterator[None]:
    """Observe the native Product through its existing non-repairing GC gate."""
    with windows_fenced_runtime_quiescence(
        product.epoch_runtime, active_message=f"{label} private-data Product runtime is active"
    ):
        product.assert_private_data_read_authority_current()
        with product.gc_gate.read_guard():
            yield
        product.assert_private_data_read_authority_current()


@contextmanager
def windows_private_data_read_descriptor(
    product: WindowsLocalWheelProductSessionOwner,
) -> Iterator[None]:
    """Pin existing state for one exact read and recheck Product authority."""
    product.assert_private_data_read_authority_current()
    with product.epoch_runtime.borrow_product_state_root_descriptor():
        yield
    product.assert_private_data_read_authority_current()


class PosixPrivateDataReadCustody:
    """Own a POSIX read lease and bind all observations to its acquired identity."""

    __slots__ = ()

    _private_data_label: ClassVar[str]
    workspace: Path
    workspace_identity: tuple[int, int]
    epoch_runtime: PackageProductPosixFencedRuntimeOwner
    state_root: Path
    state_identity: tuple[int, int]
    gc_gate: PluginPackageGcReservationJournal
    desired_state: PluginDesiredStateLedger

    def close(self) -> None:
        self.epoch_runtime.close()

    def assert_current(self) -> None:
        label = self._private_data_label
        assert_private_read_workspace(self.workspace, self.workspace_identity, label=label)
        self.epoch_runtime.assert_current()
        message = f"{label} read Product state changed"
        if private_product_state_identity(self.state_root, unsafe_message=message) != self.state_identity:
            raise ValueError(message)

    @contextmanager
    def offline(self) -> Iterator[None]:
        """Pin existing runtime and Desired state using observation-only locks."""
        assert_current = partial(PosixPrivateDataReadCustody.assert_current, self)
        assert_current()
        registry = self.epoch_runtime.registry
        with registry.exclusive_runtime_quiescence(
            store_id=registry.store_id, read_only=True
        ) as quiescence:
            if quiescence.active_runtime_lease_ids:
                raise ValueError(
                    f"{self._private_data_label} private-data Product runtime is active"
                )
            assert_current()
            with self.gc_gate.read_guard():
                assert_current()
                self.desired_state.capture_read_only()
                try:
                    yield
                finally:
                    assert_current()

    def _read_desired_snapshot(self) -> PluginDesiredStateSnapshotV1:
        return self.desired_state.capture_read_only()[0]


_PosixReaderT = TypeVar("_PosixReaderT", bound=PosixPrivateDataReadCustody)


def assert_private_read_workspace(
    workspace: Path, identity: tuple[int, int], *, label: str
) -> None:
    assert_workspace_directory_identity(
        workspace, identity, changed=lambda: ValueError(f"{label} read workspace changed")
    )


def open_posix_private_data_reader(
    workspace: Path,
    workspace_identity: tuple[int, int],
    *,
    roots: FencedRuntimeOpenKwargs,
    bind_owner: Callable[..., _PosixReaderT],
    label: str,
) -> _PosixReaderT:
    """Transfer the read epoch only after the bound owner proves it is current."""
    with open_read_only_fenced_product(**roots) as epoch:
        assert_private_read_workspace(workspace, workspace_identity, label=label)
        state_root = epoch.control_root / "product-state"
        state_identity = private_product_state_identity(
            state_root, unsafe_message=f"{label} read Product state is unsafe"
        )
        binding = bind_read_only_product_desired_state(state_root)
        epoch.assert_current()
        assert_private_read_workspace(workspace, workspace_identity, label=label)
        owner = bind_owner(
            workspace=workspace,
            workspace_identity=workspace_identity,
            epoch_runtime=epoch,
            state_root=state_root,
            state_identity=state_identity,
            gc_gate=binding.gc_reservations,
            desired_state=binding.desired,
        )
        owner.assert_current()
        return owner
