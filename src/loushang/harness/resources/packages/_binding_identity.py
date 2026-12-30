"""Canonical source identities and versioned Plugin lockfile history keys."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from loushang.harness.resources.packages.source import (
    PackageSourceIdentity,
    is_remote_package_source,
)
from loushang.harness.resources.plugins.types import PluginSource, PluginSourceBinding


def _record_key(source: str) -> str:
    return PackageSourceIdentity.parse(source).identity_key


def _plugin_source_value(source: PluginSource) -> str:
    if source.kind == "remote":
        if source.url is None:
            raise ValueError("Remote Plugin source requires a URL.")
        return source.url
    if source.path is None:
        raise ValueError("Local Plugin source requires a path.")
    return str(source.path.expanduser().resolve())


def plugin_source_identity(source: str | Path | PluginSource) -> str:
    """Return the canonical local/remote identity shared by locks and grants."""

    if isinstance(source, PluginSource):
        if source.kind == "remote":
            if source.url is None:
                raise ValueError("Remote Plugin source requires a URL.")
            return f"remote:{_record_key(source.url)}"
        if source.path is None:
            raise ValueError("Local Plugin source requires a path.")
        path = source.path
    elif isinstance(source, str) and is_remote_package_source(source):
        return f"remote:{_record_key(source)}"
    else:
        path = Path(source)
    return f"local:{path.expanduser().resolve()}"


def _plugin_binding_history_key(binding: PluginSourceBinding) -> str:
    if binding.content_digest is not None and binding.dependency_lock is not None:
        return _revision_key(
            binding.source_identity,
            binding.content_digest,
            binding.dependency_lock.digest,
        )
    return _history_key(
        binding.source_identity,
        legacyManifestDigest=binding.manifest_digest,
        legacyRevision=binding.revision,
        legacyRevisionKind=binding.revision_kind,
    )


def _revision_key(
    source_identity: str, content_digest: str, dependency_lock_digest: str
) -> str:
    return _history_key(
        source_identity,
        contentDigest=content_digest,
        dependencyLockDigest=dependency_lock_digest,
    )


def _history_key(source_identity: str, **revision: str | None) -> str:
    payload = json.dumps(
        {
            **revision,
            "sourceIdentity": source_identity,
        },
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(b"loushang.plugin-binding-history/v1\0" + payload).hexdigest()
