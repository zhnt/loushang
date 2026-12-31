"""Pinned read access to a live Product selection."""

from __future__ import annotations

import io
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Literal, Self

from loushang.harness.package_product.execution.contracts import (
    PackageProductRuntimeActivationError,
)
from loushang.harness.package_product.execution.runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.package_product.sources.manifest import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.plugin_management.package_product import (
    PackageProductRuntimeReadError,
)
from loushang.harness.resources.plugins.locators import canonical_plugin_relative_path
from loushang.harness.resources.plugins.revisions import (
    PluginRevisionError,
    VerifiedRevisionHandle,
)
from loushang.harness.sdk_surface import _restore_module_identities


class ProductSelectedRevisionHandle(VerifiedRevisionHandle):
    """Read one immutable capture only while its live Product selection agrees.

    The root is a diagnostic name, never a filesystem source. Every read
    rechecks the Product selection; bytes come from the pinned, verified
    capture, so neither a legacy root nor a stale Desired selection can
    supply executable bytes.
    """

    def __init__(
        self,
        runtime: PackageProductRuntimeBindingV1,
        selected: PackageProductSelectedPluginManifestV1,
    ) -> None:
        selected.verified_manifest()
        snapshot = selected.snapshot
        self.root = (
            Path("/__loushang_product_snapshot__")
            / snapshot.root_ref.artifact_digest
            / snapshot.installation_key.plugin_id.replace(".", "_")
        )
        self.content_digest = snapshot.root_ref.artifact_digest
        self._runtime = runtime
        self._selected = selected
        root_relative = selected.manifest.root_relative_path.as_posix()
        prefix = "" if root_relative == "." else f"{root_relative}/"
        self._files = {
            name[len(prefix) :]: body
            for name, body in snapshot.files
            if name.startswith(prefix)
        }
        self._directories = {
            PurePosixPath(*parts[:index]).as_posix()
            for name in self._files
            for parts in (PurePosixPath(name).parts,)
            for index in range(1, len(parts))
        }
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    def _snapshot_verify(self) -> None:
        self._require_open()
        try:
            self._runtime.assert_selected_plugin_manifest_current(self._selected)
        except (
            PackageProductRuntimeActivationError,
            PackageProductRuntimeReadError,
            ValueError,
        ) as exc:
            raise PluginRevisionError(
                "Product-selected Plugin revision changed",
                code="plugin_revision_changed",
                path=self.root,
            ) from exc

    def _snapshot_open_file(self, relative_path: str | PurePosixPath) -> BinaryIO:
        self.verify()
        key = canonical_plugin_relative_path(relative_path).as_posix()
        try:
            return io.BytesIO(self._files[key])
        except KeyError as exc:
            raise self._invalid_path(key) from exc

    def entry_kind(
        self, relative_path: str | PurePosixPath
    ) -> Literal["file", "directory"]:
        self.verify()
        key = canonical_plugin_relative_path(relative_path).as_posix()
        if key in self._files:
            return "file"
        if key in self._directories:
            return "directory"
        raise self._invalid_path(key)

    def file_identity(self, relative_path: str | PurePosixPath) -> tuple[str, int]:
        self.verify()
        key = canonical_plugin_relative_path(relative_path).as_posix()
        try:
            body = self._files[key]
        except KeyError as exc:
            raise self._invalid_path(key) from exc
        return (sha256(body).hexdigest(), len(body))

    def acquire(self) -> Self:
        self.verify()
        return type(self)(self._runtime, self._selected)

    def close(self) -> None:
        self._closed = True

    def __enter__(self) -> ProductSelectedRevisionHandle:
        self.verify()
        return self

    def _invalid_path(self, key: str) -> PluginRevisionError:
        return PluginRevisionError(
            "Product-selected Plugin file is unavailable",
            code="invalid_plugin_revision_path",
            path=self.root / key,
        )

    verify: Callable[..., None] = _snapshot_verify
    open_file: Callable[..., BinaryIO] = _snapshot_open_file


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._selected_plugin_revisions"
)
