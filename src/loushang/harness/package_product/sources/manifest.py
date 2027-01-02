"""Immutable manifest and bytes captured for one selected plugin."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from loushang.harness.package_product.sources._manifest_reads import (
    parse_selected_files,
)
from loushang.harness.plugin_management.package_product import (
    PackageProductSelectedRootSnapshotV1,
)
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation,
    PluginDeclaration,
    PluginDeclarationDocument,
    PluginDeclarationDocumentCodec,
)
from loushang.harness.resources.plugins.manifest import (
    InertPluginFileManifest,
)
from loushang.harness.resources.plugins.selection import PluginSourceTrustSnapshotV1
from loushang.harness.sdk_surface import _restore_module_identities


@dataclass(frozen=True, slots=True)
class PackageProductSelectedPluginManifestV1:
    """Policy-chosen inert manifest plus its complete admitted root evidence."""

    snapshot: PackageProductSelectedRootSnapshotV1
    manifest: InertPluginFileManifest
    declaration_documents: tuple[tuple[str, PluginDeclarationDocument], ...] = ()
    source_trust_snapshot: PluginSourceTrustSnapshotV1 | None = None

    def __post_init__(self) -> None:
        self.verified_manifest()

    def verified_manifest(self) -> InertPluginFileManifest:
        """Check this copyable evidence against an independent parse of captured bytes."""

        if not isinstance(self.snapshot, PackageProductSelectedRootSnapshotV1):
            raise TypeError("Selected Plugin manifest requires Product root evidence")
        if not isinstance(self.manifest, InertPluginFileManifest):
            raise TypeError("Selected Plugin manifest requires inert metadata")
        if (
            self.manifest.name != self.snapshot.installation_key.plugin_id
            or self.manifest.version != self.snapshot.root_ref.version
        ):
            raise ValueError("Selected Plugin manifest changed Product identity")
        trust = self.source_trust_snapshot
        if trust is not None and (
            not isinstance(trust, PluginSourceTrustSnapshotV1)
            or trust.plugin_id != self.manifest.name
            or trust.package_source_identity
            != self.snapshot.package_revision.package_source_identity
            or not trust.trusted
        ):
            raise ValueError("Selected Plugin source trust changed Product identity")
        root = self.manifest.root_relative_path.as_posix()
        manifest_path = "plugin.json" if root == "." else f"{root}/plugin.json"
        files = self.snapshot.files
        members = dict(files)
        body = members.get(manifest_path)
        if body is None or sha256(body).hexdigest() != self.manifest.manifest_digest:
            raise ValueError("Selected Plugin manifest changed root bytes")
        parsed = parse_selected_files(self.snapshot, files, manifest_path)
        if parsed != self.manifest:
            raise ValueError("Selected Plugin manifest changed captured bytes")
        paths = tuple(path for path, _ in self.declaration_documents)
        if paths != tuple(sorted(set(paths))):
            raise ValueError("Selected Plugin declaration paths are not canonical")
        prefix = "" if root == "." else f"{root}/"
        reservations_by_path: dict[str, list[PluginContributionReservation]] = {}
        for item in parsed.contribution_index.items:
            if item.declaration_source.kind == "document":
                path = f"{prefix}{item.declaration_source.relative_path.as_posix()}"
                reservations_by_path.setdefault(path, []).append(item)
        expected_paths = tuple(sorted(reservations_by_path))
        if paths != expected_paths:
            raise ValueError("Selected Plugin declarations are incomplete")
        for path, document in self.declaration_documents:
            body = members.get(path)
            if (
                not isinstance(document, PluginDeclarationDocument)
                or body is None
                or sha256(body).hexdigest() != document.bytes_digest
            ):
                raise ValueError("Selected Plugin declaration changed root bytes")
            if PluginDeclarationDocumentCodec.decode_bytes(body) != document:
                raise ValueError("Selected Plugin declaration changed captured bytes")
            if not document.matches_reservations(
                parsed.name, reservations_by_path[path]
            ):
                raise ValueError("Selected Plugin declaration changed reservation")
        return parsed

    def verified_data_only_declarations(
        self,
    ) -> tuple[tuple[PluginContributionReservation, PluginDeclaration], ...]:
        """Return exact path-free reservation/declaration pairs from captured bytes."""

        return self._data_only_declaration_pairs(self.verified_manifest())

    def _data_only_declaration_pairs(
        self, manifest: InertPluginFileManifest
    ) -> tuple[tuple[PluginContributionReservation, PluginDeclaration], ...]:
        root = manifest.root_relative_path.as_posix()
        prefix = "" if root == "." else f"{root}/"
        documents = {
            path: {item.contribution_id: item for item in doc.declarations}
            for path, doc in self.declaration_documents
        }
        pairs: list[tuple[PluginContributionReservation, PluginDeclaration]] = []
        for reservation in manifest.contribution_index.items:
            if (
                reservation.contribution_execution_model != "data_only"
                or reservation.declaration_source.kind != "document"
            ):
                raise ValueError("Selected Plugin contribution is not data-only")
            path = f"{prefix}{reservation.declaration_source.relative_path.as_posix()}"
            declaration = documents[path][reservation.contribution_id]
            pairs.append((reservation, declaration))
        return tuple(pairs)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product.product_local_wheel_runtime"
)
