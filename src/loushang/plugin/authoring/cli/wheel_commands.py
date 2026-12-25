"""CLI routes for inert data and Worker Wheel authoring."""

from __future__ import annotations

import json
from argparse import ArgumentParser, Namespace, _SubParsersAction
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from loushang.plugin.artifacts.files.input_capture import (
    OPENED_DOCUMENT,
    VISIBLE_FILE,
    capture_authoring_input,
)
from loushang.plugin.artifacts.wheels.archive import AuthoredWheel
from loushang.plugin.artifacts.wheels.resources import (
    AuthoredResourceWheelProfile,
)
from loushang.plugin.authoring.scaffold import author_resource_build_entry

# argparse exposes a generic only in type stubs on Python 3.11.
if TYPE_CHECKING:
    _CommandParsers = _SubParsersAction[ArgumentParser]
else:
    _CommandParsers = _SubParsersAction


class _SourceScaffold(Protocol):
    @property
    def source_path(self) -> Path: ...

    @property
    def build_command(self) -> tuple[str, ...]: ...

    @property
    def smoke_command(self) -> tuple[str, ...]: ...


@dataclass(frozen=True, slots=True)
class DataWheelCommand:
    kind: str
    source_help: str
    default_name_help: str
    build_help: str
    description: str
    default_name: Callable[[Path], str]
    wheel_profile: AuthoredResourceWheelProfile
    validate: bool = True


@dataclass(frozen=True, slots=True)
class DataWheelAuthorCli:
    """Register and execute data artifact commands for a Product's author profiles."""

    product_id: str
    product_label: str
    profiles: tuple[DataWheelCommand, ...]
    create_scaffold: Callable[..., _SourceScaffold]
    validate_wheel: Callable[[str | Path], dict[str, object]]
    validation_entry: str
    install_command: Callable[[Path], list[str]]

    def register_validation(
        self,
        commands: _CommandParsers,
        *,
        help: str,
    ) -> None:
        commands.add_parser(self.validation_entry, help=help).add_argument("path")

    def register(self, commands: _CommandParsers) -> None:
        for profile in self.profiles:
            init = commands.add_parser(
                f"init-{self.product_id}-{profile.kind}",
                help=f"create one editable {self.product_label} data {profile.kind.title()} source tree",
            )
            init.add_argument("destination")
            init.add_argument("--plugin-id", help="defaults to destination name")
            init.add_argument("--resource-name", help="defaults to Plugin ID")
            init.add_argument("--version", default="1")
        for profile in self.profiles:
            kind = profile.kind
            build = commands.add_parser(
                author_resource_build_entry(self.product_id, kind),
                help=profile.build_help,
                description=profile.description,
            )
            build.add_argument(f"{kind}_file", help=profile.source_help)
            build.add_argument(
                "--plugin-id",
                required=True,
                help="lowercase letters and digits, starting with a letter",
            )
            build.add_argument(
                "--version", required=True, help="numeric version: 1, 1.2, or 1.2.3"
            )
            build.add_argument(
                f"--{kind}-name",
                help=f"kebab-case Resource name; defaults to {profile.default_name_help}",
            )
            build.add_argument(
                "--contribution-id", help=f"defaults to <{kind}-name>-{kind}"
            )
            build.add_argument(
                "--output-dir", default="dist", help="wheel directory (default: dist)"
            )

    def dispatch(self, parser: ArgumentParser, args: Namespace) -> int | None:
        """Handle only author commands registered by this data profile."""
        if args.command == self.validation_entry:
            return self.validate_artifact(args.path)
        action, _, kind = args.command.partition(f"-{self.product_id}-")
        for profile in self.profiles:
            if kind != profile.kind:
                continue
            if action == "init":
                return self._init(parser, args, profile)
            if action == "build":
                return self._build(parser, args, profile)
        return None

    def validate_artifact(self, path: str | Path) -> int:
        report = self.validate_wheel(path)
        _print_report(report)
        return 0 if report["valid"] else 1

    def _profile_name(self, profile: DataWheelCommand) -> str:
        return f"{self.product_id}-data-{profile.kind}-v1"

    def _validation_command(self, parser: ArgumentParser, path: str) -> list[str]:
        return [parser.prog, self.validation_entry, path]

    def _init(
        self, parser: ArgumentParser, args: Namespace, profile: DataWheelCommand
    ) -> int:
        try:
            scaffold = self.create_scaffold(
                args.destination,
                kind=profile.kind,
                plugin_id=args.plugin_id,
                resource_name=args.resource_name,
                version=args.version,
            )
        except (OSError, ValueError) as error:
            parser.error(str(error))
        report: dict[str, object] = {
            **_unchecked_product_facts(),
            "buildCommand": list(scaffold.build_command),
            "disposableSmoke": "not_checked",
            "smokeCommand": list(scaffold.smoke_command),
            "profile": self._profile_name(profile),
            "sourcePath": str(scaffold.source_path),
            "validationResult": "not_checked",
        }
        if profile.validate:
            report["validationCommand"] = self._validation_command(
                parser, scaffold.smoke_command[1]
            )
        return _print_report(report)

    def _build(
        self, parser: ArgumentParser, args: Namespace, profile: DataWheelCommand
    ) -> int:
        kind = profile.kind
        source = Path(getattr(args, f"{kind}_file"))
        label = kind.title()
        try:
            body = capture_authoring_input(
                source,
                maximum_bytes=1024 * 1024,
                checks=OPENED_DOCUMENT,
                invalid_input=f"{label} source must be a regular file within 1 MiB",
                changed_before_read=f"{label} source must remain a regular file",
                changed_during_read=f"{label} source exceeds 1 MiB",
            )
            name = getattr(args, f"{kind}_name") or profile.default_name(source)
            wheel, artifact = profile.wheel_profile.publish(
                args.output_dir,
                args.plugin_id,
                args.version,
                args.contribution_id or f"{name}-{kind}",
                name,
                body,
            )
        except (OSError, ValueError) as error:
            parser.error(str(error))
        report = _wheel_report(
            wheel, artifact=artifact, profile_id=self._profile_name(profile)
        )
        report.update(
            artifactSha256=report["sha256"],
            disposableSmoke="not_checked",
            sourcePath=str(source.absolute()),
        )
        if profile.validate:
            validation = self.validate_wheel(wheel)
            report.update(
                validationResult="passed" if validation["valid"] else "failed",
                validationDiagnostics=validation["diagnostics"],
                validationCommand=self._validation_command(parser, str(wheel)),
                targetInstallCommand=self.install_command(wheel.absolute()),
            )
        else:
            report["validationResult"] = "candidate_not_checked"
        return _print_report(report)


def register_worker_wheel_command(
    commands: _CommandParsers,
    *,
    name: str,
    native_platforms: tuple[str, ...],
    dependency_help: str,
) -> None:
    worker = commands.add_parser(
        name,
        help="package a default-dark native Worker candidate without activating it",
        description="Package a native Worker candidate; Product admission and activation remain gated.",
    )
    worker.add_argument("executable_file")
    worker.add_argument("--plugin-id", required=True)
    worker.add_argument("--version", required=True)
    worker.add_argument("--contribution-id", required=True)
    worker.add_argument("--owner-id", required=True)
    worker.add_argument("--native-platform", choices=native_platforms, required=True)
    worker.add_argument("--wheel-tag")
    worker.add_argument(
        "--dependency",
        action="append",
        default=[],
        help=dependency_help,
    )
    worker.add_argument("--output-dir", default="dist")


def run_worker_wheel_command(
    parser: ArgumentParser,
    args: Namespace,
    *,
    default_tag: Callable[[str], str],
    prepare: Callable[..., AuthoredWheel],
    profile_id: str,
) -> int:
    source = Path(args.executable_file)
    try:
        executable = capture_authoring_input(
            source,
            maximum_bytes=16 * 1024 * 1024,
            checks=VISIBLE_FILE,
            invalid_input="Worker executable source must be a regular file within 16 MiB",
            changed_before_read="Worker executable source changed during open",
            changed_during_read="Worker executable source changed during read",
        )
        tag = args.wheel_tag or default_tag(args.native_platform)
        artifact = prepare(
            plugin_id=args.plugin_id,
            version=args.version,
            contribution_id=args.contribution_id,
            owner_id=args.owner_id,
            native_platform=args.native_platform,
            wheel_tag=tag,
            executable=executable,
            dependencies=tuple(args.dependency),
        )
        wheel = artifact.write(args.output_dir)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return _print_report(
        _wheel_report(wheel, artifact=artifact.content, profile_id=profile_id)
    )


def _unchecked_product_facts() -> dict[str, object]:
    return {
        "productAdmission": "not_checked",
        "productSelection": "not_checked",
        "productUse": "not_checked",
    }


def _wheel_report(path: Path, *, artifact: bytes, profile_id: str) -> dict[str, object]:
    return {
        **_unchecked_product_facts(),
        "artifactPath": str(path),
        "profile": profile_id,
        "sha256": sha256(artifact).hexdigest(),
    }


def _print_report(report: dict[str, object]) -> int:
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0
