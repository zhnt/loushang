"""Compile inert local Worker author artifacts using the existing declaration codecs."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from zipfile import ZIP_DEFLATED

from loushang.plugin.artifacts.wheels.archive import (
    AuthoredWheel,
    distribution_wheel_headers,
    pack_distribution_wheel,
    require_author_wheel_identity,
)
from loushang.plugin.protocol.declarations import (
    PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION,
    PluginContributionIndex,
    PluginContributionReservation,
    PluginDeclaration,
    PluginDeclarationDocument,
    PluginDeclarationDocumentCodec,
    PluginDeclarationSource,
    PluginLocalWorkerConfiguration,
)
from loushang.plugin.protocol.engine import required_plugin_engine_features
from loushang.plugin.protocol.native_executable_format import (
    WorkerNativeExecutablePlatform,
    verify_worker_native_executable_format,
)

_DEPENDENCY_PIN = re.compile(
    r"(?P<name>[a-z][a-z0-9]*(?:-[a-z0-9]+)*)==(?P<version>[0-9]+(?:\.[0-9]+){0,2})\Z"
)


def author_worker_wheel_filename(
    *,
    plugin_id: str,
    version: str,
    wheel_tag: str,
    label: str,
    filename_limit: int,
) -> str:
    require_author_wheel_identity(plugin_id, version, label=label)
    if not isinstance(wheel_tag, str) or not wheel_tag:
        raise ValueError(f"{label} Wheel tag is invalid")
    filename = f"{plugin_id}-{version}-{wheel_tag}.whl"
    if len(filename) > filename_limit:
        raise ValueError(f"{label} Wheel filename exceeds Product limit")
    return filename


def prepare_worker_candidate_wheel(
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    owner_id: str,
    native_platform: WorkerNativeExecutablePlatform,
    wheel_tag: str,
    executable: bytes,
    label: str,
    filename_limit: int,
    platform_tags: Mapping[
        WorkerNativeExecutablePlatform, tuple[str, Callable[[str], object]]
    ],
    build: Callable[..., bytes],
    dependency: str | None = None,
    dependencies: tuple[str, ...] = (),
) -> AuthoredWheel:
    """Compile exact Wheel bytes and bind the filename admitted for those inputs."""
    filename = author_worker_wheel_filename(
        plugin_id=plugin_id,
        version=version,
        wheel_tag=wheel_tag,
        label=label,
        filename_limit=filename_limit,
    )
    tag_policy = next(
        (
            policy
            for platform, policy in platform_tags.items()
            if native_platform == platform
        ),
        None,
    )
    if tag_policy is None:
        raise ValueError(f"{label} native platform is unsupported")
    platform_label, accept_tag = tag_policy
    if not accept_tag(wheel_tag):
        raise ValueError(f"{label} {platform_label} Wheel tag is unsupported")
    artifact = build(
        plugin_id=plugin_id,
        version=version,
        contribution_id=contribution_id,
        owner_id=owner_id,
        native_platform=native_platform,
        wheel_tag=wheel_tag,
        executable=executable,
        dependency=dependency,
        dependencies=dependencies,
    )
    return AuthoredWheel(filename, artifact)


def build_local_worker_candidate_wheel(
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    owner_id: str,
    native_platform: WorkerNativeExecutablePlatform,
    wheel_tag: str,
    executable: bytes,
    dependency: str | None,
    dependencies: tuple[str, ...],
    max_pins: int,
    entrypoint: str,
    protocol: str,
    protocol_version: int,
    payload: Mapping[str, object],
    label: str,
    tree_limit: tuple[int, str],
    artifact_limit: tuple[int, str],
) -> bytes:
    """Compile an inert Wheel for the supplied authoring profile."""
    if type(dependencies) is not tuple or (dependency is not None and dependencies):
        raise ValueError(f"{label} dependency inputs conflict")
    pins = (dependency,) if dependency is not None else dependencies
    if len(pins) > max_pins or any(type(pin) is not str for pin in pins):
        raise ValueError(f"{label} dependency pins exceed Product limit")
    names: set[str] = set()
    for pin in pins:
        match = _DEPENDENCY_PIN.fullmatch(pin)
        if match is None or match["name"] == plugin_id or match["name"] in names:
            raise ValueError(f"{label} dependencies need distinct exact pins")
        names.add(match["name"])
    pins = tuple(sorted(pins))
    verify_worker_native_executable_format(executable, platform=native_platform)
    configuration = PluginLocalWorkerConfiguration(
        entrypoint=entrypoint,
        protocol=protocol,
        protocol_version=protocol_version,
    )
    reservation = PluginContributionReservation(
        contribution_id=contribution_id,
        kind="capability_provider",
        owner=owner_id,
        declaration_source=PluginDeclarationSource.document(
            "declarations/providers.json",
            schema_version=PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
        ),
        contribution_execution_model="local_worker",
        requested_authorities=(),
        worker_configuration=configuration,
        index_version=PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION,
    )
    index = PluginContributionIndex(
        items=(reservation,), version=PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION
    )
    declaration = PluginDeclaration(
        plugin_id=plugin_id,
        contribution_id=contribution_id,
        kind="capability_provider",
        owner=owner_id,
        reservation_fingerprint=reservation.fingerprint,
        source_descriptor_fingerprint=reservation.source_descriptor_fingerprint,
        source_kind="document",
        payload=payload,
        ir_version=PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION,
        contribution_execution_model="local_worker",
        worker_configuration=configuration,
    )
    files = {
        f"{plugin_id}/plugin.json": json.dumps(
            {
                "contributionIndex": index.to_dict(),
                "engine": {
                    "apiVersion": 1,
                    "declarationIrVersion": 3,
                    "requiredFeatures": sorted(required_plugin_engine_features(index)),
                },
                "manifestVersion": 1,
                "name": plugin_id,
                "packageRoot": ".",
                "version": version,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8"),
        f"{plugin_id}/declarations/providers.json": PluginDeclarationDocumentCodec.encode_bytes(
            PluginDeclarationDocument(
                declarations=(declaration,),
                document_version=PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
            )
        ),
        f"{plugin_id}/{configuration.entrypoint}": executable,
    }
    return pack_distribution_wheel(
        files,
        distribution=plugin_id,
        version=version,
        requires_dist=pins,
        wheel_metadata=distribution_wheel_headers(
            "loushang-worker-candidate",
            purelib=False,
            tag=wheel_tag,
        ),
        compression=ZIP_DEFLATED,
        tree_limit=tree_limit,
        artifact_limit=artifact_limit,
    )
