"""Resolve only pending project members, with one index per selected endpoint."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from loushang.harness.cli._discovery import registry, team
from loushang.harness.cli._discovery.project.documents import Target
from loushang.harness.cli._discovery.project.planning import Row, View
from loushang.harness.cli._discovery.team import catalog, transport
from loushang.harness.cli._plugin_diagnostics import InspectWheel
from loushang.harness.package_product.release_trust import Policy
from loushang.harness.package_product.release_trust.files import read_proof
from loushang.harness.package_product.release_trust.statement import TrustError


@dataclass(frozen=True, slots=True)
class Input:
    base: str
    pin: str
    proof: str | None
    endpoint: transport.Endpoint | None
    data: bytes | None

    def require(self, target: Target, view: View, policy: Policy) -> str:
        item = target.item
        status = policy.require(item.plugin_id, item.version, item.digest, self.proof,
                                required=self.endpoint is not None or item.plugin_id in view.signed)
        if (policy.publishers[item.plugin_id] if self.proof else None) != target.publisher:
            raise TrustError("unexpected_publisher")
        return status

    def capture(self, target: Target, view: View, inspect: InspectWheel, check: Callable[[], None]) -> bytes:
        check()
        data = self.data
        if self.endpoint:
            data = transport.fetch(self.endpoint, target.filename, catalog.WHEEL_LIMIT)
        if data is None or sha256(data).hexdigest() != target.item.digest:
            raise ValueError("Wheel changed")
        with team._stage(self.base, target.filename, data, check, self.proof, local=self.endpoint is None) as path:
            retained = view.retained.get(target.filename)
            if retained and retained != (target.item.digest, str(path), self.proof):
                raise TrustError("retained_source_conflict")
            if inspect(path) != target.item:
                raise ValueError("Wheel mismatch")
        return data


def resolve(
    workspace: Path, rows: tuple[Row, ...], view: View, policy: Policy, inspect: InspectWheel,
    check: Callable[[], None], *, submitting: bool,
) -> dict[str, Input]:
    pending = [row.target for row in rows if row.pending]
    local = registry.read(workspace) if any(t.source == "local" for t in pending) else {}
    remote = transport.endpoints() if any(t.source == "remote" for t in pending) else {}
    indexes: dict[str, tuple[str, catalog.Snapshot]] = {}
    choices = {}
    for target in pending:
        check()
        if target.source == "remote":
            endpoint = remote[target.name]
            if endpoint.url not in indexes:
                body = transport.fetch(endpoint, "index.json", catalog.INDEX_LIMIT)
                indexes[endpoint.url] = team._pin(endpoint.url, body), catalog.parse(body)
            pin, index = indexes[endpoint.url]
            if index.rows.get(target.filename) != target.item:
                raise ValueError("Index changed")
            choice = Input(endpoint.url, pin, index.proofs.get(target.item.digest), endpoint, None)
        else:
            root = local[target.name]
            info = registry.directory(root)
            source = root / target.filename
            data = None
            if submitting:
                data = catalog.read_file(source, catalog.WHEEL_LIMIT)
            elif inspect(source) != target.item:
                raise ValueError("Local Wheel changed")
            choice = Input(str(root), f"{info.st_dev}:{info.st_ino}", read_proof(source), None, data)
        choice.require(target, view, policy)
        choices[target.item.plugin_id] = choice
    return choices
