"""CLI arguments and lifecycle commands for explicitly selected Worker Wheels."""

from __future__ import annotations

import asyncio
import os
import platform
import sys
from argparse import SUPPRESS, ArgumentParser, Namespace, _SubParsersAction
from collections.abc import Callable, Coroutine, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Generic, Literal, Protocol, TypeVar, cast

from loushang.harness.package_product._application_runtime import (
    hold_fenced_application_product,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductSelectedManifestReadPort,
)
from loushang.harness.package_product.product_worker_candidate import (
    NativeWorkerReleaseInput,
    _capture_worker_candidate_installations,
    _change_worker_candidate_lifecycle,
    _install_worker_candidate,
    _observe_installed_worker_candidate,
    _update_worker_candidate,
    _worker_candidate_revision_matches,
)
from loushang.harness.plugin_management.package_product import (
    PackageProductRuntimeReadError,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWorkerAdmissionV1,
)
from loushang.harness.worker.history._native_approval import _NativeReviewMethods
from loushang.harness.worker.package_candidate import WorkerPackageCandidateV1
from loushang.harness.worker.product_facts import (
    ProductWorkerOptInFacts,
)

from .package_lifecycle import package_operator_error_code, run_package_operator_command
from .worker_recovery import (
    add_posix_worker_recovery_commands,
    add_windows_worker_recovery_commands,
    execute_posix_worker_recovery_action,
    execute_windows_worker_recovery_action,
)

if TYPE_CHECKING:
    from loushang.harness.package_product._application_runtime import (
        FencedProductSourceCatalogs,
    )
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product._linux_worker_native_release import (
        A,
        C,
        M,
        R,
        _ApprovalDecisionT,
        _LinuxWorkerNativeReleaseCustody,
        _ProductRootedNativeApprovalRecords,
    )
    from loushang.harness.package_product._plugin_bootstrap import (
        FreshProductBootstrap,
    )
    from loushang.harness.package_product._windows_worker_backend_release import (
        _WindowsBackendInstalledMethods,
    )


_CHANGE_ACTIONS = (
    "candidate-install",
    "candidate-update",
    "candidate-enable",
    "candidate-disable",
    "candidate-remove",
)
WORKER_CANDIDATE_CHANGE_ACTIONS = frozenset(_CHANGE_ACTIONS)
WORKER_CANDIDATE_OPT_IN_ACTIONS = (
    "candidate-status",
    "candidate-allow",
    "candidate-revoke",
)

_LINUX_CANDIDATE_HELP = {
    "candidate-capture": "capture one inert Product Worker Wheel candidate",
    "candidate-install": "install one captured Worker candidate disabled",
    "candidate-update": "update one installed Worker from an exact revision",
    "candidate-enable": "enable one exact installed Worker candidate",
    "candidate-disable": "disable one exact installed Worker candidate",
    "candidate-remove": "remove one Worker candidate from Desired State",
}
_WINDOWS_CANDIDATE_HELP = {
    "candidate-capture": "capture one inert Worker Wheel",
    "candidate-install": "install one captured Worker disabled",
    "candidate-update": "update one exact installed Worker revision",
    "candidate-enable": "enable one exact installed Worker",
    "candidate-disable": "disable one exact installed Worker",
    "candidate-remove": "remove one Worker from Desired State",
}
_LINUX_OPT_IN_HELP = {
    "candidate-status": "read one explicit Product Worker opt-in decision",
    "candidate-allow": "allow one selected Worker candidate, without routing Sessions",
    "candidate-revoke": "revoke one Product Worker candidate opt-in",
}
_WINDOWS_OPT_IN_HELP = {
    "candidate-status": "read one Worker opt-in",
    "candidate-allow": "allow one selected Worker",
    "candidate-revoke": "revoke one Worker opt-in",
}


def add_worker_candidate_commands(
    actions: _SubParsersAction[ArgumentParser],
    *,
    help_text: Mapping[str, str],
    native_platform_option: str | None = None,
) -> None:
    capture = actions.add_parser(
        "candidate-capture", help=help_text["candidate-capture"]
    )
    capture.add_argument("--wheel", required=True)
    capture.add_argument("--contribution-id", required=True)
    capture.add_argument("--owner-id", required=True)
    if native_platform_option is not None:
        capture.add_argument(
            "--native-platform", choices=(native_platform_option,), required=True
        )
    for action in _CHANGE_ACTIONS:
        command = actions.add_parser(action, help=help_text[action])
        command.add_argument("--plugin-id", required=True)
        if action == "candidate-update":
            command.add_argument("--from-artifact-digest", required=True)
        command.add_argument("--artifact-digest", required=True)
        command.add_argument("--operation-id", required=True)
        if action != "candidate-install":
            command.add_argument(
                "--expected-inventory-revision", type=int, required=True
            )


def add_worker_candidate_opt_in_commands(
    actions: _SubParsersAction[ArgumentParser], *, help_text: Mapping[str, str]
) -> None:
    for action in WORKER_CANDIDATE_OPT_IN_ACTIONS:
        command = actions.add_parser(action, help=help_text[action])
        command.add_argument("--plugin-id", required=True)
        if action != "candidate-status":
            command.add_argument("--operation-id", required=True)
            command.add_argument("--expected-generation", type=int, required=True)
        if action == "candidate-allow":
            command.add_argument("--require-worker", action="store_true")


def add_native_worker_review_commands(
    actions: _SubParsersAction[ArgumentParser],
    *,
    prefix: str = "",
    review_help: str,
    approve_help: str,
) -> None:
    review = actions.add_parser(prefix + "review", help=review_help)
    review.add_argument("--wheel", required=True)
    approve = actions.add_parser(prefix + "approve", help=approve_help)
    approve.add_argument("--wheel", required=True)
    approve.add_argument("--review-id", required=True)
    approve.add_argument("--operation-id", required=True)
    approve.add_argument("--expected-generation", type=int, required=True)


_ReleaseReviewT = TypeVar("_ReleaseReviewT", bound=_NativeReviewMethods)


class _ReleaseReviewIdentity(Protocol):
    @property
    def review_id(self) -> str: ...


_ReviewIdentityT = TypeVar("_ReviewIdentityT", bound=_ReleaseReviewIdentity)


def inspect_native_worker_release(
    release_input: NativeWorkerReleaseInput,
    args: Namespace,
    inspect_release: Callable[[bytes], _ReviewIdentityT],
    *,
    require_review_id: bool,
    changed_message: str,
) -> tuple[bytes, _ReviewIdentityT]:
    """Capture the Wheel once and validate an operator's exact review reference."""
    wheel = release_input.read(args.wheel)
    review = inspect_release(wheel)
    if require_review_id and args.review_id != review.review_id:
        raise ValueError(changed_message)
    return wheel, review


def execute_linux_worker_release_action(
    product: PosixLocalWheelProductSessionOwner,
    args: Namespace,
    *,
    release_input: NativeWorkerReleaseInput,
    custody: _LinuxWorkerNativeReleaseCustody[A, _ReleaseReviewT, C, M, R],
    open_approval: Callable[
        [PosixLocalWheelProductSessionOwner],
        _ProductRootedNativeApprovalRecords[A, _ApprovalDecisionT],
    ],
    label: str,
) -> dict[str, object]:
    """Drive operator actions through the original Linux Product approval and custody."""
    approval = open_approval(product)
    action = args.action
    if action == "status":
        return native_worker_approval_document(approval.current())
    if action == "repair-install":
        decision = approval.current()
        if decision is None or decision.action != "approve" or decision.approval is None:
            raise ValueError(f"{label} native release approval is absent")
        reader = custody.repair(product, approval_owner=approval, approved=decision.approval)
        return {"nativeClosure": reader.current_closure().to_dict()}

    approved = None
    if action != "revoke":
        wheel, review = inspect_native_worker_release(
            release_input,
            args,
            lambda body: custody.review(product, wheel=body),
            require_review_id=action == "approve",
            changed_message=f"{label} native release review changed",
        )
        if action == "review":
            return {"nativeReleaseReview": review.to_dict()}
        approved = review.approval
        if action == "install":
            decision = approval.current()
            if (
                decision is None
                or decision.action != "approve"
                or decision.approval != approved
            ):
                raise ValueError(f"{label} native release approval is not current")
            reader = custody.install(
                product, approval_owner=approval, approved=approved, wheel=wheel
            )
            return {"nativeClosure": reader.current_closure().to_dict()}
        if action != "approve":
            raise ValueError(f"{label} native command is unsupported")
    return native_worker_approval_document(
        approval.change(
            operation_id=args.operation_id,
            expected_generation=args.expected_generation,
            action=action,
            approval=approved,
        )
    )


class _WorkerCandidateRecord(Protocol):
    def to_dict(self) -> dict[str, object]: ...


def native_worker_approval_document(
    decision: _WorkerCandidateRecord | None,
) -> dict[str, object]:
    return {"approvalDecision": None if decision is None else decision.to_dict()}


class _WindowsReleaseApproval(Protocol):
    def current(self) -> _WorkerCandidateRecord | None: ...

    def approve(
        self, *, loushang_wheel: bytes, review_id: str,
        operation_id: str, expected_generation: int,
    ) -> _WorkerCandidateRecord: ...

    def revoke(self, *, operation_id: str, expected_generation: int) -> _WorkerCandidateRecord: ...


def execute_windows_worker_release_action(
    product: WindowsLocalWheelProductSessionOwner,
    args: Namespace,
    *,
    release_input: NativeWorkerReleaseInput,
    open_approval: Callable[[WindowsLocalWheelProductSessionOwner], _WindowsReleaseApproval],
    backend_type: type[_WindowsBackendInstalledMethods],
) -> dict[str, object]:
    """Drive operator actions through the original Windows approval and installer."""
    action = args.action
    if action == "release-status":
        return native_worker_approval_document(open_approval(product).current())
    if action == "release-revoke":
        return native_worker_approval_document(
            open_approval(product).revoke(
                operation_id=args.operation_id, expected_generation=args.expected_generation
            )
        )
    if action not in {"release-review", "release-approve", "release-install"}:
        raise ValueError("Windows Worker candidate action is unsupported")
    wheel, review = inspect_native_worker_release(
        release_input,
        args,
        lambda body: backend_type._review_release(product, loushang_wheel=body),
        require_review_id=action != "release-review",
        changed_message="Windows Worker backend review changed",
    )
    if action == "release-review":
        return {"nativeReleaseReview": review.to_dict()}
    if action == "release-approve":
        return native_worker_approval_document(
            open_approval(product).approve(
                loushang_wheel=wheel, review_id=args.review_id,
                operation_id=args.operation_id, expected_generation=args.expected_generation,
            )
        )
    native = backend_type._install(product, loushang_wheel=wheel, review_id=args.review_id)
    return {
        "nativeClosure": native.native_closure().to_dict(),
        "approvalGeneration": native.approval_generation,
    }


class _OptInAuthority(Protocol):
    def current(self, plugin_id: str) -> _CandidateStatusDecision | None: ...

    def allow(
        self,
        *,
        plugin_id: str,
        operation_id: str,
        expected_generation: int,
        require_worker: bool,
    ) -> _WorkerCandidateRecord: ...

    def revoke(
        self, *, plugin_id: str, operation_id: str, expected_generation: int
    ) -> _WorkerCandidateRecord: ...


_ProductT = TypeVar(
    "_ProductT", PosixLocalWheelProductSessionOwner, WindowsLocalWheelProductSessionOwner
)
_ProductContraT = TypeVar(
    "_ProductContraT", PosixLocalWheelProductSessionOwner,
    WindowsLocalWheelProductSessionOwner, contravariant=True,
)


@dataclass(frozen=True, slots=True)
class _NativeWorkerCandidateActions(Generic[_ProductT]):
    product_type: type[_ProductT]
    execute: Callable[[_ProductT, Namespace], dict[str, object]]
    open_status: Callable[
        [CodingPluginLifecycleStateLayout, FencedProductSourceCatalogs],
        AbstractContextManager[_CandidateStatusReader],
    ] | None = None


def _bind_coding_posix_candidate_actions(
    operator: NativeWorkerCandidateOperator,
    *,
    load_query: Callable[[], _WorkerQuery[PosixLocalWheelProductSessionOwner]],
) -> _NativeWorkerCandidateActions[PosixLocalWheelProductSessionOwner]:
    """Use one operator for offline recovery, native release and read-only status."""
    from loushang.harness.package_product import _worker_product_authority
    from loushang.harness.package_product._coding_product_state import (
        open_coding_product_worker_status_reader,
    )
    from loushang.harness.package_product._coding_worker_installed_native import (
        _PRODUCT_NATIVE_RELEASE,
    )
    from loushang.harness.package_product._coding_worker_native_approval import (
        CodingWorkerNativeApprovalJournal,
    )
    from loushang.harness.package_product._linux_worker_recovery import (
        _REGISTERED_RECOVERY,
    )
    from loushang.harness.package_product._posix_worker_journals import (
        _CODING_GATED_RECOVERY,
    )

    execute = operator.bind_product_actions(
        opt_in_owner=lambda product: _worker_product_authority.CodingWorkerProductOptInOwner(product),
        recover=partial(
            execute_posix_worker_recovery_action,
            gated_recovery=_CODING_GATED_RECOVERY, registered_recovery=_REGISTERED_RECOVERY,
        ),
        release=partial(
            execute_linux_worker_release_action,
            release_input=NativeWorkerReleaseInput(
                "Coding Worker native Wheel", 4 * 1024 * 1024, "linux-x86_64",
            ),
            custody=_PRODUCT_NATIVE_RELEASE,
            open_approval=CodingWorkerNativeApprovalJournal, label=operator.label,
        ),
        load_query=load_query,
    )
    return _NativeWorkerCandidateActions(
        PosixLocalWheelProductSessionOwner, execute, open_coding_product_worker_status_reader,
    )


def _bind_coding_windows_candidate_actions(
    operator: NativeWorkerCandidateOperator,
) -> _NativeWorkerCandidateActions[WindowsLocalWheelProductSessionOwner]:
    """Join the original Windows release, recovery and candidate authorities."""
    from loushang.harness.package_product import _worker_product_authority
    from loushang.harness.package_product._coding_windows_worker_retirement import (
        _NORMAL_STAGE_RETIREMENT,
        _RECOVER_CRASH,
    )
    from loushang.harness.package_product._coding_worker_windows_installed_backend import (
        CodingWindowsWorkerInstalledBackendV1,
    )
    from loushang.harness.package_product._coding_worker_windows_native_approval_owner import (
        CodingWindowsWorkerNativeApprovalOwner,
    )

    execute = operator.bind_product_actions(
        opt_in_owner=lambda product: _worker_product_authority.CodingWindowsWorkerProductOptInOwner(product),
        recover=partial(
            execute_windows_worker_recovery_action,
            recover_crash=_RECOVER_CRASH,
            retirement=_NORMAL_STAGE_RETIREMENT,
        ),
        release=partial(
            execute_windows_worker_release_action,
            release_input=NativeWorkerReleaseInput(
                "Windows Worker backend Wheel", 64 * 1024 * 1024, "windows-amd64",
            ),
            open_approval=CodingWindowsWorkerNativeApprovalOwner,
            backend_type=CodingWindowsWorkerInstalledBackendV1,
        ),
    )
    return _NativeWorkerCandidateActions(WindowsLocalWheelProductSessionOwner, execute)


_WorkerCandidateCommand = Callable[[Sequence[str] | None], int]


def bind_coding_posix_candidate_command(
    *,
    error_type: type[NativeWorkerCandidateCommandError],
    resolve_layout: Callable[[Path], CodingPluginLifecycleStateLayout],
    product_bootstrap: FreshProductBootstrap[CodingPluginLifecycleStateLayout, Any, Any],
    load_query: Callable[[], _WorkerQuery[PosixLocalWheelProductSessionOwner]],
) -> tuple[NativeWorkerCandidateOperator, _WorkerCandidateCommand]:
    """Bind the Linux entry, including its selected Session query operation."""
    operator = NativeWorkerCandidateOperator.coding_linux(error_type)
    actions = _bind_coding_posix_candidate_actions(operator, load_query=load_query)
    return operator, operator._bind_coding_command(
        resolve_layout=resolve_layout, product_bootstrap=product_bootstrap,
        actions=actions,
    )


def bind_coding_windows_candidate_command(
    *,
    error_type: type[NativeWorkerCandidateCommandError],
    resolve_layout: Callable[[Path], CodingPluginLifecycleStateLayout],
    product_bootstrap: FreshProductBootstrap[CodingPluginLifecycleStateLayout, Any, Any],
) -> _WorkerCandidateCommand:
    """Bind the Windows entry to its installed owners and offline recovery."""
    operator = NativeWorkerCandidateOperator.coding_windows(error_type)
    actions = _bind_coding_windows_candidate_actions(operator)
    return operator._bind_coding_command(
        resolve_layout=resolve_layout, product_bootstrap=product_bootstrap,
        actions=actions,
    )


class _WorkerQuery(Protocol[_ProductContraT]):
    def __call__(
        self, *, product: _ProductContraT, workspace: Path, plugin_id: str,
        session_file: Path, symbol: str,
    ) -> Coroutine[object, object, str]: ...


class NativeWorkerCandidateCommandError(ValueError):
    """Keep the stable code and original diagnostic message for operator refusal."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class NativeWorkerCandidateOperator:
    """Route native candidate commands through the existing Package CLI owners."""

    product_id: str
    native_platform: Literal["linux-x86_64", "windows-amd64"]
    label: str
    error_type: Callable[[str, str], Exception]
    error_prefix: str
    not_directory: str
    refused: str
    failure_code: str
    ordinary_session_routing: str | None = None
    compact: bool = False

    @classmethod
    def coding_linux(
        cls, error_type: Callable[[str, str], Exception],
    ) -> NativeWorkerCandidateOperator:
        return cls(
            product_id="coding", native_platform="linux-x86_64", label="Coding Worker",
            error_type=error_type, error_prefix="coding_worker",
            not_directory="Coding workspace is not a directory",
            refused="Coding Worker native command refused",
            failure_code="coding_worker_native_command_unavailable",
            ordinary_session_routing="python_sdk_explicit_linux", compact=True,
        )

    @classmethod
    def coding_windows(
        cls, error_type: Callable[[str, str], Exception],
    ) -> NativeWorkerCandidateOperator:
        return cls(
            product_id="coding", native_platform="windows-amd64", label="Windows Worker",
            error_type=error_type, error_prefix="windows_worker",
            not_directory="Coding workspace must be a directory",
            refused="Windows Worker candidate refused",
            failure_code="windows_worker_candidate_recovery_unavailable",
        )

    def command_parser(
        self, *, program: str, workspace_help: str
    ) -> tuple[ArgumentParser, _SubParsersAction[ArgumentParser]]:
        parser = ArgumentParser(prog=program)
        if self.native_platform == "windows-amd64":
            parser.add_argument("--workspace", required=True, help=workspace_help)
            parser.add_argument("--windows-candidate", action="store_true", help=SUPPRESS)
        else:
            parser.add_argument("--workspace", default=".", help=workspace_help)
        return parser, parser.add_subparsers(dest="action", required=True)

    def operator_parser(self, *, program: str, workspace_help: str) -> ArgumentParser:
        """Register the supported native actions in their published help order."""
        parser, actions = self.command_parser(program=program, workspace_help=workspace_help)
        windows = self.native_platform == "windows-amd64"
        if windows:
            add_windows_worker_recovery_commands(actions)
            selection = actions.add_parser(
                "candidate-selection", help="read one exact selected Worker candidate"
            )
            selection.add_argument("--plugin-id", required=True)

        add_worker_candidate_commands(
            actions,
            help_text=_WINDOWS_CANDIDATE_HELP if windows else _LINUX_CANDIDATE_HELP,
            native_platform_option=None if windows else self.native_platform,
        )
        release_prefix = "release-" if windows else ""
        actions.add_parser(
            release_prefix + "status",
            help="read the exact native approval" if windows else "read the current Product approval decision",
        )
        add_native_worker_review_commands(
            actions,
            prefix=release_prefix,
            review_help="review the installed backend Wheel" if windows else "verify and review one native Wheel",
            approve_help="approve one exact review" if windows else "approve one unchanged review",
        )
        if windows:
            install = actions.add_parser("release-install", help="install the approved backend")
            install.add_argument("--wheel", required=True)
            install.add_argument("--review-id", required=True)
        revoke = actions.add_parser(
            release_prefix + "revoke",
            help="revoke native approval" if windows else "revoke the current release approval",
        )
        revoke.add_argument("--operation-id", required=True)
        revoke.add_argument("--expected-generation", type=int, required=True)
        add_worker_candidate_opt_in_commands(
            actions, help_text=_WINDOWS_OPT_IN_HELP if windows else _LINUX_OPT_IN_HELP
        )
        if not windows:
            query = actions.add_parser(
                "query", help="query an installed, selected Worker in an existing Session"
            )
            for argument in ("--plugin-id", "--session-file", "--symbol"):
                query.add_argument(argument, required=True)
            install = actions.add_parser("install", help="install the approved native Wheel")
            install.add_argument("--wheel", required=True)
            actions.add_parser("repair-install", help="finish one complete staged install")
            add_posix_worker_recovery_commands(actions)
        return parser

    def _bind_coding_command(
        self, *,
        resolve_layout: Callable[[Path], CodingPluginLifecycleStateLayout],
        product_bootstrap: FreshProductBootstrap[CodingPluginLifecycleStateLayout, Any, Any],
        actions: _NativeWorkerCandidateActions[_ProductT],
    ) -> Callable[[Sequence[str] | None], int]:
        """Bind an installed entry point to the native operator and its original owners."""
        windows = self.native_platform == "windows-amd64"

        def main(argv: Sequence[str] | None = None) -> int:
            return self.run(
                argv,
                program="loushang-worker-windows-candidate" if windows else "loushang-worker-native",
                workspace_help="fenced Coding workspace", resolve_layout=resolve_layout,
                product_bootstrap=product_bootstrap, actions=actions,
                platform_unavailable=(
                    "windows_worker_candidate_platform_closed" if windows else "platform_unsupported"
                ),
                product_unavailable=(
                    "Windows Worker candidate Product is unavailable" if windows
                    else "Coding Worker native Product owner is unsupported"
                ),
            )

        return main

    def run(
        self,
        argv: Sequence[str] | None,
        *,
        program: str,
        workspace_help: str,
        resolve_layout: Callable[[Path], CodingPluginLifecycleStateLayout],
        product_bootstrap: FreshProductBootstrap[CodingPluginLifecycleStateLayout, Any, Any],
        actions: _NativeWorkerCandidateActions[_ProductT],
        platform_unavailable: str,
        product_unavailable: str,
    ) -> int:
        """Keep inert capture and read-only inspection outside Product write custody."""
        args = self.operator_parser(
            program=program, workspace_help=workspace_help
        ).parse_args(argv)
        windows = self.native_platform == "windows-amd64"
        admitted = (
            os.name == "nt" and platform.machine().lower() in {"x86_64", "amd64"}
            if windows
            else os.name == "posix" and sys.platform.startswith("linux")
        )
        if not admitted:
            sys.stderr.write(f"{self.refused}: {platform_unavailable}\n")
            return 1

        def dispatch(workspace: Path) -> dict[str, object]:
            layout = resolve_layout(workspace)
            if args.action == "candidate-status" and actions.open_status is not None:
                with actions.open_status(layout, product_bootstrap.source_catalogs) as owner:
                    return self.read_candidate_status(owner, args.plugin_id)
            if args.action != "candidate-capture":
                application = product_bootstrap.open_installed_application(
                    layout, workspace=workspace, worker_candidates=True, windows_candidate=windows,
                )
                with hold_fenced_application_product(
                    application,
                    actions.product_type,
                    exact_type=windows,
                    error=product_unavailable,
                ) as product:
                    return actions.execute(product, args)
            binding = product_bootstrap.source_catalogs.capture_worker(
                Path(args.wheel).expanduser().absolute(), layout,
                admission=PackageProductLocalWorkerAdmissionV1(
                    contribution_id=args.contribution_id,
                    owner_id=args.owner_id,
                    native_platform=self.native_platform,
                ),
            )
            document: dict[str, object] = {"workerCandidateBinding": binding.to_dict()}
            if self.native_platform == "linux-x86_64":
                document["candidateCapture"] = "recorded"
            document.update(productAdmission="not_checked", productUse="not_checked")
            return document

        return run_package_operator_command(
            args.workspace,
            dispatch,
            not_directory=self.not_directory,
            refused=self.refused,
            failure_reason=partial(package_operator_error_code, fallback=self.failure_code),
            compact=self.compact,
        )

    def read_candidate_status(
        self, owner: _CandidateStatusReader, plugin_id: str,
    ) -> dict[str, object]:
        return read_worker_candidate_status(
            owner, plugin_id, ordinary_session_routing=self.ordinary_session_routing,
        )

    def bind_product_actions(
        self,
        *,
        opt_in_owner: Callable[[_ProductT], _OptInAuthority],
        recover: Callable[[_ProductT, Namespace], dict[str, object] | None],
        release: Callable[[_ProductT, Namespace], dict[str, object]],
        load_query: Callable[[], _WorkerQuery[_ProductT]] | None = None,
    ) -> Callable[[_ProductT, Namespace], dict[str, object]]:
        """Dispatch candidate, Session query, recovery and release under the Product lease."""

        def execute(product: _ProductT, args: Namespace) -> dict[str, object]:
            result = self.execute_candidate_action(
                product, args, opt_in_owner=partial(opt_in_owner, product)
            )
            if result is not None:
                return result
            if load_query is not None and args.action == "query":
                answer = asyncio.run(load_query()(
                    product=product,
                    workspace=product.workspace,
                    plugin_id=args.plugin_id,
                    session_file=Path(args.session_file).expanduser(),
                    symbol=args.symbol,
                ))
                return {"workerQuery": {"text": answer}}
            result = recover(product, args)
            return release(product, args) if result is None else result

        return execute

    def execute_candidate_action(
        self,
        product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
        args: Namespace,
        *,
        opt_in_owner: Callable[[], _OptInAuthority],
    ) -> dict[str, object] | None:
        """Execute the common candidate actions before the native operator's own routes."""
        if self.native_platform == "windows-amd64" and args.action == "candidate-selection":
            return self.read_candidate_selection(
                cast(WindowsLocalWheelProductSessionOwner, product), args.plugin_id
            )
        if args.action in WORKER_CANDIDATE_CHANGE_ACTIONS:
            return self._change_candidate(product, args, opt_in_owner=opt_in_owner)
        if args.action not in WORKER_CANDIDATE_OPT_IN_ACTIONS:
            return None
        owner = opt_in_owner()
        decision: _WorkerCandidateRecord | None
        if args.action == "candidate-status":
            decision = owner.current(args.plugin_id)
        elif args.action == "candidate-allow":
            decision = owner.allow(
                plugin_id=args.plugin_id,
                operation_id=args.operation_id,
                expected_generation=args.expected_generation,
                require_worker=args.require_worker,
            )
        else:
            decision = owner.revoke(
                plugin_id=args.plugin_id,
                operation_id=args.operation_id,
                expected_generation=args.expected_generation,
            )
        return worker_candidate_opt_in_document(
            decision, ordinary_session_routing=self.ordinary_session_routing
        )

    def read_candidate_selection(
        self, product: WindowsLocalWheelProductSessionOwner, plugin_id: str
    ) -> dict[str, object]:
        """Verify selected bytes without issuing a Worker-use receipt."""
        candidate, artifact_digest = _observe_installed_worker_candidate(
            product, plugin_id, product_id=self.product_id,
            native_platform=self.native_platform, label=self.label,
        )
        return {
            "candidateSelection": worker_candidate_selection_document(
                candidate, artifact_digest=artifact_digest,
            ),
            "productUse": "not_checked",
        }

    def _change_candidate(
        self,
        product: PosixLocalWheelProductSessionOwner | WindowsLocalWheelProductSessionOwner,
        args: Namespace,
        *,
        opt_in_owner: Callable[[], _OptInAuthority],
    ) -> dict[str, object]:
        label = self.label

        def require_revoked() -> None:
            decision = opt_in_owner().current(args.plugin_id)
            if decision is not None and decision.action == "allow":
                raise self.error_type(
                    f"{self.error_prefix}_candidate_opt_in_revoke_required",
                    f"{label} candidate opt-in must be revoked",
                )

        windows = self.native_platform == "windows-amd64"
        binding, snapshot, installed = _capture_worker_candidate_installations(
            product,
            args.plugin_id,
            args.artifact_digest,
            product_id=self.product_id,
            label=label,
        )
        if (
            windows
            and args.action in {"candidate-update", "candidate-disable", "candidate-remove"}
            and len(installed) != 1
        ):
            raise ValueError(f"{label} candidate installation changed")
        if len(installed) > 1:
            raise ValueError(f"{label} candidate installation is ambiguous")
        selected = installed[0] if installed else None
        revision = None if selected is None else selected.selection.package_revision
        document: dict[str, object] = (
            {}
            if windows
            else {"productSelection": "not_checked", "productUse": "not_checked"}
        )
        if args.action == "candidate-install":
            lifecycle, inventory_revision, already_installed = _install_worker_candidate(
                product,
                binding,
                snapshot,
                selected,
                product_id=self.product_id,
                plugin_id=args.plugin_id,
                operation_id=args.operation_id,
                label=label,
                reinstall_removed=not windows,
                refresh_inventory=windows,
            )
            install_result = {
                "pluginId": args.plugin_id,
                "artifactDigest": args.artifact_digest,
                "inventoryRevision": inventory_revision,
                "alreadyInstalled": already_installed,
            }
            if not windows:
                install_result["lifecycle"] = lifecycle
                document["productAdmission"] = "installed"
            return {"candidateInstall": install_result, **document}
        if args.action == "candidate-update":
            lifecycle, inventory_revision, already_updated = _update_worker_candidate(
                product,
                binding,
                snapshot,
                selected,
                args,
                product_id=self.product_id,
                label=label,
                require_revoked=require_revoked,
                error_type=self.error_type,
                error_code=f"{self.error_prefix}_candidate_update_selection_stale",
                post_selection_error_type=None if windows else self.error_type,
            )
            update_result = {
                "pluginId": args.plugin_id,
                "fromArtifactDigest": args.from_artifact_digest,
                "artifactDigest": args.artifact_digest,
                "inventoryRevision": inventory_revision,
                "alreadyUpdated": already_updated,
            }
            if not windows:
                update_result["lifecycle"] = lifecycle
                document["productAdmission"] = "installed"
            return {"candidateUpdate": update_result, **document}

        action = cast(
            Literal["enable", "disable", "remove"], args.action.removeprefix("candidate-")
        )
        if windows and action == "enable" and revision is None:
            raise ValueError(f"{label} candidate is not installed")
        if windows and action == "remove":
            require_revoked()
        if revision is not None and not _worker_candidate_revision_matches(
            revision, binding
        ):
            changed = "selection" if windows and action == "enable" else "installation"
            raise ValueError(f"{label} candidate {changed} changed")
        if not windows and action == "remove":
            require_revoked()
        if selected is None:
            raise ValueError(f"{label} candidate installation changed")
        operation, inventory_revision = _change_worker_candidate_lifecycle(
            product,
            binding,
            snapshot,
            selected,
            action=action,
            operation_id=args.operation_id,
            expected_inventory_revision=args.expected_inventory_revision,
            label=label,
            unsettled_message=(
                f"{label} candidate change did not settle"
                if windows and action != "enable"
                else f"{label} candidate enable did not settle"
            ),
        )
        if action == "remove":
            document["packageRetirement"] = "not_checked"
        return {
            "candidateManagementOperation": operation,
            "inventoryRevision": inventory_revision,
            **document,
        }


def worker_candidate_opt_in_document(
    decision: _WorkerCandidateRecord | None, *, ordinary_session_routing: str | None
) -> dict[str, object]:
    document: dict[str, object] = {
        "candidateOptInDecision": None if decision is None else decision.to_dict(),
        "defaultSessionRouting": "closed",
    }
    if ordinary_session_routing is not None:
        document["ordinarySessionRouting"] = ordinary_session_routing
    return document


class _CandidateSelectionEvidence(Protocol):
    @property
    def candidate(self) -> WorkerPackageCandidateV1: ...
    @property
    def artifact_digest(self) -> str: ...
    @property
    def native_platform(self) -> str: ...


class _CandidateStatusDecision(_WorkerCandidateRecord, Protocol):
    @property
    def action(self) -> str: ...
    @property
    def opt_in(self) -> ProductWorkerOptInFacts | None: ...


class _CandidateStatusReader(Protocol):
    @property
    def selected_manifests(self) -> PackageProductSelectedManifestReadPort: ...

    def worker_opt_in_decision(self, plugin_id: str) -> _CandidateStatusDecision | None: ...

    def selected_worker_candidate_evidence(self, plugin_id: str) -> _CandidateSelectionEvidence: ...


def worker_candidate_selection_document(
    candidate: WorkerPackageCandidateV1, *, artifact_digest: str | None = None,
) -> dict[str, object]:
    document: dict[str, object] = {"stage": "observed_in_read"}
    if artifact_digest is not None:
        document["pluginId"] = candidate.plugin_id
    document["pluginVersion"] = candidate.plugin_version
    if artifact_digest is not None:
        document["artifactDigest"] = artifact_digest
    document["executableDigest"] = candidate.executable_digest
    return document


def read_worker_candidate_status(
    owner: _CandidateStatusReader,
    plugin_id: str,
    *,
    ordinary_session_routing: str | None,
) -> dict[str, object]:
    """Join read-only selection and opt-in observations as partial evidence."""

    before = owner.selected_manifests.capture_plugin_desired_selection_for(plugin_id)
    decision_before = owner.worker_opt_in_decision(plugin_id)
    selection: dict[str, object] = {"stage": "not_selected"}
    evidence: _CandidateSelectionEvidence | None = None
    if before.desired_state == "installed_enabled":
        try:
            evidence = owner.selected_worker_candidate_evidence(plugin_id)
        except PackageProductRuntimeReadError as error:
            if error.code != "package_product_root_not_selected":
                raise
            selection = {"stage": "blocked", "reasonCode": error.code}
        else:
            selection = worker_candidate_selection_document(evidence.candidate)
    after = owner.selected_manifests.capture_plugin_desired_selection_for(plugin_id)
    decision_after = owner.worker_opt_in_decision(plugin_id)
    stale = (
        before.inventory_revision != after.inventory_revision
        or decision_before != decision_after
    )
    if stale:
        selection = {"stage": "stale_evidence"}
        alignment = "stale_evidence"
    elif selection["stage"] == "blocked":
        alignment = "blocked"
    elif evidence is None:
        alignment = "not_selected"
    elif decision_after is None or decision_after.action != "allow":
        alignment = "not_allowed"
    else:
        opt_in = decision_after.opt_in
        candidate = evidence.candidate
        alignment = (
            "identity_match_in_read"
            if opt_in is not None
            and opt_in.plugin_id == candidate.plugin_id
            and opt_in.contribution_id == candidate.contribution_id
            and opt_in.owner_id == candidate.owner_id
            and opt_in.artifact_digest == evidence.artifact_digest
            and opt_in.native_platform == evidence.native_platform
            else "identity_mismatch"
        )
    return {
        **worker_candidate_opt_in_document(
            decision_after, ordinary_session_routing=ordinary_session_routing
        ),
        "candidateStatusVersion": 2,
        "snapshotStatus": "stale_evidence" if stale else "partial_evidence",
        "desiredInventoryRevision": after.inventory_revision,
        "candidateSelection": selection,
        "candidateOptInAlignment": alignment,
        "productUse": "not_checked",
    }
