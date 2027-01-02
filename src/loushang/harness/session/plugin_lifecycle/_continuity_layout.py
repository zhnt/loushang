"""Shared installed Continuity paths and private directory preparation."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Self, TypeVar

from loushang.harness.resources.packages._private_directory import (
    prepare_private_directory,
    prepare_private_directory_tree,
)

if TYPE_CHECKING:
    from loushang.foundation.platform_paths import PlatformPaths
    from loushang.harness.continuity._binding_lifetime import _ContinuityBootstrapError
    from loushang.harness.package_product._legacy_runtime import (
        LegacyPluginLifecycleLayout,
    )


_PluginLayoutT = TypeVar("_PluginLayoutT", bound="LegacyPluginLifecycleLayout")


@dataclass(frozen=True)
class InstalledContinuityStateLayout:
    """Workspace and staging paths shared by installed Continuity recovery and startup."""

    # Product records keep their original concrete slots and field order.
    __slots__ = ()
    if TYPE_CHECKING:
        _public_error: ClassVar[type[_ContinuityBootstrapError]]
        _state_error: ClassVar[str]
        _temporary_error: ClassVar[str]

    root: Path
    private_state_base: Path
    package_root: Path
    private_data_base: Path
    scope_id: str
    runtime_root: Path
    temporary_base: Path
    temporary_root: Path
    desired_state: Path
    management_operations: Path
    retirement_intents: Path
    retirement_sets: Path
    instance_runtime: Path
    package_lifecycle: Path
    definition_decisions: Path
    activation_decisions: Path

    @classmethod
    def from_lifecycle(cls, lifecycle: LegacyPluginLifecycleLayout, paths: PlatformPaths) -> Self:
        from loushang.harness.approval._plugin_resume_parents import (
            PLUGIN_ACTIVATION_DECISIONS_FILENAME,
            PLUGIN_DEFINITION_DECISIONS_FILENAME,
        )

        digest = lifecycle.scope_id.removeprefix("workspace:")
        state_root = lifecycle.root
        return cls(
            root=state_root,
            private_state_base=lifecycle.private_state_base,
            package_root=lifecycle.package_root,
            private_data_base=lifecycle.private_data_base,
            scope_id=lifecycle.scope_id,
            runtime_root=paths.runtime,
            temporary_base=paths.temporary,
            temporary_root=paths.temporary / "continuity-import" / digest,
            desired_state=lifecycle.desired_state,
            management_operations=lifecycle.management_operations,
            retirement_intents=lifecycle.retirement_intents,
            retirement_sets=lifecycle.retirement_sets,
            instance_runtime=lifecycle.instance_runtime,
            package_lifecycle=lifecycle.package_lifecycle,
            definition_decisions=state_root / PLUGIN_DEFINITION_DECISIONS_FILENAME,
            activation_decisions=state_root / PLUGIN_ACTIVATION_DECISIONS_FILENAME,
        )

    def plugin_layout(self, layout_type: Callable[..., _PluginLayoutT]) -> _PluginLayoutT:
        """Use the exact supplied ledger paths, including older or customized layouts."""
        return layout_type(
            root=self.root,
            private_state_base=self.private_state_base,
            package_root=self.package_root,
            private_data_base=self.private_data_base,
            scope_id=self.scope_id,
            desired_state=self.desired_state,
            management_operations=self.management_operations,
            retirement_intents=self.retirement_intents,
            retirement_sets=self.retirement_sets,
            instance_runtime=self.instance_runtime,
            package_lifecycle=self.package_lifecycle,
        )

    def prepare_private_state(self) -> None:
        prepare_private_directory_tree(
            self.root,
            private_base=self.private_state_base,
            outside_base_error=lambda: self._public_error(code=self._state_error, retryable=False),
            private_error=lambda: self._public_error(code=self._state_error),
        )

    def prepare_installation_roots(self) -> None:
        self.prepare_private_state()
        self.prepare_runtime_roots()

    @classmethod
    def prepare_directory(cls, root: Path, *, code: str) -> None:
        try:
            prepare_private_directory(root)
        except OSError:
            raise cls._public_error(code=code) from None

    def prepare_runtime_roots(self) -> None:
        for root in (self.runtime_root, self.temporary_base, self.temporary_root.parent, self.temporary_root):
            self.prepare_directory(root, code=self._temporary_error)
