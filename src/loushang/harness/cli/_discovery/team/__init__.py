"""Request-scoped comparison and download with stable, private staging."""

from __future__ import annotations

import errno
import os
import re
import stat
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.harness.cli._discovery import query, registry
from loushang.harness.cli._discovery.team import catalog, transport
from loushang.harness.cli._plugin_diagnostics import InspectWheel
from loushang.harness.host.types import HostActionResult
from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.files import read_proof, sidecar
from loushang.harness.package_product.release_trust.statement import (
    MAX_PROOF,
    TrustError,
)

if TYPE_CHECKING:
    from loushang.harness.cli._discovery.contracts import PinnedChange

_NOTICE = "Repository freshness unverified."
_UNCERTAIN = "Check /plugins list and operation status before retrying."


def _private(path: Path) -> None:
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("Unsafe staging")


def _pin(base: str, body: bytes) -> str:
    return sha256(base.encode() + b"\0" + body).hexdigest()


@contextmanager
def _temporary_member(path: Path, data: bytes, limit: int) -> Iterator[None]:
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        if catalog.read_file(path, limit, private=True) != data:
            raise ValueError("Unsafe leftover")
        fd = None
    try:
        if fd is not None:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
        yield
    finally:
        path.unlink()


def staging_directory(base: str, data: bytes, *, local: bool) -> Path:
    root = ".loushang-plugin-local-stage" if local else ".loushang-plugin-stage"
    return Path.home() / root / _pin(base, data)


@contextmanager
def _stage(
    base: str, filename: str, data: bytes, check: Callable[[], None], proof: str | None = None,
    *, local: bool = False,
) -> Iterator[Path]:
    import fcntl

    directory = staging_directory(base, data, local=local)
    root = directory.parent
    check()
    _private(root)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check()
        _private(directory)
        path = directory / filename
        try:
            with _temporary_member(path, data, catalog.WHEEL_LIMIT):
                if proof is None:
                    if read_proof(path) is not None:
                        raise ValueError("Unexpected proof")
                    yield path
                else:
                    with _temporary_member(sidecar(path), proof.encode("ascii"), MAX_PROOF):
                        yield path
        finally:
            try:
                directory.rmdir()
            except OSError as exc:
                if exc.errno != errno.ENOTEMPTY:
                    raise
    finally:
        os.close(fd)


def execute(
    args: list[str], workspace: Path, check: Callable[[], None], inspect: InspectWheel,
    change: PinnedChange, read: Callable[[], dict[str, object]],
) -> HostActionResult:
    failure = "Check /plugins help and private repository settings."
    result = None
    try:
        match args:
            case ["publish", target, *files]:
                failure = "Publication incomplete. Check inputs and use a new destination."
                signed = catalog.publish(
                    workspace / registry.operand(target),
                    [workspace / registry.operand(raw) for raw in files], inspect, check,
                )
                label = "signed" if signed else "unsigned (legacy readers only)"
                return HostActionResult(status_message=f"Published {label} static snapshot. Deploy the complete directory.")
            case ["verify", raw]:
                source = workspace / registry.operand(raw)
                item = inspect(source)
                if item is None:
                    return HostActionResult(error_message="Invalid data Wheel.")
                trust = release_trust.observe().require(item.plugin_id, item.version, item.digest, read_proof(source))
                return HostActionResult(status_message=(
                    f"{item.plugin_id} {item.version} SHA256 {item.digest} · {trust}. Preflight only. Product admission pending."
                ))
            case ["remotes"]:
                return HostActionResult(status_message="\n".join(sorted(transport.endpoints())) or "No remotes")
            case ["remote", key]:
                selected = None
            case ["remote-apply", ("install" | "update") as action, key, pin, digest]:
                if not all(re.fullmatch("[a-f0-9]{64}", value) for value in (pin, digest)):
                    raise ValueError
                selected = action, pin, digest
            case _:
                raise ValueError
        endpoint = transport.endpoints()[registry.name(key)]
        check()
        body = transport.fetch(endpoint, "index.json", catalog.INDEX_LIMIT)
        failure = "Invalid repository index. Check the configured repository."
        snapshot = catalog.parse(body)
        rows = snapshot.rows
        policy = release_trust.observe()
        current = _pin(endpoint.url, body)
        if selected is None:
            lines = [f"{key} = {endpoint.url} · Repository claims only. " + _NOTICE]
            choices = [(key, name, item) for name, item in rows.items()]
            statuses = {}
            for item in rows.values():
                try:
                    status = policy.require(item.plugin_id, item.version, item.digest,
                                            snapshot.proofs.get(item.digest), required=True)
                except TrustError as exc:
                    status = f"Refused · {exc}"
                statuses[item.digest] = status
            check()
            guide = f"Select explicitly with /plugins remote-apply install|update {key} {current} SHA256"
            return HostActionResult(status_message=query.render(lines, choices, False, read, guide, statuses))
        action, pin, digest = selected
        failure = "Selection or artifact changed. Repeat /plugins remote before retrying."
        if current != pin:
            raise ValueError
        filename, = [name for name, row in rows.items() if row.digest == digest]
        item = rows[filename]
        proof = snapshot.proofs.get(digest)
        trust = policy.require(item.plugin_id, item.version, digest, proof, required=True)
        check()
        data = transport.fetch(endpoint, filename, catalog.WHEEL_LIMIT)
        if sha256(data).hexdigest() != digest:
            raise ValueError
        with _stage(endpoint.url, filename, data, check, proof) as source:
            if inspect(source) != rows[filename]:
                raise ValueError
            check()
            failure = _UNCERTAIN
            result = change(workspace, action, source, check, digest)
        if result.status_message:
            return replace(result, status_message=result.status_message + "\n" + trust + ". " + _NOTICE)
        return result
    except TrustError as exc:
        failure = f"Release trust refused · {exc}"
    except transport.Denied:
        failure = "Repository access denied. Check authorization."
    except transport.Unavailable:
        failure = "Repository transfer unavailable or incomplete. Retry the query."
    except (OSError, KeyError, ValueError, RecursionError, TypeError):
        if result is not None:
            return replace(result, error_message=(result.error_message or "") + " Check private staging cleanup. " + _UNCERTAIN)
    return HostActionResult(error_message=failure)
