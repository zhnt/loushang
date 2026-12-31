"""Read and verify inert Worker candidate evidence."""

from __future__ import annotations

from typing import Protocol

from loushang.harness.package_product.sources.manifest import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWheelPolicy,
)
from loushang.harness.resources.plugins.declarations import (
    PluginLocalWorkerConfiguration,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.worker.native_executable_format import (
    WorkerNativeExecutableFormatError,
    WorkerNativeExecutablePlatform,
    verify_worker_native_executable_format,
)
from loushang.harness.worker.package_candidate import (
    WorkerPackageCandidateError,
    WorkerPackageCandidateV1,
    verify_worker_package_candidate,
)


class _CurrentRuntime(Protocol):
    def assert_current(self) -> None: ...


class _SelectedManifests(Protocol):
    def capture_selected_manifest_for_plugin(
        self, plugin_id: str, *, max_files: int, max_total_bytes: int
    ) -> PackageProductSelectedPluginManifestV1: ...


_WORKER_MANIFEST_MAX_FILES = 16
_WORKER_MANIFEST_MAX_BYTES = 16 * 1024 * 1024


def verify_product_selected_worker_candidate(
    selected: PackageProductSelectedPluginManifestV1,
    *,
    contribution_id: str,
    native_platform: WorkerNativeExecutablePlatform,
) -> WorkerPackageCandidateV1:
    """Rejoin one selected root to inert Worker bytes without granting execution.

    Product selection and Store verification belong to the owner that captured
    ``selected``. It must recheck the selected root before issuing a receipt.
    """

    candidate, _, _ = _read_product_selected_worker_payload_facts(
        selected,
        contribution_id=contribution_id,
        native_platform=native_platform,
    )
    return candidate


def _read_product_selected_worker_payload_facts(
    selected: PackageProductSelectedPluginManifestV1,
    *,
    contribution_id: str,
    native_platform: WorkerNativeExecutablePlatform,
) -> tuple[WorkerPackageCandidateV1, PluginLocalWorkerConfiguration, bytes]:
    """Return the configuration and bytes from the same verified selection."""

    if not isinstance(selected, PackageProductSelectedPluginManifestV1):
        raise WorkerPackageCandidateError("worker_candidate_selection_invalid")
    try:
        manifest = selected.verified_manifest()
        root = manifest.root_relative_path.as_posix()
        manifest_path = "plugin.json" if root == "." else f"{root}/plugin.json"
        members = dict(selected.snapshot.files)
        candidate = verify_worker_package_candidate(
            members,
            manifest_logical_path=manifest_path,
            contribution_id=contribution_id,
        )
        configuration = manifest.contribution_index.items[0].worker_configuration
        assert configuration is not None
        prefix = "" if root == "." else f"{root}/"
        executable = members[f"{prefix}{configuration.entrypoint}"]
        verify_worker_native_executable_format(executable, platform=native_platform)
    except WorkerNativeExecutableFormatError as exc:
        raise WorkerPackageCandidateError(
            "worker_candidate_executable_format_invalid"
        ) from exc
    except (TypeError, ValueError, KeyError) as exc:
        raise WorkerPackageCandidateError("worker_candidate_selection_invalid") from exc
    if (
        candidate.plugin_id != selected.snapshot.installation_key.plugin_id
        or candidate.plugin_version != selected.snapshot.root_ref.version
        or candidate.manifest_digest != selected.manifest.manifest_digest
    ):
        raise WorkerPackageCandidateError("worker_candidate_selection_mismatch")
    return candidate, configuration, executable


def read_selected_worker_candidate(
    runtime: _CurrentRuntime,
    selected_manifests: _SelectedManifests,
    policy: PackageProductLocalWheelPolicy,
    plugin_id: str,
) -> tuple[WorkerPackageCandidateV1, str, WorkerNativeExecutablePlatform]:
    """Read exact Worker candidate evidence through the caller's fenced owner."""

    runtime.assert_current()
    selected = selected_manifests.capture_selected_manifest_for_plugin(
        plugin_id,
        max_files=_WORKER_MANIFEST_MAX_FILES,
        max_total_bytes=_WORKER_MANIFEST_MAX_BYTES,
    )
    matches = tuple(
        binding
        for binding in policy.bindings
        if binding.plugin_id == plugin_id
        and binding.source_trust_class == "local-worker-candidate"
        and binding.source_identity
        == selected.snapshot.package_revision.package_source_identity
        and binding.artifact_digest == selected.snapshot.root_ref.artifact_digest
        and binding.worker_admission is not None
    )
    if len(matches) != 1:
        raise ValueError("Selected Worker Product binding is unavailable")
    admission = matches[0].worker_admission
    assert admission is not None
    candidate = verify_product_selected_worker_candidate(
        selected,
        contribution_id=admission.contribution_id,
        native_platform=admission.native_platform,
    )
    if candidate.owner_id != admission.owner_id:
        raise ValueError("Selected Worker Product owner changed")
    runtime.assert_current()
    return (
        candidate,
        selected.snapshot.root_ref.artifact_digest,
        admission.native_platform,
    )


for _export in (
    _read_product_selected_worker_payload_facts,
    verify_product_selected_worker_candidate,
    read_selected_worker_candidate,
):
    _restore_identity(
        _export,
        __name__,
        "loushang.harness.package_product.product_worker_candidate",
        set(),
    )
