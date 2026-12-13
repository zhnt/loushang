"""Path admission and command-line inputs for explicit foreground launches."""

from __future__ import annotations

import asyncio
import inspect
import json
import math
import os
import re
import subprocess
import sys
import time
from argparse import ArgumentParser, Namespace, _SubParsersAction
from collections.abc import (
    Callable,
    Coroutine,
    Iterable,
    Mapping,
    MutableMapping,
    Sequence,
)
from itertools import combinations
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, TextIO, TypeVar

from ..managed.paths import _overlaps, _overlaps_session_storage

if TYPE_CHECKING:
    from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
    from loushang.harnesswork.integrations.repository_task import (
        FrozenRepositoryTaskInputs,
    )

    from ..launcher import ProcessLaunchRequest
    from ._canonical_transcript_identity import CanonicalTranscriptScope
    from ._foreground_client_control import ShellT, _BindForegroundPresentation

_LAUNCH_OPTIONS = ("workspace", "application-root", "application-id", "cwd-sessions", "home-sessions")
LOCAL_MUX_SERVICE_OPERATIONS = ("start", "stop", "restart", "status", "logs")


def add_foreground_launch_arguments(
    parser: ArgumentParser,
    *,
    default_application_id: str,
    help_text: Mapping[str, str] | None = None,
    application_id_last: bool = False,
) -> None:
    help_text = help_text or {}
    options = list(_LAUNCH_OPTIONS)
    if application_id_last:
        options.remove("application-id")
        options.append("application-id")
    for option in options:
        if option == "application-id":
            parser.add_argument(
                "--application-id", default=default_application_id, help=help_text.get(option)
            )
        else:
            parser.add_argument(f"--{option}", type=Path, required=True, help=help_text.get(option))


def resolve_foreground_launch_arguments(
    args: Namespace,
) -> tuple[Path, Path, str, Path, Path]:
    """Canonicalize the same four paths in every foreground entry point."""
    return (
        args.workspace.expanduser().resolve(),
        args.application_root.expanduser().resolve(),
        args.application_id,
        args.cwd_sessions.expanduser().resolve(),
        args.home_sessions.expanduser().resolve(),
    )


class _ForegroundLaunch(Protocol):
    @property
    def workspace(self) -> Path: ...
    @property
    def application_root(self) -> Path: ...
    @property
    def application_id(self) -> str: ...
    @property
    def cwd_sessions(self) -> Path: ...
    @property
    def home_sessions(self) -> Path: ...
    def describe(self, *, profile: AppConnectionProfileV1) -> dict[str, object]: ...


_ScopeCo = TypeVar("_ScopeCo", bound="CanonicalTranscriptScope", covariant=True)


class _ScopedForegroundLaunch(_ForegroundLaunch, Protocol[_ScopeCo]):
    @property
    def scopes(self) -> tuple[_ScopeCo, ...]: ...


_LaunchT = TypeVar("_LaunchT", bound=_ForegroundLaunch)
_CommandT = TypeVar("_CommandT")
_LaunchT_contra = TypeVar("_LaunchT_contra", bound=_ForegroundLaunch, contravariant=True)
_CommandT_co = TypeVar("_CommandT_co", covariant=True)
_BuildLaunch = Callable[[Path, Path, str, Path, Path], _LaunchT]


def add_foreground_stdio_selection(
    parser: ArgumentParser, *, allow_discovery: bool,
) -> None:
    parser.add_argument(
        "--describe", action="store_true",
        help="print path-free scope selectors without starting or writing state",
    )
    if allow_discovery:
        parser.add_argument(
            "--session-discovery", action="store_true",
            help="explicitly select the bounded session-discovery wire profile",
        )
        parser.add_argument(
            "--session-execution", action="store_true",
            help="explicitly select stable session-execution submission",
        )


def admit_foreground_stdio_options(
    parser: ArgumentParser, args: Namespace, *,
    build_launch: _BuildLaunch[_LaunchT], allow_discovery: bool,
) -> tuple[_LaunchT, bool, bool, bool]:
    try:
        launch = build_launch(*resolve_foreground_launch_arguments(args))
    except (ValueError, OSError):
        parser.error("invalid hosted launch configuration")
    return (
        launch, args.describe,
        args.session_discovery if allow_discovery else False,
        args.session_execution if allow_discovery else False,
    )


def parse_foreground_stdio_launch(
    argv: Sequence[str] | None, *, program: str, description: str,
    default_application_id: str, help_text: Mapping[str, str],
    load_launch: Callable[[], _BuildLaunch[_LaunchT]], allow_discovery: bool,
) -> tuple[_LaunchT, bool, bool, bool]:
    """Admit the installed launch type only after the stdio arguments parse."""
    parser = ArgumentParser(prog=program, description=description)
    add_foreground_launch_arguments(
        parser, default_application_id=default_application_id, help_text=help_text,
    )
    add_foreground_stdio_selection(parser, allow_discovery=allow_discovery)
    args = parser.parse_args(argv)
    return admit_foreground_stdio_options(
        parser, args, build_launch=load_launch(), allow_discovery=allow_discovery,
    )


def build_foreground_execution_child_request(
    launch: _ForegroundLaunch, *, module: str,
) -> ProcessLaunchRequest:
    """Use the foreground launch options for the terminal's owned stdio child."""
    from ..launcher import build_foreground_stdio_child_launch

    values = (
        str(launch.workspace), str(launch.application_root), launch.application_id,
        str(launch.cwd_sessions), str(launch.home_sessions),
    )
    arguments = tuple(
        part for option, value in zip(_LAUNCH_OPTIONS, values, strict=True)
        for part in (f"--{option}", value)
    )
    return build_foreground_stdio_child_launch(
        module=module, arguments=(*arguments, "--session-discovery", "--session-execution"),
        cwd=launch.workspace,
    )


class _BuildStdioCommand(Protocol[_LaunchT_contra, _CommandT_co]):
    def __call__(
        self, launch: _LaunchT_contra, *, session_discovery: bool, session_execution: bool,
    ) -> _CommandT_co: ...


def run_foreground_stdio_entry(
    argv: Sequence[str] | None, *,
    parse: Callable[[Sequence[str] | None], tuple[_LaunchT, bool, bool, bool]],
    build_command: _BuildStdioCommand[_LaunchT, _CommandT],
    run_command: Callable[[_CommandT], int],
) -> int:
    """Parse and run the explicit stdio route through its original process owner."""
    launch, describe, discovery, execution = parse(argv)
    if describe:
        from loushang.appserver.protocol.connection_profile import (
            _stdio_connection_profile,
        )

        profile = _stdio_connection_profile(discovery, execution)
        print(json.dumps(launch.describe(profile=profile), ensure_ascii=False, sort_keys=True))
        return 0
    try:
        command = build_command(
            launch, session_discovery=discovery, session_execution=execution,
        )
    except Exception:
        print("hosted_configuration_unavailable", file=sys.stderr)
        return 1
    return run_command(command)


def run_foreground_terminal_entry(
    argv: Sequence[str] | None, *, program: str, description: str,
    default_application_id: str, product_id: str, child_module: str,
    load_launch: Callable[[], _BuildLaunch[_ScopedForegroundLaunch[CanonicalTranscriptScope]]],
    load_presentation: Callable[[], _BindForegroundPresentation[ShellT]],
) -> int:
    """Keep terminal admission and execution under one startup deadline."""
    started_at = time.monotonic()
    from ._foreground_client_control import (
        _ForegroundClientControl,
        execute_foreground_command,
    )

    parser = ArgumentParser(prog=program, description=description)
    add_foreground_launch_arguments(
        parser, default_application_id=default_application_id, application_id_last=True,
    )
    parser.add_argument("--mux", default="main", help="select this mux, creating it only if absent")
    parser.add_argument("--describe", action="store_true", help="path-free selectors without startup")
    args = parser.parse_args(argv)
    output = sys.stdout
    if not args.describe and (not sys.stdin.isatty() or not output.isatty()):
        parser.error("interactive foreground client requires terminal input and output")
    try:
        from loushang.appserver.protocol import MuxSelectorV1
        from loushang.appserver.protocol.connection_profile import (
            AppConnectionProfileV1,
        )

        create_launch = load_launch()
        MuxSelectorV1(name=args.mux)
        launch = create_launch(*resolve_foreground_launch_arguments(args))
        if args.describe:
            value = launch.describe(profile=AppConnectionProfileV1.STDIO_DISCOVERY_EXECUTION)
            value.update(exitEndsApplication=True, mux=args.mux)
            print(json.dumps(value, ensure_ascii=True, sort_keys=True))
            return 0
        command = _ForegroundClientControl.for_launch(
            launch, module=child_module, mux_name=args.mux, started_at=started_at,
            product_id=product_id, bind_presentation=load_presentation(),
        )
    except Exception:
        print("hosted_configuration_unavailable", file=sys.stderr)
        return 1
    return execute_foreground_command(command, output)


def add_local_mux_arguments(
    parser: ArgumentParser,
    *,
    default_application_id: str,
) -> tuple[_SubParsersAction[ArgumentParser], ArgumentParser]:
    """Register explicit local connection and Mux operations."""
    parser.add_argument(
        "--connection-root",
        type=Path,
        help="exact private connection-record directory; parent must exist",
    )
    parser.add_argument(
        "--endpoint", help="explicit application endpoint name"
    )
    commands = parser.add_subparsers(dest="action", required=True)
    serve = commands.add_parser(
        "serve", help="run the application in this foreground process"
    )
    add_foreground_launch_arguments(serve, default_application_id=default_application_id)
    serve.add_argument(
        "--session-discovery", action="store_true",
        help="explicitly advertise bounded discovery in the authenticated record",
    )
    serve.add_argument(
        "--describe", action="store_true", help="print path-free selectors without IO"
    )
    commands.add_parser("list", help="list named muxes without attaching")
    create = commands.add_parser("create", help="create an empty named mux")
    create.add_argument("name")
    attach = commands.add_parser(
        "attach", help="control one mux in this terminal; exit only detaches"
    )
    attach.add_argument("name")
    close = commands.add_parser(
        "close", help="close a mux and its execution; not detach"
    )
    close.add_argument("name")
    close.add_argument(
        "--yes",
        action="store_true",
        required=True,
        help="confirm the destructive intent",
    )
    commands.add_parser(
        "stop",
        help="request application stop; acknowledgement is not completed cleanup",
    )
    return commands, serve


def require_local_mux_arguments(
    parser: ArgumentParser,
    args: Namespace,
    *,
    stdin: TextIO,
    stdout: TextIO,
) -> None:
    if args.connection_root is None or args.endpoint is None:
        parser.error("--connection-root and --endpoint are required for this command")
    if args.action == "attach" and (not stdin.isatty() or not stdout.isatty()):
        parser.error("interactive attach requires terminal input and output")


def add_local_mux_service_arguments(
    commands: _SubParsersAction[ArgumentParser], foreground: ArgumentParser,
) -> None:
    foreground.add_argument(
        "--systemd", action="store_true", help="signal readiness to the systemd user manager",
    )
    service = commands.add_parser("service", help="control the local AppHost service")
    service.add_argument("operation", choices=LOCAL_MUX_SERVICE_OPERATIONS)
    service.add_argument("--json", action="store_true", help="return the local service state as JSON")
    service.add_argument("--instance", help="require this running instance for stop or restart")


def take_systemd_notification_socket(
    environment: MutableMapping[str, str], *, platform: str,
) -> str | None:
    address = environment.pop("NOTIFY_SOCKET", "")
    return address if platform == "linux" and address.startswith(("/", "@")) else None


def admit_local_mux_notification(
    parser: ArgumentParser, args: Namespace, *,
    platform: str, take_socket: Callable[[], str | None],
) -> str | None:
    if not args.systemd:
        return None
    if args.describe or platform != "linux":
        parser.error("--systemd requires a Linux service launch without --describe")
    address = take_socket()
    if address is None:
        parser.error("--systemd requires the systemd notification socket")
    return address


def run_local_mux_service_entry(
    parser: ArgumentParser, args: Namespace, *,
    logs: Callable[[], int], control: Callable[[str, str | None, bool], int],
) -> int:
    if args.connection_root is not None or args.endpoint is not None:
        parser.error("service uses the local managed AppHost")
    if args.instance is not None and (
        args.operation not in {"stop", "restart"} or re.fullmatch(r"[0-9a-f]{32}", args.instance) is None
    ):
        parser.error("--instance requires a lowercase hexadecimal instance ID and stop or restart")
    try:
        if args.operation == "logs":
            if args.json:
                parser.error("service logs does not accept --json")
            return logs()
        return control(args.operation, args.instance, args.json)
    except KeyboardInterrupt:
        return 130


def run_local_mux_service_control(
    operation: str, expected: str | None, *, as_json: bool, platform: str, command_name: str,
    control: Callable[[str, str | None], Coroutine[object, object, dict[str, object]]],
    service_error: type[RuntimeError],
    render: Callable[[dict[str, object]], None] | None = None,
) -> int:
    try:
        if platform in {"linux", "darwin", "win32"}:
            reply = asyncio.run(control(operation, expected))
        else:
            raise service_error("platform_unsupported")
    except service_error as error:
        reply = {"state": "unknown", "errorCode": str(error)}
    except (OSError, subprocess.SubprocessError, ValueError):
        reply = {"state": "unknown", "errorCode": "management_unavailable"}
    if as_json:
        print(json.dumps(reply, ensure_ascii=True))
    elif "errorCode" in reply:
        print(f"{command_name} service: {reply['errorCode']}", file=sys.stderr)
    elif render is not None:
        render(reply)
    else:
        print(reply["state"])
    return int("errorCode" in reply)


def local_mux_notification_socket(parser: ArgumentParser, args: Namespace) -> str | None:
    return admit_local_mux_notification(
        parser, args, platform=sys.platform,
        take_socket=lambda: take_systemd_notification_socket(os.environ, platform=sys.platform),
    )


def _installed_web_executable() -> Path | None:
    """Find the optional Web frontend alongside the installed runtime."""
    if sys.platform != "linux":
        return None
    binary = Path(sys.executable).parent.parent.parent / "bin/loushang-web"
    return binary if binary.is_file() else None


def run_installed_local_mux_service_process(argv: Sequence[str]) -> int:
    """Forward a service command to the Mux executable in this installation."""
    name = "loushang-mux.exe" if sys.platform == "win32" else "loushang-mux"
    executable = Path(sys.executable).with_name(name)
    try:
        return subprocess.call([str(executable), *argv])
    except OSError:
        raise SystemExit("loushang-mux is unavailable") from None


def run_installed_local_mux_service(
    parser: ArgumentParser, args: Namespace, *,
    command_name: str,
    load_control: Callable[[], tuple[
        Callable[[str, str | None], Coroutine[object, object, dict[str, object]]],
        type[RuntimeError],
    ]],
    stream_logs: Callable[..., int],
) -> int:
    """Dispatch the installed service and optional Web frontend through AppHost."""
    def logs() -> int:
        if sys.platform in {"linux", "darwin"}:
            return stream_logs(stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)
        print(f"{command_name} service: logs_unavailable", file=sys.stderr)
        return 1

    def control(operation: str, expected: str | None, as_json: bool) -> int:
        from ..managed.coordinator import control_installed_web_service

        host, service_error = load_control()
        binary = _installed_web_executable()

        async def transition(action: str, instance: str | None) -> dict[str, object]:
            if binary is None:
                return await host(action, instance)
            return await control_installed_web_service(
                host, binary, action, instance, instance_changed=service_error,
            )

        return run_local_mux_service_control(
            operation, expected, as_json=as_json, platform=sys.platform,
            command_name=command_name, control=transition, service_error=service_error,
            render=_render_installed_web_status if binary is not None and not as_json else None,
        )

    return run_local_mux_service_entry(parser, args, logs=logs, control=control)


def _render_installed_web_status(reply: dict[str, object]) -> None:
    web = reply.get("web")
    print(reply["state"])
    if isinstance(web, dict):
        details = web.get("errorCode") or web.get("url")
        print(f"Web: {web['state']}" + (f" ({details})" if details else ""))


def _validate_application_launch_roots(
    application_id: str,
    host_root: Path,
    application_root: Path,
    *session_roots: Path,
    canonical_error: str,
    missing_error: str,
    overlap_error: str | None = None,
) -> None:
    """Admit canonical deployment paths before acquiring an application owner."""
    from loushang.appservice.continuity import require_application_id

    require_application_id(application_id)
    for path in (host_root, application_root, *session_roots):
        if not isinstance(path, Path) or not path.is_absolute() or path != path.resolve():
            raise ValueError(canonical_error)
    if not host_root.is_dir() or not application_root.parent.is_dir():
        raise ValueError(missing_error)
    if overlap_error is not None and any(
        _overlaps(left, right)
        for left, right in combinations((application_root, *session_roots), 2)
    ):
        raise ValueError(overlap_error)


def describe_foreground_launch(
    profile: AppConnectionProfileV1,
    *,
    product_id: str,
    application_id: str,
    read_scopes: Callable[[], Sequence[CanonicalTranscriptScope]],
) -> dict[str, object]:
    """Project the admitted scope selectors without preparing their directories."""
    from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1

    if type(profile) is not AppConnectionProfileV1:
        raise ValueError("invalid hosted connection profile")
    return {
        "profile": profile.value,
        "productId": product_id,
        "applicationId": application_id,
        "scopes": [
            {"scope": scope.scope.value, "scopeFingerprint": scope.fingerprint}
            for scope in read_scopes()
        ],
    }


def prepare_scoped_foreground_session_roots(
    launch: _ScopedForegroundLaunch[CanonicalTranscriptScope],
) -> None:
    prepare_foreground_session_roots(scope.session_dir for scope in launch.scopes)


def prepare_foreground_session_roots(roots: Iterable[Path]) -> None:
    """Prepare the admitted Session directories in launch order."""
    from loushang.harness.machine_resources import prepare_private_directory_chain

    for root in roots:
        prepare_private_directory_chain(root)


class _GoalLaunchScope(Protocol):
    @property
    def session_dir(self) -> Path: ...


class _ForegroundGoalLaunch(Protocol):
    @property
    def workspace(self) -> Path: ...

    @property
    def application_root(self) -> Path: ...

    @property
    def scopes(self) -> Sequence[_GoalLaunchScope]: ...


def validate_foreground_goal_configuration(
    workspace: Path, data_root: Path, *,
    budgets: Iterable[tuple[int, int]],
    validate_deadline: Callable[[], None],
) -> None:
    """Admit launch roots and process budgets before creating any Goal resources."""
    for path in (workspace, data_root):
        if not isinstance(path, Path) or not path.is_absolute() or path != path.resolve():
            raise ValueError("Goal paths must be canonical")
    for value, maximum in budgets:
        if type(value) is not int or not 1 <= value <= maximum:
            raise ValueError("invalid hosted Goal budget")
    validate_deadline()


def validate_foreground_goal_deadline(
    deadline: float, *, maximum: float | None = None,
    closeout_reserve: float | None = None,
) -> None:
    """Check either a fixed deadline cap or the time reserved for closeout."""
    try:
        valid = type(deadline) in (int, float) and math.isfinite(deadline) and deadline > 0
    except OverflowError:
        valid = False
    if maximum is not None:
        if not valid or deadline > maximum:
            raise ValueError("invalid hosted Goal deadline")
    elif not valid or not (
        (type(closeout_reserve) is int or type(closeout_reserve) is float)
        and 0 <= closeout_reserve < deadline
    ):
        raise ValueError("invalid repository Goal deadline or closeout reserve")


def validate_foreground_goal_roots(
    workspace: Path, data_root: Path, launch: _ForegroundGoalLaunch,
) -> None:
    """Fence a Goal to its foreground workspace and separate its durable state."""
    if launch.workspace != workspace:
        raise ValueError("Goal workspace must match hosted workspace")
    roots = (workspace, data_root, launch.application_root,
             *(scope.session_dir for scope in launch.scopes))
    if any(_overlaps(left, right) for left, right in combinations(roots, 2)):
        raise ValueError("Goal workspace and record roots must not overlap")


def validate_foreground_repository_review(
    manifest: Path, reviewer_id: str, reviewer: object, *,
    max_advances: int, advance_limit: int, review_error: str,
) -> None:
    """Admit the bounded server-side review and explicit task manifest."""
    if max_advances > advance_limit or not reviewer_id.strip() or not inspect.iscoroutinefunction(reviewer):
        raise ValueError(review_error)
    if not isinstance(manifest, Path) or not manifest.is_absolute():
        raise ValueError("explicit manifest required")


_ForegroundRepositoryTaskT = TypeVar("_ForegroundRepositoryTaskT", bound="FrozenRepositoryTaskInputs")


def admit_foreground_repository_task(
    launch: _ForegroundGoalLaunch,
    *,
    workspace: Path,
    data_root: Path,
    open_task: Callable[[], _ForegroundRepositoryTaskT],
    prepare_repair_turn: Callable[[Path, Path, Callable[[], str]], object | None],
) -> _ForegroundRepositoryTaskT:
    """Confirm frozen task data and its repair turn before opening the application."""
    task = open_task()
    task.require_hosted_environment(
        workspace=workspace, data_root=data_root,
        application_root=launch.application_root,
        session_roots=tuple(scope.session_dir for scope in launch.scopes),
        interpreter=sys.executable,
    )
    if prepare_repair_turn(task.path, task.root, lambda: "Validate protected Method") is None:
        raise ValueError("hosted repository requires the single repair Method")
    return task


def validate_managed_application_launch(
    application_id: str, host_root: Path, application_root: Path, session_root: Path,
    store_state_root: Path | None,
) -> None:
    """Admit explicit managed launch facts before opening deployment authority."""
    _validate_application_launch_roots(
        application_id, host_root, application_root, session_root,
        canonical_error="managed application requires canonical paths",
        missing_error="managed Host root and application parent must exist",
    )
    if _overlaps_session_storage(session_root, (application_root,)):
        raise ValueError("managed application state must be separate from Session storage")
    if store_state_root is not None and (
        not store_state_root.is_absolute()
        or store_state_root != store_state_root.resolve()
        or _overlaps(store_state_root, session_root.parent)
        or _overlaps(store_state_root, application_root)
    ):
        raise ValueError("store admission state must be separate from writable application data")


def require_foreground_startup_remaining(started_at: float, *, now: float) -> float:
    remaining = 30 - (now - started_at)
    if not 0 < remaining <= 30:
        raise TimeoutError("hosted_startup_timeout")
    return remaining
