"""Publish and inspect exact Product Source bytes using the existing native IO.

These private operations retain direct-target publication, including partial
files on failure. They do not grant Source admission or replace staged Sources.
"""

from __future__ import annotations

import csv
import io
import json
import os
import stat
import zipfile
from base64 import urlsafe_b64encode
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, NamedTuple, Protocol

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.journal._io_loops import write_all

from ._controlled_source_io import open_private_source_directory
from .windows_epoch_cutover import _PinnedWindowsAuthority
from .windows_quarantine import (
    open_windows_regular_file_at,
    supports_windows_rooted_io,
    windows_flush_directory,
    windows_flush_file,
)

if TYPE_CHECKING:
    from loushang.harness.resources.packages.product_local_wheel_policy import (
        PackageProductLocalWheelBindingV1,
        PackageProductLocalWheelPolicy,
    )


@dataclass(frozen=True, init=False, repr=False, eq=False)
class InstalledProductWheelSpec:
    """One installed pure-Python Wheel identity for both packaging and admission."""

    __slots__ = ()
    plugin_id: str
    package_name: str
    members: tuple[str, ...]
    version: ClassVar[str]

    @property
    def filename(self) -> str:
        return f"{self.package_name}-{self.version}-py3-none-any.whl"

    @property
    def dist_info(self) -> str:
        return f"{self.package_name}-{self.version}.dist-info"

    @property
    def distribution_name(self) -> str:
        return self.package_name.replace("_", "-")


class _ExactWheelSourceOperation(Protocol):
    def __call__(
        self, source_root: Path, *, filename: str, body: bytes, label: str
    ) -> tuple[Path, str, int]: ...


class _InstalledWheelArtifact(Protocol):
    @property
    def path(self) -> Path: ...
    @property
    def artifact_digest(self) -> str: ...
    @property
    def byte_count(self) -> int: ...


class _InstalledCapabilityArtifact(_InstalledWheelArtifact, Protocol):
    @property
    def plugin_id(self) -> str: ...


class InstalledProductWheelArtifact(NamedTuple):
    path: Path
    artifact_digest: str
    byte_count: int


@dataclass(frozen=True, slots=True)
class InstalledProductWheelRecipe:
    module_file: Callable[[], str]
    package_directory: str
    metadata_version: str
    wheel_metadata: bytes
    maximum_member_bytes: Callable[[], int]


def resolve_installed_product_root(module_file: str, parts: tuple[str, ...]) -> Path:
    """Keep the original module resolution and independent strict root lookup."""
    root = Path(module_file).resolve().parent
    for part in parts:
        root = root / part
    return root.resolve(strict=True)


class ExactProductSourceFiles:
    """Fixed Product text and a live budget; each call owns its native scope."""

    def __init__(
        self,
        product: str,
        maximum_bytes: Callable[[], int],
        *,
        retained_identities: Mapping[str, tuple[int, str]] | None = None,
    ) -> None:
        self._product = product
        self._maximum_bytes = maximum_bytes
        self._retained_identities = dict(retained_identities or ())

    def inspect_windows(
        self, source_root: Path, *, filename: str, body: bytes, label: str
    ) -> tuple[Path, str, int]:
        self._validate_windows(source_root, body, label)
        source = _PinnedWindowsAuthority.open(source_root, read_control=True)
        try:
            with WindowsPrivateDirectoryAcl() as acl:
                acl.validate(source.descriptor)
                member = open_windows_regular_file_at(
                    source.descriptor,
                    filename,
                    create_new=False,
                    write=False,
                    read_control=True,
                )
                try:
                    acl.validate(member)
                    body = self._verify_member(member, filename, body, label, posix=False)
                finally:
                    os.close(member)
            source.assert_visible()
        finally:
            source.close()
        return source_root / filename, sha256(body).hexdigest(), len(body)

    def publish_windows(
        self, source_root: Path, *, filename: str, body: bytes, label: str
    ) -> tuple[Path, str, int]:
        self._validate_windows(source_root, body, label)
        source = _PinnedWindowsAuthority.open(source_root, read_control=True)
        try:
            with WindowsPrivateDirectoryAcl() as acl:
                acl.validate(source.descriptor)
                try:
                    member = open_windows_regular_file_at(
                        source.descriptor,
                        filename,
                        create_new=True,
                        write=True,
                        security_descriptor=acl.security_descriptor,
                        read_control=True,
                    )
                except FileExistsError:
                    pass
                else:
                    try:
                        acl.validate(member)
                        self._write(member, body, label)
                        windows_flush_file(member)
                    finally:
                        os.close(member)
                    windows_flush_directory(source.descriptor)
                source.assert_visible()
        finally:
            source.close()
        return self.inspect_windows(
            source_root, filename=filename, body=body, label=label
        )

    def inspect_posix(
        self, source_root: Path, *, filename: str, body: bytes, label: str
    ) -> tuple[Path, str, int]:
        return self._access_posix(source_root, filename, body, label, publish_missing=False)

    def publish_posix(
        self, source_root: Path, *, filename: str, body: bytes, label: str
    ) -> tuple[Path, str, int]:
        return self._access_posix(source_root, filename, body, label, publish_missing=True)

    def _access_posix(
        self, source_root: Path, filename: str, body: bytes, label: str, *, publish_missing: bool
    ) -> tuple[Path, str, int]:
        directory = self._open_posix(source_root, body, label)
        try:
            try:
                member = os.open(
                    filename,
                    os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC,
                    dir_fd=directory,
                )
            except FileNotFoundError:
                if not publish_missing:
                    raise
                member = os.open(
                    filename,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                    0o600,
                    dir_fd=directory,
                )
                try:
                    os.fchmod(member, 0o600)
                    self._write(member, body, label)
                    os.fsync(member)
                finally:
                    os.close(member)
                os.fsync(directory)
            else:
                try:
                    body = self._verify_member(member, filename, body, label, posix=True)
                finally:
                    os.close(member)
        finally:
            os.close(directory)
        return source_root / filename, sha256(body).hexdigest(), len(body)

    def _write(self, member: int, body: bytes, label: str) -> None:
        write_all(
            lambda pending: os.write(member, pending),
            body,
            message="",
            error_factory=lambda _: OSError(
                f"{self._product} {label} Product Wheel write made no progress"
            ),
        )

    def _validate_windows(self, root: Path, body: bytes, label: str) -> None:
        if (
            os.name != "nt"
            or not supports_windows_rooted_io()
            or not isinstance(root, Path)
            or not root.is_absolute()
            or ".." in root.parts
            or len(body) > self._maximum_bytes()
        ):
            raise ValueError(
                f"Windows {self._product} {label} Product Source is invalid"
            )

    def _open_posix(self, root: Path, body: bytes, label: str) -> int:
        if (
            os.name != "posix"
            or not isinstance(root, Path)
            or not root.is_absolute()
            or ".." in root.parts
            or not all(
                hasattr(os, name) for name in ("O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC")
            )
        ):
            raise ValueError(
                f"POSIX {self._product} {label} Product Source root is required"
            )
        if len(body) > self._maximum_bytes():
            raise ValueError(
                f"Installed {self._product} {label} Product Wheel exceeds budget"
            )
        return open_private_source_directory(
            root, owner_uid=os.getuid,
            unsafe=lambda: ValueError(
                f"{self._product} {label} Product Source root is not private"
            ),
        )

    def _verify_member(
        self, descriptor: int, filename: str, body: bytes, label: str, *, posix: bool
    ) -> bytes:
        """Return the observed bytes only if they match an exact Product identity."""
        member = os.fstat(descriptor)
        retained = self._retained_identities.get(filename)
        length = member.st_size
        if (
            not stat.S_ISREG(member.st_mode)
            or member.st_nlink != 1
            or (
                posix
                and (member.st_uid != os.getuid() or stat.S_IMODE(member.st_mode) & 0o077)
            )
            or (
                length != len(body)
                and (retained is None or length != retained[0] or length > self._maximum_bytes())
            )
        ):
            raise ValueError(f"{self._product} {label} Product Wheel changed on disk")
        observed = os.read(descriptor, length + 1)
        if observed != body and (
            retained is None
            or len(observed) != length
            or (length, sha256(observed).hexdigest()) != retained
        ):
            raise ValueError(f"{self._product} {label} Product Wheel changed on disk")
        return observed

    def access_installed_wheel(
        self,
        source_root: Path,
        spec: InstalledProductWheelSpec,
        *,
        recipe: InstalledProductWheelRecipe,
        operation: _ExactWheelSourceOperation,
        label: str,
    ) -> InstalledProductWheelArtifact:
        """Build exact installed bytes before invoking the selected native route."""
        return InstalledProductWheelArtifact(*operation(
            source_root, filename=spec.filename,
            body=self.build_installed_wheel(spec, recipe=recipe), label=label,
        ))

    def matches_installed_wheel_digest(
        self,
        spec: InstalledProductWheelSpec,
        artifact_digest: str,
        *,
        recipe: InstalledProductWheelRecipe,
    ) -> bool:
        """Check a verified Product capture against the installed Wheel identities."""
        if artifact_digest == sha256(self.build_installed_wheel(spec, recipe=recipe)).hexdigest():
            return True
        retained = self._retained_identities.get(spec.filename)
        return retained is not None and (
            artifact_digest == retained[1] and 0 < retained[0] <= self._maximum_bytes()
        )

    def bind_installed_wheel(
        self,
        spec: InstalledProductWheelSpec,
        artifact: _InstalledWheelArtifact,
        *,
        source_root: Path | None,
        trust_class: str,
        label: str,
    ) -> PackageProductLocalWheelBindingV1:
        """Project one exact installed artifact into the selected Source policy."""
        from loushang.harness.resources.packages.product_local_wheel_policy import (
            PackageProductLocalWheelBindingV1,
        )

        if (
            (source_root is not None and artifact.path.parent != source_root)
            or artifact.path.name != spec.filename
            or artifact.byte_count <= 0
            or artifact.byte_count > self._maximum_bytes()
        ):
            raise ValueError(f"{self._product} {label} Product Wheel evidence is invalid")
        return PackageProductLocalWheelBindingV1(
            source_identity=str(artifact.path),
            requested_package=f"{spec.distribution_name}=={spec.version}",
            plugin_id=spec.plugin_id,
            artifact_digest=artifact.artifact_digest,
            plugin_manifest_path=f"{spec.package_name}/plugin.json",
            source_trust_class=trust_class,
        )

    def build_installed_wheel(
        self, spec: InstalledProductWheelSpec, *, recipe: InstalledProductWheelRecipe
    ) -> bytes:
        root = resolve_installed_product_root(
            recipe.module_file(), (recipe.package_directory, spec.package_name)
        )
        files = {
            f"{spec.package_name}/{relative}": self.read_installed_member(
                root, relative, maximum_bytes=recipe.maximum_member_bytes
            )
            for relative in spec.members
        }
        manifest = json.loads(files[f"{spec.package_name}/plugin.json"])
        if not isinstance(manifest, dict) or (
            manifest.get("name"),
            manifest.get("version"),
        ) != (spec.plugin_id, spec.version):
            raise ValueError(f"Installed {spec.plugin_id} Product manifest changed")
        return _pack_product_wheel_members(
            files,
            dist_info=spec.dist_info,
            distribution=spec.distribution_name,
            version=spec.version,
            metadata_version=recipe.metadata_version,
            wheel_metadata=recipe.wheel_metadata,
        )

    def read_installed_member(
        self, root: Path, relative: str, *, maximum_bytes: Callable[[], int]
    ) -> bytes:
        path = root / relative
        current = path.parent
        while current != root:
            directory = current.lstat()
            if not stat.S_ISDIR(directory.st_mode) or _installed_member_is_reparse(
                directory
            ):
                raise ValueError(
                    f"Installed {self._product} base Product directory is unsafe"
                )
            current = current.parent
        before = path.lstat()
        if (
            not stat.S_ISREG(before.st_mode)
            or _installed_member_is_reparse(before)
            or before.st_size > maximum_bytes()
        ):
            raise ValueError(f"Installed {self._product} base Product member is unsafe")
        body = path.read_bytes()
        after = path.lstat()
        if (
            len(body) > maximum_bytes()
            or _installed_member_is_reparse(after)
            or (
                before.st_dev,
                before.st_ino,
                before.st_nlink,
                before.st_size,
                before.st_mtime_ns,
            )
            != (
                after.st_dev,
                after.st_ino,
                after.st_nlink,
                after.st_size,
                after.st_mtime_ns,
            )
        ):
            raise ValueError(
                f"Installed {self._product} base Product member changed during read"
            )
        return body


@dataclass(frozen=True, slots=True)
class InstalledProductWheelInventory:
    """Bind a Product's installed base and ordered Capability Sources."""

    files: ExactProductSourceFiles
    recipe: InstalledProductWheelRecipe
    base: InstalledProductWheelSpec
    capabilities: Mapping[str, InstalledProductWheelSpec]
    product_id: str
    trust_class: str

    def _capability(self, plugin_id: str) -> InstalledProductWheelSpec:
        try:
            return self.capabilities[plugin_id]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Unknown {self.files._product} Capability Product Plugin") from exc

    def build_base(self) -> bytes:
        return self.files.build_installed_wheel(self.base, recipe=self.recipe)

    def build_capability(self, plugin_id: str) -> bytes:
        return self.files.build_installed_wheel(
            self._capability(plugin_id), recipe=self.recipe
        )

    def matches_digest(self, plugin_id: str, artifact_digest: str) -> bool:
        spec = self.base if plugin_id == self.base.plugin_id else self._capability(plugin_id)
        return self.files.matches_installed_wheel_digest(
            spec, artifact_digest, recipe=self.recipe
        )

    def access_base(
        self, source_root: Path, operation: _ExactWheelSourceOperation
    ) -> InstalledProductWheelArtifact:
        return self.files.access_installed_wheel(
            source_root, self.base, recipe=self.recipe, operation=operation, label="base"
        )

    def access_capabilities(
        self, source_root: Path, operation: _ExactWheelSourceOperation
    ) -> tuple[tuple[InstalledProductWheelSpec, InstalledProductWheelArtifact], ...]:
        return tuple(
            (spec, self.files.access_installed_wheel(
                source_root, spec, recipe=self.recipe, operation=operation, label="Capability"
            ))
            for spec in self.capabilities.values()
        )

    def bind_base(
        self, artifact: _InstalledWheelArtifact, *,
        project_scope_id: str,
        resolution_environment_fingerprint: str,
        policy_revision: str,
        quota_profile_revision: str,
        authority_id: str,
    ) -> PackageProductLocalWheelPolicy:
        from loushang.harness.resources.packages.product_local_wheel_policy import (
            PackageProductLocalWheelPolicy,
        )

        binding = self.files.bind_installed_wheel(
            self.base, artifact, source_root=None, trust_class=self.trust_class, label="base"
        )
        return PackageProductLocalWheelPolicy(
            product_id=self.product_id,
            project_scope_id=project_scope_id,
            source_root=artifact.path.parent,
            bindings=(binding,),
            policy_revision=policy_revision,
            quota_profile_revision=quota_profile_revision,
            resolution_environment_fingerprint=resolution_environment_fingerprint,
            authority_id=authority_id,
        )

    def extend_policy(
        self,
        policy: PackageProductLocalWheelPolicy,
        artifacts: Iterable[tuple[InstalledProductWheelSpec, _InstalledWheelArtifact]],
    ) -> PackageProductLocalWheelPolicy:
        return policy.extend_bindings(
            self.files.bind_installed_wheel(
                spec, artifact, source_root=policy.source_root,
                trust_class=self.trust_class, label="Capability",
            )
            for spec, artifact in artifacts
        )

    def bind_capabilities(
        self,
        policy: PackageProductLocalWheelPolicy,
        artifacts: tuple[_InstalledCapabilityArtifact, ...],
        *,
        artifact_type: type[_InstalledCapabilityArtifact],
    ) -> PackageProductLocalWheelPolicy:
        if (
            not isinstance(artifacts, tuple)
            or any(not isinstance(item, artifact_type) for item in artifacts)
            or tuple(item.plugin_id for item in artifacts) != tuple(self.capabilities)
        ):
            raise ValueError(f"{self.files._product} Capability Product Wheel set is incomplete")
        return self.extend_policy(
            policy, ((self.capabilities[item.plugin_id], item) for item in artifacts)
        )


def _installed_member_is_reparse(metadata: os.stat_result) -> bool:
    return os.name == "nt" and bool(
        getattr(metadata, "st_reparse_tag", 0)
        or getattr(metadata, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def product_wheel_metadata(generator: str) -> bytes:
    return (
        f"Wheel-Version: 1.0\nGenerator: {generator}\n"
        "Root-Is-Purelib: true\nTag: py3-none-any\n\n"
    ).encode("utf-8")


def _pack_product_wheel_members(
    files: dict[str, bytes],
    *,
    dist_info: str,
    distribution: str,
    version: str,
    metadata_version: str,
    wheel_metadata: bytes,
    executable_source: tuple[str, Path] | None = None,
) -> bytes:
    """Write deterministic Wheel metadata, RECORD and ZIP members."""
    files[f"{dist_info}/METADATA"] = (
        f"Metadata-Version: {metadata_version}\nName: {distribution}\nVersion: {version}\n\n"
    ).encode("utf-8")
    files[f"{dist_info}/WHEEL"] = wheel_metadata
    record = io.StringIO(newline="")
    writer = csv.writer(record, lineterminator="\n")
    for name, body in sorted(files.items()):
        digest = urlsafe_b64encode(sha256(body).digest()).rstrip(b"=").decode("ascii")
        writer.writerow((name, f"sha256={digest}", str(len(body))))
    record_name = f"{dist_info}/RECORD"
    writer.writerow((record_name, "", ""))
    files[record_name] = record.getvalue().encode("utf-8")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, body in sorted(files.items()):
            executable = False
            if executable_source is not None:
                prefix, executable_root = executable_source
                relative = name.removeprefix(f"{prefix}/")
                executable = name.startswith(f"{prefix}/") and bool(
                    (executable_root / relative).lstat().st_mode & 0o111
                )
            member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (
                stat.S_IFREG | (0o755 if executable else 0o644)
            ) << 16
            member.compress_type = zipfile.ZIP_STORED
            archive.writestr(member, body)
    return output.getvalue()
