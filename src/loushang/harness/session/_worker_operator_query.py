"""One selected Worker query inside the existing Product Session lifetime.

Original Worker, Hosting, C5, Graph and Product owners retain their authority.
This fixed program holds only the original local resources and error domain;
it adds no controller, registry, journal, retry task or phase dispatcher.
"""

from __future__ import annotations

import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, Protocol, TypeVar

from loushang.harness.package_product._worker_product_authority import (
    _issue_selected_worker_receipt,
    _IssuingWorkerReceiptOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeRequestV1,
)
from loushang.harness.transcript.product_session import ProductTranscriptSession
from loushang.harness.worker._native_profile_bridge import (
    ProductWorkerNativeProfilePort,
)
from loushang.harness.worker._ordinary_prepare import (
    _ActivationInputs,
    _admitted_worker_coordinator,
    _begin_posix_worker_effect,
    _Gate,
    _PosixSource,
    _publish_native_worker_activation,
    _release_posix_worker_host,
)
from loushang.harness.worker.contracts import (
    ManagedWorkerLaunchRequestV1,
    WorkerOperationError,
)
from loushang.harness.worker.facet_proxy import _WorkerSymbolFacetConsumer
from loushang.harness.worker.gated_start import bind_worker_gated_start_release
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationReceiptV1,
)
from loushang.harness.worker.supervisor import WorkerSupervisor

from ._worker_provider import (
    WorkerSessionInputPreparation,
    _admit_worker_query_adapter,
    _selected_query_worker_binding,
    _SelectedWorkerManifestOwner,
)

if TYPE_CHECKING:
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PosixLocalWheelProductSessionOwner,
    )

    from .agent_product import AgentProductSession
    from .product_composition_assembly import OrdinaryWorkerSessionPreparation

_PayloadT = TypeVar("_PayloadT")
_NativeT = TypeVar("_NativeT")
_TranscriptT = TypeVar("_TranscriptT", bound=ProductTranscriptSession[Any, Any])


class CodingWorkerOperatorQueryError(WorkerOperationError):
    pass


class _OperatorLaunchSource(
    _ActivationInputs,
    _IssuingWorkerReceiptOwner,
    _PosixSource[_PayloadT],
    _SelectedWorkerManifestOwner,
    Protocol[_PayloadT, _NativeT],
):
    def current_native_launch_material(
        self, receipt: ProductWorkerActivationReceiptV1
    ) -> _NativeT: ...
    def _worker_profile_from_material(
        self,
        receipt: ProductWorkerActivationReceiptV1,
        native: _NativeT,
        request: ManagedWorkerLaunchRequestV1,
        gate: _Gate,
    ) -> ProductWorkerNativeProfilePort: ...


@dataclass(frozen=True, slots=True)
class SelectedWorkerOperatorQuery(Generic[_TranscriptT, _PayloadT, _NativeT]):
    """Keep the explicit query's original admission and cleanup in one operation."""

    transcript_type: type[_TranscriptT]
    open_receipt_owner: Callable[..., _OperatorLaunchSource[_PayloadT, _NativeT]]
    session_inputs: WorkerSessionInputPreparation
    consumer_type: type[_WorkerSymbolFacetConsumer]
    clock: Callable[[], int] = lambda: int(time.time())
    eligibility_duration: int = 300
    admission_duration: int = 180
    failure: Callable[[str], RuntimeError] = CodingWorkerOperatorQueryError
    error_prefix: str = "coding_worker_query"
    invalid_product: str = "Coding Worker query requires a POSIX Product owner"
    correlation_id: str = "coding-product-worker-query"
    cleanup_note: str = "Coding Worker query C5 cleanup also failed: "

    async def query(
        self,
        *,
        product: PosixLocalWheelProductSessionOwner,
        workspace: Path,
        plugin_id: str,
        session_file: Path,
        symbol: str,
    ) -> str:
        """Consume one bounded query from an installed Worker and settle its attempt."""

        from loushang.harness.package_product.product_local_wheel_runtime import (
            PosixLocalWheelProductSessionOwner,
        )
        if not isinstance(product, PosixLocalWheelProductSessionOwner):
            raise TypeError(self.invalid_product)
        consumer_type = self.consumer_type
        failure = self.failure
        error_prefix = self.error_prefix
        try:
            symbol = consumer_type._query_profile.validate_symbol(symbol)
        except ValueError as exc:
            raise failure(error_prefix + "_symbol_invalid") from exc
        if session_file.is_symlink() or not session_file.is_file():
            raise failure(error_prefix + "_session_unavailable")
        session_file = session_file.resolve(strict=True)
        manager = await self.transcript_type.load(session_file)
        query_error: BaseException | None = None
        try:
            return await self._query_transcript(product, workspace, plugin_id, session_file, symbol, manager)
        except BaseException as error:
            query_error = error
            raise
        finally:
            if not manager.runtime_disposed:
                try:
                    await manager.dispose_runtime_profile()
                except BaseException as cleanup_error:
                    if query_error is None:
                        raise
                    query_error.add_note(
                        "Worker query Transcript cleanup also failed: " + type(cleanup_error).__name__
                    )

    async def _query_transcript(
        self, product: PosixLocalWheelProductSessionOwner, workspace: Path,
        plugin_id: str, session_file: Path, symbol: str, manager: _TranscriptT,
    ) -> str:
        from loushang.harness.worker.hosting_adapter import (
            HostingManagedWorkerSessionAdapter,
        )
        from loushang.hosting.runtime import create_child_session_host

        from .agent_product import (
            _create_query_only_session,
            capture_worker_symbol_consumer,
        )

        session_inputs = self.session_inputs
        consumer_type = self.consumer_type
        failure = self.failure
        error_prefix = self.error_prefix
        composition = session_inputs.worker_composition
        product_id = composition.product_id
        session_id = manager.get_header().conversation_id
        runtime = product.factory_for_session(
            session_id=session_id,
            cwd=workspace,
            runtime_id="worker-query-" + secrets.token_hex(16),
        ).create(
            PackageProductRuntimeRequestV1(
                product_id=product_id,
                session_id=session_id,
                cwd=str(workspace),
            )
        )
        settle_effect: Callable[[], None] | None = None
        query_error: BaseException | None = None
        try:
            runtime.activate()
            source, receipt = _issue_selected_worker_receipt(
                self.open_receipt_owner,
                product_owner=product,
                runtime=runtime,
                plugin_id=plugin_id,
                session_dir=session_file.parent,
                session_manager=manager,
                active_session=False,
            )
            if receipt is None:
                raise failure(error_prefix + "_not_selected")
            attempt_id = secrets.token_hex(16)
            with source._materialize_worker_payload(receipt, attempt_id) as payload:
                journal = source._open_worker_supervisor_journal()
                probe = source._bind_worker_launch_request(
                    receipt, payload, supervisor_epoch=1
                )
                next_epoch = journal.next_supervisor_epoch(probe.identity)
                request = (
                    probe
                    if next_epoch == 1
                    else source._bind_worker_launch_request(
                        receipt, payload, supervisor_epoch=next_epoch
                    )
                )
                native = source.current_native_launch_material(receipt)
                gate = source._worker_start_gate(receipt, request, attempt_id)
                profile = None
                host = None
                supervisor: WorkerSupervisor | None = None
                session: AgentProductSession | None = None
                try:
                    profile = source._worker_profile_from_material(
                        receipt, native, request, gate
                    )
                    host = create_child_session_host(
                        max_sessions=1, enable_posix_static_capture=True
                    )
                    active_supervisor = supervisor = WorkerSupervisor(
                        identity=request.identity,
                        journal=journal,
                        protocol=request.runtime.protocol,
                        protocol_version=request.runtime.protocol_version,
                    )
                    adapter = HostingManagedWorkerSessionAdapter(
                        hosting=host,
                        preparation=profile,
                        start_gate=bind_worker_gated_start_release(gate),
                    )
                    cleanup_evidence = source._worker_evidence(receipt)
                    coordinator = _admitted_worker_coordinator(
                        source, cleanup_evidence, receipt, failure,
                        refusal_code=error_prefix + "_c5_admission_refused",
                    )
                    with _begin_posix_worker_effect(
                        coordinator, cleanup_evidence, receipt, request.identity, profile,
                    ) as settlement:
                        settle_effect = settlement
                    await active_supervisor.start_session(
                        session_port=adapter,
                        launch_request=request,
                        correlation_id=self.correlation_id,
                    )
                    owner = composition.make_provider_owner()
                    authority = session_inputs.bind_authority(
                        receipt_owner=source,
                        receipt=receipt,
                        request=request,
                        binding=_selected_query_worker_binding(
                            request.identity, receipt, owner
                        ),
                        provider_owner=owner,
                    )
                    capability, admitted = await _admit_worker_query_adapter(
                        supervisor=active_supervisor,
                        authority=authority,
                        capability_id=composition.worker_definition.capability_id,
                        facet_id=session_inputs.facet_id,
                        failure=failure,
                        descriptor_mismatch=error_prefix + "_contract_mismatch",
                    )

                    async def release_attempt() -> None:
                        if active_supervisor.status.state == "healthy":
                            await active_supervisor.shutdown()

                    resolved, evaluated_at = composition.resolve_provider(
                        owner=owner,
                        receipt_owner=source,
                        receipt=receipt,
                        plugin_id=plugin_id,
                        clock=self.clock,
                        eligibility_duration=self.eligibility_duration,
                        admission_duration=self.admission_duration,
                    )
                    inputs = session_inputs.prepare(
                        resolved_providers=resolved,
                        provider_owner=owner,
                        receipt_owner=source,
                        receipt=receipt,
                        capability_authority=authority,
                        adapter=capability,
                        worker_admission=admitted,
                        evaluated_at=evaluated_at,
                        clock=self.clock,
                        release_attempt=release_attempt,
                    )
                    session = _create_query_only_session(
                        manager, inputs, product_id=product_id,
                        failure=failure, error_prefix=error_prefix,
                    )
                    await session.prepare_model_call_runtime()
                    _publish_native_worker_activation(
                        coordinator, receipt, request.identity, profile
                    )
                    consumer = capture_worker_symbol_consumer(session, consumer_type)
                    result = await consumer.query(symbol=symbol)
                    if (
                        source._worker_activation_authority.current_witness(receipt)
                        != receipt.authority_witness
                    ):
                        raise failure(error_prefix + "_receipt_stale")
                    return result
                finally:
                    await _release_posix_worker_host(
                        supervisor, host.close if host is not None else None,
                        failure_code=error_prefix + "_failed",
                        dispose_session=session.dispose if session is not None else None,
                        close_gate=gate.close,
                        close_profile=profile.close if profile is not None else None,
                    )
        except BaseException as error:
            query_error = error
            raise
        finally:
            try:
                try:
                    if settle_effect is not None:
                        settle_effect()
                except BaseException as cleanup_error:
                    if query_error is None:
                        raise
                    query_error.add_note(self.cleanup_note + type(cleanup_error).__name__)
            finally:
                runtime.dispose_runtime()


def bind_coding_worker_operator_query(
    *,
    ordinary: OrdinaryWorkerSessionPreparation[Any],
    consumer_type: type[_WorkerSymbolFacetConsumer],
) -> SelectedWorkerOperatorQuery[ProductTranscriptSession[Any, Any], Any, Any]:
    """Use the ordinary Session's exact POSIX receipt owner for detached queries."""
    receipt_owner_type = ordinary.posix.receipt_owner_type
    return SelectedWorkerOperatorQuery(
        transcript_type=ordinary.transcript_type,
        open_receipt_owner=lambda **inputs: receipt_owner_type._open_product_selected(**inputs),
        session_inputs=ordinary.session_inputs,
        consumer_type=consumer_type,
    )
