"""Project support from read-only management and selected Catalog facts."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from loushang.harness.plugin_management.model.records import (
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
    plugin_package_revision_fingerprint,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.paths import WorkspaceOperationGuard


def project_plugin_support_evidence(
    management: dict[str, object],
    preview: dict[str, object],
    *,
    correlation_id: str,
    product_id: str,
    product_label: str,
    repair_command: Callable[[str, str], str | None],
) -> dict[str, object]:
    """Join existing owner reads without claiming a live Session consumer."""

    if management.get("projectionVersion") != 1 or preview.get("previewVersion") != 1:
        raise ValueError('Plugin support owner projection version is unsupported')
    if (
        preview.get("productId") != product_id
        or preview.get("snapshotStatus") != "partial_evidence"
    ):
        raise ValueError(f"Plugin support requires {product_label}'s partial Product preview")
    revisions = management.get("ownerRevisions")
    desired_revision = (
        revisions.get("desiredState") if isinstance(revisions, dict) else None
    )
    preview_revision = preview.get("desiredInventoryRevision")
    if type(desired_revision) is not int or type(preview_revision) is not int:
        raise ValueError('Plugin support Desired State revision is invalid')
    installations = management.get("installations")
    compiled = preview.get("compiledPluginIds")
    admissions = preview.get("admittedResources")
    gaps = preview.get("evidenceGaps")
    resources = preview.get("catalogResources")
    selected = preview.get("selectedResources", [])
    catalog_generation = preview.get("catalogGeneration")
    catalog_fingerprint = preview.get("catalogSnapshotFingerprint")
    if (
        not isinstance(installations, list)
        or not isinstance(compiled, list)
        or any(not isinstance(item, str) for item in compiled)
        or not isinstance(admissions, list)
        or not isinstance(gaps, list)
        or any(not isinstance(item, str) for item in gaps)
        or not isinstance(resources, list)
        or not isinstance(selected, list)
    ):
        raise ValueError('Plugin support owner fields are invalid')
    scope_id = preview.get("scopeId")
    if not isinstance(scope_id, str) or not scope_id:
        raise ValueError('Plugin support scope is invalid')
    observed_at = preview.get("observedAtUnixNs")
    owner_complete = (
        isinstance(preview.get("productPolicyRevision"), str)
        and bool(preview["productPolicyRevision"])
        and isinstance(preview.get("productAuthorityRevision"), str)
        and bool(preview["productAuthorityRevision"])
        and isinstance(preview.get("disabledSkillSettingsRevision"), str)
        and bool(preview["disabledSkillSettingsRevision"])
        and type(observed_at) is int
        and observed_at >= 0
    )

    def valid_digest(value: object) -> bool:
        return (
            isinstance(value, str)
            and len(value) == 64
            and all(character in "0123456789abcdef" for character in value)
        )

    if selected and (
        type(catalog_generation) is not int
        or catalog_generation < 1
        or not valid_digest(catalog_fingerprint)
    ):
        raise ValueError('Plugin support Catalog receipt is invalid')
    selections_by_key: dict[
        PluginInstallationKeyV1, list[dict[str, object]]
    ] = {}
    for selection_receipt in selected:
        if not isinstance(selection_receipt, dict):
            raise ValueError('Plugin support Catalog selection is invalid')
        try:
            selected_key = PluginInstallationKeyV1.from_dict(
                selection_receipt.get("installationKey")
            )
            selected_instance = PluginInstanceRevisionRef.from_dict(
                selection_receipt.get("instanceRevisionRef")
            )
        except (TypeError, ValueError) as exc:
            raise ValueError('Plugin support Catalog selection is invalid') from exc
        if (
            selected_key.product_id != product_id
            or selected_key.installation_scope != "workspace"
            or selected_key.scope_id != scope_id
            or selected_key.plugin_id != selected_instance.plugin_id
            or type(selection_receipt.get("catalogGeneration")) is not int
            or selection_receipt.get("catalogGeneration") != catalog_generation
            or selection_receipt.get("catalogSnapshotFingerprint")
            != catalog_fingerprint
            or not isinstance(selection_receipt.get("contributionId"), str)
            or not selection_receipt["contributionId"]
            or not valid_digest(selection_receipt.get("admissionFingerprint"))
            or not valid_digest(selection_receipt.get("candidateFingerprint"))
            or not valid_digest(selection_receipt.get("packageRevisionFingerprint"))
            or selection_receipt.get("resourceKind") not in {"skill", "prompt", "theme"}
        ):
            raise ValueError('Plugin support Catalog selection changed Product scope')
        selections_by_key.setdefault(selected_key, []).append(selection_receipt)
    admission_kinds: dict[str, set[str]] = {}
    for item in admissions:
        if not isinstance(item, dict):
            raise ValueError('Plugin support admission is invalid')
        plugin_id, kind = item.get("pluginId"), item.get("resourceKind")
        if not isinstance(plugin_id, str) or not isinstance(kind, str):
            raise ValueError('Plugin support admission is invalid')
        admission_kinds.setdefault(plugin_id, set()).add(kind)
    coherent = desired_revision == preview_revision and "stale_snapshot" not in gaps
    blocked = preview.get("disposition") == "blocked"
    blocker = preview.get("blockingCode")
    if preview.get("disposition") not in {"projected", "blocked"} or (
        blocked and not isinstance(blocker, str)
    ):
        raise ValueError('Plugin support Product disposition is invalid')
    entries: list[dict[str, object]] = []
    for item in installations:
        if not isinstance(item, dict):
            raise ValueError('Plugin support Installation is invalid')
        key = item.get("installationKey")
        try:
            installation_key = PluginInstallationKeyV1.from_dict(key)
        except (TypeError, ValueError) as exc:
            raise ValueError('Plugin support Installation is invalid') from exc
        plugin_id = installation_key.plugin_id
        desired = item.get("desiredState")
        unknown = item.get("unknownDimensions")
        cleanup_debt = item.get("cleanupDebtIds", [])
        retirement_states = item.get("retirementStates", [])
        if (
            installation_key.product_id != product_id
            or installation_key.installation_scope != "workspace"
            or installation_key.scope_id != scope_id
            or not isinstance(plugin_id, str)
            or not plugin_id
            or desired
            not in {"installed_enabled", "installed_disabled", "absent", "unknown"}
            or not isinstance(unknown, list)
            or any(not isinstance(code, str) for code in unknown)
            or not isinstance(cleanup_debt, list)
            or any(
                not isinstance(code, str) or not code.isprintable()
                for code in cleanup_debt
            )
            or not isinstance(retirement_states, list)
            or any(
                not isinstance(code, str) or not code.isprintable()
                for code in retirement_states
            )
        ):
            raise ValueError('Plugin support Installation changed Product scope')
        owner_package = item.get("selectedPackageRevision")
        owner_instance = item.get("selectedInstanceRevisionRef")
        if owner_instance is not None:
            try:
                owner_instance = PluginInstanceRevisionRef.from_dict(
                    owner_instance
                ).to_dict()
            except (TypeError, ValueError) as exc:
                raise ValueError('Plugin support Instance revision is invalid') from exc
        if owner_package is not None:
            try:
                revision_fingerprint = plugin_package_revision_fingerprint(
                    PluginPackageRevisionRefV1.from_dict(owner_package)
                )
            except (TypeError, ValueError) as exc:
                raise ValueError('Plugin support Package revision is invalid') from exc
        else:
            revision_fingerprint = None
        exact_selection: list[dict[str, object]] = []
        identity_mismatch = False
        for receipt in selections_by_key.get(installation_key, []):
            if (
                receipt["packageRevisionFingerprint"] == revision_fingerprint
                and receipt["instanceRevisionRef"] == owner_instance
            ):
                exact_selection.append(receipt)
            else:
                identity_mismatch = True
        if identity_mismatch:
            exact_selection.clear()
        admission = (
            "observed_in_preview"
            if coherent and owner_complete and not blocked and exact_selection
            else "not_checked"
        )
        selection = (
            "stale_evidence"
            if not coherent
            else "unknown"
            if not owner_complete
            else "not_selected"
            if desired in {"installed_disabled", "absent"}
            else "blocked"
            if blocked
            else "selected"
            if exact_selection
            else "unknown"
            if identity_mismatch
            else "projected"
            if plugin_id in compiled
            else "unknown"
        )
        reason_codes = set(unknown)
        if identity_mismatch:
            reason_codes.add("selection_identity_mismatch")
        if blocked:
            assert isinstance(blocker, str)
            reason_codes.add(blocker)
        operations = item.get("operations", [])
        if not isinstance(operations, list):
            raise ValueError('Plugin support Management operations are invalid')
        pending: list[dict[str, object]] = []
        for operation in operations:
            if not isinstance(operation, dict):
                raise ValueError('Plugin support Management operation is invalid')
            if operation.get("status") not in {"accepted", "running"}:
                continue
            operation_id = operation.get("operationId")
            actor_id = operation.get("actorId")
            if (
                not isinstance(operation_id, str)
                or not operation_id
                or not operation_id.isprintable()
                or not isinstance(actor_id, str)
                or not actor_id
                or not actor_id.isprintable()
            ):
                raise ValueError('Plugin support Management operation is invalid')
            pending.append(
                {
                    "operationKind": "a1_desired",
                    "actorId": actor_id,
                    "operationId": operation_id,
                    "repairCommand": repair_command(
                        actor_id, operation_id
                    ),
                }
            )
        entries.append(
            {
                "pluginId": plugin_id,
                "installationKey": key,
                "packageRevisionFingerprint": revision_fingerprint,
                "instanceRevisionRef": owner_instance,
                "desiredState": desired,
                "cleanupDebtIds": cleanup_debt,
                "retirementStates": retirement_states,
                "resourceKinds": sorted(admission_kinds.get(plugin_id, ())),
                "artifactBuild": "not_checked",
                "productAdmission": admission,
                "productSelection": selection,
                "productUse": "not_checked",
                "selectedContributions": sorted(
                    (receipt["contributionId"] for receipt in exact_selection),
                    key=str,
                ),
                "pendingOperations": sorted(
                    pending, key=lambda operation: str(operation["operationId"])
                ),
                "reasonCodes": sorted(reason_codes),
            }
        )
    return {
        "supportStatusVersion": 2,
        "correlationId": correlation_id,
        "productId": product_id,
        "scopeId": scope_id,
        "snapshotStatus": "partial_evidence" if coherent else "stale_evidence",
        "desiredInventoryRevision": desired_revision,
        "ownerEvidence": {
            "managementRevisions": revisions,
            "previewObservedAtUnixNs": preview.get("observedAtUnixNs"),
            "productPolicyRevision": preview.get("productPolicyRevision"),
            "productAuthorityRevision": preview.get("productAuthorityRevision"),
            "disabledSkillSettingsRevision": preview.get(
                "disabledSkillSettingsRevision"
            ),
            "catalogGeneration": catalog_generation,
            "catalogSnapshotFingerprint": catalog_fingerprint,
        },
        "previewDisposition": preview["disposition"],
        "catalogResources": resources,
        "evidenceGaps": sorted(
            set(gaps)
            | ({"stale_snapshot"} if not coherent else set())
            | ({"owner_revision_missing"} if not owner_complete else set())
        ),
        "installations": sorted(entries, key=lambda entry: str(entry["pluginId"])),
    }



def read_plugin_support_evidence(
    *,
    correlation_id: str,
    management_snapshot: Callable[[str], dict[str, object]],
    preview_current: Callable[[str], dict[str, object]],
    owner_revisions: Callable[[], tuple[str, str, str]],
) -> tuple[dict[str, object], dict[str, object]]:
    """Collect support facts and recheck their owners before projection."""
    before = management_snapshot(f"{correlation_id}:before")
    preview = preview_current(f"{correlation_id}:preview")
    after = management_snapshot(f"{correlation_id}:after")
    policy_revision, authority_revision, settings_revision = owner_revisions()

    def desired_revision(document: dict[str, object]) -> int:
        revisions = document.get("ownerRevisions")
        value = revisions.get("desiredState") if isinstance(revisions, dict) else None
        if type(value) is not int:
            raise ValueError('Plugin support Desired State revision is invalid')
        return value

    first_revision = desired_revision(before)
    last_revision = desired_revision(after)
    drift: set[str] = set()
    if first_revision != last_revision:
        drift.add("desired_state_drift")
    if before.get("ownerRevisions") != after.get("ownerRevisions"):
        drift.add("management_owner_drift")
    if preview.get("productPolicyRevision") != policy_revision:
        drift.add("product_policy_drift")
    if preview.get("productAuthorityRevision") != authority_revision:
        drift.add("product_authority_drift")
    if preview.get("disabledSkillSettingsRevision") != settings_revision:
        drift.add("disabled_skill_settings_drift")
    if drift:
        gaps = preview.get("evidenceGaps")
        if not isinstance(gaps, list):
            raise ValueError('Plugin support Product evidence gaps are invalid')
        preview = {
            **preview,
            "evidenceGaps": sorted(set(gaps) | drift | {"stale_snapshot"}),
        }
    return after, preview


class _WorkspacePluginSupportReader(Protocol):
    def bind_preview(self) -> _PluginSupportPreviewOwner: ...

    def management_snapshot(self, *, correlation_id: str) -> dict[str, object]: ...

    def preview_current(
        self, *, correlation_id: str, composition_set_id: str,
    ) -> dict[str, object]: ...


class _PluginSupportPreviewOwner(Protocol):
    def owner_revisions(self) -> tuple[str, str, str]: ...


class _PluginSupportProjection(Protocol):
    def __call__(
        self, management: dict[str, object], preview: dict[str, object], /,
        *, correlation_id: str,
    ) -> dict[str, object]: ...


def read_workspace_plugin_support_status(
    reader: _WorkspacePluginSupportReader,
    *,
    correlation_id: str,
    composition_set_id: str,
    project: _PluginSupportProjection,
    require_scope: Callable[[], None],
) -> dict[str, object]:
    """Collect, recheck and publish evidence under the original workspace scope."""
    with WorkspaceOperationGuard(require_scope):
        management, preview = read_plugin_support_evidence(
            correlation_id=correlation_id,
            management_snapshot=lambda key: reader.management_snapshot(correlation_id=key),
            preview_current=lambda key: reader.preview_current(
                correlation_id=key, composition_set_id=composition_set_id,
            ),
            owner_revisions=lambda: reader.bind_preview().owner_revisions(),
        )
        return project(management, preview, correlation_id=correlation_id)


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.support_evidence"
)
