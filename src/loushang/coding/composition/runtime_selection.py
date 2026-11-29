"""Recheck pinned Session authorities and observe current composition evidence."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.harness.package_product._selected_plugin_revisions import (
    SelectionFailure,
    translate_selection_failure,
)

if TYPE_CHECKING:
    from loushang.coding.composition.base_product import (
        CodingBaseProductSessionAssembly,
    )
    from loushang.coding.package.product_worker_session_composition import (
        CodingProductWorkerOrdinarySessionBinding,
    )
    from loushang.coding.session.agent_session import AgentSession
    from loushang.harness.capabilities.provider_binding import (
        CapabilityBundleProviderBinding,
    )


def require_prepared_worker(
    *,
    base: CodingBaseProductSessionAssembly | None,
    worker: CodingProductWorkerOrdinarySessionBinding | None,
    needs_worker_receipt: bool,
    workspace_binding: CapabilityBundleProviderBinding | None,
) -> None:
    """Admit the explicit Coding Worker facade and its original ordinary graph."""
    if worker is not None:
        from loushang.coding.package.product_worker_session_composition import (
            CodingProductWorkerOrdinarySessionBinding,
        )

        CodingProductWorkerOrdinarySessionBinding._require_prepared(
            base=base,
            worker=worker,
            workspace_binding=workspace_binding,
            needs_worker_receipt=needs_worker_receipt,
        )
    elif needs_worker_receipt:
        raise ValueError("Coding Worker turn Tool requires a selected Worker receipt")


def require_current_selection(session: AgentSession, failure: SelectionFailure) -> None:
    # Construction-time admission cannot authorize work after root replacement.
    witness = session.coding_product_workspace_witness
    if witness is not None:
        witness.assert_current()
    session._product_session_selection.require_current(
        failure,
        check_desired=not session._coding_product_desired_preflight_completed,
    )
    deferred_lsp = session._deferred_lsp_slot
    active_lsp = deferred_lsp.active if deferred_lsp is not None else None
    if active_lsp is not None:
        with translate_selection_failure(failure, "deferred"):
            active_lsp.assert_current()
