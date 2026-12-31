"""Accept the first reviewed local binding under the original receipt locks."""

from __future__ import annotations

import os
import stat
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    Any,
    ClassVar,
    Generic,
    Literal,
    Protocol,
    Self,
    TypeVar,
    cast,
)

from loushang.harness.config.agent import SettingsManager
from loushang.harness.journal import (
    SORTED_UNICODE_JSONL_FORMAT,
    FunctionalJournalRecordCodec,
    JournalCodecError,
    JournalLoadPolicy,
    JournalRecordCodec,
    decode_jsonl,
    encode_jsonl_record,
    journal_file_lock,
    journal_file_read_lock,
)
from loushang.harness.journal._rooted_io import (
    RootedFile,
    RootedFileIO,
    _private_parent_matches,
    publish_private_bytes,
    read_optional_bytes,
    read_private_text,
)
from loushang.harness.package_product.execution.source_catalog import (
    _LegacyLocalSourceCatalog,
)
from loushang.harness.package_product.migration.inventory import (
    legacy_record_digest,
)
from loushang.harness.package_product.migration.local_review import (
    LegacyLocalReviewRecord,
    LegacyLocalReviews,
    _LayoutT,
)
from loushang.harness.package_product.migration.runtime import (
    _FencedRuntime,
    _LegacyEpoch,
    matches_epoch_layout,
)
from loushang.harness.package_product.sources.legacy import (
    _LegacyResourceKind,
)
from loushang.harness.package_product.sources.wheel import (
    LegacyCandidateT,
    LegacyRecordT,
)
from loushang.harness.plugin_management.ledger import (
    PluginDesiredStateSnapshotV1,
    decode_plugin_desired_state_snapshot,
)
from loushang.harness.plugin_management.records import (
    PluginInstallationKeyV1,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_module_identities

RecordT = TypeVar("RecordT")
ReviewT = TypeVar("ReviewT")
_ACCEPTANCE_FIELDS = {"acceptanceId", "acceptanceVersion", "review"}


@dataclass(frozen=True)
class _FirstAcceptanceEnvelope:
    """The common V1 acceptance envelope; review admission stays with its Product."""

    invalid_message: str
    invalid_code: str
    version_error: str
    identity_error: str

    @staticmethod
    def identity(review_id: str) -> str:
        return legacy_record_digest({"acceptanceVersion": 1, "reviewId": review_id})

    def _document(
        self, value: object, *, optional: frozenset[str] = frozenset()
    ) -> dict[str, Any]:
        allowed = _ACCEPTANCE_FIELDS | optional
        if type(value) is not dict or not _ACCEPTANCE_FIELDS <= value.keys() <= allowed:
            raise JournalCodecError(self.invalid_message, code=self.invalid_code)
        return value

    def decode(
        self,
        value: object,
        review_decoder: Callable[[object], ReviewT],
        create: Callable[[ReviewT], RecordT],
    ) -> RecordT:
        document = self._document(value)

        def propose() -> RecordT:
            if type(document["acceptanceVersion"]) is not int or document["acceptanceVersion"] != 1:
                raise ValueError(self.version_error)
            return create(review_decoder(document["review"]))

        return self._decode_proposal(document, propose)

    def _decode_proposal(
        self, document: dict[str, Any], propose: Callable[[], RecordT]
    ) -> RecordT:
        try:
            record = propose()
            if getattr(record, "acceptance_id") != document["acceptanceId"]:
                raise ValueError(self.identity_error)
            return record
        except (TypeError, ValueError) as exc:
            raise JournalCodecError(
                self.invalid_message, code=self.invalid_code
            ) from exc


class _FirstAcceptanceReview(Protocol):
    @property
    def review_id(self) -> str: ...

    def to_dict(self) -> dict[str, object]: ...

    @classmethod
    def from_dict(cls, value: object) -> Self: ...


_FirstReviewT = TypeVar("_FirstReviewT", bound=_FirstAcceptanceReview)
_ReviewResultT = TypeVar("_ReviewResultT", bound=_FirstAcceptanceReview, covariant=True)
_ReviewLayoutT = TypeVar("_ReviewLayoutT", contravariant=True)
_ReviewRuntimeT = TypeVar("_ReviewRuntimeT", bound=_FencedRuntime, contravariant=True)


class _ReadFirstReview(Protocol[_ReviewLayoutT, _ReviewRuntimeT, _ReviewResultT]):
    def __call__(
        self, layout: _ReviewLayoutT, runtime: _ReviewRuntimeT, /, *,
        settings_manager: SettingsManager,
    ) -> _ReviewResultT: ...


_AcceptanceLayoutT = TypeVar("_AcceptanceLayoutT")
_AcceptanceRuntimeT = TypeVar("_AcceptanceRuntimeT", bound=_FencedRuntime)


@dataclass(frozen=True, init=False, repr=False, eq=False)
class _FirstAcceptanceRecord(Generic[_FirstReviewT]):
    """Keep the V1 receipt codec with the journal that publishes it."""

    __slots__ = ()
    review: _FirstReviewT
    acceptance_id: str
    acceptance_version: int = 1
    _envelope: ClassVar[_FirstAcceptanceEnvelope]
    _review_type: ClassVar[type[_FirstAcceptanceReview]]
    _review_required: ClassVar[str]

    @classmethod
    def create(cls, review: _FirstReviewT) -> Self:
        if not isinstance(review, cls._review_type):
            raise TypeError(cls._review_required)
        cls._check_review(review)
        create: Callable[..., Self] = cls
        return create(
            review=review, acceptance_id=cls._envelope.identity(review.review_id)
        )

    @classmethod
    def _check_review(cls, review: _FirstReviewT) -> None:
        """Apply any Product-specific eligibility rule after the nominal check."""

    def to_dict(self) -> dict[str, object]:
        return {
            "acceptanceId": self.acceptance_id,
            "acceptanceVersion": self.acceptance_version,
            "review": self.review.to_dict(),
        }

    @classmethod
    def from_dict(cls, value: object) -> Self:
        review_type = cast(type[_FirstReviewT], cls._review_type)
        return cls._envelope.decode(value, review_type.from_dict, cls.create)

    @classmethod
    def _record_codec(cls) -> FunctionalJournalRecordCodec[Self]:
        return FunctionalJournalRecordCodec(encoder=cls.to_dict, decoder=cls.from_dict)


class _LocalAcceptanceReview(_FirstAcceptanceReview, Protocol):
    @property
    def plugin_id(self) -> str: ...

    @property
    def scope_id(self) -> str: ...


_LocalReviewT = TypeVar("_LocalReviewT", bound=_LocalAcceptanceReview)
_RESOURCE_KIND_VERSION = {"skill": 1, "prompt": 2, "theme": 3}


def require_legacy_local_resource_kind(kind: _LegacyResourceKind) -> None:
    if kind not in _RESOURCE_KIND_VERSION:
        raise ValueError("Unsupported legacy Resource type")


def _legacy_resource_kind(
    document: Mapping[str, object],
    version: object,
    *,
    invalid_version: str,
    invalid_kind: str,
) -> _LegacyResourceKind:
    if type(version) is not int:
        raise ValueError(invalid_version)
    if version == 1 and "resourceKind" not in document:
        return "skill"
    wire_kind = document.get("resourceKind")
    if version == 2 and wire_kind == "prompt":
        return "prompt"
    if version == 3 and wire_kind == "theme":
        return "theme"
    raise ValueError(invalid_kind)


class LegacyLocalAcceptanceRecord(_FirstAcceptanceRecord[_LocalReviewT]):
    """Keep the three local receipt versions with the shared first-fence codec."""

    __slots__ = ()
    resource_kind: _LegacyResourceKind
    _label: ClassVar[str]

    def __post_init__(self) -> None:
        review_type = cast(type[_LocalReviewT], self._review_type)
        if (
            not isinstance(self.review, review_type)
            or type(self.acceptance_version) is not int
            or _RESOURCE_KIND_VERSION.get(self.resource_kind) != self.acceptance_version
        ):
            raise ValueError(f"{self._label} acceptance record is invalid")
        if self.acceptance_id != self._identity(
            self.review, self.acceptance_version, self.resource_kind
        ):
            raise ValueError(self._envelope.identity_error)

    @staticmethod
    def _identity(review: _LocalAcceptanceReview, version: int, kind: _LegacyResourceKind) -> str:
        identity: dict[str, object] = {
            "acceptanceVersion": version,
            "reviewId": review.review_id,
            "pluginId": review.plugin_id,
        }
        if version >= 2:
            identity["resourceKind"] = kind
        return legacy_record_digest(identity)

    @classmethod
    def create(cls, review: _LocalReviewT, *, resource_kind: _LegacyResourceKind = "skill") -> Self:
        review_type = cast(type[_LocalReviewT], cls._review_type)
        if not isinstance(review, review_type):
            raise TypeError(cls._review_required)
        cls._check_review(review)
        version = _RESOURCE_KIND_VERSION.get(resource_kind)
        if version is None:
            raise ValueError("Unsupported legacy local Resource type")
        create: Callable[..., Self] = cls
        return create(
            review, cls._identity(review, version, resource_kind),
            acceptance_version=version, resource_kind=resource_kind,
        )

    def to_dict(self) -> dict[str, object]:
        document = super().to_dict()
        if self.acceptance_version >= 2:
            document["resourceKind"] = self.resource_kind
        return document

    @classmethod
    def from_dict(cls, value: object) -> Self:
        document = cls._envelope._document(value, optional=frozenset({"resourceKind"}))

        def propose(record_type: type[Self] = cls) -> Self:
            kind = _legacy_resource_kind(
                document, document["acceptanceVersion"],
                invalid_version=cls._envelope.version_error,
                invalid_kind=f"Unsupported {cls._label} acceptance type",
            )
            review_type = cast(type[_LocalReviewT], cls._review_type)
            return record_type.create(review_type.from_dict(document["review"]), resource_kind=kind)

        return cls._envelope._decode_proposal(document, propose)


@dataclass(frozen=True, slots=True)
class _FirstAcceptancePosixDiagnostics:
    error_type: type[Exception]
    read_label: str
    untouched_message: str


_FirstReceiptT = TypeVar("_FirstReceiptT", bound=_FirstAcceptanceRecord[Any])
_ACCEPTANCE_READ_MAX_BYTES = 1024 * 1024
_ACCEPTANCE_DESIRED_MAX_BYTES = 32 * 1024 * 1024


def _decode_acceptance_desired(
    raw: bytes, path: Path, error_type: type[Exception], incomplete_message: str
) -> PluginDesiredStateSnapshotV1:
    if raw and not raw.endswith(b"\n"):
        raise error_type(incomplete_message)
    return decode_plugin_desired_state_snapshot(raw.decode("utf-8"), path=path)


def _encode_acceptance_record(
    record: _FirstReceiptT, codec: JournalRecordCodec[_FirstReceiptT]
) -> bytes:
    return encode_jsonl_record(
        record, record_codec=codec, format_profile=SORTED_UNICODE_JSONL_FORMAT
    )


def _require_untouched_acceptance_desired(
    raw: bytes, path: Path, *, error_type: type[Exception],
    incomplete_message: str, changed_message: str,
) -> None:
    snapshot = _decode_acceptance_desired(raw, path, error_type, incomplete_message)
    if snapshot.inventory_revision != 0:
        raise error_type(changed_message)


def _decode_acceptance_records(
    raw: str, path: Path, codec: JournalRecordCodec[_FirstReceiptT]
) -> tuple[_FirstReceiptT, ...]:
    return decode_jsonl(
        raw,
        target=path,
        record_codec=codec,
        load_policy=JournalLoadPolicy(partial_tail="raise", create_lock=False),
    ).records


@dataclass(frozen=True)
class _FirstAcceptanceJournal(
    Generic[_AcceptanceLayoutT, _AcceptanceRuntimeT, _FirstReviewT, _FirstReceiptT]
):
    """One frozen first-adoption receipt, committed before any Desired mutation.

    Products supply the authenticated record and original diagnostic profile.
    This owner retains receipt-before-Desired lock order and native publication;
    it neither selects a review nor authorizes the later adoption.
    """

    filename: str
    record_type: type[_FirstReceiptT]
    error_type: type[Exception]
    directory_label: str
    posix: _FirstAcceptancePosixDiagnostics
    changed_review: str
    accept_conflict: str
    read_conflict: str
    review: _ReadFirstReview[_AcceptanceLayoutT, _AcceptanceRuntimeT, _FirstReviewT]
    resolve_epoch: Callable[[_AcceptanceLayoutT], _LegacyEpoch]
    windows_receipts: WindowsPrivateReceiptIO | None = None
    windows_untouched_message: str = ""
    postcheck: Literal["separate", "combined"] = "separate"
    check_replay_epoch: bool = False
    check_epoch_before_read: bool = False
    empty_is_missing: bool = True
    codec: JournalRecordCodec[_FirstReceiptT] = field(init=False, repr=False)
    create: Callable[[_FirstReviewT], _FirstReceiptT] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "codec", self.record_type._record_codec())
        object.__setattr__(self, "create", self.record_type.create)

    def accept_review(
        self,
        lifecycle: _AcceptanceLayoutT,
        epoch_runtime: _AcceptanceRuntimeT,
        *,
        settings_manager: SettingsManager,
        accepted_review_id: str,
    ) -> _FirstReceiptT:
        authenticated = self.review(lifecycle, epoch_runtime, settings_manager=settings_manager)
        if accepted_review_id != authenticated.review_id:
            raise self.error_type(self.changed_review)
        proposed = self.create(authenticated)
        self._require_store(epoch_runtime, self.resolve_epoch(lifecycle).store_id)
        return self.accept(epoch_runtime, proposed)

    def read_acceptance(
        self,
        lifecycle: _AcceptanceLayoutT,
        epoch_runtime: _AcceptanceRuntimeT,
        *,
        settings_manager: SettingsManager,
    ) -> _FirstReceiptT | None:
        self._require_store(epoch_runtime, self.resolve_epoch(lifecycle).store_id)
        if self.check_epoch_before_read:
            epoch_runtime.assert_current()
        path = epoch_runtime.control_root / "product-state" / self.filename
        records = self.records(
            path,
            windows=self.check_epoch_before_read
            and isinstance(epoch_runtime, PackageProductWindowsFencedRuntimeOwner),
        )
        if records is None or (self.empty_is_missing and not records):
            if self.check_epoch_before_read:
                epoch_runtime.assert_current()
            return None
        current_review = self.review(lifecycle, epoch_runtime, settings_manager=settings_manager)
        if len(records) != 1 or records[0] != self.create(current_review):
            raise self.error_type(self.read_conflict)
        epoch_runtime.assert_current()
        return records[0]

    def _require_store(self, runtime: _FencedRuntime, expected_store_id: str) -> None:
        if runtime.registry.store_id != expected_store_id:
            raise self.error_type("Product Store changed")

    def accept(
        self,
        epoch_runtime: (
            PackageProductPosixFencedRuntimeOwner
            | PackageProductWindowsFencedRuntimeOwner
        ),
        proposed: _FirstReceiptT,
    ) -> _FirstReceiptT:
        path = epoch_runtime.prepare_product_state_root() / self.filename
        windows = isinstance(epoch_runtime, PackageProductWindowsFencedRuntimeOwner)
        with journal_file_lock(path, "exclusive"):
            epoch_runtime.assert_current()
            records = self.decode(
                self.read_private(path, windows=windows, allow_windows_stage=True), path
            )
            if records:
                if len(records) != 1 or records[0] != proposed:
                    raise self.error_type(self.accept_conflict)
                if self.check_replay_epoch:
                    epoch_runtime.assert_current()
                return records[0]
            desired_path = path.parent / "desired-state.jsonl"
            with journal_file_lock(desired_path, "exclusive"):
                self.require_empty_desired(desired_path, windows=windows)
                self.publish(path, proposed, windows=windows)
            epoch_runtime.assert_current()
            return proposed

    def records(
        self, path: Path, *, windows: bool = False
    ) -> tuple[_FirstReceiptT, ...] | None:
        with journal_file_read_lock(path, "shared", create_lock=False):
            raw = self.read_private(path, windows=windows)
            return None if raw is None else self.decode(raw, path)

    def decode(self, raw: str | None, path: Path) -> tuple[_FirstReceiptT, ...]:
        if raw is None:
            return ()
        return _decode_acceptance_records(raw, path, self.codec)

    def read_private(
        self,
        path: Path,
        *,
        windows: bool = False,
        allow_windows_stage: bool = False,
    ) -> str | None:
        if windows:
            assert self.windows_receipts is not None
            raw = self.windows_receipts.read_private_receipt(
                path,
                maximum_bytes=_ACCEPTANCE_READ_MAX_BYTES,
                allow_unpublished_stage=allow_windows_stage,
            )
            return None if raw is None else raw.decode("utf-8")
        return read_private_text(
            path,
            max_bytes=16 * 1024 * 1024,
            error_type=self.posix.error_type,
            directory_label=f"{self.posix.read_label} state directory",
            file_label=f"{self.posix.read_label} acceptance",
        )

    def publish(self, path: Path, record: _FirstReceiptT, *, windows: bool = False) -> None:
        payload = _encode_acceptance_record(record, self.codec)
        if windows:
            assert self.windows_receipts is not None
            self.windows_receipts.write_private_receipt(
                path, payload, maximum_bytes=4 * 1024 * 1024
            )
        else:
            publish_private_bytes(
                path,
                payload,
                error_type=self.error_type,
                directory_label=self.directory_label,
                postcheck=self.postcheck,
            )

    def require_empty_desired(self, path: Path, *, windows: bool = False) -> None:
        if windows:
            assert self.windows_receipts is not None
            raw = self.windows_receipts.read_ledger_bytes(
                path, maximum_bytes=_ACCEPTANCE_DESIRED_MAX_BYTES
            )
            if raw is not None:
                _require_untouched_acceptance_desired(
                    raw, path, error_type=self.error_type,
                    incomplete_message="Windows Product Desired State journal is incomplete",
                    changed_message=self.windows_untouched_message,
                )
            return
        try:
            descriptor = os.open(
                path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
            )
        except FileNotFoundError:
            return
        try:
            metadata = os.fstat(descriptor)
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) & 0o077
                or metadata.st_size > _ACCEPTANCE_DESIRED_MAX_BYTES
            ):
                raise self.posix.error_type(
                    "Product Desired State journal is unsafe"
                )
            with os.fdopen(descriptor, "rb", closefd=False) as handle:
                raw = handle.read(_ACCEPTANCE_DESIRED_MAX_BYTES + 1)
            incomplete = "Product Desired State journal is incomplete"
            if len(raw) > _ACCEPTANCE_DESIRED_MAX_BYTES:
                raise self.posix.error_type(incomplete)
            _require_untouched_acceptance_desired(
                raw, path, error_type=self.posix.error_type,
                incomplete_message=incomplete,
                changed_message=self.posix.untouched_message,
            )
        finally:
            os.close(descriptor)


_LocalReceiptT = TypeVar("_LocalReceiptT", bound=LegacyLocalAcceptanceRecord[Any])


@contextmanager
def _bind_legacy_posix_receipt(
    path: Path,
    *,
    error_type: type[Exception],
    directory_label: str,
    missing_root_ok: bool = False,
    recheck_root: bool = False,
) -> Iterator[RootedFile | None]:
    root = path.parent
    try:
        descriptor = os.open(
            root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        )
    except FileNotFoundError:
        if not missing_root_ok:
            raise
        yield None
        return
    unsafe = f"{directory_label} is unsafe"
    try:
        before = os.fstat(descriptor)
        if not _private_parent_matches(root, before):
            raise error_type(unsafe)
        with RootedFileIO(root, descriptor) as file_io:
            with file_io.bind(path) as target:
                yield target
            if recheck_root:
                after = os.fstat(descriptor)
                if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                    raise error_type(f"{directory_label} changed")
                if not _private_parent_matches(root, after):
                    raise error_type(unsafe)
    finally:
        os.close(descriptor)


_ApprovedLocalReviewT = TypeVar("_ApprovedLocalReviewT", bound=LegacyLocalReviewRecord)


@dataclass(frozen=True, slots=True)
class LegacyLocalAcceptance(Generic[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]):
    """Bind the first-fence receipt policy to each local Installation."""

    error_type: type[Exception]
    label: str
    product_id: str
    record_type: type[_LocalReceiptT]
    resolve_epoch: Callable[[_LayoutT], _LegacyEpoch]
    reviews: LegacyLocalReviews[_LayoutT, _ApprovedLocalReviewT]

    def bind(
        self, lifecycle: _LayoutT, epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        *, plugin_id: str, policy_revision: str,
    ) -> _LocalAcceptanceProtocol[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]:
        return _LocalAcceptanceProtocol(self, epoch_runtime, lifecycle, plugin_id, policy_revision)

    def accept_review(
        self, lifecycle: _LayoutT, epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        *, plugin_id: str, policy_revision: str, accepted_review_id: str,
        resource_kind: _LegacyResourceKind = "skill",
    ) -> _LocalReceiptT:
        """Accept one exact current review while the Installation is untouched."""
        return self.bind(
            lifecycle, epoch_runtime, plugin_id=plugin_id, policy_revision=policy_revision,
        ).accept_review(accepted_review_id, resource_kind)

    def reopen_acceptance(
        self, lifecycle: _LayoutT, epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        *, plugin_id: str, policy_revision: str,
    ) -> _LocalReceiptT | None:
        """Verify the durable receipt against the frozen first-fence evidence."""
        return self.bind(
            lifecycle, epoch_runtime, plugin_id=plugin_id, policy_revision=policy_revision,
        ).read_acceptance()

    def read_acceptance(
        self, lifecycle: _LayoutT, epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        *, plugin_id: str, policy_revision: str,
    ) -> _LocalReceiptT | None:
        """Verify the durable receipt and recheck the live Source."""
        return self.bind(
            lifecycle, epoch_runtime, plugin_id=plugin_id, policy_revision=policy_revision,
        ).read_acceptance(check_live=True)


    def publish_accepted_source(
        self,
        lifecycle: _LayoutT,
        epoch_runtime: PackageProductPosixFencedRuntimeOwner,
        *,
        plugin_id: str,
        policy_revision: str,
        catalog: type[_LegacyLocalSourceCatalog[LegacyRecordT, LegacyCandidateT, _LocalReceiptT]],
    ) -> LegacyRecordT:
        """Bind the exact accepted Wheel using this review and epoch authority."""
        return catalog.publish_reviewed_source(
            plugin_id=plugin_id,
            acceptance_reader=lambda selected: self.reopen_acceptance(
                lifecycle, epoch_runtime, plugin_id=selected, policy_revision=policy_revision,
            ),
            reacquire=partial(self.reviews.reacquire, lifecycle, epoch_runtime, plugin_id=plugin_id),
            epoch_runtime=epoch_runtime,
            resolve_epoch=partial(self.resolve_epoch, lifecycle),
            read_scope_id=lambda: lifecycle.scope_id,
            policy_revision=policy_revision,
        )


@dataclass(frozen=True)
class _LocalAcceptanceProtocol(Generic[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]):
    policy: LegacyLocalAcceptance[_LayoutT, _ApprovedLocalReviewT, _LocalReceiptT]
    epoch_runtime: PackageProductPosixFencedRuntimeOwner
    layout: _LayoutT
    plugin_id: str
    policy_revision: str

    def _review_live(self) -> _ApprovedLocalReviewT:
        return self.policy.reviews.read_live(
            self.layout,
            self.epoch_runtime,
            plugin_id=self.plugin_id,
            policy_revision=self.policy_revision,
        )

    def accept_review(
        self, accepted_review_id: str, resource_kind: _LegacyResourceKind
    ) -> _LocalReceiptT:
        review = self._review_live()
        if accepted_review_id != review.review_id:
            raise self.policy.error_type(f"{self.policy.label} review ID changed")
        self._require_epoch()
        proposed = self.policy.record_type.create(review, resource_kind=resource_kind)

        epoch_runtime = self.epoch_runtime
        state_root = epoch_runtime.prepare_product_state_root()
        path = self._path(state_root, review.plugin_id)
        with self._bound_receipt(path) as target:
            assert target is not None
            target.acquire_lock(exclusive=True, suffix=".lock")
            epoch_runtime.assert_current()
            raw = read_optional_bytes(target, max_bytes=_ACCEPTANCE_READ_MAX_BYTES)
            if raw is not None:
                records = self._decode(raw, path)
                if len(records) != 1 or records[0] != proposed:
                    raise self.policy.error_type(
                        f"{self.policy.label} acceptance conflicts with prior review"
                    )
            else:
                desired = target.sibling("desired-state.jsonl")
                desired.acquire_lock(exclusive=True, suffix=".lock")
                self._require_unseen_installation(
                    desired, state_root / "desired-state.jsonl", review
                )
                self._require_live_resource_kind(resource_kind)
                if self._review_live() != review:
                    raise self.policy.error_type(
                        f"{self.policy.label} review changed before acceptance"
                    )
                payload = _encode_acceptance_record(
                    proposed, self.policy.record_type._record_codec()
                )
                target.atomic_write(payload, exclusive=True)
                epoch_runtime.assert_current()
        return proposed

    def _require_live_resource_kind(self, resource_kind: _LegacyResourceKind) -> None:
        from loushang.harness.plugin_authoring.resource_item import (
            _inspect_legacy_local_data_wheel,
        )

        _, _, wheel = self.policy.reviews.reacquire(
            self.layout, self.epoch_runtime, plugin_id=self.plugin_id
        )
        try:
            inspected_kind, _ = _inspect_legacy_local_data_wheel(wheel)
        except (OSError, ValueError) as exc:
            raise self.policy.error_type(f"{self.policy.label} Resource type is unsupported") from exc
        if inspected_kind != resource_kind:
            raise self.policy.error_type(f"{self.policy.label} Resource type differs from accepted route")

    def read_acceptance(self, *, check_live: bool = False) -> _LocalReceiptT | None:
        plugin_id = self.plugin_id
        if not isinstance(plugin_id, str) or not plugin_id:
            raise ValueError(f"{self.policy.label} Plugin identity is required")
        self._require_epoch()
        epoch_runtime = self.epoch_runtime
        state_root = epoch_runtime.control_root / "product-state"
        path = self._path(state_root, plugin_id)
        with self._bound_receipt(path, missing_root_ok=True) as target:
            raw = (
                None if target is None
                else read_optional_bytes(target, max_bytes=_ACCEPTANCE_READ_MAX_BYTES)
            )
        if raw is None:
            epoch_runtime.assert_current()
            return None
        records = self._decode(raw, path)
        if len(records) != 1:
            raise self.policy.error_type(f"{self.policy.label} acceptance has multiple records")
        record = records[0]
        self.policy.reviews.require_frozen(
            self.layout,
            epoch_runtime,
            record.review,
            plugin_id=plugin_id,
            error_type=self.policy.error_type,
            label=self.policy.label,
            policy_revision=self.policy_revision,
        )
        epoch_runtime.assert_current()
        if check_live:
            if record != self.policy.record_type.create(
                self._review_live(), resource_kind=record.resource_kind
            ):
                raise self.policy.error_type(
                    f"{self.policy.label} acceptance conflicts with current review"
                )
            epoch_runtime.assert_current()
        return record

    def _bound_receipt(
        self, path: Path, *, missing_root_ok: bool = False
    ) -> AbstractContextManager[RootedFile | None]:
        return _bind_legacy_posix_receipt(
            path,
            error_type=self.policy.error_type,
            directory_label=f"{self.policy.label} Product state directory",
            missing_root_ok=missing_root_ok,
            recheck_root=True,
        )

    def _require_epoch(self) -> None:
        if not matches_epoch_layout(self.epoch_runtime, self.policy.resolve_epoch(self.layout)):
            raise self.policy.error_type(f"{self.policy.label} Product epoch changed")

    def _decode(self, raw: bytes, path: Path) -> tuple[_LocalReceiptT, ...]:
        return _decode_acceptance_records(
            raw.decode("utf-8"), path, self.policy.record_type._record_codec()
        )

    def _require_unseen_installation(
        self,
        desired: RootedFile,
        path: Path,
        review: _ApprovedLocalReviewT,
    ) -> None:
        raw = read_optional_bytes(desired, max_bytes=_ACCEPTANCE_DESIRED_MAX_BYTES)
        if raw is None:
            return
        snapshot = _decode_acceptance_desired(
            raw, path, self.policy.error_type, "Product Desired State is incomplete"
        )
        key = PluginInstallationKeyV1.workspace(self.policy.product_id, review.scope_id, review.plugin_id)
        if any(item.installation_key == key for item in snapshot.installations):
            raise self.policy.error_type(
                f"{self.policy.label} Installation already has Product Desired history"
            )

    @staticmethod
    def _path(state_root: Path, plugin_id: str) -> Path:
        name_digest = sha256(plugin_id.encode()).hexdigest()[:24]
        return state_root / f"legacy-local-acceptance-{name_digest}.jsonl"


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._legacy_local_migration"
)
