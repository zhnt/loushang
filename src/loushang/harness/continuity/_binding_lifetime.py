"""Bound Continuity composition and failed construction cleanup lifetimes.

One existing binding owns shutdown flags and retry state; these methods add no
second manager, task registry, profile selection or publication authority.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable, Iterable, Mapping
from contextlib import ExitStack, suppress
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import ClassVar, Generic, Literal, NoReturn, Protocol, Self, TypeVar

from loushang.harness.capabilities.owner_component_host import (
    CapabilityOwnerComponentHost,
)
from loushang.harness.diagnostics.service import DiagnosticsService
from loushang.harness.runtime import (
    RuntimeCapabilityImplementation,
    RuntimeProfileBinder,
    RuntimeProfileBinding,
    RuntimeProfileLayer,
    RuntimeProfileLayerGrant,
    await_owned_task,
)

from .composition import (
    ExperienceComposition,
    _bind_base_continuity_profile,
    canonical_session_directory,
)
from .hub import ContinuityHub, build_continuity_hub
from .import_provider import ContinuityActivationBridge
from .mutation import ContinuityDeletionRecoveryAuthority
from .plugin_runtime import (
    ContinuityPluginGeneration,
    ContinuityPluginGenerationAuthority,
    ContinuityPluginInstanceFamilyAuthority,
    ContinuityPluginLifecycleError,
    ContinuityPluginPendingCleanup,
    ContinuityPluginPublication,
    ResolvedContinuityPluginSelection,
    construct_continuity_plugin_generation,
    publish_continuity_plugin_generation,
    publish_continuity_plugin_generation_with_mutations,
)
from .provider import ContinuityProvider
from .types import ExperienceDescriptor

_STABLE_BOOTSTRAP_CODE = re.compile(r"^[a-z][a-z0-9_]{0,95}$")
_ConfiguredCompositionT = TypeVar(
    "_ConfiguredCompositionT", bound="_ContinuityCompositionLifetime"
)


def configured_continuity_request_fingerprint(
    sources: tuple[str, ...],
    *,
    disabled_plugins: frozenset[str],
    cwd: str | Path,
    all_sessions: bool,
    policy_revision: str,
    digest_domain: bytes,
) -> str:
    """Seal the ordered Sources and enabled scope of a Continuity binding."""
    workspace = Path(cwd).expanduser().resolve(strict=False)
    digest = sha256(digest_domain)

    def update_value(label: str, value: str) -> None:
        label_bytes = label.encode("ascii")
        encoded = value.encode("utf-8", errors="surrogatepass")
        digest.update(len(label_bytes).to_bytes(4, "big"))
        digest.update(label_bytes)
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)

    update_value("policyRevision", policy_revision)
    update_value("workspace", str(workspace))
    update_value("listingScope", "all" if all_sessions else "workspace")
    update_value("sourceCount", str(len(sources)))
    for source in sources:
        update_value("source", source)
    ordered_disabled = tuple(sorted(disabled_plugins))
    update_value("disabledPluginCount", str(len(ordered_disabled)))
    for plugin_id in ordered_disabled:
        update_value("disabledPlugin", plugin_id)
    return digest.hexdigest()


class _ContinuityBootstrapError(RuntimeError):
    _product_label: ClassVar[str]

    def __init__(self, *, code: str, retryable: bool = True) -> None:
        super().__init__(f"{self._product_label} Continuity bootstrap failed ({code}).")
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class _ContinuityBootstrapStatus:
    """Publish and recover a Product's diagnostic projection for startup."""

    __slots__ = ()

    _public_error: ClassVar[type[_ContinuityBootstrapError]]
    _already_bound_code: ClassVar[str]
    _status_attribute: ClassVar[str]
    _last_ready_attribute: ClassVar[str]
    _product_label: ClassVar[str]
    _ready_code: ClassVar[str]
    _failure_code: ClassVar[str]
    state: Literal["idle", "ready", "failed"]
    code: str
    configured_source_count: int = 0
    plugin_count: int = 0
    provider_count: int = 0
    recovered_deletion_count: int = 0
    retryable: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "state": self.state,
            "code": self.code,
            "configuredSourceCount": self.configured_source_count,
            "pluginCount": self.plugin_count,
            "providerCount": self.provider_count,
            "recoveredDeletionCount": self.recovered_deletion_count,
            "retryable": self.retryable,
        }

    @classmethod
    def _current_status(cls, runtime: object) -> Self | None:
        status = getattr(runtime, cls._status_attribute, None)
        return status if isinstance(status, cls) else None

    @classmethod
    def _previous_ready_status(cls, runtime: object) -> Self | None:
        status = getattr(runtime, cls._last_ready_attribute, None)
        if isinstance(status, cls):
            return status
        current = cls._current_status(runtime)
        return current if current is not None and current.state == "ready" else None

    @classmethod
    def _record_ready_status(
        cls,
        runtime: object,
        diagnostics: DiagnosticsService | None,
        plugin_count: int,
        provider_count: int,
        recovered_deletion_count: int,
        *,
        configured_source_count: int,
    ) -> None:
        cls(
            state="ready",
            code=cls._ready_code,
            configured_source_count=configured_source_count,
            plugin_count=plugin_count,
            provider_count=provider_count,
            recovered_deletion_count=recovered_deletion_count,
        )._publish(runtime, diagnostics)

    @classmethod
    def _restore_ready_status(
        cls, runtime: object, diagnostics: DiagnosticsService | None
    ) -> None:
        status = cls._previous_ready_status(runtime)
        if status is not None:
            cls._record_ready_status(
                runtime,
                diagnostics,
                configured_source_count=status.configured_source_count,
                plugin_count=status.plugin_count,
                provider_count=status.provider_count,
                recovered_deletion_count=status.recovered_deletion_count,
            )

    @classmethod
    def _finish_configured_startup(
        cls,
        runtime: object,
        diagnostics: DiagnosticsService | None,
        *,
        lease: ExitStack,
        existing: _ConfiguredCompositionT | None,
        bind_base: Callable[[], _ConfiguredCompositionT],
        request_fingerprint: str,
        has_sources: bool,
        cwd: str | Path,
        all_sessions: bool,
        record_ready: Callable[[int, int, int], None],
    ) -> _ConfiguredCompositionT:
        """Complete a base binding or reuse a compatible published composition."""
        if existing is None:
            composition = bind_base()
            composition.configured_request_fingerprint = request_fingerprint
            record_ready(0, 0, 0)
        else:
            composition = existing
            if existing.admit_configured_reentry(
                request_fingerprint, has_sources=has_sources, cwd=cwd,
                all_sessions=all_sessions,
                conflict=lambda: cls._public_error(code=cls._already_bound_code, retryable=False),
            ):
                cls._restore_ready_status(runtime, diagnostics)
            else:
                record_ready(0, 0, 0)
        lease.close()
        return composition

    @classmethod
    def _raise_bootstrap_failure(
        cls,
        runtime: object,
        diagnostics: DiagnosticsService | None,
        error: BaseException,
        *,
        configured_source_count: int,
        public_error: type[Exception] | None = None,
        make_error: Callable[[str], Exception] | None = None,
        startup_lease: ExitStack | None = None,
        preserve_ready_code: str | None = None,
    ) -> NoReturn:
        if startup_lease is not None:
            startup_lease.close()
        if (
            preserve_ready_code is not None
            and isinstance(error, cls._public_error if public_error is None else public_error)
            and getattr(error, "code") == preserve_ready_code
        ):
            raise error
        if not isinstance(error, Exception):
            raise error
        code = getattr(error, "code", None)
        if not isinstance(code, str) or not _STABLE_BOOTSTRAP_CODE.fullmatch(code):
            code = cls._failure_code
        product_error = isinstance(error, cls._public_error if public_error is None else public_error)
        cls(
            state="failed",
            code=code,
            configured_source_count=configured_source_count,
            retryable=getattr(error, "retryable") if product_error else True,
        )._publish(runtime, diagnostics)
        if product_error:
            raise error
        if make_error is not None:
            raise make_error(code) from None
        raise cls._public_error(code=code) from None

    def _publish(self, runtime: object, diagnostics: DiagnosticsService | None) -> None:
        ready = self.state == "ready"
        with suppress(AttributeError, TypeError):
            setattr(runtime, self._status_attribute, self)
            if ready:
                setattr(runtime, self._last_ready_attribute, self)
        capture = getattr(diagnostics, "capture_failure", None)
        if callable(capture):
            with suppress(Exception):
                capture(
                    code=self.code,
                    error=(
                        f"{self._product_label} Continuity composition is ready."
                        if ready
                        else f"{self._product_label} Continuity bootstrap failed ({self.code})."
                    ),
                    phase="startup",
                    source="bootstrap",
                    **({"level": "info"} if ready else {}),
                    details=self.to_dict(),
                )


@dataclass(init=False, repr=False, eq=False)
class _ContinuityCompositionLifetime:
    binding: RuntimeProfileBinding
    binder: RuntimeProfileBinder
    hub: ContinuityHub
    plugin_publication: ContinuityPluginPublication | None = None
    owned_cleanup: Callable[[], None] | None = None
    runtime_owned: bool = False
    binding_cwd: str | None = None
    all_sessions: bool = False
    configured_request_fingerprint: str | None = None
    _core_shutdown: bool = False
    _owned_cleanup_complete: bool = False
    _shutdown: bool = False

    def admit_configured_reentry(
        self,
        request_fingerprint: str,
        *,
        has_sources: bool,
        cwd: str | Path,
        all_sessions: bool,
        conflict: Callable[[], Exception],
    ) -> bool:
        """Reuse the exact binding, or pin a previously unconfigured base Hub."""
        if self.configured_request_fingerprint == request_fingerprint:
            return True
        if (
            not has_sources
            and self.plugin_publication is None
            and self.configured_request_fingerprint is None
            and self.binding_cwd == canonical_session_directory(cwd)
            and self.all_sessions == all_sessions
        ):
            self.configured_request_fingerprint = request_fingerprint
            return False
        raise conflict()

    async def dispose(self) -> None:
        """Release a caller view; the process-scoped runtime remains bound."""

        if not self.runtime_owned:
            await self.shutdown()

    async def shutdown(self) -> None:
        """Close the authority, then dispose the process-scoped binding.

        Close-then-record: shutdown completion is recorded only after the hub
        has staled references, aborted outstanding activation leases, joined
        in-flight operations, and the binding has been disposed.  A failed or
        cancelled close leaves the composition unrecorded and retryable.
        """

        if self._shutdown:
            return
        if not self._core_shutdown:
            if self.plugin_publication is None:
                await self.hub.close()
            else:
                await self.plugin_publication.shutdown()
            await self.binder.dispose(self.binding)
            self._core_shutdown = True
        if not self._owned_cleanup_complete:
            if self.owned_cleanup is not None:
                self.owned_cleanup()
            self._owned_cleanup_complete = True
        self._shutdown = True


@dataclass
class _ContinuityBindingReservationLifetime:
    _base_cleanup_code: ClassVar[str]
    binder: RuntimeProfileBinder | None = None
    binding: RuntimeProfileBinding | None = None
    generation: ContinuityPluginGeneration | None = None
    construction_cleanup: ContinuityPluginPendingCleanup | None = None
    generation_authority: ContinuityPluginGenerationAuthority | None = None

    async def retry_cleanup(self) -> tuple[str, ...]:
        codes: list[str] = []
        construction_cleanup = self.construction_cleanup
        if construction_cleanup is not None:
            try:
                await construction_cleanup.retry()
            except BaseException:
                codes.append("continuity_provider_construction_cleanup_retryable")
            else:
                self.construction_cleanup = None
        generation = self.generation
        if generation is not None:
            try:
                await generation.dispose()
            except BaseException:
                codes.append("continuity_provider_generation_cleanup_retryable")
            else:
                self.generation = None
        if self.binder is not None and self.binding is not None:
            try:
                await self.binder.dispose(self.binding)
            except BaseException:
                codes.append(self._base_cleanup_code)
            else:
                self.binder = None
                self.binding = None
        return tuple(codes)


_CompositionT = TypeVar("_CompositionT", bound=_ContinuityCompositionLifetime)
_CompositionCo = TypeVar("_CompositionCo", bound=_ContinuityCompositionLifetime, covariant=True)


class _CompositionFactory(Protocol[_CompositionCo]):
    def __call__(
        self,
        *,
        binding: RuntimeProfileBinding,
        binder: RuntimeProfileBinder,
        hub: ContinuityHub,
        binding_cwd: str | None,
        all_sessions: bool,
        plugin_publication: ContinuityPluginPublication | None = None,
        owned_cleanup: Callable[[], None] | None = None,
    ) -> _CompositionCo: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class ContinuityBindingProfile(Generic[_CompositionT]):
    """Bind one Product's base or installed Continuity to its runtime slot."""

    product_id: str
    implementation: str
    implementation_version: int
    describe_experience: Callable[[], ExperienceDescriptor]
    create_provider: Callable[[object | None, str | Path | None, bool], ContinuityProvider]
    binding_attribute: str
    composition_type: type[_CompositionT]
    create_composition: _CompositionFactory[_CompositionT]
    reservation_type: type[_ContinuityBindingReservationLifetime]
    label: str
    cleanup_error_code: str
    direct_extension_error: str | None = None

    def _require_layers(self, layers: tuple[RuntimeProfileLayer, ...]) -> None:
        if self.direct_extension_error is not None and any(layer.source == "extension" for layer in layers):
            raise ValueError(self.direct_extension_error)

    def _compose_base(
        self, runtime: object, *,
        cwd: str | Path | None,
        all_sessions: bool,
        layers: tuple[RuntimeProfileLayer, ...],
        grants: tuple[RuntimeProfileLayerGrant, ...],
        implementations: tuple[RuntimeCapabilityImplementation, ...],
    ) -> tuple[RuntimeProfileBinder, RuntimeProfileBinding, ExperienceComposition]:
        return _bind_base_continuity_profile(
            product_id=self.product_id, context=runtime,
            implementation=self.implementation, implementation_version=self.implementation_version,
            create_provider=lambda context: self.create_provider(context, cwd, all_sessions),
            describe_experience=self.describe_experience,
            layers=layers, grants=grants, implementations=implementations,
        )

    def get(self, runtime: object) -> _CompositionT | None:
        composition = getattr(runtime, self.binding_attribute, None)
        return composition if isinstance(composition, self.composition_type) else None

    def bind_base(
        self, runtime: object, *,
        cwd: str | Path | None,
        all_sessions: bool,
        layers: Iterable[RuntimeProfileLayer],
        grants: Iterable[RuntimeProfileLayerGrant],
        implementations: Iterable[RuntimeCapabilityImplementation],
    ) -> _CompositionT:
        layer_values, grant_values, implementation_values = (
            tuple(layers), tuple(grants), tuple(implementations),
        )
        self._require_layers(layer_values)
        existing = getattr(runtime, self.binding_attribute, None)
        if isinstance(existing, self.composition_type):
            if layer_values or grant_values or implementation_values:
                raise RuntimeError(f"{self.label} is already sealed for this Product runtime")
            return existing
        if existing is not None:
            raise RuntimeError(f"{self.label} binding or cleanup is already pending")

        binder, binding, base = self._compose_base(
            runtime, cwd=cwd, all_sessions=all_sessions, layers=layer_values,
            grants=grant_values, implementations=implementation_values,
        )
        composition = self.create_composition(
            binding=binding, binder=binder, hub=build_continuity_hub(base),
            binding_cwd=canonical_session_directory(cwd), all_sessions=all_sessions,
        )
        try:
            setattr(runtime, self.binding_attribute, composition)
        except (AttributeError, TypeError):
            pass
        else:
            composition.runtime_owned = True
        return composition

    async def bind_plugins(
        self, runtime: object, *,
        runtime_id: str,
        resolved_plugins: ResolvedContinuityPluginSelection,
        component_host: CapabilityOwnerComponentHost,
        activation_decision_ids: Mapping[str, str],
        instance_family_authority: ContinuityPluginInstanceFamilyAuthority,
        deletion_authority: ContinuityDeletionRecoveryAuthority | None,
        create_activation_bridge: Callable[[], ContinuityActivationBridge],
        owned_cleanup: Callable[[], None] | None,
        cwd: str | Path | None,
        all_sessions: bool,
        layers: Iterable[RuntimeProfileLayer],
        grants: Iterable[RuntimeProfileLayerGrant],
        implementations: Iterable[RuntimeCapabilityImplementation],
    ) -> _CompositionT:
        if getattr(runtime, self.binding_attribute, None) is not None:
            raise RuntimeError(f"{self.label} is already sealed for this Product runtime")
        layer_values = tuple(layers)
        self._require_layers(layer_values)
        generation_authority = ContinuityPluginGenerationAuthority(product_id=self.product_id, runtime_id=runtime_id)
        reservation = self.reservation_type(generation_authority=generation_authority)
        try:
            setattr(runtime, self.binding_attribute, reservation)
        except (AttributeError, TypeError) as exc:
            raise RuntimeError(
                "Plugin continuity runtime must retain its sealed binding"
            ) from exc
        try:
            binder, binding, base = self._compose_base(
                runtime, cwd=cwd, all_sessions=all_sessions, layers=layer_values,
                grants=tuple(grants), implementations=tuple(implementations),
            )
            reservation.binder = binder
            reservation.binding = binding
            generation = await construct_continuity_plugin_generation(
                resolved_plugins,
                component_host=component_host,
                activation_decision_ids=activation_decision_ids,
                instance_family_authority=instance_family_authority,
                generation_authority=generation_authority,
            )
            reservation.generation = generation
            activation_bridge = create_activation_bridge()
            if deletion_authority is None:
                publication = publish_continuity_plugin_generation(
                    base,
                    generation,
                    activation_bridge=activation_bridge,
                )
            else:
                publication = await publish_continuity_plugin_generation_with_mutations(
                    base,
                    generation,
                    activation_bridge=activation_bridge,
                    deletion_authority=deletion_authority,
                )
        except BaseException as error:
            if (
                isinstance(error, ContinuityPluginLifecycleError)
                and error.pending_cleanup is not None
            ):
                reservation.construction_cleanup = error.pending_cleanup
            codes = await retry_bound_continuity_reservation(
                runtime,
                reservation,
                binding_attribute=self.binding_attribute,
            )
            if codes:
                raise _cleanup_error(
                    f"{self.label} binding cleanup remains retryable.", self.cleanup_error_code, codes
                ) from error
            raise

        composition = self.create_composition(
            binding=binding, binder=binder, hub=publication.hub,
            plugin_publication=publication, owned_cleanup=owned_cleanup,
            binding_cwd=canonical_session_directory(cwd), all_sessions=all_sessions,
        )
        if getattr(runtime, self.binding_attribute, None) is not reservation:
            raise RuntimeError(f"{self.label} binding reservation was replaced")
        setattr(runtime, self.binding_attribute, composition)
        composition.runtime_owned = True
        return composition

    async def shutdown(self, runtime: object) -> None:
        composition = getattr(runtime, self.binding_attribute, None)
        if isinstance(composition, self.reservation_type):
            codes = await retry_bound_continuity_reservation(
                runtime,
                composition,
                binding_attribute=self.binding_attribute,
            )
            if codes:
                raise _cleanup_error(
                    f"{self.label} binding cleanup remains retryable.", self.cleanup_error_code, codes
                )
            return
        if not isinstance(composition, self.composition_type):
            return
        shutdown_task = asyncio.create_task(composition.shutdown())
        try:
            await await_owned_task(shutdown_task)
        except asyncio.CancelledError:
            if shutdown_task.done() and not shutdown_task.cancelled():
                try:
                    shutdown_task.result()
                except BaseException:
                    pass
                else:
                    delete_runtime_binding_if(
                        runtime, composition, binding_attribute=self.binding_attribute
                    )
            raise
        delete_runtime_binding_if(runtime, composition, binding_attribute=self.binding_attribute)


def _cleanup_error(
    message: str,
    code: str,
    cleanup_codes: tuple[str, ...],
) -> ContinuityPluginLifecycleError:
    error = ContinuityPluginLifecycleError(message, code=code)
    for cleanup_code in cleanup_codes:
        error.add_note(cleanup_code)
    return error


async def retry_bound_continuity_reservation(
    runtime: object,
    reservation: _ContinuityBindingReservationLifetime,
    *,
    binding_attribute: str,
) -> tuple[str, ...]:
    cleanup_task = asyncio.create_task(reservation.retry_cleanup())
    try:
        codes = await await_owned_task(cleanup_task)
    except asyncio.CancelledError:
        if cleanup_task.done() and not cleanup_task.cancelled():
            try:
                codes = cleanup_task.result()
            except BaseException:
                pass
            else:
                if not codes:
                    delete_runtime_binding_if(
                        runtime, reservation, binding_attribute=binding_attribute
                    )
        raise
    if not codes:
        delete_runtime_binding_if(
            runtime, reservation, binding_attribute=binding_attribute
        )
    return codes


def delete_runtime_binding_if(
    runtime: object, expected: object, *, binding_attribute: str
) -> None:
    if getattr(runtime, binding_attribute, None) is not expected:
        return
    with suppress(AttributeError):
        delattr(runtime, binding_attribute)
