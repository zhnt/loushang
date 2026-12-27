"""Use the original fenced Package and TUI actors with a confirmed predecessor."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.harness.cli._discovery.project.planning import Current, View
from loushang.harness.cli._plugin_center import TerminalPackageOutput
from loushang.harness.cli._plugin_diagnostics import InspectWheel, WheelCandidate
from loushang.harness.cli.plugin_management import submit_observed_desired
from loushang.harness.package_product import release_trust
from loushang.harness.package_product._application_runtime import (
    fenced_source_catalog_roots,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    bind_read_only_product_desired_state,
)
from loushang.harness.package_product.release_trust.bindings import ReleaseBindings
from loushang.harness.package_product.release_trust.statement import TrustError
from loushang.harness.plugin_management import PluginInstallationKeyV1
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LOCAL_DATA_WHEEL_TRUST_CLASS,
)

if TYPE_CHECKING:
    from loushang.harness.cli._discovery.project.documents import Target
    from loushang.harness.cli.package_lifecycle import FencedPackageCliRoutes
    from loushang.harness.cli.plugin_management import PluginTerminalCommandClient
    from loushang.harness.host.types import HostActionResult
    from loushang.harness.package_product._application_runtime import (
        FencedOrdinaryProductApplication,
    )
    from loushang.harness.plugin_management import (
        PluginDesiredSelectionV1,
        PluginPackageRevisionRefV1,
    )


def _current(selection: PluginDesiredSelectionV1, bindings: ReleaseBindings, policy: release_trust.Policy) -> Current:
    state, ref = selection.desired_state, selection.package_revision
    if state == "absent":
        return Current()
    if ref is not None:
        item = bindings.sources.get(ref.package_source_identity)
        if (item and item.source_trust_class == LOCAL_DATA_WHEEL_TRUST_CLASS and item.plugin_id == ref.plugin_id
                and item.requested_package == f"{ref.plugin_id}=={ref.plugin_version}"
                and item.artifact_digest == ref.package_content_digest):
            try:
                trust = bindings.require(item, policy)
                return Current(state, ref, trust, policy.publishers[item.plugin_id] if item.release_proof else None)
            except TrustError as exc:
                return Current(state, ref, str(exc), refused=True)
    return Current(state, ref, "unavailable", unsupported=True)


def _inspect_controlled(
    root: Path, identity: str, ref: PluginPackageRevisionRefV1, inspect: InspectWheel,
) -> WheelCandidate | None:
    path = root / Path(identity).name
    if str(path) != identity:
        return None
    try:
        member = inspect(path)
    except (OSError, ValueError, RuntimeError):
        return None
    if (member and member.plugin_id == ref.plugin_id and member.version == ref.plugin_version
            and member.digest == ref.package_content_digest):
        return member
    return None


class FencedProduct:
    def __init__(
        self, workspace: Path, routes: FencedPackageCliRoutes, client: Callable[[Path], PluginTerminalCommandClient],
    ) -> None:
        self._catalog: tuple[object, ReleaseBindings, dict[str, tuple[str, str, str | None]]] | None = None
        self._selections: tuple[object, dict[str, PluginDesiredSelectionV1]] | None = None
        self.workspace = workspace
        self.routes = routes
        self.client = client
        self.layout = routes.resolve_layout(workspace)
        if not routes.management.matches_layout(workspace, self.layout) or not routes.management.fenced_product_exists(self.layout):
            raise ValueError("No current Product")

    def read(
        self, keys: frozenset[str] | None, policy: release_trust.Policy, *, inspect: InspectWheel | None = None,
    ) -> View:
        catalogs = self.routes.product_bootstrap.source_catalogs
        epoch = catalogs.resolve_epoch(self.layout)
        runtime = PackageProductPosixFencedRuntimeOwner.open(**epoch.fenced_runtime_open_kwargs(), read_only=True)
        with closing(runtime):
            roots = fenced_source_catalog_roots(
                runtime, scope_id=self.layout.scope_id, no_namespace="No source namespace",
                read_only=True, require_existing_source=True,
            )
            snapshot = bind_read_only_product_desired_state(roots.state_root).desired.snapshot()
            data = catalogs.data.for_roots(roots, read_only=True)
            records = tuple(r for r in data.records() if keys is None or r.plugin_id in keys)
            catalog_key = roots, records
            if self._catalog is None or self._catalog[0] != catalog_key:
                bindings = ReleaseBindings(tuple(r.policy_binding(data.source_root) for r in records))
                retained = {r.wheel_filename: (r.artifact_digest, r.original_source, r.release_proof) for r in records}
                self._catalog = catalog_key, bindings, retained
            _, bindings, retained = self._catalog
            selection_key = roots, keys, snapshot
            if self._selections is None or self._selections[0] != selection_key:
                selections = {}
                for state in snapshot.installations:
                    key = state.installation_key
                    if keys is None or key.plugin_id in keys:
                        if key != PluginInstallationKeyV1.workspace(self.routes.product_id, self.layout.scope_id, key.plugin_id):
                            raise ValueError("Ambiguous scope")
                        selections[key.plugin_id] = state.selection
                self._selections = selection_key, selections
            installed = dict.fromkeys(keys or (), Current())
            for plugin, selection in self._selections[1].items():
                installed[plugin] = _current(selection, bindings, policy)
            member = None
            if inspect and keys and len(keys) == 1:
                plugin, = keys
                selected = installed[plugin]
                ref = selected.ref
                if ref and not selected.refused and not selected.unsupported:
                    binding = bindings.sources[ref.package_source_identity]
                    member = _inspect_controlled(data.source_root, binding.source_identity, ref, inspect)
            runtime.assert_current()
            stat = self.workspace.stat()
            identity = (str(self.workspace), str(stat.st_dev), str(stat.st_ino), self.routes.product_id,
                        self.layout.scope_id, roots.identity["store_id"], roots.identity["namespace_id"])
            return View(identity, snapshot.inventory_revision, installed, bindings.signed, retained, member)

    def apply(
        self, target: Target, action: str, path: Path | None, prior: View, check: Callable[[], None],
        started: Callable[[str], None],
    ) -> HostActionResult:
        key = target.item.plugin_id
        if action in ("enable", "disable"):
            client = self.client(self.workspace)
            if getattr(client.layout, "scope_id", None) != self.layout.scope_id:
                raise ValueError("Stale scope")
            check()
            return submit_observed_desired(client, action, key, prior.revision,
                                           product_id=self.routes.product_id, started=started, require_terminal=True)
        if path is None or action not in ("install", "update"):
            raise ValueError
        output = TerminalPackageOutput(pinned=True)

        def begin(operation: str) -> None:
            output.started(operation)
            started(operation)

        def guard(app: FencedOrdinaryProductApplication, operation: str, source: str) -> None:
            owner = app.runtime_owner.product_owner
            if not isinstance(owner, PosixLocalWheelProductSessionOwner):
                raise ValueError
            epoch = owner.epoch_runtime
            switch = epoch.cutover_result.switch_receipt
            if not switch or (epoch.registry.store_id, switch.namespace_id) != prior.identity[-2:]:
                raise ValueError("Stale epoch")
            snapshot = owner.desired_state.snapshot()
            installation = PluginInstallationKeyV1.workspace(self.routes.product_id, self.layout.scope_id, key)
            current = snapshot.installation(installation).selection
            expected = prior.installed[key]
            if (snapshot.inventory_revision != prior.revision or current.package_revision != expected.ref
                    or current.desired_state != expected.state):
                raise ValueError("Stale predecessor")
            check()
            if action == "update":
                if expected.ref is None:
                    raise ValueError
                owner.gc_bindings.anchor_update(
                    operation_id=operation, source_identity=source, plugin_id=key,
                    expected_inventory_revision=prior.revision, expected_package_revision=expected.ref,
                )

        result = self.routes._change(
            self.layout, action="install" if action == "install" else "update",
            sources=(str(path),), workspace=self.workspace, output=output, check=check,
            started=begin, entrypoint="session", expected_digest=target.item.digest, before_route=guard,
        )
        if result:
            return output.result if output.result and output.result.error_message else output.incomplete()
        return output.result or output.incomplete()
