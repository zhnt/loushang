"""Product data Resource selection, capture, and owner-rebinding policies."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import Field, dataclass, replace
from itertools import chain
from typing import TYPE_CHECKING, Any, ClassVar, Generic, Protocol, TypeVar

from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionCandidateEnvelope,
)
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation,
    PluginDeclaration,
)
from loushang.harness.resources.plugins.selection import (
    PluginContributionRef,
    PluginSelectionPlanV2,
    build_product_data_selection_plan,
)
from loushang.harness.session._product_composition._constants import (
    _AGENT_HOST_DEFINITIONS,
    _AGENT_HOST_REQUIRED_ROOTS,
)
from loushang.harness.session._product_composition.contributions import (
    ProductContributionOwnerBinding,
    _assemble_product_contribution_candidates,
    _rebind_resource_owner_trust,
)

if TYPE_CHECKING:
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )
    from loushang.harness.resource_catalog.product_snapshot_source import (
        CapturedProductResourceBody,
    )
    from loushang.harness.session.composition_evidence import _CompositionSetPlanRecord


_BodyT = TypeVar("_BodyT", bound="CapturedProductResourceBody")
_DataCompilationT = TypeVar("_DataCompilationT")


SelectedProductDataDeclaration = tuple[
    "PackageProductSelectedPluginManifestV1",
    PluginContributionReservation,
    PluginDeclaration,
]


SelectedProductDataCandidatePreparer = Callable[
    [
        "PackageProductSelectedPluginManifestV1",
        PluginSelectionPlanV2,
        PluginContributionReservation,
        PluginDeclaration,
    ],
    OwnerContributionCandidateEnvelope,
]


_BodyCo = TypeVar("_BodyCo", covariant=True)


class _CaptureResourceBodies(Protocol[_BodyCo]):
    def __call__(
        self,
        selected: PackageProductSelectedPluginManifestV1 | None,
        compilation: ProductCompositionCompilation,
        /,
        *,
        external_selected: tuple[PackageProductSelectedPluginManifestV1, ...],
    ) -> tuple[_BodyCo, ...]: ...


class _DataBasePolicy(Protocol):
    @property
    def product_id(self) -> str: ...
    @property
    def product_label(self) -> str: ...
    def require_composition(
        self, value: object, message: str
    ) -> _CompositionSetPlanRecord: ...


class _FencedBaseCompilation(Protocol):
    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]

    @property
    def plan(self) -> PluginSelectionPlanV2: ...
    @property
    def selected_manifest(self) -> PackageProductSelectedPluginManifestV1: ...

    @property
    def product_composition(self) -> ProductCompositionCompilation: ...
    def _data_base_selection(self) -> ProductDataBaseSelection: ...


_FencedBaseT = TypeVar("_FencedBaseT", bound=_FencedBaseCompilation)


def _complete_product_base_compilation(
    base: _FencedBaseT,
    selected: PackageProductSelectedPluginManifestV1,
    external: tuple[PackageProductSelectedPluginManifestV1, ...],
    *,
    plan: PluginSelectionPlanV2,
    compilation: ProductCompositionCompilation,
    owners: tuple[ProductContributionOwnerBinding, ...],
    capture_bodies: _CaptureResourceBodies[CapturedProductResourceBody],
    read_capabilities: Callable[[], tuple[PackageProductSelectedPluginManifestV1, ...]]
    | None = None,
) -> _FencedBaseT:
    """Capture admitted bytes before delivering the new immutable base selection."""
    bodies = capture_bodies(selected, compilation, external_selected=external)
    changes = (
        {"selected_capability_manifests": read_capabilities()}
        if read_capabilities is not None
        else {}
    )
    return replace(
        base,
        plan=plan,
        product_composition=compilation,
        owner_bindings=owners,
        resource_bodies=bodies,
        **changes,
        selected_external_data_manifests=external,
    )


@dataclass(frozen=True, slots=True)
class ProductDataBaseSelection:
    """Existing facts for extending a base-only plan with external resources."""

    plan: PluginSelectionPlanV2
    manifest: PackageProductSelectedPluginManifestV1
    owner_bindings: tuple[ProductContributionOwnerBinding, ...]
    trust_classes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class StandaloneProductDataSelection:
    """Product context for Resources compiled without a base Plugin."""

    product_id: str
    scope_id: str
    policy_revision_prefix: str


def selected_data_declarations(
    manifest: PackageProductSelectedPluginManifestV1,
) -> Iterable[SelectedProductDataDeclaration]:
    return (
        (manifest, reservation, declaration)
        for reservation, declaration in manifest.verified_data_only_declarations()
    )


def assemble_agent_data_composition(
    plan: PluginSelectionPlanV2,
    declarations: Iterable[SelectedProductDataDeclaration],
    *,
    prepare: SelectedProductDataCandidatePreparer,
    bind_owners: Callable[
        [tuple[OwnerContributionCandidateEnvelope, ...]],
        tuple[ProductContributionOwnerBinding, ...],
    ],
    evaluated_at: int,
    incomplete: Callable[[], Exception] | None = None,
) -> tuple[ProductCompositionCompilation, tuple[ProductContributionOwnerBinding, ...]]:
    """Compile exact Store declarations and their owners against the Agent host."""
    selected_refs = set(plan.selected_contributions)
    candidates = tuple(
        prepare(item, plan, reservation, declaration)
        for item, reservation, declaration in declarations
        if PluginContributionRef(item.manifest.name, reservation.contribution_id)
        in selected_refs
    )
    if (
        incomplete is not None
        and {
            PluginContributionRef(item.plugin_id, item.contribution_id)
            for item in candidates
        }
        != selected_refs
    ):
        raise incomplete()
    owners = bind_owners(candidates)
    compilation = _assemble_product_contribution_candidates(
        plan=plan,
        candidates=candidates,
        owner_bindings=owners,
        mandatory_roots=_AGENT_HOST_REQUIRED_ROOTS,
        definitions=_AGENT_HOST_DEFINITIONS,
        select_optional_requirements=lambda _: (),
        evaluated_at=evaluated_at,
    )
    return compilation, owners


@dataclass(frozen=True, slots=True)
class ProductDataResourcePolicy(Generic[_BodyT]):
    """Compile captured external Resources using their Product's trust policy."""

    trust_classes: tuple[str, ...]
    resource_owners: frozenset[str]
    permits_owner: Callable[[str, str], bool]
    prepare_candidate: SelectedProductDataCandidatePreparer
    make_resource_owners: Callable[
        [set[str]], tuple[ProductContributionOwnerBinding, ...]
    ]
    capture_bodies: _CaptureResourceBodies[_BodyT]

    def bind_owners(
        self,
        bindings: tuple[ProductContributionOwnerBinding, ...],
        trust_by_owner: Mapping[str, tuple[str, ...]],
    ) -> tuple[ProductContributionOwnerBinding, ...]:
        missing = trust_by_owner.keys() - {item.owner_key[0] for item in bindings}
        if missing:
            bindings = (
                *bindings,
                *self.make_resource_owners(missing & self.resource_owners),
            )
        return tuple(
            _rebind_resource_owner_trust(
                binding, trust_by_owner[binding.owner_key[0]]
            )
            if binding.owner_key[0] in trust_by_owner
            else binding
            for binding in bindings
        )

    def extend_base(
        self,
        base: _FencedBaseT,
        external: tuple[PackageProductSelectedPluginManifestV1, ...],
        *,
        base_id: str,
        evaluated_at: int,
    ) -> _FencedBaseT:
        if not external:
            return base
        if base.plan.selected_plugin_ids != (base_id,):
            raise ValueError("External data extension requires the base-only plan")
        if tuple(sorted(item.manifest.name for item in external)) != tuple(
            item.manifest.name for item in external
        ):
            raise ValueError("External data selections must be sorted and unique")
        plan, compilation, owners = self.compile(
            external, base._data_base_selection, evaluated_at=evaluated_at
        )
        return _complete_product_base_compilation(
            base,
            base.selected_manifest,
            external,
            plan=plan,
            compilation=compilation,
            owners=owners,
            capture_bodies=self.capture_bodies,
        )

    def compile_standalone(
        self,
        selected: tuple[PackageProductSelectedPluginManifestV1, ...],
        *,
        composition_set: object,
        base_policy: _DataBasePolicy,
        policy_revision_prefix: str,
        session_id: str,
        evaluated_at: int,
        make_result: Callable[
            [
                ProductCompositionCompilation,
                tuple[PackageProductSelectedPluginManifestV1, ...],
                tuple[_BodyT, ...],
            ],
            _DataCompilationT,
        ],
    ) -> _DataCompilationT:
        if not selected or tuple(
            sorted(item.manifest.name for item in selected)
        ) != tuple(item.manifest.name for item in selected):
            raise ValueError(
                "Product external data selections must be sorted and nonempty"
            )
        if len({item.manifest.name for item in selected}) != len(selected):
            raise ValueError("Product external data Plugin identity is duplicated")
        label = base_policy.product_label
        composition = base_policy.require_composition(
            composition_set, f"{label} composition set is required"
        )
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError(f"{label} Product Session id is invalid")
        if type(evaluated_at) is not int or evaluated_at < 0:
            raise ValueError(f"{label} Product evaluation time is invalid")
        context = StandaloneProductDataSelection(
            product_id=base_policy.product_id,
            scope_id=f"session:{session_id.strip()}",
            policy_revision_prefix=f"{policy_revision_prefix}:{composition.set_id}:{composition.fingerprint}",
        )
        _, compilation, _ = self.compile(
            selected,
            lambda: context,
            standalone=True,
            evaluated_at=evaluated_at,
        )
        bodies = self.capture_bodies(None, compilation, external_selected=selected)
        return make_result(compilation, selected, bodies)

    def compile(
        self,
        external: tuple[PackageProductSelectedPluginManifestV1, ...],
        read_context: Callable[
            [], ProductDataBaseSelection | StandaloneProductDataSelection
        ],
        *,
        standalone: bool = False,
        evaluated_at: int,
    ) -> tuple[
        PluginSelectionPlanV2,
        ProductCompositionCompilation,
        tuple[ProductContributionOwnerBinding, ...],
    ]:
        """Capture typed declarations before compiling or binding their owners."""
        from loushang.harness.package_product._selected_plugin_revisions import (
            capture_external_data_declarations,
            fingerprint_external_data_selection,
        )

        invalid = (
            "Product external data Resource selection changed"
            if standalone
            else "External Product data Resource selection changed"
        )
        trust_classes = frozenset(self.trust_classes)
        declarations = tuple(
            (item, reservation, declaration)
            for item in external
            for reservation, declaration in capture_external_data_declarations(
                item,
                trust_classes=trust_classes,
                resource_owners=self.resource_owners,
                permits_owner=self.permits_owner,
                invalid=invalid,
                standalone=standalone,
            )
        )
        base: ProductDataBaseSelection | None = None
        if standalone:
            digest = fingerprint_external_data_selection(external)
            context = read_context()
            assert isinstance(context, StandaloneProductDataSelection)
            product_id, scope_id = context.product_id, context.scope_id
            policy_revision = f"{context.policy_revision_prefix}:{digest}"
        else:
            context = read_context()
            assert isinstance(context, ProductDataBaseSelection)
            base = context
            base_context = base.plan.context
            product_id, scope_id = base_context.product_id, base_context.scope_id
            policy_revision = base_context.policy_revision
        plan = build_product_data_selection_plan(
            (
                (item.manifest.name, reservation)
                for item, reservation, _ in declarations
            ),
            product_id=product_id,
            scope_id=scope_id,
            policy_revision=policy_revision,
            plugin_ids=tuple(item.manifest.name for item in external),
            instance_refs=tuple(
                item.snapshot.instance_revision_ref for item in external
            ),
            source_trust=(
                item.source_trust_snapshot
                for item in external
                if item.source_trust_snapshot is not None
            ),
            base=base.plan if base is not None else None,
        )
        inputs: Iterable[SelectedProductDataDeclaration] = declarations
        if base is not None:
            inputs = chain(
                selected_data_declarations(base.manifest), declarations
            )

        def bind_owners(
            candidates: tuple[OwnerContributionCandidateEnvelope, ...],
        ) -> tuple[ProductContributionOwnerBinding, ...]:
            trust_by_owner = {
                reservation.owner: self.trust_classes
                for _, reservation, _ in declarations
            }
            if base is not None:
                base_plugin_id = base.plan.selected_plugin_ids[0]
                for owner in {
                    candidate.owner_id
                    for candidate in candidates
                    if candidate.plugin_id == base_plugin_id
                } & trust_by_owner.keys():
                    trust_by_owner[owner] = (*base.trust_classes, *self.trust_classes)
            owners = self.bind_owners(
                base.owner_bindings if base is not None else (), trust_by_owner
            )
            return (
                tuple(sorted(owners, key=lambda binding: binding.owner_key))
                if base is not None
                else owners
            )

        compilation, owners = assemble_agent_data_composition(
            plan,
            inputs,
            prepare=self.prepare_candidate,
            bind_owners=bind_owners,
            evaluated_at=evaluated_at,
        )
        return plan, compilation, owners
