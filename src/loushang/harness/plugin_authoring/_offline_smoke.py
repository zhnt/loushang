"""Disposable Product state and evidence for offline authoring checks."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
from collections.abc import AsyncIterator, Callable, Coroutine, Iterator, Sequence
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from io import StringIO
from pathlib import Path
from re import Pattern
from secrets import token_hex
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, Literal, Protocol, TypeVar
from zipfile import BadZipFile, ZipFile

from loushang.ai.provider._offline_adapter import OfflineModelAdapter
from loushang.ai.types import ToolCall
from loushang.harness.capabilities.prompt import expand_prompt_template
from loushang.harness.plugin_authoring.input_capture import capture_authoring_input
from loushang.harness.resources.frontmatter import strip_frontmatter

if TYPE_CHECKING:
    from loushang.ai.model import Model
    from loushang.harness.resources.types import ResourceBundle
    from loushang.harness.transcript.product_session import ProductTranscriptSession


_DataResourceKind = Literal["skill", "prompt", "theme"]
_SmokeKind = Literal["skill", "prompt", "theme", "bundle"]


class _DataWheelSmoke(Protocol):
    def __call__(
        self, wheel_path: str, /, *, kind: _SmokeKind, plugin_id: str,
        resource_name: str,
    ) -> dict[str, object]: ...


class _WorkerWheelSmoke(Protocol):
    def __call__(
        self, wheel_path: str, /, *, plugin_id: str, contribution_id: str, owner_id: str,
    ) -> dict[str, object]: ...


def run_authoring_wheel_smoke_cli(
    argv: Sequence[str] | None,
    *,
    program: str,
    description: str,
    smoke_data: _DataWheelSmoke,
    smoke_worker: _WorkerWheelSmoke,
) -> int:
    """Run the selected offline Wheel proof and emit its report."""
    parser = argparse.ArgumentParser(prog=program, description=description)
    parser.add_argument("wheel_file")
    parser.add_argument(
        "--kind", choices=("skill", "prompt", "theme", "worker", "bundle"), required=True
    )
    parser.add_argument("--plugin-id", required=True)
    parser.add_argument("--resource-name")
    parser.add_argument("--contribution-id")
    parser.add_argument("--owner-id")
    args = parser.parse_args(argv)
    if args.kind == "worker":
        if args.resource_name is not None:
            parser.error("--resource-name is for data Resources only")
        if args.contribution_id is None or args.owner_id is None:
            parser.error("Worker smoke requires --contribution-id and --owner-id")
        report = smoke_worker(
            args.wheel_file, plugin_id=args.plugin_id,
            contribution_id=args.contribution_id, owner_id=args.owner_id,
        )
    else:
        if args.resource_name is None:
            parser.error("Data Resource smoke requires --resource-name")
        if args.contribution_id is not None or args.owner_id is not None:
            parser.error("--contribution-id and --owner-id are for Worker only")
        report = smoke_data(
            args.wheel_file, kind=args.kind, plugin_id=args.plugin_id,
            resource_name=args.resource_name,
        )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["status"] == "passed" else 1


class _AuthoringSmokeContext(Protocol):
    @property
    def messages(self) -> Sequence[object]: ...


class _AuthoringSmokeSessionPort(Protocol):
    async def execute_command_async(self, invocation_name: str, args: str, /) -> object: ...

    def get_active_tool_names(self) -> list[str]: ...

    async def prompt(self, user_input: str, /) -> None: ...

    def get_session_context(self) -> _AuthoringSmokeContext: ...


class _AuthoringResourceSessionPort(Protocol):
    @property
    def resource_bundle(self) -> ResourceBundle | None: ...

    async def prompt(self, user_input: str, /) -> None: ...


class _DisposableAuthoringSession(_AuthoringSmokeSessionPort, _AuthoringResourceSessionPort, Protocol):
    async def dispose(self) -> None: ...


_TranscriptT = TypeVar("_TranscriptT", bound="ProductTranscriptSession")
_SessionT = TypeVar("_SessionT", bound=_DisposableAuthoringSession)


@dataclass(frozen=True, slots=True)
class OfflineAuthoringModel:
    """Model identity for a disposable authoring proof over the existing Session."""

    api_prefix: str
    response_id: str
    response_text: str
    model_id: str
    model_name: str
    endpoint: str

    @asynccontextmanager
    async def hold_session(
        self,
        transcript_type: type[_TranscriptT],
        build_session: Callable[[_TranscriptT, Model], _SessionT],
        *,
        workspace: Path,
        session_dir: Path,
        tool_call: ToolCall | None = None,
    ) -> AsyncIterator[tuple[_TranscriptT, _SessionT]]:
        adapter = OfflineModelAdapter(
            f"{self.api_prefix}-{token_hex(8)}", response_id=self.response_id,
            text=self.response_text, tool_call=tool_call,
        )
        with adapter.registered():
            manager = await transcript_type.new(
                session_dir=session_dir, cwd=str(workspace), persist=True,
            )
            try:
                session = build_session(manager, adapter.model(
                    model_id=self.model_id, name=self.model_name, endpoint=self.endpoint,
                ))
            except BaseException as error:
                try:
                    await manager.dispose_runtime_profile()
                except Exception as cleanup_error:
                    error.add_note(
                        f"Offline authoring Transcript cleanup failed: {type(cleanup_error).__name__}"
                    )
                raise
            try:
                yield manager, session
            finally:
                await session.dispose()


class _SelectionRefusal(RuntimeError):
    pass


class _UseRefusal(RuntimeError):
    pass


def _read_authoring_resource_body(
    wheel: Path, *, kind: Literal["skill", "prompt", "theme"],
    plugin_id: str, resource_name: str, arguments: str,
) -> str:
    member = (
        f"{plugin_id}/skills/{resource_name}/SKILL.md"
        if kind == "skill"
        else f"{plugin_id}/prompts/{resource_name}.md"
        if kind == "prompt"
        else f"{plugin_id}/themes/{resource_name}.json"
    )
    try:
        with ZipFile(wheel) as archive:
            info = archive.getinfo(member)
            if not 0 < info.file_size <= 1024 * 1024:
                raise _SelectionRefusal("selected Resource document is empty or oversized")
            body = archive.read(info).decode("utf-8")
    except (BadZipFile, KeyError, UnicodeDecodeError) as exc:
        raise _SelectionRefusal("Wheel lacks the requested Resource document") from exc
    try:
        if kind != "theme":
            body = strip_frontmatter(body).strip()
            if kind == "prompt":
                body = expand_prompt_template(body, arguments)
    except ValueError as exc:
        raise _SelectionRefusal(
            "requested Resource frontmatter or template is invalid"
        ) from exc
    if not body:
        raise _SelectionRefusal("selected Resource document has no body")
    return body


def require_authoring_resource_selection(
    bundle: ResourceBundle | None,
    *,
    kind: Literal["skill", "prompt", "theme"],
    name: str,
) -> ResourceBundle:
    """Check the selected Resource identity before exercising its body."""
    if bundle is None:
        raise _SelectionRefusal("new Session has no Resource bundle")
    selected = (
        bundle.skills if kind == "skill" else bundle.prompts if kind == "prompt" else bundle.themes
    )
    if not any(
        item.name == name and item.source_kind == "external_package" for item in selected
    ):
        raise _SelectionRefusal("requested external Resource is absent from new Session")
    return bundle


def require_authoring_tool_result(
    messages: Sequence[object], *, tool_name: str, expected_text: str | None
) -> None:
    results = [
        message
        for message in messages
        if getattr(message, "role", None) == "toolResult"
        and getattr(message, "tool_name", None) == tool_name
    ]
    if len(results) != 1 or getattr(results[0], "is_error"):
        raise RuntimeError("The requested tool did not return one successful result")
    result_text = "\n".join(
        part.text for part in getattr(results[0], "content")
        if getattr(part, "type", None) == "text"
    )
    if expected_text is not None and expected_text not in result_text:
        raise RuntimeError("Tool result did not contain the expected text")


@contextmanager
def hold_authoring_home(path: Path) -> Iterator[None]:
    previous = os.environ.get("LOUSHANG_HOME")
    path.mkdir(mode=0o700)
    os.environ["LOUSHANG_HOME"] = str(path)
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("LOUSHANG_HOME", None)
        else:
            os.environ["LOUSHANG_HOME"] = previous


def record_product_smoke_failure(
    report: dict[str, object],
    stage: str,
    code: str,
    detail: str | None = None,
    scratch_root: Path | None = None,
) -> dict[str, object]:
    report["failedStage"] = stage
    report["errorCode"] = code
    if stage in {"product_admission", "product_selection", "product_use"}:
        key = {
            "product_admission": "productAdmission",
            "product_selection": "productSelection",
            "product_use": "productUse",
        }[stage]
        report[key] = "failed"
    if detail:
        report["detail"] = (
            detail.replace(str(scratch_root), "<disposable-workspace>")
            if scratch_root is not None
            else detail
        )[:1000]
    return report


_ProductSettingsT = TypeVar("_ProductSettingsT")


def smoke_authoring_extension(
    source_file: str | Path,
    *,
    tool_name: str,
    name_pattern: Pattern[str],
    source_directory: Path,
    bind_product: Callable[[Path, Path, str], tuple[_ProductSettingsT, Callable[[], object]]],
    offline_model: OfflineAuthoringModel,
    transcript_type: type[_TranscriptT],
    build_session: Callable[[Path, _TranscriptT, Model, _ProductSettingsT], _DisposableAuthoringSession],
    arguments: dict[str, object],
    expected_text: str | None,
    session_label: str,
) -> dict[str, object]:
    """Exercise trusted Extension source in a disposable, offline Product."""
    report: dict[str, object] = {
        "status": "failed",
        "sourceLoad": "not_checked",
        "sessionSelection": "not_checked",
        "toolUse": "not_checked",
        "workspace": "disposable",
        "modelTransport": "offline",
        "executionTrust": "trusted_in_process",
    }
    source = Path(source_file).expanduser().absolute()
    if source.suffix != ".py" or name_pattern.fullmatch(source.stem) is None:
        return _extension_smoke_failure(report, "source_load", "invalid_extension_source")
    if name_pattern.fullmatch(tool_name) is None:
        return _extension_smoke_failure(report, "session_selection", "invalid_tool_name")
    try:
        source_bytes = capture_authoring_input(
            source,
            maximum_bytes=1024 * 1024,
            invalid_input="source must be a regular Python file of at most 1 MiB",
            changed_before_read="source changed while being captured",
            changed_during_read="source changed while being captured",
            require_visible_source=True,
        )
    except (OSError, ValueError) as exc:
        return _extension_smoke_failure(report, "source_load", "source_capture_refused", str(exc))
    with (
        TemporaryDirectory(prefix="loushang-extension-smoke-") as scratch,
        hold_authoring_home(Path(scratch) / "home"),
    ):
        workspace = Path(scratch) / "workspace"
        extensions = workspace / source_directory
        extensions.mkdir(mode=0o700, parents=True)
        (extensions / source.name).write_bytes(source_bytes)
        try:
            settings, bootstrap = bind_product(
                Path(scratch), workspace, sha256(source_bytes).hexdigest()
            )
            bootstrap()
            asyncio.run(prove_offline_authoring_extension(
                offline_model,
                transcript_type,
                lambda manager, model: build_session(workspace, manager, model, settings),
                workspace=workspace, extension_name=source.stem, report=report,
                tool_name=tool_name, arguments=arguments, expected_text=expected_text,
                session_label=session_label,
            ))
        except Exception as exc:
            stage = (
                "tool_use"
                if report["sessionSelection"] == "passed"
                else "session_selection"
                if report["sourceLoad"] == "passed"
                else "source_load"
            )
            return _extension_smoke_failure(report, stage, "extension_smoke_failed", str(exc))
    report["status"] = "passed"
    return report


def _extension_smoke_failure(
    report: dict[str, object], stage: str, code: str, detail: str | None = None
) -> dict[str, object]:
    report[
        {
            "source_load": "sourceLoad",
            "session_selection": "sessionSelection",
            "tool_use": "toolUse",
        }[stage]
    ] = "failed"
    report["failedStage"] = stage
    report["code"] = code
    if detail:
        report["detail"] = detail
    return report


async def prove_authoring_extension_tool(
    session: _AuthoringSmokeSessionPort,
    *,
    extension_name: str,
    tool_name: str,
    expected_text: str | None,
    session_label: str,
    report: dict[str, object],
) -> None:
    """Observe actual Extension discovery, selection and Tool result in order."""
    extensions_result = await session.execute_command_async("/extensions", "")
    extension_listing = getattr(extensions_result, "result", None)
    if extension_name not in str(extension_listing):
        raise RuntimeError(f"Extension was not listed by the {session_label}")
    report["sourceLoad"] = "passed"
    if tool_name not in session.get_active_tool_names():
        raise RuntimeError(f"Tool {tool_name} is not active in the {session_label}")
    report["sessionSelection"] = "passed"
    await session.prompt(f"Call {tool_name} with the supplied arguments.")
    require_authoring_tool_result(
        session.get_session_context().messages,
        tool_name=tool_name,
        expected_text=expected_text,
    )
    report["toolUse"] = "passed"


async def prove_offline_authoring_extension(
    model: OfflineAuthoringModel,
    transcript_type: type[_TranscriptT],
    build_session: Callable[[_TranscriptT, Model], _DisposableAuthoringSession],
    *,
    workspace: Path,
    extension_name: str,
    tool_name: str,
    arguments: dict[str, object],
    expected_text: str | None,
    session_label: str,
    report: dict[str, object],
) -> None:
    """Run and observe one trusted Extension call on a disposable Session."""
    tool_call = ToolCall(type="toolCall", id="extension-smoke-call", name=tool_name, arguments=arguments)
    async with model.hold_session(
        transcript_type, build_session, workspace=workspace,
        session_dir=workspace / ".loushang-sessions", tool_call=tool_call,
    ) as (_, session):
        await prove_authoring_extension_tool(
            session, extension_name=extension_name, tool_name=tool_name,
            expected_text=expected_text, session_label=session_label, report=report,
        )


@contextmanager
def hold_authoring_wheel(
    path: str | Path,
    report: dict[str, object],
    *,
    native_worker: bool,
    bind_product: Callable[[Path, Path], tuple[_ProductSettingsT, Callable[[], object]]],
) -> Iterator[tuple[Path, Path, Path, _ProductSettingsT] | None]:
    """Capture the Wheel and retain the isolated, bootstrapped Product through use."""
    try:
        source = Path(path)
        body = capture_authoring_input(
            source,
            maximum_bytes=2 * 1024 * 1024,
            invalid_input="Wheel must be a regular file within 2 MiB",
            changed_before_read="Wheel changed before capture",
            changed_during_read="Wheel changed during capture",
        )
    except (OSError, ValueError) as exc:
        record_product_smoke_failure(report, "artifact", "wheel_capture_refused", str(exc))
        yield None
        return
    report["artifactSha256"] = sha256(body).hexdigest()
    prefix = "loushang-worker-author-smoke-" if native_worker else "loushang-author-smoke-"
    with TemporaryDirectory(prefix=prefix) as scratch:
        root = Path(scratch)
        if native_worker:
            # Native Package admission requires resolved on-disk paths.
            root = root.resolve(strict=True)
        workspace = root / "workspace"
        workspace.mkdir(mode=0o700)
        if native_worker:
            workspace = workspace.resolve(strict=True)
            artifact_dir = root
        else:
            artifact_dir = root / "artifact"
            artifact_dir.mkdir(mode=0o700)
        captured = artifact_dir / source.name
        captured.write_bytes(body)
        with hold_authoring_home(root / "home"):
            settings, bootstrap = bind_product(root, workspace)
            try:
                bootstrap()
            except Exception as exc:
                record_product_smoke_failure(
                    report, "workspace_setup", "product_cutover_refused", str(exc), root
                )
                yield None
                return
            yield root, workspace, captured, settings


def smoke_data_plugin_use(
    *,
    wheel_path: str | Path,
    bind_product: Callable[[Path, Path], tuple[_ProductSettingsT, Callable[[], object]]],
    plugin_id: str,
    kind: _SmokeKind,
    resource_name: str,
    invocation_arguments: str,
    run_cli: Callable[..., Coroutine[object, object, int]],
    cli_label: str,
    plugin_id_pattern: Pattern[str],
    resource_name_pattern: Pattern[str],
    offline_model: OfflineAuthoringModel,
    transcript_type: type[_TranscriptT],
    build_session: Callable[[_TranscriptT, Model, _ProductSettingsT], _DisposableAuthoringSession],
    prove_theme: Callable[[str, _ProductSettingsT, ResourceBundle], None],
    after_enable: Callable[[_ProductSettingsT], None] | None = None,
) -> dict[str, object]:
    """Prove the standard Package install and enable before checking resource use."""
    report: dict[str, object] = {
        "status": "failed",
        "artifactSha256": None,
        "productAdmission": "not_checked",
        "productSelection": "not_checked",
        "productUse": "not_checked",
        "modelTransport": "offline",
        "workspace": "disposable",
    }
    if os.name != "posix":
        return record_product_smoke_failure(report, "artifact", "ordinary_posix_product_required")
    if kind not in {"skill", "prompt", "theme", "bundle"} or plugin_id_pattern.fullmatch(plugin_id) is None:
        return record_product_smoke_failure(report, "artifact", "invalid_profile_identity")
    group: list[tuple[Literal["skill", "prompt"], str]] = []
    if kind == "bundle":
        try:
            members = json.loads(resource_name)
            if not isinstance(members, list) or not 2 <= len(members) <= 8:
                raise ValueError
            for pair in members:
                if not isinstance(pair, list) or len(pair) != 2:
                    raise ValueError
                category, name = pair
                if (category not in ("skill", "prompt") or not isinstance(name, str) or len(name) > 64
                        or not resource_name_pattern.fullmatch(name) or (category, name) in group):
                    raise ValueError
                group.append((category, name))
        except (ValueError, RecursionError):
            return record_product_smoke_failure(report, "artifact", "invalid_resource_name")
    elif resource_name_pattern.fullmatch(resource_name) is None:
        return record_product_smoke_failure(report, "artifact", "invalid_resource_name")

    async def prove_resource_use(
        body: str, workspace: Path, session_root: Path, settings: _ProductSettingsT, wheel: Path,
    ) -> None:
        async with offline_model.hold_session(
            transcript_type, lambda manager, model: build_session(manager, model, settings),
            workspace=workspace, session_dir=session_root,
        ) as (manager, session):
            if kind == "bundle":
                await _prove_group(session, manager, wheel, plugin_id, group, invocation_arguments, report)
                return
            await prove_authoring_session_resource_use(
                session, manager, kind=kind, resource_name=resource_name,
                invocation_arguments=invocation_arguments, expected_body=body,
                prove_theme=partial(prove_theme, body, settings),
            )

    with hold_authoring_wheel(
        wheel_path, report, native_worker=False, bind_product=bind_product,
    ) as prepared:
        if prepared is None:
            return report
        root, workspace, wheel, settings = prepared

        def command(*args: str) -> str | None:
            stderr = StringIO()
            try:
                result = asyncio.run(run_cli(
                    list(args), cwd=workspace, stdin=StringIO(), stdout=StringIO(), stderr=stderr,
                ))
            except Exception as exc:
                return f"{type(exc).__name__}: {exc}"
            if result != 0:
                return stderr.getvalue().strip()[-1000:] or f"{cli_label} returned {result}"
            return None

        refusal = command("--install-package", str(wheel), "--package-scope", "project")
        if refusal is not None:
            return record_product_smoke_failure(
                report, "product_admission", "product_install_refused", refusal, root
            )
        report["productAdmission"] = "passed"
        refusal = command("--enable-plugin", plugin_id)
        if refusal is not None:
            return record_product_smoke_failure(
                report, "product_selection", "product_enable_refused", refusal, root
            )
        if after_enable is not None:
            after_enable(settings)
        try:
            body = "" if kind == "bundle" else _read_authoring_resource_body(
                wheel, kind=kind, plugin_id=plugin_id, resource_name=resource_name,
                arguments=invocation_arguments,
            )
            asyncio.run(prove_resource_use(body, workspace, root / "sessions", settings, wheel))
        except _SelectionRefusal as exc:
            stage, code, detail = "product_selection", "resource_not_selected", str(exc)
        except _UseRefusal as exc:
            report["productSelection"] = "passed"
            stage, code, detail = "product_use", "resource_use_unproven", str(exc)
        except Exception as exc:
            stage, code, detail = "product_selection", "resource_selection_unproven", str(exc)
        else:
            report.update(productSelection="passed", productUse="passed", status="passed")
            return report
        return record_product_smoke_failure(report, stage, code, detail, root)


def prove_prepared_authoring_resource_use(
    transcript: ProductTranscriptSession, *, invocation: str, expected_body: str,
) -> None:
    """Check both the logical input and prepared request after the offline turn."""
    snapshots = [
        entry for entry in transcript.get_entries() if entry.kind == "model.input.prepared"
    ]
    if len(snapshots) != 1:
        raise RuntimeError("new Session did not persist exactly one prepared model input")
    snapshot_id = getattr(snapshots[0].payload, "snapshot_id", None)
    if not isinstance(snapshot_id, str):
        raise RuntimeError("prepared model input has no snapshot ID")
    rebuilt = transcript.rebuild_model_input(snapshot_id)
    for surface in (rebuilt.logical_input, rebuilt.prepared_payload):
        user_text = tuple(_user_message_text(surface))
        if not any(expected_body in text for text in user_text):
            raise RuntimeError("selected Resource body is absent from prepared user message")
        if any(invocation in text for text in user_text):
            raise RuntimeError("raw slash invocation remained in prepared user message")


async def prove_authoring_session_resource_use(
    session: _AuthoringResourceSessionPort,
    transcript: ProductTranscriptSession,
    *,
    kind: _DataResourceKind,
    resource_name: str,
    invocation_arguments: str,
    expected_body: str,
    prove_theme: Callable[[ResourceBundle], None],
) -> None:
    """Check the selected Resource and its actual offline consumer."""
    bundle = require_authoring_resource_selection(
        session.resource_bundle, kind=kind, name=resource_name
    )
    if kind == "theme":
        try:
            prove_theme(bundle)
        except Exception as exc:
            raise _UseRefusal(str(exc)) from exc
        return

    command = f"/skill:{resource_name}" if kind == "skill" else f"/{resource_name}"
    invocation = f"{command} {invocation_arguments}"
    try:
        await session.prompt(invocation)
        prove_prepared_authoring_resource_use(
            transcript, invocation=invocation, expected_body=expected_body,
        )
    except Exception as exc:
        raise _UseRefusal(str(exc)) from exc


def _user_message_text(logical_input: object) -> Iterator[str]:
    if not isinstance(logical_input, dict):
        return
    messages = logical_input.get("messages")
    if not isinstance(messages, list):
        return
    for message in messages:
        if not isinstance(message, dict) or message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            yield content
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    value = part.get("text")
                    if isinstance(value, str):
                        yield value


_WorkerSettingsCo = TypeVar("_WorkerSettingsCo", covariant=True)


class _WorkerAuthoringProduct(Protocol[_WorkerSettingsCo]):
    def __call__(
        self, root: Path, workspace: Path, /, *, windows_candidate: bool,
    ) -> tuple[_WorkerSettingsCo, Callable[[], object]]: ...


def smoke_worker_candidate_selection(
    *,
    wheel_path: str | Path,
    bind_product: _WorkerAuthoringProduct[_ProductSettingsT],
    linux_command_module: str,
    windows_command_module: str,
    plugin_id: str,
    plugin_id_pattern: Pattern[str],
    contribution_id: str,
    owner_id: str,
    smoke_profile: str,
) -> dict[str, object]:
    """Exercise native candidate admission and read-back in an authoring workspace."""
    report: dict[str, object] = {
        "status": "failed",
        "smokeProfile": smoke_profile,
        "artifactSha256": None,
        "productAdmission": "not_checked",
        "productSelection": "not_checked",
        "nativeRelease": "not_checked",
        "productUse": "not_checked",
        "workspace": "disposable",
    }
    native_platform: Literal["linux-x86_64", "windows-amd64"]
    if sys.platform == "linux" and os.name == "posix":
        native_platform = "linux-x86_64"
    elif sys.platform == "win32" and os.name == "nt":
        native_platform = "windows-amd64"
    else:
        return record_product_smoke_failure(report, "artifact", "native_worker_candidate_required")
    if plugin_id_pattern.fullmatch(plugin_id) is None:
        return record_product_smoke_failure(report, "artifact", "invalid_profile_identity")
    windows = native_platform == "windows-amd64"
    with hold_authoring_wheel(
        wheel_path, report, native_worker=True,
        bind_product=partial(bind_product, windows_candidate=windows),
    ) as prepared:
        if prepared is None:
            return report
        root, workspace, wheel, _ = prepared
        command_prefix = (
            sys.executable, "-m", windows_command_module if windows else linux_command_module,
            "--workspace", str(workspace), *(("--windows-candidate",) if windows else ()),
        )

        def command(action: str, *arguments: str) -> dict[str, object]:
            completed = subprocess.run(
                (*command_prefix, action, *arguments),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
            if completed.returncode != 0:
                raise RuntimeError(completed.stderr.strip()[-1000:] or "Worker command refused")
            result = json.loads(completed.stdout)
            if not isinstance(result, dict):
                raise ValueError("Worker command returned an invalid Product result")
            return result

        linux = native_platform == "linux-x86_64"
        failure_stage = "product_admission"
        try:
            capture = command(
                "candidate-capture",
                "--wheel",
                str(wheel),
                "--contribution-id",
                contribution_id,
                "--owner-id",
                owner_id,
                *(("--native-platform", native_platform) if linux else ()),
            )
            binding = capture["workerCandidateBinding"]
            if not isinstance(binding, dict) or binding.get("pluginId") != plugin_id:
                raise ValueError("Captured Worker identity differs from request")
            digest = binding["artifactDigest"]
            if digest != report["artifactSha256"]:
                raise ValueError("Captured Worker differs from the author Wheel")
            candidate = ("--plugin-id", plugin_id, "--artifact-digest", digest)
            installed = command(
                "candidate-install", *candidate, "--operation-id", "author-smoke-install"
            )
            report["productAdmission"] = "passed"
            failure_stage = "product_selection"
            install_result = installed["candidateInstall"]
            if not isinstance(install_result, dict):
                raise ValueError("Product install result is unavailable")
            revision = install_result["inventoryRevision"]
            if type(revision) is not int:
                raise ValueError("Product inventory revision is unavailable")
            command(
                "candidate-enable",
                *candidate,
                "--operation-id",
                "author-smoke-enable",
                "--expected-inventory-revision",
                str(revision),
            )
            status = command(
                "candidate-status" if linux else "candidate-selection", "--plugin-id", plugin_id
            )
            selection = status["candidateSelection"]
            if not isinstance(selection, dict) or selection.get("stage") != "observed_in_read":
                raise ValueError("Selected Worker was not observed in Product")
            if linux:
                selected = (
                    status.get("snapshotStatus") == "partial_evidence"
                    and status.get("candidateOptInAlignment") == "not_allowed"
                )
            else:
                selected = (
                    selection.get("pluginId") == plugin_id
                    and selection.get("artifactDigest") == digest
                    and status.get("productUse") == "not_checked"
                )
            if not selected:
                raise ValueError("Selected Worker was not observed in Product")
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            code = (
                "worker_candidate_admission_refused"
                if failure_stage == "product_admission"
                else "worker_candidate_selection_refused"
            )
            return record_product_smoke_failure(report, failure_stage, code, str(exc), root)
        report["productSelection"] = "passed"
        report["selectedPluginVersion"] = selection["pluginVersion"]
        report["status"] = "passed"
        return report


def _latest_message(surface: object, expected: str, invocation: str, count: int) -> None:
    if not isinstance(surface, dict) or not isinstance(surface.get("messages"), list):
        raise _UseRefusal("No model input messages")
    users = [item for item in surface["messages"] if isinstance(item, dict) and item.get("role") == "user"]
    if len(users) != count:
        raise _UseRefusal("No unique new user message")
    texts = tuple(_user_message_text({"messages": [users[-1]]}))
    if not any(expected in text for text in texts) or any(invocation in text for text in texts):
        raise _UseRefusal("New input does not contain the expanded resource")


async def _prove_group(
    session: _AuthoringResourceSessionPort, manager: ProductTranscriptSession, wheel: Path,
    plugin_id: str, group: list[tuple[Literal["skill", "prompt"], str]], arguments: str, report: dict[str, object],
) -> None:
    proven: list[tuple[str, str]] = []
    report["provenItems"] = proven
    bundle = session.resource_bundle
    bodies = []
    with ZipFile(wheel) as archive:
        for kind, name in group:
            require_authoring_resource_selection(bundle, kind=kind, name=name)
            relative = f"skills/{name}/SKILL.md" if kind == "skill" else f"prompts/{name}.md"
            info = archive.getinfo(f"{plugin_id}/{relative}")
            if not 0 < info.file_size <= 1024 * 1024:
                raise _SelectionRefusal("Invalid selected member")
            text = strip_frontmatter(archive.read(info).decode()).strip()
            bodies.append(text if kind == "skill" else expand_prompt_template(text, arguments))
    ids: list[str] = []
    try:
        for (kind, name), expected in zip(group, bodies, strict=True):
            command = f"/skill:{name}" if kind == "skill" else f"/{name}"
            invocation = f"{command} {arguments}"
            await session.prompt(invocation)
            snapshots = [getattr(entry.payload, "snapshot_id", None) for entry in manager.get_entries()
                         if entry.kind == "model.input.prepared"]
            if (not expected or len(snapshots) != len(ids) + 1 or snapshots[:-1] != ids
                    or not isinstance(snapshots[-1], str) or not snapshots[-1] or snapshots[-1] in ids):
                raise _UseRefusal("Unexpected prepared input history")
            ids.append(snapshots[-1])
            rebuilt = manager.rebuild_model_input(ids[-1])
            for surface in (rebuilt.logical_input, rebuilt.prepared_payload):
                _latest_message(surface, expected, invocation, len(ids))
            proven.append((kind, name))
    except Exception as exc:
        raise _UseRefusal("Bundle invocation failed") from exc
