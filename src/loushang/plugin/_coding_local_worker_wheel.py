"""Offline author recipe for a default-dark local Worker Wheel candidate.

This builder creates inert bytes. A Product must separately authorize
the Source, admit the Wheel, select its revision, and issue a Worker receipt.
"""

from __future__ import annotations

import re
from functools import partial
from pathlib import Path

from loushang.harness.plugin_authoring.worker_wheel import (
    author_worker_wheel_filename,
    build_local_worker_candidate_wheel,
    prepare_worker_candidate_wheel,
)
from loushang.harness.resources.packages._wheel_archive import write_new_wheel
from loushang.harness.worker.native_executable_format import (
    WorkerNativeExecutablePlatform,
)

_LINUX_TAG = re.compile(r"py3-none-(?:linux|manylinux_[0-9]+_[0-9]+)_x86_64\Z")
_WINDOWS_TAG = "py3-none-win_amd64"
_MAX_TREE_BYTES = 16 * 1024 * 1024
_MAX_WHEEL_BYTES = 2 * 1024 * 1024
_MAX_FILENAME = 180
_WORKER_LABEL = "Coding Worker"


def coding_local_worker_candidate_wheel_filename(
    *, plugin_id: str, version: str, wheel_tag: str
) -> str:
    """Return the exact Wheel filename after bounded author-input validation."""

    return author_worker_wheel_filename(
        plugin_id=plugin_id, version=version, wheel_tag=wheel_tag,
        label=_WORKER_LABEL, filename_limit=_MAX_FILENAME,
    )


def _require_coding_worker_wheel_tag(
    native_platform: WorkerNativeExecutablePlatform, wheel_tag: str,
) -> None:
    if native_platform == "linux-x86_64":
        if _LINUX_TAG.fullmatch(wheel_tag) is None:
            raise ValueError("Coding Worker Linux Wheel tag is unsupported")
    elif native_platform == "windows-amd64":
        if wheel_tag != _WINDOWS_TAG:
            raise ValueError("Coding Worker Windows Wheel tag is unsupported")
    else:
        raise ValueError("Coding Worker native platform is unsupported")


_prepare_coding_local_worker_candidate_wheel = partial(
    prepare_worker_candidate_wheel,
    label=_WORKER_LABEL, filename_limit=_MAX_FILENAME,
    require_tag=_require_coding_worker_wheel_tag,
    build=partial(
        build_local_worker_candidate_wheel, max_pins=3,
        entrypoint="worker/bin/query-worker", protocol="capability.query", protocol_version=1,
        payload={"querySchema": "loushang.capability-query/read-only/v1"},
        label=_WORKER_LABEL,
        tree_limit=(_MAX_TREE_BYTES, "Coding Worker extracted tree exceeds Product limit"),
        artifact_limit=(_MAX_WHEEL_BYTES, "Coding Worker Wheel exceeds current Product Source limit"),
    ),
)


def build_coding_local_worker_candidate_wheel(
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    owner_id: str,
    native_platform: WorkerNativeExecutablePlatform,
    wheel_tag: str,
    executable: bytes,
    dependency: str | None = None,
    dependencies: tuple[str, ...] = (),
) -> bytes:
    """Build one inert Capability Worker candidate with bounded exact pins."""

    _, wheel = _prepare_coding_local_worker_candidate_wheel(
        plugin_id=plugin_id, version=version, contribution_id=contribution_id,
        owner_id=owner_id, native_platform=native_platform, wheel_tag=wheel_tag,
        executable=executable, dependency=dependency, dependencies=dependencies,
    )
    return wheel


def write_coding_local_worker_candidate_wheel(
    directory: str | Path,
    *,
    plugin_id: str,
    version: str,
    contribution_id: str,
    owner_id: str,
    native_platform: WorkerNativeExecutablePlatform,
    wheel_tag: str,
    executable: bytes,
    dependency: str | None = None,
    dependencies: tuple[str, ...] = (),
) -> Path:
    """Write a new candidate Wheel without replacing an existing artifact."""

    filename, wheel = _prepare_coding_local_worker_candidate_wheel(
        plugin_id=plugin_id, version=version, contribution_id=contribution_id,
        owner_id=owner_id, native_platform=native_platform, wheel_tag=wheel_tag,
        executable=executable, dependency=dependency, dependencies=dependencies,
    )
    return write_new_wheel(Path(directory), filename, wheel)


__all__ = [
    "build_coding_local_worker_candidate_wheel",
    "coding_local_worker_candidate_wheel_filename",
    "write_coding_local_worker_candidate_wheel",
]
