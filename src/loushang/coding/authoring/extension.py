"""Small native Extension author journey owned by Coding."""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Sequence
from functools import partial
from pathlib import Path
from secrets import token_hex

from loushang.ai.provider._offline_adapter import OfflineModelAdapter
from loushang.ai.types import ToolCall
from loushang.coding.composition.bootstrap import create_agent_session, create_services
from loushang.coding.package.pre_b_snapshot import (
    bind_disposable_coding_product_bootstrap,
)
from loushang.coding.resources.runtime import CodingResourceLoader
from loushang.coding.session.manager import SessionManager
from loushang.harness.config.agent import SettingsManager
from loushang.harness.plugin_authoring._offline_smoke import (
    prove_authoring_extension_tool,
    smoke_authoring_extension,
)
from loushang.harness.session._cleanup import hold_authoring_session

_NAME = re.compile(r"[a-z][a-z0-9_]*\Z")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="loushang-coding-extension",
        description="Create or prove a trusted workspace Python Extension.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="create one no-replace Extension file")
    init.add_argument("destination", help="file under .loushang/extensions/")
    smoke = commands.add_parser(
        "smoke", help="run one Extension tool in a disposable offline Coding Session"
    )
    smoke.add_argument("source_file")
    smoke.add_argument("--tool", required=True)
    smoke.add_argument(
        "--arguments", default="{}", help="JSON object of tool arguments"
    )
    smoke.add_argument("--expect", help="text expected in the tool result")
    args = parser.parse_args(argv)
    if args.command == "init":
        try:
            report = create_extension_source(args.destination)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        return 0
    try:
        arguments = json.loads(args.arguments)
    except json.JSONDecodeError as exc:
        parser.error(f"--arguments must be a JSON object: {exc}")
    if not isinstance(arguments, dict) or any(
        not isinstance(key, str) for key in arguments
    ):
        parser.error("--arguments must be a JSON object")
    report = smoke_extension_source(
        args.source_file,
        tool_name=args.tool,
        arguments=arguments,
        expected_text=args.expect,
    )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["status"] == "passed" else 1


def create_extension_source(destination: str | Path) -> dict[str, object]:
    """Create a trusted single-file Extension without replacing existing source."""

    source = Path(destination).expanduser().absolute()
    name = source.stem
    if source.suffix != ".py" or _NAME.fullmatch(name) is None:
        raise ValueError(
            "Extension destination must be a lowercase snake_case .py file"
        )
    if source.exists() or source.is_symlink():
        raise FileExistsError(f"Extension source already exists: {source}")
    source.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tool_name = f"{name}_echo"
    body = (
        "from loushang.harness.tools.authoring import direct_tool\n"
        "from loushang.harness.tools.core import tool\n\n\n"
        f'@tool(label="{name} Echo")\n'
        f"async def {tool_name}(message: str) -> str:\n"
        '    """Return the supplied message."""\n'
        f'    return f"{name}: {{message}}"\n\n\n'
        "def register(api):\n"
        f"    api.register_tool(direct_tool({tool_name}))\n"
    )
    with source.open("x", encoding="utf-8") as output:
        output.write(body)
    return {
        "sourcePath": str(source),
        "profile": "coding-native-extension-v1",
        "sourceLoad": "not_checked",
        "sessionSelection": "not_checked",
        "toolUse": "not_checked",
        "smokeCommand": [
            "loushang-coding-extension",
            "smoke",
            str(source),
            "--tool",
            tool_name,
            "--arguments",
            '{"message":"hello"}',
            "--expect",
            f"{name}: hello",
        ],
    }


def smoke_extension_source(
    source_file: str | Path,
    *,
    tool_name: str,
    arguments: dict[str, object],
    expected_text: str | None = None,
) -> dict[str, object]:
    """Prove a trusted Extension tool through real Coding Session execution.

    The temporary workspace isolates Product files, not Python execution. The
    source runs in this process with the caller's own permissions.
    """

    return smoke_authoring_extension(
        source_file,
        tool_name=tool_name,
        name_pattern=_NAME,
        source_directory=Path(".loushang", "extensions"),
        bind_product=lambda root, workspace, digest: bind_disposable_coding_product_bootstrap(
            root, workspace, namespace_id=digest, runtime_version="0.1.0",
        ),
        prove_tool=partial(
            _prove_tool_use, tool_name=tool_name, arguments=arguments,
            expected_text=expected_text,
        ),
    )


async def _prove_tool_use(
    workspace: Path,
    extension_name: str,
    report: dict[str, object],
    settings: SettingsManager,
    *,
    tool_name: str,
    arguments: dict[str, object],
    expected_text: str | None,
) -> None:
    adapter = OfflineModelAdapter(
        f"coding-extension-smoke-{token_hex(8)}",
        response_id="extension-smoke",
        text="Extension smoke complete.",
        tool_call=ToolCall(
            type="toolCall", id="extension-smoke-call", name=tool_name, arguments=arguments
        ),
    )
    async with hold_authoring_session(
        adapter.registered(),
        SessionManager,
        lambda manager: create_agent_session(
            session_manager=manager,
            model=adapter.model(
                model_id="offline-extension-smoke",
                name="Offline Extension Smoke",
                endpoint="extension-smoke-offline",
            ),
            system_prompt="Run the author Extension tool.",
            tools=[],
            services=create_services(
                settings_manager=settings,
                resource_loader=CodingResourceLoader(
                    workspace_root=workspace, project_resource_mode="standard"
                ),
            ),
        ),
        workspace=workspace,
        session_dir=workspace / ".loushang-sessions",
    ) as (_, session):
        await prove_authoring_extension_tool(
            session, extension_name=extension_name, tool_name=tool_name,
            expected_text=expected_text, session_label="Coding Session", report=report,
        )


__all__ = ["create_extension_source", "main", "smoke_extension_source"]
