"""Plugin bootstrap/adoption coordination over existing Product owners."""

from __future__ import annotations

import os
import secrets
from collections.abc import Callable, Collection, Sequence
from contextlib import ExitStack, closing
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, NamedTuple, Protocol, TypeVar

from loushang.harness.config.agent import SettingsManager
from loushang.harness.journal._lookup import interactive_session_start
from loushang.harness.journal._terminal import terminal_check
from loushang.harness.package_product.application.admission import (
    require_current_product_admission,
)
from loushang.harness.package_product.application.runtime import (
    FencedOrdinaryProductApplication,
    FencedProductSourceCatalogs,
    LegacyProductWorkspace,
    _SessionManagerT,
    hold_accepted_product_adoption,
)
from loushang.harness.package_product.execution.local_wheel import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
    local_wheel_product_desired_command,
)
from loushang.harness.package_product.execution.project import (
    route_project_package as route_project_package,
)
from loushang.harness.package_product.execution.runtime import (
    hold_local_wheel_product_runtime,
)
from loushang.harness.package_product.migration.layout import LegacyProductEpochLayout
from loushang.harness.package_product.migration.runtime import (
    LegacyProductSnapshotCutover,
    _FencedRuntime,
    _LegacyStateRoots,
    inspect_fresh_product_epoch,
    legacy_product_fence_exists,
    native_product_session_blocked,
    open_native_fenced_product_epoch,
    reopen_legacy_product_cutover,
)
from loushang.harness.plugin_management.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.records import (
    PluginDesiredStateMutationV1,
    PluginDesiredStateTransitionV1,
    PluginInstallationKeyV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochFenceJournal,
)
from loushang.harness.resources.packages.plugin_lifecycle.retention_handoff import (
    PackageRetentionHandoffJournal,
    PackageRetentionHandoffReceiptV1,
)
from loushang.harness.resources.packages.product_pre_b_snapshot import (
    PackageProductPosixCutoverAttemptV1,
)
from loushang.harness.resources.packages.product_windows_pre_b_snapshot import (
    PackageProductWindowsCutoverAttemptV1,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.package_product.migration.inventory import (
        LegacyBuiltinReviewRecord,
        LegacyDisabledReviewRecord,
    )
    from loushang.harness.package_product.migration.local_review import (
        LegacyLocalReviewRecord,
    )
    from loushang.harness.package_product.migration.removed_review import (
        LegacyRemovalReviewRecord,
    )

_ProductOwner = (
    PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner
)


@dataclass(frozen=True, slots=True)
class _PluginBootstrapPolicy:
    product_id: str
    operation_id_prefix: str
    enable_id_prefix: str
    error_prefix: str
    plugin_ids: tuple[str, ...]

    def installation_key(self, scope_id: str, plugin_id: str) -> PluginInstallationKeyV1:
        return PluginInstallationKeyV1.workspace(self.product_id, scope_id, plugin_id)

    def operation_id(self, store_id: str, plugin_id: str) -> str:
        return (
            self.operation_id_prefix
            + sha256(f"{store_id}:{plugin_id}".encode()).hexdigest()
        )


def _initial_install_was_enabled(
    history: Sequence[PluginDesiredStateJournalTransition],
    initial_command: str | None,
    actor_id: str,
    enable_prefix: str,
) -> bool:
    return (
        initial_command is not None
        and len(history) >= 2
        and history[0].mutation.operation_id == initial_command
        and history[0].committed_state.selection.desired_state == "installed_disabled"
        and history[1].mutation.operation_id.startswith(enable_prefix)
        and isinstance(history[1].mutation, PluginDesiredStateMutationV1)
        and history[1].mutation.actor_id == actor_id
        and history[1].committed_state.selection.desired_state == "installed_enabled"
        and history[1].committed_state.selection.package_revision
        == history[0].committed_state.selection.package_revision
    )


def product_bootstrap_completed(
    application: FencedOrdinaryProductApplication,
    *,
    policy: _PluginBootstrapPolicy,
) -> bool:
    """Recognize completed startup even after later operator choices."""
    product = application.runtime_owner.product_owner
    store_id = application.epoch_runtime.registry.store_id
    if isinstance(product, PosixLocalWheelProductSessionOwner) and interactive_session_start():
        return _session_bootstrap_completed(product, policy, store_id)
    transitions = product.desired_state.transitions()
    for plugin_id in policy.plugin_ids:
        key = policy.installation_key(product.policy.project_scope_id, plugin_id)
        history = tuple(
            item for item in transitions if item.mutation.installation_key == key
        )
        initial_command = product.settled_install_command_id(
            operation_id=policy.operation_id(store_id, plugin_id),
            plugin_id=plugin_id,
        )
        if not _initial_install_was_enabled(
            history, initial_command, product.actor_id, policy.enable_id_prefix
        ):
            return False
    return True


def _session_bootstrap_completed(
    product: PosixLocalWheelProductSessionOwner, policy: _PluginBootstrapPolicy, store_id: str,
    *, prepare: bool = False,
) -> bool:
    """Prove the original builtin installation, never select a current plugin."""
    scope = product.policy.project_scope_id
    handoff = product.state_root / "handoff.jsonl"

    def verify() -> bool:
        transitions = product.desired_state.transitions()
        # One locked projection gives the latest receipt for each handoff.
        # Repeated records for an operation must belong to the same handoff.
        expected = {policy.operation_id(store_id, key): key for key in policy.plugin_ids}
        latest: dict[str, PackageRetentionHandoffReceiptV1] = {}
        for record in PackageRetentionHandoffJournal(handoff).records():
            receipt = record.receipt
            if receipt is None or receipt.request.operation_id not in expected:
                continue
            operation = receipt.request.operation_id
            previous = latest.get(operation)
            if previous is not None and previous.request.handoff_id != receipt.request.handoff_id:
                raise ValueError("Package Product operation has multiple handoffs")
            latest[operation] = receipt
        for operation, plugin_id in expected.items():
            settled = latest.get(operation)
            if settled is None:
                return False
            desired = settled.request.desired_request
            if (
                settled.state != "settled" or settled.desired_receipt is None
                or desired.product_id != product.policy.product_id
                or desired.scope_id != scope or desired.plugin_id != plugin_id
            ):
                raise ValueError("Package Product install handoff is not settled")
            key = policy.installation_key(scope, plugin_id)
            history = tuple(item for item in transitions if item.mutation.installation_key == key)
            if not _initial_install_was_enabled(
                history, desired.command_id, product.actor_id, policy.enable_id_prefix
            ):
                return False
        return True

    product.assert_root_gc_authority_current()
    completed = terminal_check(
        "builtin-installation-v1", (handoff, product.desired_state.path),
        (store_id, scope, product.actor_id, product.policy.product_id, policy.product_id,
         policy.operation_id_prefix, policy.enable_id_prefix, *policy.plugin_ids),
        verify, prepare=prepare,
    )
    product.assert_root_gc_authority_current()
    return completed


class _FreshCutover(Protocol):
    @property
    def attempt(self) -> PackageProductPosixCutoverAttemptV1 | PackageProductWindowsCutoverAttemptV1: ...


class _CutoverReview(Protocol):
    def to_dict(self) -> dict[str, object]: ...


class _FreshWorkspaceLayout(_LegacyStateRoots, Protocol):
    @property
    def scope_id(self) -> str: ...


_FreshLayoutT = TypeVar("_FreshLayoutT", bound=_FreshWorkspaceLayout)
_FreshLayoutCo = TypeVar("_FreshLayoutCo", bound=_FreshWorkspaceLayout, covariant=True)


class _FreshWorkspaceLayoutResolver(Protocol[_FreshLayoutCo]):
    def __call__(
        self, workspace: Path, /, *, historical_origin: Path | None = None
    ) -> _FreshLayoutCo: ...


_FreshCutoverT = TypeVar("_FreshCutoverT", bound=_FreshCutover)


class _AcceptedBootstrapReview(Protocol):
    @property
    def review(self) -> LegacyBuiltinReviewRecord | LegacyDisabledReviewRecord | LegacyRemovalReviewRecord: ...


_ReceiptT = TypeVar("_ReceiptT", bound=_AcceptedBootstrapReview)


class _OpenWorkspaceSettings(Protocol):
    def __call__(
        self, workspace: Path, /, *, global_settings_path: Path | None = None,
    ) -> SettingsManager: ...


@dataclass(frozen=True, slots=True)
class FreshProductBootstrap(Generic[_FreshLayoutT, _FreshCutoverT, _SessionManagerT]):
    """Share the native fence and builtin installation across Product entry points."""

    label: str
    policy: _PluginBootstrapPolicy
    runtime_protocol_epoch: int
    cutover: LegacyProductSnapshotCutover[_FreshLayoutT, Any, Any, Any, _FreshCutoverT]
    open_application: Callable[..., FencedOrdinaryProductApplication[_SessionManagerT]]
    source_catalogs: FencedProductSourceCatalogs
    read_installed_version: Callable[[], str]
    resolve_layout: _FreshWorkspaceLayoutResolver[_FreshLayoutT]
    open_settings: _OpenWorkspaceSettings

    def prepare_installation_proof(self, application: FencedOrdinaryProductApplication) -> None:
        """The first GC writer seal changes the source of the builtin installation proof."""
        product = application.runtime_owner.product_owner
        if isinstance(product, PosixLocalWheelProductSessionOwner):
            _session_bootstrap_completed(
                product, self.policy, application.epoch_runtime.registry.store_id, prepare=True,
            )

    def open_installed_application(
        self,
        layout: _FreshLayoutT,
        *,
        workspace: Path,
        windows_candidate: bool = False,
        worker_candidates: bool = False,
        require_current_admission: Callable[[], None] | None = None,
    ) -> FencedOrdinaryProductApplication[_SessionManagerT]:
        """Open an application using the Product's installed runtime contract."""
        return self.open_application(
            layout, workspace=workspace, runtime_version=self.read_installed_version(),
            runtime_protocol_epoch=self.runtime_protocol_epoch,
            windows_candidate=windows_candidate, worker_candidates=worker_candidates,
            require_current_admission=require_current_admission,
        )

    def bind_disposable_workspace(
        self,
        root: Path,
        workspace: Path,
        *,
        namespace_id: str | None = None,
        runtime_version: str | None = None,
        windows_candidate: bool = False,
    ) -> tuple[SettingsManager, Callable[[], None]]:
        """Bind an isolated workspace for the original Product cutover."""
        layout = self.resolve_layout(workspace)
        settings = self.open_settings(workspace, global_settings_path=root / "global-settings.json")

        def bootstrap() -> None:
            self.first_cutover(
                layout, settings, workspace=workspace,
                namespace_id=secrets.token_hex(32) if namespace_id is None else namespace_id,
                runtime_version=self.read_installed_version() if runtime_version is None else runtime_version,
                runtime_protocol_epoch=self.runtime_protocol_epoch,
                windows_candidate=windows_candidate,
            )

        return settings, bootstrap

    def select_session_workspace(
        self,
        workspace: Path,
        owner: FencedOrdinaryProductApplication[_SessionManagerT] | None,
        *,
        historical_origin: Path | None,
        settings_manager: SettingsManager | None,
        windows_candidate: bool,
        worker_candidates: bool,
        require_current_admission: Callable[[], None] | None,
    ) -> FencedOrdinaryProductApplication[_SessionManagerT] | LegacyProductWorkspace:
        """Resolve one workspace layout and select its current Product owner."""
        layout = self.resolve_layout(workspace, historical_origin=historical_origin)
        if owner is not None:
            if self.source_catalogs.matches_selected_product(owner, scope_id=layout.scope_id):
                return owner
        else:
            prepared = self.prepare_session_workspace(
                layout, workspace=workspace, settings_manager=settings_manager,
                windows_candidate=windows_candidate, worker_candidates=worker_candidates,
                require_current_admission=require_current_admission,
            )
            if prepared is not None:
                return prepared
        return self.open_installed_application(
            layout, workspace=workspace,
            windows_candidate=windows_candidate, worker_candidates=worker_candidates,
            require_current_admission=require_current_admission,
        )

    def install(
        self,
        layout: _FreshLayoutT,
        settings: SettingsManager,
        *,
        workspace: Path,
        runtime_version: str,
        runtime_protocol_epoch: int,
        windows_candidate: bool,
        require_current_admission: Callable[[], None] | None,
    ) -> bool:
        self.cutover.inputs.require_loaded(layout, settings)
        with closing(self.open_application(
            layout, workspace=workspace, runtime_version=runtime_version,
            runtime_protocol_epoch=runtime_protocol_epoch, windows_candidate=windows_candidate,
            require_current_admission=require_current_admission,
        )) as application:
            changed = bootstrap_product_plugins(
                application.runtime_owner.product_owner,
                policy=self.policy,
                require_current_admission=partial(
                    require_current_product_admission,
                    require_current_admission,
                    label=f"{self.label} Product",
                ),
            )

            if changed and interactive_session_start() and not windows_candidate:
                require_current_product_admission(
                    require_current_admission, label=f"{self.label} Product"
                )
                product_bootstrap_completed(application, policy=self.policy)
            return changed

    def first_cutover(
        self,
        layout: _FreshLayoutT,
        settings: SettingsManager,
        *,
        workspace: Path,
        namespace_id: str,
        runtime_version: str,
        runtime_protocol_epoch: int,
        windows_candidate: bool,
        require_current_admission: Callable[[], None] | None = None,
    ) -> _FreshCutoverT:
        if type(windows_candidate) is not bool or os.name not in {"posix", "nt"}:
            raise RuntimeError(f"{self.label} Product bootstrap requires a native Package runtime owner")
        if os.name == "nt" and not windows_candidate:
            raise RuntimeError(f"{self.label} Windows fresh Product bootstrap is not yet admitted")
        require_current_product_admission(
            require_current_admission, label=f"{self.label} Product"
        )
        cutover = self.cutover.prepare_and_commit(
            layout, settings, namespace_id=namespace_id, minimum_runtime_version=runtime_version,
            minimum_runtime_protocol_epoch=runtime_protocol_epoch, fresh_only=True,
        )
        if cutover.attempt.result.disposition != "fenced":
            raise RuntimeError(f"{self.label} Package Product cutover refused")
        self.install(
            layout, settings, workspace=workspace, runtime_version=runtime_version,
            runtime_protocol_epoch=runtime_protocol_epoch, windows_candidate=windows_candidate,
            require_current_admission=require_current_admission,
        )
        return cutover

    def prepare_session_workspace(
        self,
        layout: _FreshLayoutT,
        *,
        workspace: Path,
        settings_manager: SettingsManager | None,
        windows_candidate: bool,
        require_current_admission: Callable[[], None] | None,
        worker_candidates: bool,
    ) -> LegacyProductWorkspace | FencedOrdinaryProductApplication[_SessionManagerT] | None:
        """Return the selected owner or request a new open after bootstrap."""
        epoch = self.cutover.resolve_epoch(layout)
        legacy = LegacyProductWorkspace(epoch.control_root, layout.root, layout.package_root)
        native_blocked = native_product_session_blocked(windows_candidate=windows_candidate)
        initial = not legacy_product_fence_exists(legacy.control_root)
        if initial:
            if native_blocked or self.cutover.inputs.needs_legacy(
                layout, workspace=workspace, settings_manager=settings_manager
            ):
                require_current_product_admission(
                    require_current_admission, label=f"{self.label} Product"
                )
                return legacy
            self.cutover.inputs.require_unopened(
                layout, workspace=workspace, settings_manager=settings_manager,
            )
        elif native_blocked:
            PackageEpochFenceJournal(
                legacy.control_root / "epoch.jsonl", read_only=True
            ).current(epoch.store_id)
            raise RuntimeError(f"{self.label} native B Session route is not yet admitted")
        windows = os.name == "nt"
        if os.name not in {"posix", "nt"}:
            if initial:
                raise RuntimeError(
                    f"{self.label} native automatic B Session route is not yet admitted"
                )
            return None

        if initial:
            if not workspace.is_dir():
                raise ValueError(f"{self.label} Product workspace must be an existing directory")
        else:
            roots = self.cutover.resolve_epoch(layout).fenced_runtime_open_kwargs()
            require_current_product_admission(
                require_current_admission, label=f"{self.label} Product"
            )
            if not inspect_fresh_product_epoch(
                roots, windows=windows,
                verify_snapshot=partial(self.cutover.inputs.verify_snapshot, layout),
            ):
                return None
            with ExitStack() as pending:
                application = self.open_installed_application(
                    layout, workspace=workspace,
                    windows_candidate=windows_candidate,
                    require_current_admission=require_current_admission,
                )
                pending.callback(application.close)
                if product_bootstrap_completed(application, policy=self.policy):
                    # Bootstrap deliberately excludes worker candidates. Only transfer
                    # this owner when its capability policy matches the requested one.
                    if worker_candidates:
                        return None
                    require_current_product_admission(
                        require_current_admission, label=f"{self.label} Product"
                    )
                    pending.pop_all()
                    return application

        global_path, project_path = self.cutover.inputs.settings_paths(workspace)
        if settings_manager is not None:
            if initial:
                self.cutover.inputs.require_loaded(layout, settings_manager, roots_may_be_absent=True)
            global_path = settings_manager.global_settings_path or global_path
            project_path = settings_manager.project_settings_path or project_path
        require_current_product_admission(
            require_current_admission, label=f"{self.label} Product"
        )
        settings = SettingsManager(
            global_settings_path=global_path, project_settings_path=project_path
        )
        install: Callable[..., object] = self.install
        if initial:
            namespace_id = self.cutover.inputs.namespace_id(self.cutover.resolve_epoch(layout).store_id)
            install = partial(self.first_cutover, namespace_id=namespace_id)
        install(
            layout, settings, workspace=workspace, runtime_version=self.read_installed_version(),
            runtime_protocol_epoch=self.runtime_protocol_epoch, windows_candidate=windows_candidate,
            require_current_admission=require_current_admission,
        )
        return None

    def adopt_reviewed(
        self,
        lifecycle: _FreshLayoutT,
        settings_manager: SettingsManager,
        *,
        workspace: Path,
        accepted_review_id: str,
        runtime_version: str,
        runtime_protocol_epoch: int,
        accept_review: Callable[..., _ReceiptT],
        removal_label: str = "",
        windows_candidate: bool = False,
        native_candidate_label: str | None = None,
    ) -> _ReceiptT:
        """Release the acceptance epoch before applying reviewed Product choices."""
        from loushang.harness.package_product.migration.inventory import (
            LegacyDisabledReviewRecord,
        )

        if native_candidate_label is not None:
            if type(windows_candidate) is not bool:
                raise TypeError(f"{native_candidate_label} must be explicit")
            if os.name == "nt" and not windows_candidate:
                raise RuntimeError(f"{native_candidate_label} is not admitted")
            if os.name != "nt" and windows_candidate:
                raise ValueError(f"{native_candidate_label} requires Windows")
        roots = self.cutover.resolve_epoch(lifecycle).fenced_runtime_open_kwargs()
        with hold_accepted_product_adoption(
            open_epoch=partial(open_native_fenced_product_epoch, windows=windows_candidate, **roots),
            accept_review=lambda owner: accept_review(
                lifecycle, owner, settings_manager=settings_manager,
                accepted_review_id=accepted_review_id,
            ),
            open_application=partial(
                self.open_application, lifecycle, workspace=workspace,
                runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
                windows_candidate=windows_candidate,
            ),
        ) as (receipt, application):
            product = application.runtime_owner.product_owner
            review = receipt.review
            if isinstance(review, LegacyDisabledReviewRecord):
                bootstrap_product_plugins(
                    product, policy=self.policy, disabled_ids=frozenset(review.reviewed_disabled_ids()),
                )
            else:
                replay_reviewed_product_plugins(
                    product, choices=ReviewedPluginChoices.from_review(review),
                    removal_label=removal_label, policy=self.policy,
                    strict_history=True, history_label=f"{self.label} builtin-only Product",
                )
            return receipt

    def review_cutover(
        self,
        layout: _FreshLayoutT,
        epoch: LegacyProductEpochLayout,
        *,
        windows: bool,
        read_review: Callable[[_FencedRuntime], _CutoverReview],
        first_settings: SettingsManager | None,
        snapshot_admission: Callable[..., None] | None = None,
        disabled_only: bool = False,
    ) -> dict[str, object]:
        """Read a legacy review, preparing its requested first fence when absent."""
        namespace_id = self.cutover.inputs.namespace_id(epoch.store_id)
        roots = epoch.fenced_runtime_open_kwargs()
        if first_settings is not None:
            if legacy_product_fence_exists(roots["control_root"]):
                reopen_legacy_product_cutover(
                    **roots, read_only=False, expected_namespace=namespace_id,
                    label=f"{self.label} Product",
                )
            else:
                if disabled_only:
                    self.cutover.prepare_roots(layout)
                    self.cutover.inputs.require_disabled_only_review(layout, first_settings)
                attempt = self.cutover.prepare_and_commit(
                    layout, first_settings, namespace_id=namespace_id,
                    minimum_runtime_version=self.read_installed_version(),
                    minimum_runtime_protocol_epoch=self.runtime_protocol_epoch,
                    snapshot_admission=snapshot_admission,
                ).attempt
                self._require_committed(attempt.result.disposition)

        with closing(
            open_native_fenced_product_epoch(windows=windows, posix_read_only=True, **roots)
        ) as runtime:
            review = read_review(runtime)
            if windows:
                return review.to_dict()
        return review.to_dict()

    def operator(
        self,
        layout: _FreshLayoutT,
        epoch: LegacyProductEpochLayout,
        *,
        workspace: Path,
        windows: bool,
        replay_posix: Callable[..., None],
    ) -> str:
        """Fence a new workspace or continue the explicitly selected offline route."""
        namespace_id = self.cutover.inputs.namespace_id(epoch.store_id)
        has_fence = legacy_product_fence_exists(epoch.control_root)
        if not has_fence:
            self.cutover.inputs.require_unopened(layout, workspace=workspace)
        settings = self.open_settings(workspace)
        if not has_fence:
            result = self.first_cutover(
                layout, settings, workspace=workspace, namespace_id=namespace_id,
                runtime_version=self.read_installed_version(), runtime_protocol_epoch=self.runtime_protocol_epoch,
                windows_candidate=windows,
            ).attempt.result
        else:
            posix_version = None if windows else self.read_installed_version()
            result = self.cutover.reopen(layout, expected_namespace=namespace_id)
            if windows:
                if not inspect_fresh_product_epoch(
                    epoch.fenced_runtime_open_kwargs(), windows=True,
                    verify_snapshot=partial(self.cutover.inputs.verify_snapshot, layout),
                ):
                    raise RuntimeError(f"{self.label} Product fence is not a fresh cutover")
                self._require_committed(result.disposition)
                self.install(
                    layout, settings, workspace=workspace, runtime_version=self.read_installed_version(),
                    runtime_protocol_epoch=self.runtime_protocol_epoch, windows_candidate=True,
                    require_current_admission=None,
                )
            else:
                replay_posix(
                    layout, lambda: settings, roots=epoch.fenced_runtime_open_kwargs(),
                    workspace=workspace, runtime_version=posix_version,
                    runtime_protocol_epoch=self.runtime_protocol_epoch,
                )
        self._require_committed(result.disposition)
        return namespace_id

    def _require_committed(self, disposition: str) -> None:
        if disposition != "fenced":
            raise RuntimeError(f"{self.label} Product fence was not committed")


def bootstrap_product_plugins(
    product: _ProductOwner,
    *,
    policy: _PluginBootstrapPolicy,
    disabled_ids: Collection[str] = (),
    require_current_admission: Callable[[], None] | None = None,
) -> bool:
    """Replay the Product's ordered first-party selections under its admission."""
    changed = False
    for plugin_id in policy.plugin_ids:
        if require_current_admission is not None:
            require_current_admission()
        changed = bootstrap_product_plugin(
            product,
            plugin_id,
            store_id=product.epoch_runtime.registry.store_id,
            policy=policy,
            enable=plugin_id not in disabled_ids,
        ) or changed
    return changed


def bootstrap_product_plugin(
    product: _ProductOwner,
    plugin_id: str,
    *,
    store_id: str,
    policy: _PluginBootstrapPolicy,
    enable: bool = True,
) -> bool:
    desired = product.desired_state
    key = policy.installation_key(product.policy.project_scope_id, plugin_id)
    operation_id = policy.operation_id(store_id, plugin_id)
    snapshot = desired.snapshot()
    current = snapshot.installation(key).selection.desired_state
    if current == "installed_enabled":
        return False
    if current == "installed_disabled" and enable:
        initial_command = product.settled_install_command_id(
            operation_id=operation_id,
            plugin_id=plugin_id,
        )
        history = tuple(
            item
            for item in desired.transitions()
            if item.mutation.installation_key == key
        )
        if (
            _initial_install_was_enabled(
                history, initial_command, product.actor_id, policy.enable_id_prefix
            )
            and snapshot.installation(key).selection.package_revision
            == history[0].committed_state.selection.package_revision
        ):
            # A later operator disable is now the current Product choice.
            raise RuntimeError(f"{policy.error_prefix} was superseded")
    if current == "absent" and any(
        item.installation_key == key for item in snapshot.installations
    ):
        raise RuntimeError(f"{policy.error_prefix} was removed")
    bootstrap_id = f"{policy.operation_id_prefix}{secrets.token_hex(16)}"
    with hold_local_wheel_product_runtime(
        product, product_id=policy.product_id, session_id=bootstrap_id
    ) as binding:
        if current == "absent":
            source = next(
                item.source_identity
                for item in product.policy.bindings
                if item.plugin_id == plugin_id
            )
            outcome = route_project_package(
                binding,
                operation_id=operation_id,
                action="install",
                source=source,
                entrypoint="startup",
            )
            if (
                not outcome.handled
                or outcome.record is None
                or outcome.record.lifecycle != "installed"
                or outcome.evidence.operation_id != operation_id
            ):
                failure_code = (
                    outcome.record.failure_code if outcome.record is not None else None
                ) or "no_failure_record"
                raise RuntimeError(
                    f"{policy.error_prefix} install refused: {failure_code}"
                )
        expected_command_id = product.settled_install_command_id(
            operation_id=operation_id,
            plugin_id=plugin_id,
        )
        if expected_command_id is None:
            raise RuntimeError(f"{policy.error_prefix} handoff is missing")

    snapshot = desired.snapshot()
    selected = snapshot.installation(key)
    if selected.selection.desired_state != "installed_disabled":
        raise RuntimeError(f"{policy.error_prefix} selection changed")
    prior = next(
        (
            transition
            for transition in reversed(desired.transitions())
            if transition.mutation.installation_key == key
        ),
        None,
    )
    if (
        not isinstance(prior, PluginDesiredStateTransitionV1)
        or prior.mutation.operation_id != expected_command_id
        or prior.mutation.actor_id != product.actor_id
        or prior.committed_state != selected
    ):
        raise RuntimeError(f"{policy.error_prefix} was superseded")
    if not enable:
        return current == "absent"
    enable_id = (
        policy.enable_id_prefix
        + sha256(f"{operation_id}:{snapshot.inventory_revision}".encode()).hexdigest()
    )
    enabled = product.management.submit(
        local_wheel_product_desired_command(
            product,
            action="enable",
            operation_id=enable_id,
            expected_inventory_revision=snapshot.inventory_revision,
            installation_key=key,
        )
    )
    if enabled.result is None or enabled.result.disposition != "succeeded":
        raise RuntimeError(f"{policy.error_prefix} enable refused")
    return True


def preserve_removed_product_plugin(
    product: _ProductOwner,
    key: PluginInstallationKeyV1,
    operation_id: str,
    *,
    error_prefix: str,
) -> None:
    """Replay one reviewed absent choice through existing Product management.

    A matching first transition proves the choice was already seeded; later
    operator choices are preserved. Only an empty history submits a tombstone.
    The caller owns selection, admission and the Product resource scope.
    """
    history = tuple(
        item
        for item in product.desired_state.transitions()
        if item.mutation.installation_key == key
    )
    if history:
        first = history[0]
        if (
            first.mutation.operation_id != operation_id
            or not isinstance(first.mutation, PluginDesiredStateMutationV1)
            or first.mutation.actor_id != product.actor_id
            or first.committed_state.selection.desired_state != "absent"
        ):
            raise RuntimeError(f"{error_prefix} history changed")
        return
    command = local_wheel_product_desired_command(
        product,
        action="remove",
        operation_id=operation_id,
        expected_inventory_revision=product.desired_state.snapshot().inventory_revision,
        installation_key=key,
    )
    result = product.management.submit(command)
    if result.result is None or result.result.disposition != "succeeded":
        raise RuntimeError(f"{error_prefix} tombstone refused")


def _require_reviewed_bootstrap_history(
    product: _ProductOwner,
    plugin_id: str,
    history: tuple[PluginDesiredStateJournalTransition, ...],
    *,
    store_id: str,
    policy: _PluginBootstrapPolicy,
    history_label: str,
) -> None:
    operation_id = policy.operation_id(store_id, plugin_id)
    command_id = product.settled_install_command_id(
        operation_id=operation_id, plugin_id=plugin_id
    )
    first = history[0]
    mutation = first.mutation
    selection = first.committed_state.selection
    if (
        command_id is None
        or not isinstance(mutation, PluginDesiredStateMutationV1)
        or mutation.operation_id != command_id
        or mutation.actor_id != product.actor_id
        or selection.desired_state != "installed_disabled"
        or selection.package_revision is None
    ):
        raise RuntimeError(f"{history_label} bootstrap history changed")
    if (
        len(history) > 1
        and getattr(history[1].mutation, "actor_id", None) == product.actor_id
        and not _initial_install_was_enabled(
            history, command_id, product.actor_id, policy.enable_id_prefix
        )
    ):
        raise RuntimeError(f"{history_label} enable history changed")


class ReviewedPluginChoices(NamedTuple):
    disabled_ids: Collection[str]
    removed_ids: Collection[str]
    operation_id_for: Callable[[str], str]

    @classmethod
    def from_review(
        cls,
        review: LegacyBuiltinReviewRecord | LegacyLocalReviewRecord | LegacyRemovalReviewRecord,
    ) -> ReviewedPluginChoices:
        """Project accepted review facts without changing operation identities."""
        from loushang.harness.package_product.migration.removed_review import (
            LegacyRemovalReviewRecord,
        )

        if isinstance(review, LegacyRemovalReviewRecord):
            removed_ids: Collection[str] = sorted(
                {item.plugin_id for item in review.removed_local}.union(review.removed_builtin_ids)
            )
            operation_id_for = review.removed_operation_id
        else:
            removed_ids = review.removed_builtin_ids
            operation_id_for = review.removed_builtin_operation_id
        return cls(review.reviewed_disabled_ids(review.builtin_intent), removed_ids, operation_id_for)


def replay_reviewed_product_plugins(
    product: _ProductOwner,
    *,
    choices: ReviewedPluginChoices,
    removal_label: str,
    policy: _PluginBootstrapPolicy,
    strict_history: bool,
    history_label: str = "Product",
) -> None:
    """Replay reviewed removals before applying the remaining builtin choices.

    Strict first-adoption paths validate exact scoped history. Active-local
    continuation retains its older plugin-only history selection and yields
    to subsequent operator choices. Products choose the supported mode.
    """
    for plugin_id in choices.removed_ids:
        removal_key = policy.installation_key(product.policy.project_scope_id, plugin_id)
        preserve_removed_product_plugin(
            product,
            removal_key,
            choices.operation_id_for(plugin_id),
            error_prefix=removal_label,
        )

    for plugin_id in policy.plugin_ids:
        if plugin_id in choices.removed_ids:
            continue
        key = (
            policy.installation_key(product.policy.project_scope_id, plugin_id)
            if strict_history
            else None
        )
        history = tuple(
            item
            for item in product.desired_state.transitions()
            if (
                item.mutation.installation_key == key
                if strict_history
                else item.mutation.installation_key.plugin_id == plugin_id
            )
        )
        if history:
            if strict_history:
                _require_reviewed_bootstrap_history(
                    product,
                    plugin_id,
                    history,
                    store_id=product.epoch_runtime.registry.store_id,
                    policy=policy,
                    history_label=history_label,
                )
            if getattr(history[-1].mutation, "actor_id", None) != product.actor_id:
                continue
        bootstrap_product_plugin(
            product,
            plugin_id,
            store_id=product.epoch_runtime.registry.store_id,
            policy=policy,
            enable=plugin_id not in choices.disabled_ids,
        )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._plugin_bootstrap"
)
