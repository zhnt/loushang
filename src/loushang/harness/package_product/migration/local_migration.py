"""Fixed legacy acceptance and settings-consumption transactions.

Package Product owns receipt/Desired locking, replay, Settings transaction and
rooted IO. Products retain nominal codecs and authenticated legacy admission.
"""

from __future__ import annotations

import json
import secrets
from collections.abc import Callable, Collection, Sequence
from contextlib import closing
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    Any,
    Generic,
    NamedTuple,
    Protocol,
    Self,
    TypeVar,
    cast,
)

from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product._application_runtime import (
    FencedOrdinaryProductApplication,
    _FencedProductManifestCustody,
    hold_accepted_product_adoption,
)
from loushang.harness.package_product._plugin_bootstrap import (
    ReviewedPluginChoices,
    _PluginBootstrapPolicy,
    _ProductOwner,
    replay_reviewed_product_plugins,
)
from loushang.harness.package_product.execution.project import route_project_package
from loushang.harness.package_product.execution.source_catalog import (
    _LegacyLocalSourceCatalog,
)
from loushang.harness.package_product.migration.acceptance import (
    LegacyLocalAcceptance,
    RecordT,
    _ApprovedLocalReviewT,
    _FirstAcceptanceRecord,
    _LocalAcceptanceProtocol,
    _LocalReceiptT,
    require_legacy_local_resource_kind,
)
from loushang.harness.package_product.migration.consumption import (
    _SourceConsumptionProtocol,
)
from loushang.harness.package_product.migration.evidence import (
    LegacyInventoryEvidence,
    LegacyReviewPreparation,
    _LegacyReviewSource,
)
from loushang.harness.package_product.migration.inventory import (
    LegacyBuiltinReviewRecord,
    LegacyInventoryReader,
    LegacySnapshotReview,
    admit_legacy_builtin_snapshot,
    legacy_operation_digest,
)
from loushang.harness.package_product.migration.layout import (
    FencedRuntimeOpenKwargs,
    LegacyLifecyclePreBMembers,
    LegacyPackagePreBStoreMembers,
)
from loushang.harness.package_product.migration.local_review import (
    _LayoutT,
)
from loushang.harness.package_product.migration.projection import (
    _LEGACY_PACKAGE_FILTER_KEYS as _LEGACY_PACKAGE_FILTER_KEYS,
)
from loushang.harness.package_product.migration.projection import (
    _LEGACY_SOURCE_SCOPES as _LEGACY_SOURCE_SCOPES,
)
from loushang.harness.package_product.migration.projection import (
    _SOURCE_PROJECTION_DIGEST as _SOURCE_PROJECTION_DIGEST,
)
from loushang.harness.package_product.migration.projection import (
    _ConfiguredSource as _ConfiguredSource,
)
from loushang.harness.package_product.migration.projection import (
    _LegacySourceProjection as _LegacySourceProjection,
)
from loushang.harness.package_product.migration.projection import (
    _valid_snapshot_package_source as _valid_snapshot_package_source,
)
from loushang.harness.package_product.migration.removed_review import (
    LegacyRemovalReviewRecord,
    admit_legacy_removed_snapshot,
)
from loushang.harness.package_product.migration.runtime import (
    _FencedRuntime,
    _LegacyFirstSnapshot,
    _LegacyPreBMembers,
    _LegacyStateRoots,
    handoff_product_open,
    legacy_product_state_has_inputs,
    read_fresh_product_source_snapshot,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    local_wheel_product_desired_command,
)
from loushang.harness.package_product.product_runtime import (
    hold_local_wheel_product_runtime,
)
from loushang.harness.package_product.sources.legacy import (
    _AcceptedReview as _AcceptedReview,
)
from loushang.harness.package_product.sources.legacy import (
    _AcceptedSource as _AcceptedSource,
)
from loushang.harness.package_product.sources.legacy import _BindingHead as _BindingHead
from loushang.harness.package_product.sources.legacy import (
    _LegacyResourceKind as _LegacyResourceKind,
)
from loushang.harness.package_product.sources.legacy import (
    verify_accepted_legacy_wheel as verify_accepted_legacy_wheel,
)
from loushang.harness.plugin_management.journal_codecs import (
    PluginDesiredStateJournalTransition,
)
from loushang.harness.plugin_management.ledger import (
    PluginDesiredStateLedger,
)
from loushang.harness.plugin_management.records import (
    PluginDesiredStateTransitionV1,
    PluginInstallationKeyV1,
    PluginInstallationStateV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_epoch_cutover import (
    PackageEpochCutoverSnapshotReceiptV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.retention_handoff import (
    PackageRetentionHandoffJournal,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelBindingV1,
)
from loushang.harness.sdk_surface import _restore_module_identities


def match_legacy_replay_source(
    bindings: Sequence[PackageProductLocalWheelBindingV1],
    accepted: _AcceptedSource,
    *,
    plugin_id: str,
    trust_classes: Collection[str],
    expected_trust: str,
) -> tuple[bool, PackageProductLocalWheelBindingV1 | None]:
    """Report whether the selected legacy binding is absent or exactly approved."""
    matches = tuple(
        item
        for item in bindings
        if item.plugin_id == plugin_id and item.source_trust_class in trust_classes
    )
    if not matches:
        return True, None
    candidate = matches[0]
    if (
        len(matches) != 1
        or candidate.source_trust_class != expected_trust
        or candidate.artifact_digest != accepted.review.wheel_artifact_digest
        or Path(candidate.source_identity).name != accepted.review.wheel_filename
    ):
        return False, None
    return True, candidate


_AcceptedT = TypeVar("_AcceptedT", bound=_AcceptedSource)
_AdoptionResultT = TypeVar("_AdoptionResultT", covariant=True)


_ReplayRoute = tuple[
    Callable[..., _FirstAcceptanceRecord[Any] | None], Callable[..., _FirstAcceptanceRecord[Any]]
]
@dataclass(frozen=True, slots=True)
class PosixLegacyProductReplay(Generic[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT, _AdoptionResultT]):
    """Replay the Product's accepted first-cutover routes after releasing the reader."""

    local_adoptions: PosixLegacyLocalAdoptions[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]
    project_local_receipt: Callable[
        [_LocalReceiptT, _LegacyLocalInstallationResult, _LegacyLocalInstallationResult | None, str],
        _AdoptionResultT,
    ]
    read_inventory: Callable[
        [_LayoutT, PackageProductPosixFencedRuntimeOwner], LegacyInventoryEvidence,
    ]
    disabled: _ReplayRoute
    builtin: _ReplayRoute
    removed: _ReplayRoute
    bootstrap: Callable[..., object]
    default_local_kind: _LegacyResourceKind
    removals_pending: str
    pre_adoption_removals_pending: str
    sources_pending: str

    def adopt_local(
        self,
        layout: _LayoutT,
        *,
        workspace: Path,
        plugin_id: str,
        accepted_review_id: str,
        runtime_version: str,
        runtime_protocol_epoch: int,
        resource_kind: _LegacyResourceKind,
    ) -> _AdoptionResultT:
        """Settle the reviewed local adoption before projecting its receipts."""
        require_legacy_local_resource_kind(resource_kind)
        binding = self.local_adoptions.bind(layout, workspace, plugin_id)
        self.replay(
            layout, binding._open_settings, roots=binding._resolve_roots(),
            workspace=workspace, before_local_adoption=True,
            runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        )
        acceptance, installation, enablement = binding.adopt(
            accepted_review_id=accepted_review_id, runtime_version=runtime_version,
            runtime_protocol_epoch=runtime_protocol_epoch, resource_kind=resource_kind,
        )
        return self.project_local_receipt(acceptance, installation, enablement, plugin_id)

    def replay(
        self,
        layout: _LayoutT,
        open_settings: Callable[[], SettingsManager],
        *,
        roots: FencedRuntimeOpenKwargs,
        workspace: Path,
        runtime_version: str,
        runtime_protocol_epoch: int,
        before_local_adoption: bool = False,
    ) -> None:
        read_disabled, replay_disabled = self.disabled
        read_builtin, replay_builtin = self.builtin
        read_removed, replay_removed = self.removed
        owner = PackageProductPosixFencedRuntimeOwner.open(**roots, read_only=True)
        with handoff_product_open(owner, cleanup_note="Legacy Product replay epoch cleanup also failed"):
            settings = open_settings()
        with owner:
            inventory = self.read_inventory(layout, owner).inventory
            pending_removals = bool(inventory.unselected_source_identities)
            if before_local_adoption and not pending_removals:
                return
            # A local adoption only settles the removals that precede its own receipt.
            local_ids = () if before_local_adoption else tuple(
                binding.plugin_id for binding, _, _ in inventory.active_local
            )
            accepted_kinds = {
                plugin_id: accepted.resource_kind
                for plugin_id in local_ids
                if (
                    accepted := self.local_adoptions.acceptance.reopen_acceptance(
                        layout, owner, plugin_id=plugin_id,
                        policy_revision=self.local_adoptions.policy_revision,
                    )
                )
                is not None
            }
            disabled_acceptance = builtin_acceptance = None
            if not local_ids and not before_local_adoption:
                disabled_acceptance = read_disabled(layout, owner, settings_manager=settings)
                builtin_acceptance = read_builtin(layout, owner, settings_manager=settings)
            removed_acceptance = read_removed(layout, owner, settings_manager=settings)
            if before_local_adoption and removed_acceptance is None:
                raise ValueError(self.pre_adoption_removals_pending)

        replay_options = dict(
            workspace=workspace,
            runtime_version=runtime_version,
            runtime_protocol_epoch=runtime_protocol_epoch,
        )
        if pending_removals and removed_acceptance is None:
            raise RuntimeError(self.removals_pending)
        if removed_acceptance is not None and (pending_removals or not local_ids):
            replay_removed(
                layout,
                settings,
                accepted_review_id=removed_acceptance.review.review_id,
                **replay_options,
            )
        if local_ids:
            if not all(
                self.local_adoptions.bind(layout, workspace, plugin_id).settled(
                    resource_kind=accepted_kinds.get(plugin_id, self.default_local_kind),
                )
                for plugin_id in local_ids
            ):
                raise RuntimeError(self.sources_pending)
            return
        if removed_acceptance is not None:
            return
        for acceptance, replay in (
            (builtin_acceptance, replay_builtin),
            (disabled_acceptance, replay_disabled),
        ):
            if acceptance is not None:
                replay(
                    layout,
                    settings,
                    accepted_review_id=acceptance.review.review_id,
                    **replay_options,
                )
                return
        self.bootstrap(layout, settings, **replay_options)


_SourceLayoutT = TypeVar("_SourceLayoutT", contravariant=True)


class _LegacySourceAdmission(Protocol[_SourceLayoutT]):
    def require_frozen_sources(
        self, lifecycle: _SourceLayoutT, epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        *, plugin_id: str,
    ) -> None: ...

    def require_live_source(
        self, lifecycle: _SourceLayoutT, epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        *, plugin_id: str, resource_kind: _LegacyResourceKind,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class PosixLegacyLocalAdoptions(Generic[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]):
    """Own each local migration from accepted Source through settled Product state."""

    acceptance: LegacyLocalAcceptance[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]
    open_settings: Callable[[Path], SettingsManager]
    open_application: Callable[..., FencedOrdinaryProductApplication]
    consume_source: Callable[
        [_LayoutT, PackageProductPosixFencedRuntimeOwner, _LocalReceiptT, SettingsManager],
        _SourceConsumptionProtocol,
    ]
    source_admission: _LegacySourceAdmission[_LayoutT]
    source_catalog: type[_LegacyLocalSourceCatalog[Any, Any, _LocalReceiptT]]
    install_policy: _LegacyLocalInstallPolicy
    bootstrap_policy: _PluginBootstrapPolicy
    open_manifests: Callable[[_LayoutT], _FencedProductManifestCustody]
    policy_revision: str
    trust_classes: Collection[str]
    product_label: str
    removal_label: str
    handoff_error: str

    def bind(
        self, layout: _LayoutT, workspace: Path, plugin_id: str,
    ) -> _BoundLegacyLocalAdoption[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]:
        return _BoundLegacyLocalAdoption(self, layout, workspace, plugin_id)


@dataclass(frozen=True, slots=True)
class _BoundLegacyLocalAdoption(Generic[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]):
    product: PosixLegacyLocalAdoptions[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]
    layout: _LayoutT
    workspace: Path
    plugin_id: str

    def _resolve_roots(self) -> FencedRuntimeOpenKwargs:
        return self.product.acceptance.resolve_epoch(self.layout).fenced_runtime_open_kwargs()

    def _open_settings(self) -> SettingsManager:
        return self.product.open_settings(self.workspace)

    def _open_application(
        self, *, runtime_version: str, runtime_protocol_epoch: int,
    ) -> FencedOrdinaryProductApplication:
        return self.product.open_application(
            self.layout, workspace=self.workspace,
            runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        )

    def _acceptance(
        self, epoch: PackageProductPosixFencedRuntimeOwner,
    ) -> _LocalAcceptanceProtocol[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]:
        return self.product.acceptance.bind(
            self.layout, epoch, plugin_id=self.plugin_id, policy_revision=self.product.policy_revision,
        )

    def _read_acceptance(self, epoch: PackageProductPosixFencedRuntimeOwner) -> _LocalReceiptT | None:
        return self._acceptance(epoch).read_acceptance()

    def _consume_source(
        self, epoch: PackageProductPosixFencedRuntimeOwner, accepted: _LocalReceiptT,
    ) -> _SourceConsumptionProtocol:
        return self.product.consume_source(self.layout, epoch, accepted, self._open_settings())

    def _require_frozen_source(self, epoch: PackageProductPosixFencedRuntimeOwner) -> None:
        self.product.source_admission.require_frozen_sources(
            self.layout, epoch, plugin_id=self.plugin_id,
        )

    def _require_live_source(
        self, epoch: PackageProductPosixFencedRuntimeOwner, resource_kind: _LegacyResourceKind,
    ) -> None:
        self.product.source_admission.require_live_source(
            self.layout, epoch, plugin_id=self.plugin_id, resource_kind=resource_kind,
        )

    def replay_installation(
        self,
        *,
        runtime_version: str,
        runtime_protocol_epoch: int,
        enable: bool,
        resource_kind: _LegacyResourceKind | None = None,
        scope_id: str | None = None,
    ) -> _LegacyLocalInstallationResult:
        application = self._open_application(
            runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        )
        if scope_id is None:
            with handoff_product_open(
                application, cleanup_note="Legacy local Product application cleanup also failed"
            ):
                scope_id = self.layout.scope_id
        return self.product.install_policy.replay(
            application, reopen_acceptance=self._read_acceptance, scope_id=scope_id,
            plugin_id=self.plugin_id, enable=enable, resource_kind=resource_kind,
        )

    def adopt(
        self,
        *,
        runtime_version: str,
        runtime_protocol_epoch: int,
        accepted_review_id: str,
        resource_kind: _LegacyResourceKind,
    ) -> tuple[_LocalReceiptT, _LegacyLocalInstallationResult, _LegacyLocalInstallationResult | None]:
        """Complete the replayable Source, installation and builtin adoption chain."""
        open_epoch = partial(PackageProductPosixFencedRuntimeOwner.open, **self._resolve_roots())
        open_application = partial(
            self._open_application, runtime_version=runtime_version,
            runtime_protocol_epoch=runtime_protocol_epoch,
        )
        scope_id = self.layout.scope_id

        def accept_and_consume(
            epoch: PackageProductPosixFencedRuntimeOwner,
        ) -> tuple[_LocalReceiptT, bool]:
            protocol = self._acceptance(epoch)
            accepted = protocol.read_acceptance()
            first_acceptance = accepted is None
            if accepted is None:
                self._require_live_source(epoch, resource_kind)
                accepted = protocol.accept_review(accepted_review_id, resource_kind)
            else:
                if accepted.review.review_id != accepted_review_id:
                    raise ValueError(f"{self.product.product_label} legacy local review ID changed")
                self._require_frozen_source(epoch)
            if accepted.resource_kind != resource_kind:
                raise ValueError(
                    f"{self.product.product_label} legacy data adoption requires a matching Resource receipt"
                )
            self._consume_source(epoch, accepted).consume()
            return accepted, first_acceptance

        with hold_accepted_product_adoption(
            open_epoch=open_epoch,
            accept_review=accept_and_consume,
            open_application=open_application,
        ) as ((acceptance, first_acceptance), application):
            matches, bound = match_legacy_replay_source(
                application.runtime_owner.product_owner.policy.bindings,
                acceptance,
                plugin_id=self.plugin_id,
                trust_classes=self.product.trust_classes,
                expected_trust=self.product.install_policy.source_trust(resource_kind),
            )
            if not matches:
                raise RuntimeError(
                    f"{self.product.product_label} legacy local Product Source binding changed"
                )
        if bound is None:
            with closing(open_epoch()) as epoch:
                if not first_acceptance:
                    self._require_live_source(epoch, resource_kind)
                self.product.acceptance.publish_accepted_source(
                    self.layout, epoch, plugin_id=self.plugin_id,
                    policy_revision=self.product.policy_revision,
                    catalog=self.product.source_catalog,
                )
        replay = partial(
            self.replay_installation, scope_id=scope_id,
            runtime_version=runtime_version, runtime_protocol_epoch=runtime_protocol_epoch,
        )
        installation = replay(enable=False)
        enablement = (
            replay(enable=True, resource_kind=resource_kind)
            if acceptance.review.desired_state == "installed_enabled" else None
        )
        with closing(open_application()) as application:
            choices = ReviewedPluginChoices.from_review(acceptance.review)
            replay_reviewed_product_plugins(
                application.runtime_owner.product_owner,
                choices=choices,
                removal_label=self.product.removal_label,
                policy=self.product.bootstrap_policy,
                strict_history=False,
            )
        return acceptance, installation, enablement

    def settled(self, *, resource_kind: _LegacyResourceKind) -> bool:
        """Close the frozen receipt reader before joining Product handoffs and history."""
        require_legacy_local_resource_kind(resource_kind)
        with closing(
            PackageProductPosixFencedRuntimeOwner.open(**self._resolve_roots(), read_only=True)
        ) as runtime:
            self._require_frozen_source(runtime)
            accepted = self._read_acceptance(runtime)
            consumed = (
                accepted is not None
                and accepted.resource_kind == resource_kind
                and self._consume_source(runtime, accepted).consumed()
            )
        if accepted is None or not consumed:
            return False
        with self.product.open_manifests(self.layout) as manifests:
            return _verify_settled_legacy_local_installation(
                accepted,
                desired=manifests.selected_manifests.root_reader.desired_state,
                epoch_runtime=manifests.epoch_runtime,
                bindings=manifests.policy.bindings,
                scope_id=self.layout.scope_id,
                plugin_id=self.plugin_id,
                source_trust_class=self.product.install_policy.source_trust(resource_kind),
                install_policy=self.product.install_policy,
                choices=ReviewedPluginChoices.from_review(accepted.review),
                bootstrap_policy=self.product.bootstrap_policy,
                handoff_error=self.product.handoff_error,
            )


class _LegacyLocalInstallationResult(NamedTuple):
    acceptance_id: str
    install_operation_id: str
    install_command_id: str
    enable_operation_id: str
    package_revision: PluginPackageRevisionRefV1


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _LegacyLocalInstallReceipt:
    __slots__ = ()

    acceptance_id: str
    operation_id: str
    desired_command_id: str
    plugin_id: str
    package_revision: PluginPackageRevisionRefV1

    @classmethod
    def _from_replay(cls, result: _LegacyLocalInstallationResult, plugin_id: str) -> Self:
        return cast(Callable[..., Self], cls)(
            result.acceptance_id, result.install_operation_id, result.install_command_id,
            plugin_id, result.package_revision,
        )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _LegacyLocalEnablementReceipt:
    __slots__ = ()

    acceptance_id: str
    install_operation_id: str
    install_command_id: str
    enable_operation_id: str
    plugin_id: str
    package_revision: PluginPackageRevisionRefV1

    @classmethod
    def _from_replay(cls, result: _LegacyLocalInstallationResult, plugin_id: str) -> Self:
        return cast(Callable[..., Self], cls)(
            result.acceptance_id, result.install_operation_id, result.install_command_id,
            result.enable_operation_id, plugin_id, result.package_revision,
        )


@dataclass(frozen=True, slots=True)
class _LegacyLocalInstallPolicy:
    product_id: str
    install_prefix: str
    enable_prefix: str
    session_prefix: str
    source_trust: Callable[[_LegacyResourceKind], str]
    error_type: type[Exception]

    def operation_identity(
        self, accepted: _AcceptedSource, *, scope_id: str, plugin_id: str
    ) -> tuple[PluginInstallationKeyV1, str, str]:
        key = PluginInstallationKeyV1.workspace(self.product_id, scope_id, plugin_id)
        digest = legacy_operation_digest(accepted.review.store_id, accepted.acceptance_id)
        return key, self.install_prefix + digest, self.enable_prefix + digest

    def replay(
        self,
        application: FencedOrdinaryProductApplication,
        *,
        reopen_acceptance: Callable[
            [PackageProductPosixFencedRuntimeOwner], _AcceptedT | None
        ],
        scope_id: str,
        plugin_id: str,
        enable: bool,
        resource_kind: str | None,
    ) -> _LegacyLocalInstallationResult:
        """Hold the original epoch through acceptance, Desired replay and receipt."""
        with closing(application):
            epoch = application.epoch_runtime
            if not isinstance(epoch, PackageProductPosixFencedRuntimeOwner):
                raise self.error_type(
                    "Legacy local migration requires a POSIX Product epoch"
                )
            accepted = reopen_acceptance(epoch)
            if accepted is None or (
                enable
                and (
                    accepted.resource_kind != resource_kind
                    or accepted.review.desired_state != "installed_enabled"
                )
            ):
                raise self.error_type(
                    "Legacy local data Resource has no accepted enabled selection"
                    if enable
                    else "Legacy local Installation has no accepted review"
                )
            installation = _LegacyLocalInstallation.from_accepted_source(
                application.runtime_owner.product_owner,
                accepted,
                scope_id=scope_id,
                plugin_id=plugin_id,
                source_trust_class=self.source_trust(accepted.resource_kind),
                policy=self,
            )
            command_id, revision = (
                installation.enable()
                if enable
                else installation.install(
                    allow_enabled=accepted.review.desired_state == "installed_enabled"
                )
            )
            epoch.assert_current()
            return _LegacyLocalInstallationResult(
                accepted.acceptance_id,
                installation.install_operation_id,
                command_id,
                installation.enable_operation_id,
                revision,
            )


@dataclass(frozen=True)
class _LegacyLocalInstallation:
    """Replay one approved source through the existing Product Desired owner.

    Products supply admission, trust and operation prefixes. This owner
    executes the exact install/enable history and holds the runtime lifetime.
    """

    product: _ProductOwner
    key: PluginInstallationKeyV1
    source_identity: str
    install_operation_id: str
    enable_operation_id: str
    error_type: type[Exception]
    session_id_prefix: str

    @classmethod
    def from_accepted_source(
        cls,
        product: _ProductOwner,
        accepted: _AcceptedSource,
        *,
        scope_id: str,
        plugin_id: str,
        source_trust_class: str,
        policy: _LegacyLocalInstallPolicy,
    ) -> _LegacyLocalInstallation:
        review = accepted.review
        sources = tuple(
            binding
            for binding in product.policy.bindings
            if binding.plugin_id == plugin_id
            and binding.source_trust_class == source_trust_class
            and binding.artifact_digest == review.wheel_artifact_digest
            and Path(binding.source_identity).name == review.wheel_filename
        )
        if len(sources) != 1:
            raise policy.error_type(
                "Legacy local Installation has no exact Product Source binding"
            )
        key, install_id, enable_id = policy.operation_identity(
            accepted, scope_id=scope_id, plugin_id=plugin_id
        )
        return cls(
            product=product,
            key=key,
            source_identity=sources[0].source_identity,
            install_operation_id=install_id,
            enable_operation_id=enable_id,
            error_type=policy.error_type,
            session_id_prefix=policy.session_prefix,
        )

    def _settled_install_command(self) -> str:
        command_id = self.product.settled_install_command_id(
            operation_id=self.install_operation_id, plugin_id=self.key.plugin_id
        )
        if command_id is None:
            raise self.error_type("Legacy local Product install handoff is not settled")
        return command_id

    def _require_selected_revision(
        self, selected: PluginInstallationStateV1
    ) -> PluginPackageRevisionRefV1:
        revision = selected.selection.package_revision
        if (
            selected.selection.desired_state in {"installed_disabled", "installed_enabled"}
            and revision is not None
            and revision.package_source_identity == self.source_identity
        ):
            return revision
        raise self.error_type("Legacy local Product Installation selection changed")

    def _matches_enablement(
        self,
        transitions: tuple[PluginDesiredStateJournalTransition, ...],
        selected: PluginInstallationStateV1,
    ) -> bool:
        return (
            len(transitions) == 2
            and isinstance(transitions[1], PluginDesiredStateTransitionV1)
            and transitions[1].mutation.operation_id == self.enable_operation_id
            and transitions[1].mutation.actor_id == self.product.actor_id
            and transitions[1].committed_state == selected
        )

    def install(self, *, allow_enabled: bool) -> tuple[str, PluginPackageRevisionRefV1]:
        product, key = self.product, self.key
        initial = product.desired_state.snapshot()
        prior_state = next(
            (item for item in initial.installations if item.installation_key == key),
            None,
        )
        if prior_state is not None and prior_state.selection.desired_state not in {
            "installed_disabled",
            "installed_enabled",
        }:
            raise self.error_type(
                "Legacy local Product Desired State was independently changed"
            )
        if prior_state is None:
            self.route_install()
        command_id = self._settled_install_command()
        selected = product.desired_state.snapshot().installation(key)
        revision = self._require_selected_revision(selected)
        self._require_install_history(command_id, revision, selected, allow_enabled=allow_enabled)
        return command_id, revision

    def enable(self) -> tuple[str, PluginPackageRevisionRefV1]:
        product, key = self.product, self.key
        install_command_id = self._settled_install_command()
        snapshot = product.desired_state.snapshot()
        selected = snapshot.installation(key)
        revision = self._require_selected_revision(selected)
        self._require_install_history(install_command_id, revision, selected, allow_enabled=True)
        if selected.selection.desired_state == "installed_disabled":
            enabled = product.management.submit(
                local_wheel_product_desired_command(
                    product,
                    action="enable",
                    operation_id=self.enable_operation_id,
                    expected_inventory_revision=snapshot.inventory_revision,
                    installation_key=key,
                )
            )
            if enabled.result is None or enabled.result.disposition != "succeeded":
                raise self.error_type("Legacy local Product enablement refused")
            selected = product.desired_state.snapshot().installation(key)
            if (
                selected.selection.desired_state != "installed_enabled"
                or selected.selection.package_revision != revision
            ):
                raise self.error_type("Legacy local Product enablement handoff changed")
        final_transitions = tuple(
            transition
            for transition in product.desired_state.transitions()
            if transition.mutation.installation_key == key
        )
        if (
            not self._matches_enablement(final_transitions, selected)
            or product.desired_state.snapshot().installation(key) != selected
        ):
            raise self.error_type("Legacy local Product enablement was superseded")
        return install_command_id, revision

    def _require_install_history(
        self,
        command_id: str,
        revision: PluginPackageRevisionRefV1,
        selected: PluginInstallationStateV1,
        *,
        allow_enabled: bool,
    ) -> None:
        transitions = tuple(
            transition
            for transition in self.product.desired_state.transitions()
            if transition.mutation.installation_key == self.key
        )
        event = _initial_legacy_install_event(transitions, command_id)
        if (
            event is None
            or event.mutation.actor_id != self.product.actor_id
            or event.committed_state.selection.package_revision != revision
        ):
            raise self.error_type("Legacy local Product install was superseded")
        if selected.selection.desired_state == "installed_disabled":
            if len(transitions) != 1 or event.committed_state != selected:
                raise self.error_type(
                    "Legacy local Product disablement was independently changed"
                )
        elif not allow_enabled or not self._matches_enablement(transitions, selected):
            raise self.error_type("Legacy local Product enablement was independently changed")

    def route_install(self) -> None:
        session_id = self.session_id_prefix + secrets.token_hex(16)
        with hold_local_wheel_product_runtime(
            self.product, product_id=self.key.product_id, session_id=session_id
        ) as binding:
            outcome = route_project_package(
                binding,
                operation_id=self.install_operation_id,
                action="install",
                source=self.source_identity,
                entrypoint="operations",
            )
            if (
                not outcome.handled
                or outcome.record is None
                or outcome.record.lifecycle != "installed"
                or outcome.evidence is None
                or outcome.evidence.operation_id != self.install_operation_id
            ):
                raise self.error_type("Legacy local Product Package install refused")


_FreshLayoutT = TypeVar("_FreshLayoutT", bound=_LegacyStateRoots)


@dataclass(frozen=True, slots=True)
class FreshProductInputs(Generic[_FreshLayoutT]):
    """Recognize fresh Product inputs without opening a writer or repairing history."""

    projection: _LegacySourceProjection
    layout_type: type[_FreshLayoutT]
    settings_paths: Callable[[Path], tuple[Path, Path]]
    observe_lifecycle: Callable[[_FreshLayoutT], LegacyLifecyclePreBMembers]
    observe_store: Callable[[_FreshLayoutT], LegacyPackagePreBStoreMembers]
    snapshot_reader: Callable[[_FreshLayoutT, _FencedRuntime], _LegacyFirstSnapshot]
    namespace_domain: bytes

    def state_roots(
        self, lifecycle: _FreshLayoutT,
    ) -> tuple[tuple[Path, Callable[[], _LegacyPreBMembers]], ...]:
        """Bind each deployed root to the same inventory used for its snapshot."""
        return (
            (lifecycle.root, partial(self.observe_lifecycle, lifecycle)),
            (lifecycle.package_root, partial(self.observe_store, lifecycle)),
        )

    def namespace_id(self, store_id: str) -> str:
        return sha256(self.namespace_domain + store_id.encode()).hexdigest()

    def needs_legacy(
        self,
        lifecycle: _FreshLayoutT,
        *,
        workspace: Path,
        settings_manager: SettingsManager | None = None,
    ) -> bool:
        label = self.projection.label
        if not isinstance(lifecycle, self.layout_type):
            raise TypeError(f"{label} Plugin lifecycle layout is required")
        if not isinstance(workspace, Path) or not workspace.is_absolute():
            raise ValueError(f"{label} workspace must be absolute")
        return self.projection.workspace_has_pre_fence_inputs(
            self.settings_paths(workspace), settings_manager
        ) or legacy_product_state_has_inputs(self.state_roots(lifecycle), skip_missing=True)

    def require_unopened(
        self,
        lifecycle: _FreshLayoutT,
        *,
        workspace: Path,
        settings_manager: SettingsManager | None = None,
    ) -> None:
        self.projection.require_fresh_inputs(self.needs_legacy(
            lifecycle, workspace=workspace, settings_manager=settings_manager
        ))

    def require_loaded(
        self,
        lifecycle: _FreshLayoutT,
        settings_manager: SettingsManager,
        *,
        roots_may_be_absent: bool = False,
    ) -> None:
        label = self.projection.label
        if not isinstance(settings_manager, SettingsManager):
            raise TypeError(f"{label} settings manager is required")
        self.projection.require_fresh_inputs(
            self.projection.has_loaded_pre_fence_inputs(settings_manager)
        )
        if type(roots_may_be_absent) is not bool:
            raise TypeError(f"{label} fresh Product root policy is invalid")
        self.projection.require_fresh_inputs(legacy_product_state_has_inputs(
            self.state_roots(lifecycle), skip_missing=roots_may_be_absent
        ))

    def require_disabled_only_review(
        self, lifecycle: _FreshLayoutT, settings: SettingsManager
    ) -> None:
        """Admit a disabled-only review before committing its first fence."""
        projection = self.projection
        label = projection.label
        with settings.transaction():
            patches = settings.get_global_settings(), settings.get_project_settings()
            if not any(patch.get(projection.disabled_setting) for patch in patches):
                raise RuntimeError(f"{label} workspace has no legacy disabled Plugins")
            if any(patch.get(key) for patch in patches for key in projection.configured_source_keys):
                raise RuntimeError(f"{label} configured Sources need a separate migration")
            if settings.get_session_settings():
                raise RuntimeError(f"{label} session settings cannot enter offline cutover")
        members = tuple(observe() for _, observe in self.state_roots(lifecycle))
        if any(any(group.domain_members().values()) for group in members):
            raise RuntimeError(f"{label} old Plugin state needs a separate migration")

    def verify_snapshot(self, lifecycle: _FreshLayoutT, runtime: _FencedRuntime) -> bool:
        reader = self.snapshot_reader(lifecycle, runtime)
        raw = read_fresh_product_source_snapshot(
            reader,
            namespace_id=self.namespace_id(reader.layout.store_id),
            source_member=self.projection.projection_name,
            maximum_bytes=self.projection.maximum_bytes,
            label=self.projection.label,
        )
        if raw is None:
            return False
        disabled, sources = self.projection.classify(json.loads(raw))
        return not (disabled or sources)


_LegacySourceEvidenceT = TypeVar("_LegacySourceEvidenceT", bound=_LegacyReviewSource)


@dataclass(frozen=True, slots=True)
class LegacySourceEvidenceReader(Generic[_LayoutT, RecordT, _LegacySourceEvidenceT]):
    """Read and decode the Source projection from the authenticated first fence."""

    open_snapshot: Callable[[_LayoutT, _FencedRuntime], _LegacyFirstSnapshot]
    projection: _LegacySourceProjection
    classify: Callable[[object], RecordT]
    record_type: Callable[[bytes, RecordT, str], _LegacySourceEvidenceT]
    error_type: type[ValueError]
    maximum_bytes: int
    inventory_reader: Callable[[_LayoutT], LegacyInventoryReader]
    operation_error: type[ValueError]

    def snapshot_review(
        self, lifecycle: _LayoutT, epoch: _FencedRuntime, settings: SettingsManager,
    ) -> LegacySnapshotReview[_LegacySourceEvidenceT]:
        return LegacySnapshotReview(
            epoch, settings, partial(self.open_snapshot, lifecycle, epoch),
            self._read_from_snapshot, lambda: lifecycle.scope_id,
            label=self.projection.label, source_member=self.projection.projection_name,
            inventory_reader=partial(self.inventory_reader, lifecycle),
            operation_error=self.operation_error,
            verify_sources=self.projection.index_configured_local_sources,
        )

    def admit_builtin(
        self, lifecycle: _LayoutT, prepared: LegacyReviewPreparation,
        snapshot: PackageEpochCutoverSnapshotReceiptV1, *,
        review_type: type[LegacyBuiltinReviewRecord], refusal_code: str,
    ) -> None:
        admit_legacy_builtin_snapshot(
            prepared, snapshot, label=self.projection.label,
            source_member=self.projection.projection_name,
            inventory_reader=partial(self.inventory_reader, lifecycle),
            review_type=review_type, refusal_code=refusal_code,
        )

    def admit_removed(
        self, lifecycle: _LayoutT, prepared: LegacyReviewPreparation,
        snapshot: PackageEpochCutoverSnapshotReceiptV1, *,
        review_type: type[LegacyRemovalReviewRecord], refusal_code: str,
    ) -> None:
        admit_legacy_removed_snapshot(
            prepared, snapshot, label=self.projection.label,
            source_member=self.projection.projection_name,
            inventory_reader=partial(self.inventory_reader, lifecycle),
            operation_error=self.operation_error,
            review_type=review_type, refusal_code=refusal_code,
        )

    def read(
        self, lifecycle: _LayoutT, epoch_runtime: _FencedRuntime,
        *, global_settings_path: Path, project_settings_path: Path,
    ) -> _LegacySourceEvidenceT:
        return self._read_from_snapshot(
            self.open_snapshot(lifecycle, epoch_runtime), (global_settings_path, project_settings_path),
        )

    def _read_from_snapshot(
        self, reader: _LegacyFirstSnapshot, paths: tuple[Path, Path]
    ) -> _LegacySourceEvidenceT:
        raw = reader.read_required_member(
            domain="source_configuration",
            member_name=self.projection.projection_name,
            maximum_bytes=self.maximum_bytes,
            missing=lambda: self.error_type(
                f"{self.projection.label} legacy Source settings snapshot is missing"
            ),
        )
        return self.parse(
            raw, global_settings_path=paths[0], project_settings_path=paths[1]
        )

    def parse(
        self, raw: bytes, *, global_settings_path: Path, project_settings_path: Path,
    ) -> _LegacySourceEvidenceT:
        classification, digest = self.projection.verify_snapshot(
            raw,
            global_settings_path=global_settings_path,
            project_settings_path=project_settings_path,
            classify=self.classify,
            maximum_bytes=self.maximum_bytes,
            error_type=self.error_type,
        )
        return self.record_type(raw, classification, digest)


def _verify_settled_legacy_local_installation(
    accepted: _AcceptedSource,
    *,
    desired: PluginDesiredStateLedger,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    bindings: Sequence[PackageProductLocalWheelBindingV1],
    scope_id: str,
    plugin_id: str,
    source_trust_class: str,
    install_policy: _LegacyLocalInstallPolicy,
    choices: ReviewedPluginChoices,
    bootstrap_policy: _PluginBootstrapPolicy,
    handoff_error: str,
) -> bool:
    """Verify initial adoption on the original read-only Product owners."""
    matches, bound = match_legacy_replay_source(
        bindings,
        accepted,
        plugin_id=plugin_id,
        trust_classes=(source_trust_class,),
        expected_trust=source_trust_class,
    )
    if not matches or bound is None:
        return False
    handoffs = PackageRetentionHandoffJournal(
        epoch_runtime.control_root / "product-state" / "handoff.jsonl"
    )
    key, install_id, enable_id = install_policy.operation_identity(
        accepted,
        scope_id=scope_id,
        plugin_id=plugin_id,
    )
    require_enablement = accepted.review.desired_state == "installed_enabled"
    disabled_ids = frozenset(choices.disabled_ids)
    removed_operations = {
        name: choices.operation_id_for(name)
        for name in bootstrap_policy.plugin_ids
        if name in choices.removed_ids
    }
    before, history = desired.capture_read_only()
    store_id = epoch_runtime.registry.store_id

    def transitions_for(
        selected: PluginInstallationKeyV1,
    ) -> tuple[PluginDesiredStateJournalTransition, ...]:
        return tuple(
            item for item in history if item.mutation.installation_key == selected
        )

    def command_for(operation_id: str, selected_plugin: str) -> str | None:
        receipt = handoffs.read_operation(operation_id)
        if receipt is None or receipt.state != "settled":
            return None
        request = receipt.request.desired_request
        if (
            receipt.desired_receipt is None
            or receipt.desired_receipt.request != request
            or request.operation_id != operation_id
            or request.plugin_id != selected_plugin
            or request.product_id != key.product_id
            or request.scope_id != key.scope_id
        ):
            raise ValueError(handoff_error)
        return request.command_id

    command_id = command_for(install_id, plugin_id)
    old_events = transitions_for(key)
    if not _initial_legacy_install_matches(
        old_events, command_id, bound.source_identity
    ):
        return False
    if require_enablement and not (
        _initial_legacy_enablement_matches(old_events, operation_id=enable_id)
    ):
        return False

    for builtin_id in bootstrap_policy.plugin_ids:
        events = transitions_for(
            PluginInstallationKeyV1.workspace(key.product_id, key.scope_id, builtin_id)
        )
        if builtin_id in removed_operations:
            if (
                not events
                or events[0].mutation.operation_id != removed_operations[builtin_id]
                or events[0].committed_state.selection.desired_state != "absent"
                or any(
                    event.mutation.operation_id.startswith(
                        bootstrap_policy.operation_id_prefix
                    )
                    for event in events[1:]
                )
            ):
                return False
            continue
        command_id = command_for(
            bootstrap_policy.operation_id(store_id, builtin_id), builtin_id
        )
        builtin_sources = tuple(
            item.source_identity for item in bindings if item.plugin_id == builtin_id
        )
        if len(builtin_sources) != 1 or not _initial_legacy_install_matches(
            events, command_id, builtin_sources[0]
        ):
            return False
        if builtin_id in disabled_ids:
            if any(
                event.mutation.operation_id.startswith(
                    bootstrap_policy.enable_id_prefix
                )
                for event in events[1:]
            ):
                return False
        elif not _initial_legacy_enablement_matches(events):
            return False
    after, later_history = desired.capture_read_only()
    epoch_runtime.assert_current()
    return before == after and history == later_history


def _initial_legacy_install_event(
    events: tuple[PluginDesiredStateJournalTransition, ...], command_id: str | None
) -> PluginDesiredStateTransitionV1 | None:
    if (
        command_id is None
        or not events
        or not isinstance(events[0], PluginDesiredStateTransitionV1)
        or events[0].mutation.operation_id != command_id
        or events[0].committed_state.selection.desired_state != "installed_disabled"
    ):
        return None
    return events[0]


def _initial_legacy_install_matches(
    events: tuple[PluginDesiredStateJournalTransition, ...],
    command_id: str | None,
    source_identity: str,
) -> bool:
    event = _initial_legacy_install_event(events, command_id)
    if event is None:
        return False
    revision = event.committed_state.selection.package_revision
    return revision is not None and revision.package_source_identity == source_identity


def _initial_legacy_enablement_matches(
    events: tuple[PluginDesiredStateJournalTransition, ...],
    *,
    operation_id: str | None = None,
) -> bool:
    return (
        len(events) >= 2
        and isinstance(events[1], PluginDesiredStateTransitionV1)
        and (operation_id is None or events[1].mutation.operation_id == operation_id)
        and events[1].committed_state.selection.desired_state == "installed_enabled"
        and events[1].committed_state.selection.package_revision
        == events[0].committed_state.selection.package_revision
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_local_migration"
)
