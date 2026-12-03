"""Explicit foreground stdio Coding application, separate from default routes."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from typing import TYPE_CHECKING

from loushang.agent.types import StreamFn
from loushang.ai.model import Model, ModelSelection
from loushang.apphost.integrations._foreground_launch import (
    add_foreground_launch_arguments,
    add_foreground_stdio_selection,
    admit_foreground_stdio_options,
    run_foreground_stdio_entry,
)
from loushang.apphost.integrations._foreground_stdio import (
    _InheritedStdioForeground,
    execute_foreground_stdio_command,
    require_foreground_stdio_configuration,
)
from loushang.harness.tools.core import ToolDefinition

if TYPE_CHECKING:
    from loushang.coding.hosted.bootstrap import (
        CodingHostedLaunchV1 as CodingHostedLaunchV1,
    )
    from loushang.coding.hosted.session import (
        CodingHostedProductRuntimeFactoryForSession,
    )


def __getattr__(name: str) -> type[CodingHostedLaunchV1]:
    if name == "CodingHostedLaunchV1":
        from loushang.coding.hosted.bootstrap import CodingHostedLaunchV1

        globals()[name] = CodingHostedLaunchV1
        return CodingHostedLaunchV1
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class CodingHostedCommandV1(_InheritedStdioForeground):
    """Publish startup and shutdown ownership before acquiring the G13 lease.

    Model/transport and safe-tool overrides are trusted library test seams;
    the installed command never accepts remote factory/module selection.
    """

    def __init__(
        self,
        launch: CodingHostedLaunchV1,
        *,
        model: Model | ModelSelection | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
        connection_timeout: float = 10.0,
        settlement_timeout: float = 60.0,
        session_discovery: bool = False,
        session_execution: bool = False,
        package_product_runtime_factory_for_session: (
            CodingHostedProductRuntimeFactoryForSession | None
        ) = None,
    ) -> None:
        require_foreground_stdio_configuration(
            session_discovery=session_discovery, session_execution=session_execution,
            connection_timeout=connection_timeout, settlement_timeout=settlement_timeout,
        )
        from loushang.coding.hosted.bootstrap import (
            create_coding_hosted_attempt,
            prepare_coding_hosted_session_roots,
        )

        self._launch = launch
        attempt = create_coding_hosted_attempt(
            launch,
            model=model,
            stream_fn=stream_fn,
            tools=tools,
            session_discovery=session_discovery,
            owned_transcripts=session_execution,
            package_product_runtime_factory_for_session=(
                package_product_runtime_factory_for_session
            ),
        )
        super().__init__(
            attempt,
            connection_timeout=connection_timeout,
            settlement_timeout=settlement_timeout,
            session_discovery=session_discovery,
            session_execution=session_execution,
            prepare_session_roots=(
                (lambda: prepare_coding_hosted_session_roots(self._launch))
                if session_execution
                else None
            ),
        )


def _parser(*, allow_discovery: bool = False) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="loushang-hosted",
        description="Explicit foreground Coding application over inherited stdio; EOF shuts it down.",
    )
    add_foreground_launch_arguments(
        parser,
        default_application_id="coding.default",
        help_text={
            "workspace": "trusted execution workspace",
            "application-root": "private continuity directory (parent must exist)",
            "application-id": "stable application key to recover",
            "cwd-sessions": "exact cwd canonical Session directory",
            "home-sessions": "exact user-global canonical Session directory",
        },
    )
    add_foreground_stdio_selection(parser, allow_discovery=allow_discovery)
    return parser


def parse_launch(
    argv: Sequence[str] | None = None,
) -> tuple[CodingHostedLaunchV1, bool]:
    """Legacy library parser: never accept a selection this pair cannot carry."""
    launch, describe, _, _ = _parse_options(argv, allow_discovery=False)
    return launch, describe


def _parse_options(
    argv: Sequence[str] | None,
    *,
    allow_discovery: bool,
) -> tuple[CodingHostedLaunchV1, bool, bool, bool]:
    parser = _parser(allow_discovery=allow_discovery)
    args = parser.parse_args(argv)
    from loushang.coding.hosted.bootstrap import CodingHostedLaunchV1

    return admit_foreground_stdio_options(
        parser, args, build_launch=CodingHostedLaunchV1, allow_discovery=allow_discovery,
    )


def execute_hosted_command(command: CodingHostedCommandV1) -> int:
    """Run the explicit foreground stdio command and report its exit status."""
    return execute_foreground_stdio_command(command)


def main(argv: Sequence[str] | None = None) -> int:
    launch, describe, discovery, execution = _parse_options(
        argv, allow_discovery=True
    )
    return run_foreground_stdio_entry(
        launch, describe=describe, discovery=discovery, execution=execution,
        build_command=lambda selected, discover, execute: CodingHostedCommandV1(
            selected, session_discovery=discover, session_execution=execute,
        ),
        run_command=execute_hosted_command,
    )


if __name__ == "__main__":
    raise SystemExit(main())
