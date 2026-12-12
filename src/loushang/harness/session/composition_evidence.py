"""Read Session composition evidence and resolve capability mount intent."""

from __future__ import annotations

import json
from collections.abc import Callable, Collection, Iterable, Mapping
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from itertools import chain
from re import fullmatch
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Generic,
    Literal,
    Protocol,
    Self,
    TypeGuard,
    TypeVar,
    cast,
)

from loushang.ai.types import UserMessage
from loushang.foundation.json import JSONValue
from loushang.harness.config.agent import CapabilityMountMode
from loushang.harness.plugin_management.current_preview import (
    plugin_package_revision_fingerprint,
)
from loushang.harness.resources._catalog_records import (
    ResourceCatalogSnapshot,
    fingerprint_catalog_value,
)
from loushang.harness.transcript._resume_records import (
    CodingCompositionProvenanceV1 as CodingCompositionProvenanceV1,
)

if TYPE_CHECKING:
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionCompilation,
    )
    from loushang.harness.conversation.types import ConversationHeader
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductBaseSelectionEvidence,
        ProductSessionSelection,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )
    from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1
    from loushang.harness.resources.plugins.selection import (
        PluginInstanceRevisionRef,
    )
    from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
    from loushang.harness.session.bootstrap_services import (
        BootstrapServices,
        _AttachedWorkspaceExecutionRoots,
    )
    from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
        _PublishedCapabilityComposition,
    )
    from loushang.harness.session.plugin_lifecycle._publication import (
        OwnerReceiptGroups,
        OwnerReceipts,
        _OwnerPublication,
    )
    from loushang.harness.transcript._resume_continuation import (
        _ResumeContinuationTranscript,
    )
    from loushang.harness.transcript.product_session import ProductTranscriptSession
    from loushang.harness.worker.product_activation import (
        ProductWorkerActivationReceiptV1,
    )

_IDENTITY_FIELDS = {"version", "setId", "planFingerprint"}
_MOUNT_MODES = frozenset({"disabled", "on_demand", "always"})


CompositionPluginKind = Literal["resource", "capability_provider"]
_COMPOSITION_PLUGIN_KINDS = frozenset({"resource", "capability_provider"})


class _CompositionPluginRequestRecord:
    """Validate and project an inert resource or capability request."""

    __slots__ = ()
    plugin_id: str
    plugin_kind: CompositionPluginKind
    required: bool
    capability_id: str | None
    mount_mode: CapabilityMountMode | None
    _product_label: ClassVar[str]

    def __post_init__(self) -> None:
        _require_normalized_plan_text(self.plugin_id, name=f"{self._product_label} composition Plugin id")
        if self.plugin_kind not in _COMPOSITION_PLUGIN_KINDS:
            raise ValueError(f"Unsupported {self._product_label} composition Plugin kind")
        if type(self.required) is not bool:
            raise TypeError(f"{self._product_label} composition Plugin required must be a bool")
        if self.plugin_kind == "resource":
            if self.capability_id is not None or self.mount_mode is not None:
                raise ValueError(
                    f"{self._product_label} Resource Plugin cannot declare a Capability mount"
                )
            return
        if self.capability_id is None or self.mount_mode is None:
            raise ValueError(
                f"{self._product_label} Capability Provider request requires a Capability mount"
            )
        _require_normalized_plan_text(
            self.capability_id,
            name=f"{self._product_label} composition Capability id",
        )
        if self.mount_mode not in _MOUNT_MODES:
            raise ValueError(f"Unsupported {self._product_label} composition Capability mount mode")
        if self.mount_mode == "disabled":
            raise ValueError(
                "Disabled Capability Providers must be absent from the composition set"
            )

    def to_dict(self) -> dict[str, object]:
        return {
            "capabilityId": self.capability_id,
            "mountMode": self.mount_mode,
            "pluginId": self.plugin_id,
            "pluginKind": self.plugin_kind,
            "required": self.required,
        }


_CompositionSetIdT = TypeVar("_CompositionSetIdT", bound=str)
_CompositionPluginRequestT = TypeVar(
    "_CompositionPluginRequestT", bound=_CompositionPluginRequestRecord,
)


class _CompositionSetPlanRecord(Generic[_CompositionSetIdT, _CompositionPluginRequestT]):
    """Keep normalized composition and its fingerprint at the Session boundary."""

    __slots__ = ()
    set_id: _CompositionSetIdT
    composition_chain: tuple[_CompositionSetIdT, ...]
    plugin_requests: tuple[_CompositionPluginRequestT, ...]
    kernel_prompt_revision: str
    plan_version: int
    _product_label: ClassVar[str]
    _set_ids: ClassVar[frozenset[str]]
    _minimal_set_id: ClassVar[str]
    _request_type: ClassVar[type[_CompositionPluginRequestRecord]]
    _schema_version: ClassVar[int]
    _digest_domain: ClassVar[bytes]

    def __post_init__(self) -> None:
        if self.set_id not in self._set_ids:
            raise ValueError(f"Unsupported {self._product_label} composition set")
        chain = tuple(self.composition_chain)
        if not chain or chain[0] != self._minimal_set_id or chain[-1] != self.set_id:
            raise ValueError(
                f"{self._product_label} composition chain must run from minimal to the selected set"
            )
        if len(chain) != len(set(chain)):
            raise ValueError(f"{self._product_label} composition chain must not repeat a set")
        requests = tuple(self.plugin_requests)
        if any(
            not isinstance(item, self._request_type) for item in requests
        ):
            raise TypeError(f"{self._product_label} composition Plugin requests have invalid type")
        if requests != tuple(sorted(requests, key=lambda item: item.plugin_id)):
            raise ValueError(f"{self._product_label} composition Plugin requests must be id-sorted")
        plugin_ids = tuple(item.plugin_id for item in requests)
        if len(plugin_ids) != len(set(plugin_ids)):
            raise ValueError(f"{self._product_label} composition Plugin requests must be unique")
        capability_ids = tuple(
            item.capability_id for item in requests if item.capability_id is not None
        )
        if len(capability_ids) != len(set(capability_ids)):
            raise ValueError(f"{self._product_label} composition Capability requests must be unique")
        _require_normalized_plan_text(
            self.kernel_prompt_revision,
            name=f"{self._product_label} Kernel Prompt revision",
        )
        if self.plan_version != self._schema_version:
            raise ValueError(f"Unsupported {self._product_label} composition-set plan version")
        object.__setattr__(self, "composition_chain", chain)
        object.__setattr__(self, "plugin_requests", requests)

    @classmethod
    def resolve_catalog_plan(
        cls, set_id: str, plans: Mapping[_CompositionSetIdT, Self],
    ) -> Self:
        if not isinstance(set_id, str):
            raise TypeError(f"{cls._product_label} composition set id must be a string")
        if set_id != set_id.strip():
            raise ValueError(f"Unsupported {cls._product_label} composition set: {set_id!r}")
        try:
            return plans[cast(_CompositionSetIdT, set_id)]
        except KeyError as exc:
            raise ValueError(f"Unsupported {cls._product_label} composition set: {set_id!r}") from exc

    def read_mount_mode(
        self, settings_manager: object | None, capability: str,
    ) -> CapabilityMountMode:
        """Read Settings using the installed Product plan as the default."""
        default: CapabilityMountMode = next(
            (
                request.mount_mode
                for request in self.plugin_requests
                if request.capability_id == capability and request.mount_mode is not None
            ),
            "disabled",
        )
        return configured_mount_mode(settings_manager, capability, default)

    @property
    def fingerprint(self) -> str:
        return composition_plan_fingerprint(
            self.to_dict(include_fingerprint=False),
            digest_domain=self._digest_domain,
        )

    def to_dict(self, *, include_fingerprint: bool = True) -> dict[str, object]:
        document: dict[str, object] = {
            "compositionChain": list(self.composition_chain),
            "kernelPromptRevision": self.kernel_prompt_revision,
            "planVersion": self.plan_version,
            "pluginRequests": [item.to_dict() for item in self.plugin_requests],
            "setId": self.set_id,
        }
        if include_fingerprint:
            document["fingerprint"] = self.fingerprint
        return document

    def requested_preview(self) -> dict[str, object]:
        """Expose the inert requested composition separately from observed state."""
        document = self.to_dict()
        return {
            "setId": document["setId"],
            "planFingerprint": document["fingerprint"],
            "pluginRequests": document["pluginRequests"],
        }


def _require_normalized_plan_text(value: str, *, name: str) -> None:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{name} must be a non-empty normalized string")


def composition_plan_fingerprint(document: object, *, digest_domain: bytes) -> str:
    """Encode the deployed composition fingerprint with its original JSON codec."""
    payload = json.dumps(
        document, ensure_ascii=True, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    return sha256(digest_domain + payload).hexdigest()


def composition_identity_fields(
    set_id: str, plan_fingerprint: str
) -> dict[str, JSONValue]:
    return {"version": 1, "setId": set_id, "planFingerprint": plan_fingerprint}


def composition_receipt_matches(
    receipt: Mapping[str, object], set_id: str, plan_fingerprint: str
) -> bool:
    return not (
        receipt["setId"] != set_id or receipt["planFingerprint"] != plan_fingerprint
    )


def read_composition_header(
    metadata: Mapping[str, object], *, header_key: str, label: str
) -> tuple[str, str] | None:
    if header_key not in metadata:
        return None
    raw = metadata.get(header_key)
    if not isinstance(raw, dict) or set(raw) != _IDENTITY_FIELDS:
        raise ValueError(f"{label} composition provenance is malformed")
    if raw.get("version") != 1 or type(raw.get("version")) is not int:
        raise ValueError(f"{label} composition provenance version is invalid")
    set_id, fingerprint = raw.get("setId"), raw.get("planFingerprint")
    if not _nonempty_text(set_id) or not _digest(fingerprint):
        raise ValueError(f"{label} composition provenance identity is invalid")
    return set_id, fingerprint


def read_composition_receipt(
    entries: Iterable[object],
    *,
    extension_type: str,
    label: str,
    require_current: Callable[[str, str], None] | None = None,
) -> dict[str, object] | None:
    """Validate one owned receipt without resolving a current composition by default."""
    from loushang.harness.transcript.types import ExtensionData

    found: dict[str, object] | None = None
    for entry in entries:
        payload = getattr(entry, "payload", None)
        if (
            not isinstance(payload, ExtensionData)
            or payload.extension_type != extension_type
        ):
            continue
        if found is not None or not isinstance(payload.data, dict):
            raise ValueError(f"{label} composition startup provenance is malformed")
        found = _validate_startup_record(
            payload.data, label=label, require_current=require_current
        )
    return found


def _capture_worker_startup_selection(
    *,
    runtime: PackageProductRuntimeBindingV1,
    plugin_id: str,
    receipt: ProductWorkerActivationReceiptV1,
    existing_startup: dict[str, object] | None,
    failure: Callable[[str], RuntimeError],
) -> PackageProductSelectedPluginManifestV1:
    from loushang.harness.package_product.product_worker_candidate import (
        _capture_selected_worker_manifest,
    )

    selected_worker = _capture_selected_worker_manifest(runtime, plugin_id)

    if (
        selected_worker.snapshot.root_ref.artifact_digest
        != receipt.policy.plugin_revision_digest
    ):
        raise failure("selection_changed")

    if existing_startup is not None:
        worker = existing_startup.get("workerSelection")
        expected_revision = {
            "pluginId": plugin_id,
            "packageRevisionFingerprint": plugin_package_revision_fingerprint(
                selected_worker.snapshot.package_revision
            ),
            "instanceRevisionRef": selected_worker.snapshot.instance_revision_ref.to_dict(),
        }
        revisions = existing_startup.get("selectedRevisions")
        if (
            not isinstance(worker, dict)
            or not isinstance(revisions, list)
            or expected_revision not in revisions
            or (worker.get("pluginId") != receipt.policy.plugin_id)
            or (
                worker.get("productPolicyRevision")
                != receipt.policy.product_policy_revision
            )
            or (worker.get("nativeProfileId") != receipt.policy.native_profile_id)
            or (
                worker.get("selectedLocatorRevision")
                != receipt.policy.selected_locator_revision
            )
            or (
                worker.get("selectedLocatorFingerprint")
                != receipt.policy.selected_locator_fingerprint
            )
            or (
                worker.get("workerConfigurationFingerprint")
                != receipt.policy.worker_configuration_fingerprint
            )
        ):
            raise failure("startup_selection_changed")

    return selected_worker


def _validate_startup_record(
    raw: dict[str, JSONValue],
    *,
    label: str,
    require_current: Callable[[str, str], None] | None,
) -> dict[str, object]:
    from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef

    receipt_label = f"{label} composition startup"
    keys = _IDENTITY_FIELDS | {
        "productPolicyRevision",
        "catalogSelectionFingerprint",
        "selectedRevisions",
        "ownerGenerations",
    }
    if (
        set(raw) not in (keys, keys | {"workerSelection"})
        or type(raw["version"]) is not int
        or raw["version"] != 1
    ):
        raise ValueError(f"{receipt_label} provenance is malformed")
    set_id, fingerprint = raw["setId"], raw["planFingerprint"]
    if not _nonempty_text(set_id) or not _digest(fingerprint):
        raise ValueError(f"{receipt_label} identity is malformed")
    if require_current is not None:
        require_current(set_id, fingerprint)
    policy = raw["productPolicyRevision"]
    if policy is not None and not _nonempty_text(policy):
        raise ValueError(f"{receipt_label} policy is malformed")
    catalog = raw["catalogSelectionFingerprint"]
    if catalog is not None and not _digest(catalog):
        raise ValueError(f"{receipt_label} Catalog evidence is malformed")
    revisions = raw["selectedRevisions"]
    if not isinstance(revisions, list):
        raise ValueError(f"{receipt_label} revisions are malformed")
    revision_ids: list[str] = []
    for item in revisions:
        if not isinstance(item, dict) or set(item) != {
            "pluginId",
            "packageRevisionFingerprint",
            "instanceRevisionRef",
        }:
            raise ValueError(f"{receipt_label} revision is malformed")
        plugin_id = item["pluginId"]
        if not _nonempty_text(plugin_id) or not _digest(
            item["packageRevisionFingerprint"]
        ):
            raise ValueError(f"{receipt_label} revision identity is malformed")
        try:
            instance = PluginInstanceRevisionRef.from_dict(item["instanceRevisionRef"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{receipt_label} Instance revision is malformed") from exc
        if instance.plugin_id != plugin_id:
            raise ValueError(f"{receipt_label} revision ids differ")
        revision_ids.append(plugin_id)
    if revision_ids != sorted(set(revision_ids)):
        raise ValueError(f"{receipt_label} revisions are not canonical")
    if "workerSelection" in raw:
        worker = raw["workerSelection"]
        if not isinstance(worker, dict) or set(worker) != {
            "pluginId",
            "receiptFingerprint",
            "productPolicyRevision",
            "nativeProfileId",
            "selectedLocatorRevision",
            "selectedLocatorFingerprint",
            "workerConfigurationFingerprint",
        }:
            raise ValueError(f"{label} Worker startup evidence is malformed")
        if (
            not isinstance(worker["pluginId"], str)
            or worker["pluginId"] not in revision_ids
            or not _digest(worker["receiptFingerprint"])
            or not _digest(worker["workerConfigurationFingerprint"])
            or not _digest(worker["selectedLocatorFingerprint"])
            or any(
                not _nonempty_text(worker[key])
                for key in (
                    "productPolicyRevision",
                    "nativeProfileId",
                    "selectedLocatorRevision",
                )
            )
        ):
            raise ValueError(f"{label} Worker startup identity is malformed")
    generations = raw["ownerGenerations"]
    if not isinstance(generations, list):
        raise ValueError(f"{receipt_label} owner generations are malformed")
    generation_keys: list[tuple[str, str]] = []
    for item in generations:
        if not isinstance(item, dict) or set(item) != {
            "ownerReference",
            "ownerGenerationReference",
            "contributionIds",
        }:
            raise ValueError(f"{receipt_label} owner generation is malformed")
        owner, generation, contributions = (
            item["ownerReference"],
            item["ownerGenerationReference"],
            item["contributionIds"],
        )
        if (
            not _nonempty_text(owner)
            or not _nonempty_text(generation)
            or not isinstance(contributions, list)
            or not contributions
            or any(not _nonempty_text(value) for value in contributions)
        ):
            raise ValueError(f"{receipt_label} owner identity is malformed")
        values = [str(value) for value in contributions]
        if values != sorted(set(values)):
            raise ValueError(f"{receipt_label} contributions are not canonical")
        generation_keys.append((owner, generation))
    if generation_keys != sorted(set(generation_keys)):
        raise ValueError(f"{receipt_label} owner generations are not canonical")
    return deepcopy(dict[str, object](raw))


def _nonempty_text(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and bool(value)


def _digest(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and fullmatch(r"[0-9a-f]{64}", value) is not None


def configured_mount_mode(
    settings_manager: object | None, capability: str, default: CapabilityMountMode
) -> CapabilityMountMode:
    """Read one mode from the existing Settings owner with its Product default."""
    if settings_manager is None:
        return default
    get_settings = getattr(settings_manager, "get_settings", None)
    if not callable(get_settings):
        return default
    configured = getattr(get_settings(), "capabilities", {})
    if not isinstance(configured, Mapping):
        return default
    mode = configured.get(capability, default)
    return mode if mode in _MOUNT_MODES else default


def parse_mount(value: str) -> tuple[str, CapabilityMountMode]:
    """Parse the existing command-line capability mount syntax."""
    capability, separator, mode = value.partition("=")
    capability = capability.strip()
    mode = mode.strip()
    if not separator or not capability:
        raise ValueError("expected CAPABILITY=disabled|on_demand|always")
    if mode not in _MOUNT_MODES:
        raise ValueError("mount mode must be disabled, on_demand, or always")
    return capability, cast(CapabilityMountMode, mode)


def should_defer_mount(
    plugin_id: str,
    *,
    enabled: bool,
    mode: CapabilityMountMode,
    has_history: bool,
    startup: Mapping[str, object] | None,
    legacy_disabled: bool,
) -> bool:
    """Defer a fresh on-demand mount when history has no eager selection."""
    if not enabled or mode != "on_demand" or legacy_disabled:
        return False
    if not has_history:
        return True
    if startup is None:
        return False
    return not any(
        item["pluginId"] == plugin_id
        for item in cast(list[dict[str, object]], startup["selectedRevisions"])
    )


@dataclass(frozen=True, slots=True)
class WorkspaceCapabilityMounts:
    """Keep Plugin admission and Tool publication on the same mount observation."""

    entries: tuple[tuple[str, str, CapabilityMountMode], ...]

    @classmethod
    def read(
        cls,
        bindings: Iterable[tuple[str, str]],
        read_mode: Callable[[str], CapabilityMountMode],
    ) -> WorkspaceCapabilityMounts:
        return cls(tuple(
            (plugin_id, capability_id, read_mode(capability_id))
            for plugin_id, capability_id in bindings
        ))

    def plugin_modes(self) -> dict[str, CapabilityMountMode]:
        return {plugin_id: mode for plugin_id, _, mode in self.entries}

    def tool_modes(self) -> dict[str, CapabilityMountMode]:
        return {capability_id: mode for _, capability_id, mode in self.entries}


@dataclass(frozen=True, slots=True)
class WorkspaceCapabilityStartup:
    """The admitted eager and deferred Plugin selection for one startup."""

    eager: frozenset[str]
    deferred: frozenset[str]
    eager_requests: tuple[tuple[str, bool], ...]

    @property
    def enabled(self) -> frozenset[str]:
        return self.eager | self.deferred


def select_workspace_capability_startup(
    *,
    requested: Collection[str],
    modes: Mapping[str, CapabilityMountMode],
    allow_workspace_tools: bool,
    excluded: Collection[str],
    may_defer: Collection[str],
    legacy_disabled: Collection[str],
    has_history: bool,
    read_startup: Callable[[], Mapping[str, object] | None],
) -> WorkspaceCapabilityStartup:
    """Select mounts before startup can prepare any Plugin owner."""
    enabled = frozenset(
        plugin for plugin, mode in modes.items()
        if allow_workspace_tools and plugin in requested and plugin not in excluded
        and mode != "disabled"
    )
    on_demand = tuple(
        plugin for plugin, mode in modes.items()
        if mode == "on_demand" and plugin in enabled and plugin in may_defer
    )
    startup = read_startup() if has_history and on_demand else None
    deferred = frozenset(
        plugin for plugin in on_demand
        if should_defer_mount(
            plugin, enabled=True, mode="on_demand", has_history=has_history,
            startup=startup, legacy_disabled=plugin in legacy_disabled,
        )
    )
    eager = enabled - deferred
    return WorkspaceCapabilityStartup(
        eager, deferred, tuple((plugin, plugin in eager) for plugin in modes),
    )


@dataclass(frozen=True, slots=True)
class ResumeCapabilityStartup:
    """Apply the current mount policy to the startup facts displayed by Resume."""

    historical_plugins: Mapping[str, str]
    resolve_composition: Callable[[str], _CompositionSetPlanRecord]
    minimal_set_id: str
    read_mode: Callable[[object | None, str], CapabilityMountMode]
    unsupported_composition: str

    def requires_effects(
        self,
        plan_set_id: str,
        settings_manager: object | None,
        *,
        tools_disabled: bool,
        read_startup: Callable[[], Mapping[str, object] | None],
    ) -> bool:
        if tools_disabled or plan_set_id == self.minimal_set_id:
            return False
        historical = select_workspace_capability_startup(
            requested=self.historical_plugins.keys(),
            modes={
                plugin: self.read_mode(settings_manager, capability)
                for plugin, capability in self.historical_plugins.items()
            },
            allow_workspace_tools=True, excluded=(),
            may_defer=self.historical_plugins.keys(), legacy_disabled=(),
            # First input records an activation intent before Session startup.
            has_history=True, read_startup=read_startup,
        )
        try:
            plan = self.resolve_composition(plan_set_id)
        except (TypeError, ValueError):
            raise ValueError(self.unsupported_composition) from None
        current = tuple(
            self.read_mode(settings_manager, request.capability_id)
            for request in plan.plugin_requests
            if request.capability_id is not None
            and request.plugin_id not in self.historical_plugins
        )
        return bool(historical.eager) or any(mode != "disabled" for mode in current)


def composition_manifest_revision_evidence(
    selected: Iterable[PackageProductSelectedPluginManifestV1],
    *,
    managed_revisions: Iterable[
        tuple[str, PluginPackageRevisionRefV1, PluginInstanceRevisionRef]
    ] = (),
) -> list[dict[str, object]]:
    """Project both Store manifests and managed leases with the same receipt format."""
    revisions = chain(
        (
            (
                item.manifest.name,
                item.snapshot.package_revision,
                item.snapshot.instance_revision_ref,
            )
            for item in selected
        ),
        managed_revisions,
    )
    return [
        {
            "pluginId": plugin_id,
            "packageRevisionFingerprint": plugin_package_revision_fingerprint(package),
            "instanceRevisionRef": instance.to_dict(),
        }
        for plugin_id, package, instance in revisions
    ]


def composition_generation_evidence(
    receipts: Iterable[OwnerGenerationRetirementReceipt],
) -> list[dict[str, object]]:
    """Project the ordered live generations without changing their ownership."""
    return sorted(
        (
            {
                "ownerReference": receipt.owner_reference,
                "ownerGenerationReference": receipt.owner_generation_reference,
                "contributionIds": list(receipt.contribution_ids),
            }
            for receipt in receipts
        ),
        key=lambda item: (
            str(item["ownerReference"]),
            str(item["ownerGenerationReference"]),
        ),
    )

def catalog_composition_selection_fingerprint(
    catalog_snapshot: object | None, *, catalog_schema: str
) -> str | None:
    """Fingerprint the currently projected Catalog selections."""
    return (
        fingerprint_catalog_value(
            catalog_schema,
            {
                "activationPolicyFingerprint": (
                    catalog_snapshot.activation_policy_fingerprint
                ),
                "mergePolicyRevision": catalog_snapshot.merge_policy_revision,
                "effectiveEntries": [
                    {
                        "identity": item.identity.to_payload(),
                        "modelInvocable": item.model_invocable,
                        "candidates": [
                            {
                                "canonicalName": candidate.canonical_name,
                                "description": candidate.description,
                                "mediaType": candidate.media_type,
                                "sourceClass": candidate.source_class,
                                "sourceRootOrder": candidate.source_root_order,
                                "expectedContentDigest": candidate.expected_content_digest,
                                "expectedContentLength": candidate.expected_content_length,
                                "invocationPolicy": candidate.invocation_policy.to_payload(),
                            }
                            for candidate in sorted(
                                (
                                    catalog_snapshot.candidate_by_fingerprint(
                                        fingerprint
                                    )
                                    for fingerprint in item.candidate_fingerprints
                                ),
                                key=lambda candidate: (
                                    candidate.canonical_name,
                                    candidate.source_class,
                                    candidate.expected_content_digest or "",
                                ),
                            )
                        ],
                    }
                    for item in catalog_snapshot.effective_entries
                ],
            },
        )
        if isinstance(catalog_snapshot, ResourceCatalogSnapshot)
        else None
    )

def worker_composition_selection_evidence(
    worker_receipt: ProductWorkerActivationReceiptV1 | None,
) -> dict[str, object] | None:
    """Project the ordered Worker activation facts already selected by the caller."""
    return (
        {
            "pluginId": worker_receipt.policy.plugin_id,
            "receiptFingerprint": worker_receipt.fingerprint,
            "productPolicyRevision": worker_receipt.policy.product_policy_revision,
            "nativeProfileId": worker_receipt.policy.native_profile_id,
            "selectedLocatorRevision": worker_receipt.policy.selected_locator_revision,
            "selectedLocatorFingerprint": (
                worker_receipt.policy.selected_locator_fingerprint
            ),
            "workerConfigurationFingerprint": (
                worker_receipt.policy.worker_configuration_fingerprint
            ),
        }
        if worker_receipt is not None
        else None
    )


def observe_session_composition_evidence(
    selected: ProductSessionSelection,
    *,
    set_id: str,
    plan_fingerprint: str,
    base: ProductBaseSelectionEvidence | None,
    external: ProductCompositionCompilation | None,
    capability: _PublishedCapabilityComposition | None,
    base_publication: _OwnerPublication[OwnerReceipts] | None,
    capability_publication: _OwnerPublication[OwnerReceiptGroups] | None,
    catalog_snapshot: object | None,
    catalog_schema: str,
    worker_receipt: ProductWorkerActivationReceiptV1 | None,
) -> dict[str, object]:
    """Project a detached startup and Resume receipt from the selected authorities."""
    managed_revisions = (
        (
            (plugin_id, lease.package_revision, lease.instance_revision_ref)
            for plugin_id, lease in capability.management_leases.items()
        )
        if base is None and not selected.capabilities and capability is not None
        else ()
    )
    policy_revision = (
        base.plan.context.policy_revision
        if base is not None
        else external.authority_context.product_policy_revision
        if external is not None
        else capability.selection.plan.context.policy_revision
        if capability is not None
        else None
    )
    manifests = selected.manifests()
    base_receipts = base_publication.receipts if base_publication is not None else ()
    capability_receipts = (
        capability_publication.receipts.values()
        if capability_publication is not None
        else ()
    )
    revisions = composition_manifest_revision_evidence(
        manifests, managed_revisions=managed_revisions
    )
    generations = composition_generation_evidence(
        chain(base_receipts, chain.from_iterable(capability_receipts))
    )
    evidence: dict[str, object] = {
        **composition_identity_fields(set_id, plan_fingerprint),
        "productPolicyRevision": policy_revision,
        "catalogSelectionFingerprint": catalog_composition_selection_fingerprint(
            catalog_snapshot, catalog_schema=catalog_schema
        ),
        "selectedRevisions": sorted(revisions, key=lambda item: str(item["pluginId"])),
        "ownerGenerations": generations,
    }
    worker = worker_composition_selection_evidence(worker_receipt)
    if worker is not None:
        evidence["workerSelection"] = worker
    return evidence


class _CompositionChoice(Protocol):
    @property
    def set_id(self) -> str: ...


class _FingerprintedComposition(_CompositionChoice, Protocol):
    @property
    def fingerprint(self) -> str: ...


_ChoiceT = TypeVar("_ChoiceT", bound=_CompositionChoice)
_FingerprintedChoiceT = TypeVar("_FingerprintedChoiceT", bound=_FingerprintedComposition)
_ServicesT = TypeVar("_ServicesT", bound="BootstrapServices")


class _WorkspaceStartupTranscript(Protocol):
    @property
    def _hosted_workspace(self) -> _AttachedWorkspaceExecutionRoots | None: ...

    def get_cwd(self) -> str: ...

    def get_header(self) -> ConversationHeader: ...


@dataclass(frozen=True, slots=True)
class CompositionStartupEvidence:
    """Correlate the pinned header, startup receipt and original Writer's gate."""

    header_key: str
    extension_type: str
    label: str

    def write_header(
        self, plan: _FingerprintedChoiceT, *,
        resolve: Callable[[str], _FingerprintedChoiceT], noncanonical: str,
    ) -> dict[str, JSONValue]:
        """Project only a canonical Product choice into the original Header format."""
        if resolve(plan.set_id) != plan:
            raise ValueError(noncanonical)
        return {self.header_key: composition_identity_fields(plan.set_id, plan.fingerprint)}

    def read_header(self, metadata: Mapping[str, object]) -> tuple[str, str] | None:
        return read_composition_header(
            metadata, header_key=self.header_key, label=self.label
        )

    def read_receipt(
        self,
        entries: Iterable[object],
        *,
        require_current: Callable[[str, str], None] | None = None,
    ) -> dict[str, object] | None:
        return read_composition_receipt(
            entries, extension_type=self.extension_type, label=self.label,
            require_current=require_current,
        )

    def resolve_pinned_plan(
        self, metadata: Mapping[str, object], *,
        resolve: Callable[[str], _FingerprintedChoiceT],
    ) -> _FingerprintedChoiceT | None:
        identity = self.read_header(metadata)
        if identity is None:
            return None
        set_id, fingerprint = identity
        plan = resolve(set_id)
        if plan.fingerprint != fingerprint:
            raise ValueError(f"{self.label} composition plan has changed")
        return plan

    def read_current_receipt(
        self, entries: Iterable[object], *,
        resolve: Callable[[str], _FingerprintedComposition],
    ) -> dict[str, object] | None:
        def require_current(set_id: str, fingerprint: str) -> None:
            try:
                plan = resolve(set_id)
            except ValueError as exc:
                raise ValueError(f"{self.label} composition startup set is unknown") from exc
            if plan.fingerprint != fingerprint:
                raise ValueError(f"{self.label} composition startup plan has changed")

        return self.read_receipt(entries, require_current=require_current)

    def fork_header(self, metadata: Mapping[str, object]) -> dict[str, JSONValue] | None:
        identity = self.read_header(metadata)
        if identity is None:
            # A legacy fork remains unproven until it has a pinned composition.
            return None
        return {self.header_key: composition_identity_fields(*identity)}

    def require_canonical_plan(
        self, plan: _FingerprintedChoiceT, *,
        plan_type: type[_FingerprintedChoiceT],
        resolve: Callable[[str], _FingerprintedChoiceT],
    ) -> _FingerprintedChoiceT:
        if not isinstance(plan, plan_type):
            raise TypeError(f"{self.label} composition set is invalid")
        canonical = resolve(plan.set_id)
        if plan != canonical or plan.fingerprint != canonical.fingerprint:
            raise ValueError(f"{self.label} composition set must be a canonical plan")
        return canonical

    def prepare_workspace_startup_choice(
        self,
        transcript: _WorkspaceStartupTranscript,
        read_requested: Callable[[], _ChoiceT],
        *,
        explicit: bool,
        resolve: Callable[[str], _ChoiceT],
        services: _ServicesT | None,
        load_services: Callable[[], _ServicesT],
        infer_current: Callable[[Mapping[str, CapabilityMountMode]], str] | None,
        settings_changed: str,
        bind: Callable[[_ChoiceT], _ChoiceT],
        require_resume: Callable[[_ChoiceT], _ChoiceT] | None,
    ) -> tuple[_ChoiceT, _ServicesT]:
        """Prepare workspace-bound services before admitting and pinning the choice."""
        from loushang.harness.session.bootstrap_services import (
            configure_session_skill_discovery,
        )

        services = services or load_services()
        configure_session_skill_discovery(services, transcript.get_cwd, transcript._hosted_workspace)
        requested = read_requested()
        identity = self.read_header(transcript.get_header().metadata)
        if identity is not None and not explicit:
            requested = resolve(identity[0])
        if require_resume is not None:
            require_resume(requested)
        services = services or load_services()
        if (
            not explicit and infer_current is not None
            and infer_current(services.settings_manager.get_settings().capabilities) != requested.set_id
        ):
            raise ValueError(settings_changed)
        resolved = bind(requested) if require_resume is None else require_resume(requested)
        if explicit and resolved.set_id != requested.set_id:
            raise ValueError(
                f"{self.label} composition set is pinned to {resolved.set_id}; "
                f"requested {requested.set_id}. Create a new Session to switch sets"
            )
        return resolved, services

    def bind_choice(
        self,
        writer: _ResumeContinuationTranscript,
        plan: _ChoiceT,
        *,
        build_header: Callable[[_ChoiceT], dict[str, JSONValue]],
    ) -> _ChoiceT:
        writer._composition_startup_prepared = False
        if writer.persist:
            writer.require_no_unsettled_resume_activation()
        identity = self.read_header(writer.get_header().metadata)
        if identity is not None:
            if identity[0] != plan.set_id:
                raise ValueError(
                    f"{self.label} is pinned to {identity[0]}; requested {plan.set_id}"
                )
            return plan
        if writer.persist:
            try:
                writer._transcript.bind_unmaterialized_header_metadata(build_header(plan))
            except RuntimeError as exc:
                raise ValueError(
                    f"{self.label} has no proven composition choice; create a new Session"
                ) from exc
        return plan

    def require_input_ready(
        self, writer: _ResumeContinuationTranscript, message: object
    ) -> None:
        if (
            writer.persist
            and isinstance(message, UserMessage)
            and self.read_header(writer.get_header().metadata) is not None
            and not writer._composition_startup_prepared
        ):
            raise ValueError(
                f"{self.label} composition startup is not prepared; "
                "prepare the Session before committing input"
            )

    def mark_prepared(self, writer: _ResumeContinuationTranscript) -> None:
        if writer.persist:
            writer.require_no_unsettled_resume_activation()
        identity = self.read_header(writer.get_header().metadata)
        if identity is None:
            raise ValueError(f"{self.label} has no pinned composition plan")
        receipt = self.read_receipt(writer.get_entries())
        if receipt is None:
            raise ValueError(f"{self.label} has no startup composition receipt")
        if not composition_receipt_matches(receipt, *identity):
            raise ValueError(f"{self.label} startup receipt differs from its header")
        writer._composition_startup_prepared = True

    def describe(self, transcript: ProductTranscriptSession) -> dict[str, object]:
        identity = self.read_header(transcript.get_header().metadata)
        receipt = self.read_receipt(transcript.get_entries())
        if receipt is not None and (
            identity is None or not composition_receipt_matches(receipt, *identity)
        ):
            raise ValueError(f"{self.label} composition startup differs from its header")
        return {
            "set_id": None if identity is None else identity[0],
            "plan_fingerprint": None if identity is None else identity[1],
            "startup": receipt,
        }

    async def publish(
        self,
        transcript: ProductTranscriptSession,
        *,
        set_id: str,
        existing_only: bool,
        had_entries_at_construction: Callable[[], bool],
        build_current_receipt: Callable[[], dict[str, object]],
        mark_prepared: Callable[[], None],
    ) -> None:
        """Correlate sealed history under the caller's existing startup lock."""
        identity = self.read_header(transcript.get_header().metadata)
        if identity is None or identity[0] != set_id:
            raise ValueError(f"{self.label} composition startup changed its pinned set")
        existing = self.read_receipt(transcript.get_entries())
        if existing is not None:
            if not composition_receipt_matches(existing, *identity):
                raise ValueError(f"{self.label} composition startup differs from its header")
        else:
            startup_data = build_current_receipt()
            if had_entries_at_construction():
                raise ValueError(
                    f"{self.label} has input without startup composition evidence; "
                    "create a new Session"
                )
            if not existing_only:
                await transcript.append_custom_entry(self.extension_type, startup_data)
        if not existing_only:
            mark_prepared()



CODING_COMPOSITION_HEADER_KEY = "codingCompositionSetV1"
CODING_COMPOSITION_STARTUP_TYPE = "coding.composition-startup/v1"
CODING_COMPOSITION_STARTUP_EVIDENCE = CompositionStartupEvidence(
    header_key=CODING_COMPOSITION_HEADER_KEY,
    extension_type=CODING_COMPOSITION_STARTUP_TYPE,
    label="Coding Session",
)


def read_coding_composition_provenance(
    metadata: Mapping[str, object],
) -> CodingCompositionProvenanceV1 | None:
    """Read the recorded composition without consulting the current registry."""
    identity = CODING_COMPOSITION_STARTUP_EVIDENCE.read_header(metadata)
    return CodingCompositionProvenanceV1(*identity) if identity is not None else None
