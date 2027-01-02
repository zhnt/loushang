"""Parse managed mux commands before loading their runtime or Product bindings."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from typing import Protocol, TextIO

from .contracts import (
    _HEX32,
    _HEX64,
    _MAX_MANAGED_LOG_TAIL,
    _MAX_MANAGED_TRACE_SECONDS,
    ManagedContractError,
    _match,
    require_mux_name,
    require_service_alias,
)

_DEFAULT_LOG_LIMIT = 50


def build_managed_mux_parser(*, program: str, description: str, allow_observe: bool = False) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=program, description=description)
    parser.add_argument("--json", dest="creation_json", action="store_true",
                        help="print the original JSON plan when creating a mux")
    commands = parser.add_subparsers(dest="action")
    if allow_observe:
        receive = commands.add_parser("receive", help="receive control from another local client")
        receive.add_argument("--server", required=True, help="exact existing service ID")
        observe = commands.add_parser("observe", help="wait for one local read-only activity share")
    new = commands.add_parser("new", help="create a named mux, start/reuse its service, and attach")
    new.add_argument("-s", "--name", required=True)
    new.add_argument("--empty", action="store_true",
                     help="require /new or /resume instead of opening a session on the first message")
    new.add_argument("--json", dest="creation_json", action="store_true", default=argparse.SUPPRESS,
                     help="print the original JSON plan before reserving the name")
    new.add_argument("--workspace", help="workspace for the new mux; defaults to cwd")
    creation = commands.add_parser("create", help="query an exact previous creation, or explicitly continue it")
    creation.add_argument("--server", required=True, help="exact original service ID (not an alias)")
    creation.add_argument("--operation", required=True, help="original creation operation ID")
    creation.add_argument("--continue", dest="continue_create", action="store_true",
                          help="confirm and continue the same creation once; never attach automatically")
    creation.add_argument("--yes", action="store_true", help="confirm continuing this exact creation")
    creation_status = commands.add_parser("create-status", help="read-only recorded creation fact; never start or resend")
    creation_status.add_argument("--server", required=True)
    creation_status.add_argument("--operation", required=True)
    attach = commands.add_parser("attach", help="reconnect by global name; never start a service")
    attach.add_argument("-t", "--target")
    attach.add_argument("--workspace", help="workspace for an empty mux")
    if allow_observe:
        for command in (observe, new, attach):
            command.add_argument("--service-activity", action="store_true",
                                 help="use explicit service-authorized read-only activity")
    listing = commands.add_parser("ls", help="read-only global reservations and recorded state (not liveness)")
    listing.add_argument("--after", help="page after this global name")
    diagnostic = commands.add_parser("status", help="read recorded service state and paths; never start or probe readiness")
    selected = diagnostic.add_mutually_exclusive_group()
    selected.add_argument("-t", "--target", help="global mux name, independent of cwd")
    selected.add_argument("--server", help="service alias or exact service ID, including services without mux names")
    logs = commands.add_parser("logs", help="read bounded lifecycle log tails; never create or repair logs")
    selected_logs = logs.add_mutually_exclusive_group(required=True)
    selected_logs.add_argument("-t", "--target")
    selected_logs.add_argument("--server", help="service alias or exact service ID")
    logs.add_argument(
        "--limit", type=int, default=_DEFAULT_LOG_LIMIT,
        help=f"maximum visible events, 1..{_MAX_MANAGED_LOG_TAIL} (default: {_DEFAULT_LOG_LIMIT})",
    )
    start = commands.add_parser("start", help="explicitly start/reuse a named mux's service; never replay mux creation")
    start.add_argument("-t", "--target", required=True)
    server = commands.add_parser("server", help="manage the Host independently of workspace and mux names")
    server_commands = server.add_subparsers(dest="server_action", required=True)
    server_start = server_commands.add_parser("start", help="start/reuse the Host without opening a workspace")
    server_start.add_argument("--name", help="optional stable service alias (separate from mux names)")
    server_start.add_argument("--trace-for", type=int, metavar="SECONDS",
                              help=f"request bounded trace for this new instance only, 1..{_MAX_MANAGED_TRACE_SECONDS} seconds")
    tunnel = server_commands.add_parser(
        "provision-tunnel", help="issue an app-only credential for a protected port forward"
    )
    tunnel.add_argument("--port", type=int, required=True, help="AppHost-side loopback port")
    stop = commands.add_parser("stop", help="gracefully stop a selected service; never force-kill")
    stopped = stop.add_mutually_exclusive_group(required=True)
    stopped.add_argument("--server", help="service alias or exact service ID")
    stopped.add_argument("--all", action="store_true", help="stop only the confirmed namespace instance snapshot")
    stop.add_argument("--yes", action="store_true", help="confirm stopping this service and all its muxes")
    close = commands.add_parser("close", help="close one mux, or reconcile an exact previous close; keep Session files")
    target = close.add_mutually_exclusive_group(required=True)
    target.add_argument("-t", "--target")
    target.add_argument("--server")
    close.add_argument("--operation", help="exact previous close operation ID; requires --server")
    close.add_argument("--continue", dest="continue_close", action="store_true",
                       help="explicitly resend the same idempotent close; requires --server and --operation")
    close.add_argument("--yes", action="store_true", help="confirm this exact close or reconciliation")
    status = commands.add_parser("close-status", help="read-only close result; never start, renew, close, or reconcile")
    status.add_argument("--server", required=True)
    status.add_argument("--operation", required=True)
    return parser


def parse_managed_mux_arguments(
    parser: argparse.ArgumentParser,
    argv: Sequence[str] | None,
    *,
    stdin: TextIO,
    stdout: TextIO,
) -> argparse.Namespace:
    """Validate the management request and terminal admission before dispatch."""
    args = parser.parse_args(argv)
    if args.creation_json and args.action not in (None, "new"):
        parser.error("--json applies only to mux creation")
    if args.action == "logs" and not 1 <= args.limit <= _MAX_MANAGED_LOG_TAIL:
        parser.error(f"--limit must be between 1 and {_MAX_MANAGED_LOG_TAIL}")
    if getattr(args, "trace_for", None) is not None and not 1 <= args.trace_for <= _MAX_MANAGED_TRACE_SECONDS:
        parser.error(f"--trace-for must be between 1 and {_MAX_MANAGED_TRACE_SECONDS} seconds")
    if args.action in (None, "new", "attach", "receive") and (not stdin.isatty() or not stdout.isatty()):
        parser.error(f"interactive {parser.prog} requires a terminal on stdin and stdout")
    if args.action in ("stop", "close") and not args.yes and (not stdin.isatty() or not stdout.isatty()):
        parser.error("non-interactive " + args.action + " requires --yes")
    if args.action == "create":
        if args.yes and not args.continue_create:
            parser.error("--yes requires --continue")
        if args.continue_create and not args.yes and (not stdin.isatty() or not stdout.isatty()):
            parser.error("non-interactive create --continue requires --yes")
    if args.action == "close" and (bool(args.server) != bool(args.operation) or args.continue_close and not args.operation):
        parser.error("--operation requires --server; --continue requires both")
    if getattr(args, "server_action", None) == "provision-tunnel":
        if not 1 <= args.port <= 65535:
            parser.error("--port must be between 1 and 65535")
        return args

    for name in (getattr(args, "name", None), getattr(args, "target", None), getattr(args, "after", None)):
        if name is not None:
            try:
                (require_service_alias if args.action == "server" else require_mux_name)(name)
            except ManagedContractError:
                parser.error("invalid service alias" if args.action == "server" else "invalid mux name")
    if args.action in ("receive", "stop", "close", "close-status", "create", "create-status", "status", "logs"):
        try:
            if args.server is not None:
                if args.action in ("stop", "status", "logs") and _HEX64.fullmatch(args.server) is None:
                    require_service_alias(args.server)
                else:
                    _match(args.server, _HEX64)
            if getattr(args, "operation", None) is not None:
                _match(args.operation, _HEX32)
        except ManagedContractError:
            parser.error("expected service alias or exact service ID" if args.action in ("stop", "status", "logs")
                         else "expected exact service and operation IDs")
    return args


class _ManagedMuxEntryCommand(Protocol):
    def __call__(
        self, args: argparse.Namespace, *, stdin: TextIO, stdout: TextIO, stderr: TextIO,
    ) -> int: ...


def run_managed_mux_entry(
    argv: Sequence[str] | None,
    *,
    program: str,
    description: str,
    load_command: Callable[[], _ManagedMuxEntryCommand],
    product_id: str,
    application_id: str,
    observe: Callable[[TextIO], int] | None = None,
    observe_service: Callable[[TextIO, TextIO], int] | None = None,
) -> int:
    """Admit the CLI request before resolving its managed runtime or credential."""
    parser = build_managed_mux_parser(program=program, description=description, allow_observe=observe is not None)
    stdin, stdout = sys.stdin, sys.stdout
    args = parse_managed_mux_arguments(parser, argv, stdin=stdin, stdout=stdout)
    if args.action == "observe" and observe is not None:
        if args.service_activity:
            if not observe_service or not stdin.isatty() or not stdout.isatty():
                parser.error("service activity requires interactive confirmation")
            return observe_service(stdin, stdout)
        return observe(stdout)
    if getattr(args, "server_action", None) != "provision-tunnel":
        return load_command()(args, stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)

    from loushang.appserver.app_tunnel_record import provision_app_tunnel_record

    from .defaults import resolve_managed_defaults

    try:
        home = resolve_managed_defaults().platform.home
        path = provision_app_tunnel_record(
            home, args.port, application_id=application_id, product_id=product_id,
        )
    except FileExistsError:
        parser.error("app tunnel directory already exists")
    except FileNotFoundError:
        parser.error("initialize Loushang home before provisioning a tunnel")
    print(path, file=stdout)
    return 0
