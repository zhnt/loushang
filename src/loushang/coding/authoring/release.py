"""Compose the existing author, proof and local snapshot owners for one request."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from loushang.coding.authoring.plugin_sign import generate_key, sign_release
from loushang.coding.authoring.wheel import inspect_wheel
from loushang.harness.cli._discovery.team import catalog
from loushang.harness.cli._plugin_diagnostics import WheelCandidate
from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.files import read_proof
from loushang.plugin.authoring.cli.product_check import check_disposable_product
from loushang.plugin.authoring.coding.verification import check_project

_HINTS = {
    "environment": "Use POSIX with the installed author tools.",
    "keygen": "Choose a new private key file outside the project and repository.",
    "check": "Run check --json on the project and inspect any cleanup failure.",
    "inspect": "Use a valid Skill, Prompt or composite data Wheel.",
    "sign": "Check the Ed25519 key file, its private permissions, publisher and unused sidecar.",
    "verify": "Check the adjacent proof, local publisher mapping, key validity and revocation.",
    "publish": "Check signed inputs and trust policy. Inspect partial output and retry in a new directory.",
    "cleanup": "The index may already exist. Inspect the output and private scratch space before retrying.",
}


def _identity(item: WheelCandidate) -> dict[str, str]:
    return dict(pluginId=item.plugin_id, version=item.version, sha256=item.digest)


def _publish(directory: Path, wheels: list[Path], expected: dict[str, str] | None = None) -> list[dict[str, str]]:
    artifacts = []

    def inspect_copy(path: Path) -> WheelCandidate | None:
        item = inspect_wheel(path)
        if not item or (expected and _identity(item) != expected):
            raise ValueError
        artifacts.append(_identity(item))
        return item

    catalog.publish(directory, wheels, inspect_copy, lambda: None, signed_author=True)
    return artifacts


def run(verb: str, args: argparse.Namespace, result: dict[str, object]) -> None:
    stage = "environment"
    try:
        if os.name != "posix":
            raise ValueError
        if verb == "keygen":
            stage = "keygen"
            public, kid = generate_key(args.key_file)
            result.update(publicKey=public, kid=kid)
        elif verb == "release":
            stage = "check"
            with TemporaryDirectory(prefix="loushang-release-") as scratch:
                report = check_project(args.project.absolute(), check_disposable_product, Path(scratch))
                if report.failed_stage or report.cleanup_failed or not report.output or not report.project or not report.digest:
                    raise ValueError
                key, version = report.project.plugin_id, report.project.version
                stage = "sign"
                sign_release(args.key_file, args.publisher, report.output, key, version, report.digest)
                stage = "publish"
                expected = dict(pluginId=key, version=version, sha256=report.digest)
                members = _publish(args.directory, [report.output], expected)
                stage = "cleanup"
            result.update(artifacts=members, evidence="disposable Product use and signed local publication")
        elif verb == "publish":
            stage = "publish"
            result.update(artifacts=_publish(args.directory, args.wheels), evidence="signed local publication")
        elif verb in ("verify", "sign"):
            stage = "inspect"
            item = inspect_wheel(args.wheel)
            if item is None:
                raise ValueError
            stage = verb
            if verb == "verify":
                evidence = release_trust.observe().require(
                    item.plugin_id, item.version, item.digest, read_proof(args.wheel), required=True,
                )
            else:
                sign_release(args.key_file, args.publisher, args.wheel, item.plugin_id, item.version, item.digest)
                evidence = "detached proof created"
            result.update(artifacts=[_identity(item)], evidence=evidence)
        else:
            raise ValueError
        result["status"] = "passed"
    except Exception:
        result.update(status="failed", failedStage=stage, hint=_HINTS[stage])
