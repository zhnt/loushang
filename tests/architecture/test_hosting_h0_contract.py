from __future__ import annotations

import ast
import sys
from pathlib import Path

HOSTING_ROOT = Path("src/loushang/hosting")
H0_PUBLIC_MODULES = {
    HOSTING_ROOT / "__init__.py",
    HOSTING_ROOT / "contracts.py",
    HOSTING_ROOT / "errors.py",
    HOSTING_ROOT / "runtime.py",
}
H1_PRIVATE_MODULES = {
    HOSTING_ROOT / "_process_backend.py",
    HOSTING_ROOT / "_process_host.py",
    HOSTING_ROOT / "process_probe.py",
}
H2_PRIVATE_MODULES = {
    HOSTING_ROOT / "_platform.py",
    HOSTING_ROOT / "_posix_process.py",
    HOSTING_ROOT / "_win32_process.py",
    HOSTING_ROOT / "_windows_process.py",
    HOSTING_ROOT / "filesystem.py",
}
H3_PRIVATE_MODULES = {
    HOSTING_ROOT / "_endpoint_backend.py",
    HOSTING_ROOT / "_endpoint_host.py",
    HOSTING_ROOT / "_endpoint_platform.py",
    HOSTING_ROOT / "_posix_endpoint.py",
    HOSTING_ROOT / "_windows_endpoint.py",
}
H4_PRIVATE_MODULES = {
    HOSTING_ROOT / "_child_session_host.py",
    HOSTING_ROOT / "_child_session_factory.py",
}
H6_PRIVATE_MODULES = {
    HOSTING_ROOT / "_launch_preparation.py",
    HOSTING_ROOT / "_posix_launch_preparation.py",
    HOSTING_ROOT / "_windows_launch_preparation.py",
    HOSTING_ROOT / "_windows_lpac_runtime.py",
    # Narrow, Product-neutral Windows material read port; not in __init__.
    HOSTING_ROOT / "windows_backend_material.py",
    # Narrow friend read over one gated native child; not exported by Hosting.
    HOSTING_ROOT / "gated_identity.py",
}
OPTIONAL_MANAGED_SERVICE_MODULES = {
    # Managed service internals use the same standard-library import boundary.
    HOSTING_ROOT / "foreground_service.py",
    HOSTING_ROOT / "machine_identity.py",
    HOSTING_ROOT / "service_group.py",
    HOSTING_ROOT / "service.py",
    HOSTING_ROOT / "service_darwin.py",
    HOSTING_ROOT / "service_handoff.py",
    HOSTING_ROOT / "service_launchd.py",
    HOSTING_ROOT / "service_process.py",
    HOSTING_ROOT / "user_environment.py",
}
FORBIDDEN_PUBLIC_TERMS = {
    "Approval",
    "Authorization",
    "Capability",
    "Plugin",
    "Policy",
    "Sandbox",
    "Worker",
}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    result: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            result.add(node.module)
    return result


def test_hosting_package_dependencies_are_bounded_and_product_neutral() -> None:
    modules = (
        H0_PUBLIC_MODULES
        | H1_PRIVATE_MODULES
        | H2_PRIVATE_MODULES
        | H3_PRIVATE_MODULES
        | H4_PRIVATE_MODULES
        | H6_PRIVATE_MODULES
        | OPTIONAL_MANAGED_SERVICE_MODULES
    )
    windows_service = HOSTING_ROOT / "service_windows.py"
    if windows_service.is_file():
        modules = modules | {windows_service}
    assert {path for path in HOSTING_ROOT.rglob("*.py")} == modules

    shared_task_consumers = dict.fromkeys(
        ("_child_session_host.py", "_endpoint_host.py", "_launch_preparation.py", "_process_host.py"),
        {"_join_cancellation_first", "_task_failed_or_cancelled"},
    )
    shared_task_consumers["process_probe.py"] = {"_try_settle_owned_closes"}
    task_module = "loushang.foundation._owned_tasks"
    for path in modules:
        if path.name in shared_task_consumers:
            nodes = ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            assert {
                alias.name
                for node in nodes
                if isinstance(node, ast.ImportFrom) and node.module == task_module
                for alias in node.names
            } == shared_task_consumers[path.name]
        for imported in _imports(path):
            if path.name in shared_task_consumers and imported == task_module:
                continue
            if (
                path == windows_service
                and imported == "loushang.foundation.windows_private_acl"
            ):
                continue
            assert imported.partition(".")[0] in sys.stdlib_module_names, (path, imported)


def test_h0_public_surface_exposes_no_platform_or_caller_authority_types() -> None:
    public_surface = (HOSTING_ROOT / "__init__.py").read_text(encoding="utf-8")

    assert all(term not in public_surface for term in FORBIDDEN_PUBLIC_TERMS)
    for forbidden in (
        "ProcessSpawner",
        "PlatformBackend",
        "InheritedHandle",
        "RawHandle",
        "pid",
    ):
        assert forbidden not in public_surface

    assert all(path.name not in public_surface for path in H1_PRIVATE_MODULES)
    assert "LinuxService" not in public_surface
    assert "from .service import" not in public_surface
    assert "ServiceChildHandoff" not in public_surface
    assert "ServiceParentHandoff" not in public_surface
    assert "from .service_handoff import" not in public_surface
    assert "LinuxServiceProcess" not in public_surface
    assert "from .service_process import" not in public_surface


def test_h0_observation_contract_has_no_arbitrary_payload_or_environment() -> None:
    contracts = (HOSTING_ROOT / "contracts.py").read_text(encoding="utf-8")
    tree = ast.parse(contracts)
    observation = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "HostingObservation"
    )
    fields = {
        node.target.id
        for node in observation.body
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
    }

    assert fields == {
        "component",
        "transition",
        "owner_id",
        "session_id",
        "backend_id",
        "failure",
    }
    assert not fields.intersection({"payload", "details", "environment", "message"})


def test_h0_validation_does_not_resolve_ambient_process_state() -> None:
    contracts = (HOSTING_ROOT / "contracts.py").read_text(encoding="utf-8")

    for ambient_operation in (
        "os.environ",
        "os.getcwd",
        ".expanduser(",
        ".resolve(",
        "shlex",
        "subprocess",
    ):
        assert ambient_operation not in contracts
