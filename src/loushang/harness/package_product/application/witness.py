"""Bind the selected workspace to its Product witness."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import (
    ClassVar,
    TypeVar,
)

from loushang.harness.package_product.execution.local_wheel import (
    PosixLocalWheelProductRuntimeFactory,
    WindowsLocalWheelProductRuntimeFactory,
    _ApplicationWorkerProductRuntimeFactory,
    _SessionOwnedProductRuntimeFactory,
)
from loushang.harness.sdk_surface import _restore_module_identities


@dataclass(frozen=True, slots=True)
class ProductWorkspaceWitness:
    """Recheck the original Session workspace through its admitting factory."""

    session_id: str
    workspace: Path
    _assert_current: Callable[[], None] = field(repr=False, compare=False)
    _product_label: ClassVar[str]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.session_id, str)
            or not self.session_id
            or not isinstance(self.workspace, Path)
            or not self.workspace.is_absolute()
            or not callable(self._assert_current)
        ):
            raise ValueError(f"{self._product_label} Product workspace witness is invalid")

    def assert_current(self) -> None:
        self._assert_current()


_WorkspaceWitnessT = TypeVar("_WorkspaceWitnessT")


def bind_product_workspace_witness(
    factory: object,
    *,
    session_id: str,
    witness: Callable[..., _WorkspaceWitnessT],
    product_label: str,
) -> _WorkspaceWitnessT | None:
    """Pin the admitted Session workspace through the selected native factory."""
    if isinstance(factory, _SessionOwnedProductRuntimeFactory):
        factory = factory.factory
    if isinstance(factory, _ApplicationWorkerProductRuntimeFactory):
        factory = factory.factory
    if not isinstance(
        factory,
        (PosixLocalWheelProductRuntimeFactory, WindowsLocalWheelProductRuntimeFactory),
    ):
        return None
    return witness(
        session_id=session_id,
        workspace=factory.admit_session_workspace(
            session_id, changed=f"{product_label} Product Session workspace witness changed Session"
        ),
        _assert_current=factory.assert_workspace_current,
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._application_runtime"
)
